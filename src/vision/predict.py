"""Interfaz de análisis visual de hojas y frutos de palta Hass."""

from pathlib import Path
from typing import Any


def analizar_imagen_cultivo(ruta_imagen: str) -> dict[str, Any]:
    """Clasifica una fotografía de cultivo e informa su nivel de confianza.

    Args:
        ruta_imagen: Ruta local al archivo de imagen cargado por el usuario.

    Returns:
        Diccionario compatible con ``src.schemas.HallazgoVisual``.
    """
    # TODO [Integrante 3]: Cargar los pesos del modelo CV (MobileNetV3/EfficientNet),
    # validar calidad/iluminación de la imagen (clase 'no_evaluable' si falla) y
    # devolver la predicción real con su probabilidad.
    if not ruta_imagen or not Path(ruta_imagen).name:
        return {
            "clase": "no_evaluable",
            "confianza": 0.0,
            "es_evaluable": False,
            "advertencia": "No se proporcionó una ruta de imagen válida.",
        }

    return {
        "clase": "mancha_visible",
        "confianza": 0.87,
        "es_evaluable": True,
        "advertencia": "Alerta visual preliminar (mock); no constituye diagnóstico etiológico.",
    }
