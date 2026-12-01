"""Pruebas automáticas para verificar que todos los módulos cumplen los contratos."""

import pytest

from src.ml.predict import predecir_rendimiento
from src.rag.retriever import consultar_manual_agronomico
from src.schemas import (
    ConsultaRAG,
    HallazgoVisual,
    N8nWebhookPayload,
    ParcelaInput,
    PrediccionRendimiento,
)
from src.vision.predict import analizar_imagen_cultivo


def test_contrato_ml() -> None:
    entrada = ParcelaInput(
        parcela="P-01",
        campana="2026-II",
        edad_cultivo_anios=6.0,
        area_ha=3.5,
        temperatura_media_c=21.0,
        precipitacion_mm=80.0,
        riego="Goteo",
        fertilizacion="NPK",
        rendimiento_previo_t_ha=15.0,
    )
    salida = predecir_rendimiento(entrada.model_dump())
    validado = PrediccionRendimiento(**salida)
    assert validado.parcela == "P-01"
    assert validado.intervalo[0] <= validado.rendimiento_estimado_t_ha <= validado.intervalo[1]


def test_contrato_vision() -> None:
    salida = analizar_imagen_cultivo("muestra_hoja.jpg")
    validado = HallazgoVisual(**salida)
    assert 0.0 <= validado.confianza <= 1.0


def test_contrato_rag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("src.rag.config.RAG_MODO", "demo")
    salida = consultar_manual_agronomico("inspección por manchas foliares", top_k=2)
    validado = ConsultaRAG(**salida)
    assert validado.hay_respaldo is True
    assert len(validado.fragmentos) >= 1


def test_contrato_n8n_payload() -> None:
    payload = N8nWebhookPayload(
        parcela="P-01",
        rendimiento_estimado_t_ha=14.8,
        hallazgo_visual="mancha_visible",
        confianza_visual=0.87,
        requiere_aprobacion_humana=True,
        recomendacion_de_monitoreo="Inspección presencial en campo.",
        fuentes=["inia_pe_cosecha_hass_2011.pdf p.12"],
    )
    assert payload.requiere_aprobacion_humana is True
