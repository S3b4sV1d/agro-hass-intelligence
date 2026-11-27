"""Puertos (Protocols) y adaptadores por defecto para desacoplar los módulos del grafo."""

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

import requests

from configs import settings
from src.ml.predict import predecir_rendimiento
from src.rag.retriever import consultar_manual_agronomico
from src.vision.predict import analizar_imagen_cultivo


@runtime_checkable
class YieldPredictor(Protocol):
    """Puerto para predicción tabular de rendimiento (t/ha)."""

    def predict(self, datos_parcela: dict[str, Any]) -> dict[str, Any]:
        """Estima el rendimiento de una parcela a partir de datos tabulares."""
        ...


@runtime_checkable
class VisionAnalyzer(Protocol):
    """Puerto para análisis visual de fotografías de cultivo."""

    def analyze(self, ruta_imagen: str) -> dict[str, Any]:
        """Clasifica una fotografía de cultivo e informa confianza y evaluabilidad."""
        ...


@runtime_checkable
class ManualRetriever(Protocol):
    """Puerto para recuperación documental (RAG) sobre manuales agronómicos."""

    def retrieve(self, consulta: str, top_k: int = 4) -> dict[str, Any]:
        """Recupera fragmentos verificables del corpus documental."""
        ...


@runtime_checkable
class ReportDispatcher(Protocol):
    """Puerto para despacho de fichas consolidadas hacia sistemas externos (p. ej. n8n)."""

    def dispatch(
        self,
        payload: dict[str, Any],
        *,
        webhook_url: str | None = None,
        enabled: bool = True,
    ) -> dict[str, Any]:
        """Envía el payload de la ficha y devuelve el estado del despacho."""
        ...


class DefaultYieldPredictor:
    """Adaptador por defecto que delega en ``src.ml.predict.predecir_rendimiento``."""

    def predict(self, datos_parcela: dict[str, Any]) -> dict[str, Any]:
        """Delega la predicción tabular al stub/modelo ML."""
        return predecir_rendimiento(datos_parcela)


class DefaultVisionAnalyzer:
    """Adaptador por defecto que delega en ``src.vision.predict.analizar_imagen_cultivo``."""

    def analyze(self, ruta_imagen: str) -> dict[str, Any]:
        """Delega el análisis de imagen al stub/modelo de visión."""
        return analizar_imagen_cultivo(ruta_imagen)


class DefaultManualRetriever:
    """Adaptador por defecto que delega en ``src.rag.retriever.consultar_manual_agronomico``."""

    def retrieve(self, consulta: str, top_k: int = 4) -> dict[str, Any]:
        """Delega la búsqueda documental al stub/índice RAG."""
        return consultar_manual_agronomico(consulta, top_k=top_k)


class N8nReportDispatcher:
    """Adaptador por defecto para envío HTTP al webhook de n8n con fallback seguro."""

    def dispatch(
        self,
        payload: dict[str, Any],
        *,
        webhook_url: str | None = None,
        enabled: bool = True,
    ) -> dict[str, Any]:
        """Envía el payload al webhook de n8n o devuelve un estado fallback sin lanzar excepción."""
        target_url = webhook_url if webhook_url is not None else settings.N8N_WEBHOOK_URL
        if not enabled or not target_url:
            return {
                "enviado": False,
                "modo": "local_fallback",
                "detalle": "Envío a n8n desactivado por el usuario.",
            }

        try:
            resp = requests.post(
                target_url,
                json=payload,
                timeout=settings.N8N_TIMEOUT_SECONDS,
            )
            return {
                "enviado": resp.ok,
                "modo": "n8n_webhook",
                "status_code": resp.status_code,
                "detalle": "Webhook ejecutado correctamente" if resp.ok else resp.text[:200],
            }
        except requests.RequestException as exc:
            return {
                "enviado": False,
                "modo": "offline_fallback" if settings.DEMO_MODE else "error_fallback",
                "detalle": f"n8n no disponible ({exc}); ficha conservada localmente.",
            }


@dataclass(frozen=True)
class ServiceBundle:
    """Contenedor inmutable de puertos para inyección en LangGraph y pruebas."""

    yield_predictor: YieldPredictor
    vision_analyzer: VisionAnalyzer
    manual_retriever: ManualRetriever
    report_dispatcher: ReportDispatcher


def get_default_services() -> ServiceBundle:
    """Construye el ``ServiceBundle`` con las implementaciones por defecto."""
    return ServiceBundle(
        yield_predictor=DefaultYieldPredictor(),
        vision_analyzer=DefaultVisionAnalyzer(),
        manual_retriever=DefaultManualRetriever(),
        report_dispatcher=N8nReportDispatcher(),
    )
