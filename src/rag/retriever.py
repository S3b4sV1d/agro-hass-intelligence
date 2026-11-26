"""Interfaz de recuperación documental (RAG) sobre manuales agronómicos."""

from typing import Any


def consultar_manual_agronomico(consulta: str, top_k: int = 4) -> dict[str, Any]:
    """Recupera fragmentos verificables del corpus documental de palta Hass.

    Args:
        consulta: Pregunta técnica o contexto de búsqueda.
        top_k: Cantidad máxima de fragmentos a devolver.

    Returns:
        Diccionario compatible con ``src.schemas.ConsultaRAG``.
    """
    # TODO [Integrante 4]: Conectar el índice vectorial (FAISS/Chroma) construido
    # sobre los PDFs de docs/corpus/, recuperar top_k fragmentos reales con documento
    # y página exacta, y devolver hay_respaldo=False cuando la similitud sea baja.
    if not consulta or not consulta.strip():
        return {"hay_respaldo": False, "fragmentos": []}

    fragmentos_demo = [
        {
            "documento": "Manual_Palta_Hass_INIA.pdf",
            "pagina": 24,
            "texto": (
                "Ante manchas foliares visibles, realizar inspección en campo por "
                "lotes muestreados antes de definir cualquier medida de manejo."
            ),
        }
    ]
    return {
        "hay_respaldo": True,
        "fragmentos": fragmentos_demo[: max(1, top_k)],
    }
