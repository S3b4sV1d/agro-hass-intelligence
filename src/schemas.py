"""Contratos de datos Pydantic congelados para la integración entre los 4 módulos."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


ClaseVisual = Literal[
    "hoja_sana",
    "mancha_visible",
    "dano_mecanico",
    "no_evaluable",
]


class ParcelaInput(BaseModel):
    """Datos tabulares de entrada para una parcela y campaña."""

    parcela: str = Field(..., min_length=1, description="Identificador de parcela, ej. P-01")
    campana: str = Field(..., min_length=1, description="Campaña agrícola, ej. 2026-II")
    variedad: str = Field(default="Hass", min_length=1)
    edad_cultivo_anios: float = Field(..., ge=0.0, le=80.0)
    area_ha: float = Field(..., gt=0.0, le=5000.0)
    temperatura_media_c: float = Field(..., ge=-5.0, le=50.0)
    precipitacion_mm: float = Field(..., ge=0.0, le=10000.0)
    riego: str = Field(..., min_length=1)
    fertilizacion: str = Field(..., min_length=1)
    rendimiento_previo_t_ha: Optional[float] = Field(default=None, ge=0.0, le=60.0)


class PrediccionRendimiento(BaseModel):
    """Contrato de salida del módulo ML (Integrante 2)."""

    parcela: str
    rendimiento_estimado_t_ha: float = Field(..., ge=0.0)
    error_esperado_mae: float = Field(..., ge=0.0)
    intervalo: list[float] = Field(..., min_length=2, max_length=2)
    modelo_usado: str


class HallazgoVisual(BaseModel):
    """Contrato de salida del módulo de Visión Computacional (Integrante 3)."""

    clase: ClaseVisual
    confianza: float = Field(..., ge=0.0, le=1.0)
    es_evaluable: bool
    advertencia: str


class FragmentoDocumento(BaseModel):
    """Fragmento recuperado con trazabilidad de fuente y página."""

    documento: str
    pagina: int = Field(..., ge=1)
    texto: str


class ConsultaRAG(BaseModel):
    """Contrato de salida del módulo RAG (Integrante 4)."""

    hay_respaldo: bool
    fragmentos: list[FragmentoDocumento]


class FichaParcela(BaseModel):
    """Contrato de salida estructurada del asistente / LangGraph."""

    parcela: str
    rendimiento_estimado_t_ha: float
    hallazgo_visual: str
    incertidumbre: str
    fuentes: list[str]
    recomendacion_de_monitoreo: str
    requiere_aprobacion_humana: bool


class N8nWebhookPayload(BaseModel):
    """Payload JSON enviado por LangGraph al Webhook de n8n (Integrante 1 -> Integrante 2)."""

    parcela: str
    rendimiento_estimado_t_ha: float
    hallazgo_visual: str
    confianza_visual: float = Field(..., ge=0.0, le=1.0)
    requiere_aprobacion_humana: bool
    recomendacion_de_monitoreo: str
    fuentes: list[str]
