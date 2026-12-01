"""Pruebas offline de integridad del manifiesto y de los PDFs versionados del corpus."""

import json
import re

import pytest

from src.rag import config
from src.rag.descargar_corpus import MANIFEST, cargar_manifiesto, sha256_de

CAMPOS = {"id", "archivo", "titulo", "autor", "institucion", "anio", "url", "procedencia",
          "licencia", "redistribuible", "sha256", "paginas"}


def test_manifiesto_completo_y_ids_unicos() -> None:
    datos = json.loads(MANIFEST.read_text(encoding="utf-8"))
    docs = datos["documentos"]
    assert len(docs) >= 3
    for d in docs:
        faltan = CAMPOS - d.keys()
        assert not faltan, f"{d.get('id')}: faltan {faltan}"
        assert re.fullmatch(r"[0-9a-f]{64}", d["sha256"])
        assert d["url"].startswith(("http://", "https://"))
    ids = [d["id"] for d in docs]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("doc", [d for d in cargar_manifiesto() if d.redistribuible], ids=lambda d: d.id)
def test_pdf_redistribuible_versionado_y_hash_correcto(doc) -> None:
    ruta = config.CORPUS_DIR / doc.archivo
    assert ruta.exists(), f"{doc.archivo} debe estar versionado en docs/corpus/"
    assert sha256_de(ruta) == doc.sha256


def test_gitignore_excluye_no_redistribuibles() -> None:
    reglas = (config.CORPUS_DIR / ".gitignore").read_text(encoding="utf-8").split()
    for doc in cargar_manifiesto():
        if not doc.redistribuible:
            assert doc.archivo in reglas, f"{doc.archivo} no está en docs/corpus/.gitignore"
