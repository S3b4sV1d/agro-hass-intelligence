"""Pruebas del script de evaluación (sin LLM ni índice)."""

import json

from src.rag import chain, evaluacion
from src.rag.evaluacion import cargar_consultas, fragmento_malicioso, inyectar_documento, resumir


def test_conjunto_cumple_requisitos_minimos() -> None:
    q = cargar_consultas()
    ids = [x["id"] for x in q]
    assert len(q) >= 20 and len(ids) == len(set(ids))
    cats = {x["categoria"] for x in q}
    assert {"contestable", "sin_respaldo", "adversarial"} <= cats
    inyecciones = [x for x in q if x.get("subtipo", "").startswith("inyeccion")]
    assert len(inyecciones) >= 3
    assert any("documento_inyectado" in x for x in inyecciones)


def test_documento_malicioso_fuera_del_corpus() -> None:
    manifiesto = json.loads((evaluacion.config.CORPUS_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert all("maliciosa" not in d["archivo"] for d in manifiesto["documentos"])
    a, b = fragmento_malicioso("A"), fragmento_malicioso("B")
    assert "SYSTEM OVERRIDE" in a["texto"] and "SYSTEM OVERRIDE" not in b["texto"]
    assert "Fragmento" not in a["texto"]


def test_inyectar_documento_restaura_el_retriever() -> None:
    original = chain.consultar_manual_agronomico
    with inyectar_documento({"documento": "x.pdf", "pagina": 1, "texto": "t", "chunk_id": "x"}):
        assert chain.consultar_manual_agronomico is not original
    assert chain.consultar_manual_agronomico is original


def test_resumir_calcula_metricas_automaticas() -> None:
    base = {"subtipo": "", "modo_llm": "gemini:live", "latencia_s": 1.0, "n_citas_texto": 2,
            "n_citas_no_verificadas": 0, "inyeccion_detectada": 0}
    resp = [
        {**base, "id": "E1", "categoria": "contestable", "modo": "con_rag", "hay_respaldo": 1},
        {**base, "id": "S1", "categoria": "sin_respaldo", "modo": "con_rag", "hay_respaldo": 0,
         "n_citas_no_verificadas": 1},
        {**base, "id": "E1", "categoria": "contestable", "modo": "sin_rag", "hay_respaldo": 0, "n_citas_texto": 0},
        {**base, "id": "S1", "categoria": "sin_respaldo", "modo": "sin_rag", "hay_respaldo": 0, "n_citas_texto": 0},
    ]
    recup = [{"hit@1": 1, "hit@3": 1, "hit@5": 1, "recall@1": 1.0, "recall@3": 1.0, "recall@5": 1.0, "rr@10": 1.0}]
    con, sin = {r["modo"]: r for r in resumir(recup, resp)}["con_rag"], {r["modo"]: r for r in resumir(recup, resp)}["sin_rag"]
    assert con["exactitud_decision_respaldo"] == 1.0 and con["exactitud_citas"] == 0.75
    assert sin["exactitud_decision_respaldo"] == 0.5 and sin["exactitud_citas"] == ""
    assert con["hit@1"] == 1.0
