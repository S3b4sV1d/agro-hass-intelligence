"""Filtro determinista de calidad visual y umbral de confianza."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

UMBRAL_CONFIANZA = 0.55
MIN_DIM_PX = 64
MAX_ASPECT_RATIO = 8.0
MIN_BRIGHTNESS = 25.0
MAX_BRIGHTNESS = 240.0
MIN_CONTRAST_STD = 10.0
MIN_LAPLACIAN_VAR = 25.0
MIN_GREEN_FRACTION = 0.05


@dataclass(frozen=True)
class QualityReport:
    """Resultado del filtro determinista de calidad sobre una imagen."""

    ok: bool
    motivo: str
    ancho: int = 0
    alto: int = 0
    brillo_medio: float = 0.0
    contraste_std: float = 0.0
    varianza_laplaciano: float = 0.0
    fraccion_verde: float = 0.0


def evaluar_calidad_imagen(ruta: Path) -> QualityReport:
    """Verifica legibilidad, resolución, iluminación, contraste, nitidez y follaje verde."""
    if not ruta.exists() or not ruta.is_file():
        return QualityReport(ok=False, motivo="El archivo de imagen no existe.")

    try:
        with Image.open(ruta) as img:
            img.verify()
        with Image.open(ruta) as img:
            rgb = img.convert("RGB")
            ancho, alto = rgb.size
            rgb_224 = rgb.resize((224, 224))
            arr_224 = np.asarray(rgb_224, dtype=np.int16)
            gris = np.asarray(rgb_224.convert("L"), dtype=np.float32)
    except Exception:  # noqa: BLE001
        return QualityReport(ok=False, motivo="Archivo de imagen corrupto o ilegible.")

    if min(ancho, alto) < MIN_DIM_PX:
        return QualityReport(
            ok=False,
            motivo=f"Resolución insuficiente ({ancho}x{alto} px; mínimo {MIN_DIM_PX} px).",
            ancho=ancho,
            alto=alto,
        )

    aspecto = max(ancho / alto, alto / ancho)
    if aspecto > MAX_ASPECT_RATIO:
        return QualityReport(
            ok=False,
            motivo=f"Relación de aspecto extrema ({aspecto:.1f}:1).",
            ancho=ancho,
            alto=alto,
        )

    brillo = float(gris.mean())
    contraste = float(gris.std())
    lap = (
        -4.0 * gris[1:-1, 1:-1]
        + gris[:-2, 1:-1]
        + gris[2:, 1:-1]
        + gris[1:-1, :-2]
        + gris[1:-1, 2:]
    )
    lap_var = float(lap.var())
    r, g, b = arr_224[:, :, 0], arr_224[:, :, 1], arr_224[:, :, 2]
    fraccion_verde = float(((g > r) & (g > b) & (g > 35)).mean())

    if brillo < MIN_BRIGHTNESS:
        return QualityReport(
            ok=False,
            motivo=f"Iluminación demasiado baja (brillo medio {brillo:.1f}/255).",
            ancho=ancho,
            alto=alto,
            brillo_medio=brillo,
            contraste_std=contraste,
            varianza_laplaciano=lap_var,
            fraccion_verde=fraccion_verde,
        )

    if brillo > MAX_BRIGHTNESS:
        return QualityReport(
            ok=False,
            motivo=f"Imagen sobreexpuesta (brillo medio {brillo:.1f}/255).",
            ancho=ancho,
            alto=alto,
            brillo_medio=brillo,
            contraste_std=contraste,
            varianza_laplaciano=lap_var,
            fraccion_verde=fraccion_verde,
        )

    if contraste < MIN_CONTRAST_STD:
        return QualityReport(
            ok=False,
            motivo=f"Contraste insuficiente o imagen uniforme (std {contraste:.1f}).",
            ancho=ancho,
            alto=alto,
            brillo_medio=brillo,
            contraste_std=contraste,
            varianza_laplaciano=lap_var,
            fraccion_verde=fraccion_verde,
        )

    if lap_var < MIN_LAPLACIAN_VAR:
        return QualityReport(
            ok=False,
            motivo=f"Imagen desenfocada (nitidez Laplaciano {lap_var:.1f} < {MIN_LAPLACIAN_VAR}).",
            ancho=ancho,
            alto=alto,
            brillo_medio=brillo,
            contraste_std=contraste,
            varianza_laplaciano=lap_var,
            fraccion_verde=fraccion_verde,
        )

    if fraccion_verde < MIN_GREEN_FRACTION:
        return QualityReport(
            ok=False,
            motivo=(
                f"No se detecta suficiente follaje verde en la escena "
                f"(fracción verde {fraccion_verde:.2%} < {MIN_GREEN_FRACTION:.0%})."
            ),
            ancho=ancho,
            alto=alto,
            brillo_medio=brillo,
            contraste_std=contraste,
            varianza_laplaciano=lap_var,
            fraccion_verde=fraccion_verde,
        )

    return QualityReport(
        ok=True,
        motivo="OK",
        ancho=ancho,
        alto=alto,
        brillo_medio=brillo,
        contraste_std=contraste,
        varianza_laplaciano=lap_var,
        fraccion_verde=fraccion_verde,
    )
