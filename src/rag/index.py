"""Construcción reproducible del índice vectorial FAISS del corpus.

Un solo comando (descarga/verifica el corpus, fragmenta, embebe e indexa):
    python -m src.rag.index
Opciones:
    --modelo e5-small|e5-base|minilm-l12   (por defecto: RAG_EMBED_MODELO)
    --salida RUTA                          (por defecto: RAG_INDICE_DIR)
"""

from __future__ import annotations

import argparse
import json
import logging
import platform
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import faiss
import numpy as np

from src.rag import config, ingesta
from src.rag.descargar_corpus import cargar_manifiesto, preparar_corpus
from src.rag.embeddings import obtener_embebedor

logger = logging.getLogger(__name__)

ARCHIVO_INDICE = "index.faiss"
ARCHIVO_FRAGMENTOS = "fragmentos.jsonl"
ARCHIVO_META = "meta.json"


def _versiones() -> dict[str, str]:
    """Versiones de librerías relevantes para reproducibilidad."""
    salida = {"python": platform.python_version()}
    for pkg in ("sentence-transformers", "transformers", "torch", "faiss-cpu", "pypdf", "numpy"):
        try:
            salida[pkg] = version(pkg)
        except PackageNotFoundError:
            salida[pkg] = "no instalado"
    return salida


def construir_indice(clave_modelo: str | None = None, salida: Path | None = None,
                     revision: str | None = None) -> dict:
    """Construye y persiste el índice. Devuelve los metadatos guardados."""
    clave_modelo = clave_modelo or config.RAG_EMBED_MODELO
    if revision is None and clave_modelo == config.RAG_EMBED_MODELO:
        revision = config.RAG_EMBED_REVISION  # la revisión fijada solo aplica a su propio modelo
    salida = salida or config.INDICE_DIR
    salida.mkdir(parents=True, exist_ok=True)

    estados = preparar_corpus()
    fallidos = {k: v for k, v in estados.items() if v not in {"ok", "descargado_ok"}}
    if fallidos:
        raise RuntimeError(f"Corpus incompleto o alterado: {fallidos}")

    t0 = time.perf_counter()
    fragmentos = ingesta.fragmentar_corpus(config.CORPUS_DIR, config.CORPUS_DIR / "manifest.json")
    embebedor = obtener_embebedor(clave_modelo, revision)
    vectores = embebedor.pasajes([f.texto for f in fragmentos])

    indice = faiss.IndexFlatIP(embebedor.dimension)  # búsqueda exacta por coseno
    indice.add(vectores)
    faiss.write_index(indice, str(salida / ARCHIVO_INDICE))
    ingesta.guardar_jsonl(fragmentos, salida / ARCHIVO_FRAGMENTOS)

    meta = {
        "creado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modelo_clave": clave_modelo,
        "modelo_repo": embebedor.espec.repo,
        "modelo_revision": embebedor.revision,
        "dimension": embebedor.dimension,
        "metrica": "coseno (producto interno sobre vectores normalizados)",
        "n_fragmentos": len(fragmentos),
        "chunking": {"tam_chars": ingesta.TAM_CHUNK, "solape_chars": ingesta.SOLAPE,
                     "min_chars": ingesta.MIN_CHARS_CHUNK, "cruza_paginas": False},
        "corpus": {d.id: d.sha256 for d in cargar_manifiesto()},
        "versiones": _versiones(),
        "segundos_construccion": round(time.perf_counter() - t0, 1),
    }
    (salida / ARCHIVO_META).write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Índice %s: %d fragmentos en %.1fs -> %s", clave_modelo, len(fragmentos),
                meta["segundos_construccion"], salida)
    return meta


def main() -> int:
    """CLI de indexación."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Construye el índice FAISS del RAG.")
    parser.add_argument("--modelo", default=None)
    parser.add_argument("--salida", type=Path, default=None)
    args = parser.parse_args()
    meta = construir_indice(args.modelo, args.salida)
    print(json.dumps({k: meta[k] for k in ("modelo_repo", "modelo_revision", "n_fragmentos")}, indent=2))
    return 0


if __name__ == "__main__":
    np.random.seed(config.SEMILLA)
    sys.exit(main())
