"""Pruebas de la interfaz pública del RAG (Fase 1: versión provisional)."""

from pathlib import Path

import pytest

from src.rag import config, retriever
from src.rag.retriever import DOCUMENTO_DEMO, consultar_manual_agronomico
from src.schemas import ConsultaRAG


@pytest.fixture
def sin_indice(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Apunta el índice a una carpeta vacía para simular que no existe."""
    monkeypatch.setattr(config, "INDICE_DIR", tmp_path / "no_existe")


@pytest.mark.parametrize("consulta", ["", "   ", None, 123])
def test_consulta_vacia_o_invalida_no_tiene_respaldo(consulta: object) -> None:
    salida = consultar_manual_agronomico(consulta)  # type: ignore[arg-type]
    assert ConsultaRAG(**salida).hay_respaldo is False
    assert salida["fragmentos"] == []


def test_modo_auto_sin_indice_devuelve_demo_marcado(
    monkeypatch: pytest.MonkeyPatch, sin_indice: None
) -> None:
    monkeypatch.setattr(config, "RAG_MODO", "auto")
    salida = consultar_manual_agronomico("inspección por manchas foliares")
    validado = ConsultaRAG(**salida)
    assert salida["modo"] == retriever.MODO_DEMO
    assert all(f.documento == DOCUMENTO_DEMO for f in validado.fragmentos)
    assert "NO ES EVIDENCIA" in validado.fragmentos[0].texto


def test_modo_indice_sin_indice_declara_sin_respaldo(
    monkeypatch: pytest.MonkeyPatch, sin_indice: None
) -> None:
    monkeypatch.setattr(config, "RAG_MODO", "indice")
    salida = consultar_manual_agronomico("inspección por manchas foliares")
    assert salida["hay_respaldo"] is False
    assert salida["modo"] == retriever.MODO_SIN_RESPALDO
    assert "no disponible" in salida["motivo"]


def test_modo_demo_forzado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "RAG_MODO", "demo")
    salida = consultar_manual_agronomico("riego en palta Hass", top_k=2)
    assert salida["modo"] == retriever.MODO_DEMO
    assert len(salida["fragmentos"]) <= 2


@pytest.mark.parametrize("top_k, esperado", [(0, 1), (-5, 1), (None, 4), (999, 20)])
def test_top_k_se_acota(monkeypatch: pytest.MonkeyPatch, top_k: int | None, esperado: int) -> None:
    monkeypatch.setattr(config, "RAG_TOP_K", 4)
    assert retriever._normalizar_top_k(top_k) == esperado


def test_error_inesperado_no_rompe_el_agente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "RAG_MODO", "auto")

    def _falla(consulta: str, top_k: int) -> dict:
        raise ValueError("fallo simulado")

    monkeypatch.setattr(retriever, "_recuperar_desde_indice", _falla)
    salida = consultar_manual_agronomico("consulta cualquiera")
    assert salida["hay_respaldo"] is False
    assert "ValueError" in salida["motivo"]


def test_firma_compatible_con_el_agente() -> None:
    """El agente llama con un único argumento posicional."""
    salida = consultar_manual_agronomico("plan de inspección")
    ConsultaRAG(**salida)
