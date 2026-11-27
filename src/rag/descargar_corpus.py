"""Descarga y verifica el corpus documental del RAG a partir de docs/corpus/manifest.json.

Uso:
    python -m src.rag.descargar_corpus            # descarga lo que falte y verifica todo
    python -m src.rag.descargar_corpus --verificar  # solo verifica, sin descargar

Los PDFs con ``redistribuible=false`` no se versionan en Git: se descargan desde su URL
oficial y se aceptan solo si su SHA-256 coincide con el del manifiesto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from src.rag import config

logger = logging.getLogger(__name__)

MANIFEST = config.CORPUS_DIR / "manifest.json"
USER_AGENT = "AgroHass-RAG-corpus/1.0"
TIMEOUT_S = 180


@dataclass(frozen=True)
class Documento:
    """Entrada del manifiesto necesaria para descargar y verificar un PDF."""

    id: str
    archivo: str
    url: str
    sha256: str
    redistribuible: bool


def cargar_manifiesto(ruta: Path = MANIFEST) -> list[Documento]:
    """Lee el manifiesto y devuelve la lista de documentos."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return [
        Documento(d["id"], d["archivo"], d["url"], d["sha256"].lower(), bool(d["redistribuible"]))
        for d in datos["documentos"]
    ]


def sha256_de(ruta: Path) -> str:
    """Calcula el SHA-256 de un archivo leyéndolo por bloques."""
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _descargar(doc: Documento, destino: Path) -> None:
    """Descarga a un archivo temporal y solo lo renombra si el hash coincide."""
    tmp = destino.with_suffix(".part")
    req = urllib.request.Request(doc.url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp, tmp.open("wb") as f:
        f.write(resp.read())
    obtenido = sha256_de(tmp)
    if obtenido != doc.sha256:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"SHA-256 distinto para {doc.id}: {obtenido} != {doc.sha256}")
    tmp.replace(destino)


def preparar_corpus(solo_verificar: bool = False, carpeta: Path | None = None) -> dict[str, str]:
    """Descarga los PDFs faltantes y verifica todos. Devuelve {id: estado}."""
    carpeta = carpeta or config.CORPUS_DIR
    estados: dict[str, str] = {}
    for doc in cargar_manifiesto():
        destino = carpeta / doc.archivo
        try:
            if not destino.exists():
                if solo_verificar:
                    estados[doc.id] = "falta"
                    continue
                logger.info("Descargando %s", doc.id)
                _descargar(doc, destino)
                estados[doc.id] = "descargado_ok"
            elif sha256_de(destino) == doc.sha256:
                estados[doc.id] = "ok"
            else:
                estados[doc.id] = "hash_distinto"
        except Exception as exc:  # red caída, 404, hash distinto
            logger.error("No se pudo preparar %s: %s", doc.id, exc)
            estados[doc.id] = f"error: {type(exc).__name__}"
    return estados


def main() -> int:
    """Punto de entrada CLI; código de salida 1 si algún documento no queda verificado."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verificar", action="store_true", help="solo verificar, sin descargar")
    args = parser.parse_args()

    estados = preparar_corpus(solo_verificar=args.verificar)
    for doc_id, estado in estados.items():
        print(f"{estado:>16}  {doc_id}")
    return 0 if all(e in {"ok", "descargado_ok"} for e in estados.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
