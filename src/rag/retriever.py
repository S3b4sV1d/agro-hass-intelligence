"""Interfaz pública del módulo RAG: ``consultar_manual_agronomico``.

Contrato de salida: ``src.schemas.ConsultaRAG`` (congelado). Se añaden claves extra
opcionales que Pydantic ignora al validar el contrato:
    - nivel superior: ``modo`` (demo_provisional | indice | sin_respaldo) y ``motivo``.
    - por fragmento: ``chunk_id`` y ``score`` (se llenarán con el índice real, Fase 3).

ESTADO (Fase 1): el índice vectorial aún no existe. En modo "auto" se devuelve un
fragmento PROVISIONAL claramente marcado como [DEMO]; no es evidencia documental ni
cita un documento real. Se reemplaza automáticamente cuando exista el índice.
"""

from __future__ import annotations

import logging
from typing import Any

from src.rag import config
from src.schemas import ConsultaRAG

logger = logging.getLogger(__name__)

MODO_DEMO = "demo_provisional"
MODO_INDICE = "indice"
MODO_SIN_RESPALDO = "sin_respaldo"

DOCUMENTO_DEMO = "[DEMO] sin_corpus_no_citable"
TEXTO_DEMO = (
    "[DEMO PROVISIONAL - NO ES EVIDENCIA DOCUMENTAL] Fragmento sintético para pruebas "
    "de integración. No proviene de ningún documento real: el corpus de palta Hass "
    "aún no está indexado. No usar como cita ni como base de recomendación."
)


class IndiceNoDisponibleError(RuntimeError):
    """El índice vectorial no existe o no se pudo cargar."""


def _sin_respaldo(motivo: str) -> dict[str, Any]:
    """Respuesta estándar cuando no hay evidencia documental que devolver."""
    return {"hay_respaldo": False, "fragmentos": [], "modo": MODO_SIN_RESPALDO, "motivo": motivo}


def _respuesta_demo() -> dict[str, Any]:
    """Respuesta provisional marcada [DEMO] para integrar sin esperar al índice."""
    fragmento = {
        "documento": DOCUMENTO_DEMO,
        "pagina": 1,
        "texto": TEXTO_DEMO,
        "chunk_id": "demo-0000",
        "score": None,
    }
    return {
        "hay_respaldo": True,
        "fragmentos": [fragmento],
        "modo": MODO_DEMO,
        "motivo": "Índice no disponible: respuesta provisional [DEMO], sin valor documental.",
    }


def indice_disponible() -> bool:
    """Indica si existe un índice persistido en ``config.INDICE_DIR``."""
    return config.INDICE_DIR.is_dir() and any(config.INDICE_DIR.glob("*.faiss"))


def _recuperar_desde_indice(consulta: str, top_k: int) -> dict[str, Any]:
    """Recupera top-k fragmentos del índice vectorial (se implementa en la Fase 3)."""
    if not indice_disponible():
        raise IndiceNoDisponibleError(f"No se encontró índice en {config.INDICE_DIR}")
    raise NotImplementedError("Recuperación desde índice pendiente (Fase 3).")


def _normalizar_top_k(top_k: int | None) -> int:
    """Acota top_k al rango [1, RAG_TOP_K_MAX]; usa el valor por defecto si es None."""
    valor = config.RAG_TOP_K if top_k is None else int(top_k)
    acotado = max(1, min(valor, config.RAG_TOP_K_MAX))
    if acotado != valor:
        logger.warning("top_k=%s fuera de rango; se usa %s", valor, acotado)
    return acotado


def consultar_manual_agronomico(consulta: str, top_k: int | None = None) -> dict[str, Any]:
    """Recupera fragmentos del corpus documental de palta Hass con documento y página.

    Args:
        consulta: Pregunta técnica o contexto de búsqueda.
        top_k: Máximo de fragmentos a devolver (por defecto ``RAG_TOP_K``).

    Returns:
        Diccionario compatible con ``src.schemas.ConsultaRAG`` (más claves extra
        ``modo`` y ``motivo``). Nunca lanza excepciones: ante fallos devuelve
        ``hay_respaldo=False`` con el motivo.
    """
    if not isinstance(consulta, str) or not consulta.strip():
        logger.info("Consulta vacía: sin respaldo documental.")
        return _sin_respaldo("Consulta vacía.")

    k = _normalizar_top_k(top_k)
    modo = config.RAG_MODO if config.RAG_MODO in config.MODOS_VALIDOS else "auto"

    if modo == "demo":
        logger.warning("RAG en modo demo: respuesta provisional sin valor documental.")
        return _validar(_respuesta_demo())

    try:
        return _validar(_recuperar_desde_indice(consulta.strip(), k))
    except IndiceNoDisponibleError as exc:
        if modo == "auto":
            logger.warning("%s; se usa respuesta provisional [DEMO].", exc)
            return _validar(_respuesta_demo())
        logger.error("%s", exc)
        return _sin_respaldo("Índice documental no disponible.")
    except Exception as exc:  # fallo inesperado: no romper el agente
        logger.exception("Error al recuperar documentos: %s", exc)
        return _sin_respaldo(f"Error interno del RAG: {type(exc).__name__}.")


def _validar(respuesta: dict[str, Any]) -> dict[str, Any]:
    """Valida la respuesta contra el contrato congelado y la devuelve sin alterar."""
    ConsultaRAG(**respuesta)
    return respuesta
