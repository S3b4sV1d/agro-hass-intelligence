"""Interfaz de predicción tabular del rendimiento certificado (t/ha) de palta Hass en Ica.

Contrato (congelado en ``src/schemas.py``):
    entrada  -> ``ParcelaInput`` (como dict)
    salida   -> ``PrediccionRendimiento`` (como dict)

Qué usa el modelo: ``area_ha``, ``temperatura_media_c`` y ``precipitacion_mm`` del contrato, más la
ubicación (provincia, altitud, lat/lon) que se consulta por el código SENASA del lugar de
producción en el campo ``parcela``. Si el código no está registrado, esos datos se imputan.

Qué NO usa (no hay datos públicos para aprenderlos): ``edad_cultivo_anios``, ``riego``,
``fertilizacion`` y ``rendimiento_previo_t_ha``. Se aceptan por compatibilidad con el contrato,
pero no cambian la predicción.

El modelo se entrena con ``python -m src.ml.train`` y se guarda en
``src/ml/artifacts/modelo_rendimiento.joblib``. Si falta o no carga (por ejemplo, otra versión de
scikit-learn), se lanza ``ModeloNoDisponibleError``; nunca se devuelven cifras inventadas.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

import joblib
import pandas as pd
from pydantic import ValidationError

from src.data.preparar import FEATURES, PROVINCIA_DESCONOCIDA, registro_parcela
from src.ml.modelo import RUTA_MODELO
from src.schemas import ParcelaInput, PrediccionRendimiento

logger = logging.getLogger(__name__)


class ModeloNoDisponibleError(RuntimeError):
    """El modelo entrenado no existe o no pudo cargarse."""


class DatosInvalidosError(ValueError):
    """Los datos de la parcela no cumplen el contrato ``ParcelaInput``."""


@lru_cache(maxsize=1)
def _cargar_artefacto() -> dict[str, Any]:
    if not RUTA_MODELO.exists():
        raise ModeloNoDisponibleError(
            f"No existe el modelo entrenado en {RUTA_MODELO}. Ejecute: python -m src.ml.train"
        )
    try:
        artefacto = joblib.load(RUTA_MODELO)
        _ = artefacto["pipeline"], artefacto["meta"]
    except Exception as exc:  # noqa: BLE001 - cualquier fallo de carga debe verse como modelo no disponible
        raise ModeloNoDisponibleError(
            f"No se pudo cargar el modelo ({exc}). Reentrene con: python -m src.ml.train"
        ) from exc
    return artefacto


def modelo_disponible() -> bool:
    """True si el modelo se puede cargar (útil para el indicador 'modelos cargados' de la UI)."""
    try:
        _cargar_artefacto()
        return True
    except ModeloNoDisponibleError:
        return False


def predecir_rendimiento(datos_parcela: dict[str, Any]) -> dict[str, Any]:
    """Estima el rendimiento certificado (t/ha) de un lugar de producción en la campaña indicada.

    Args:
        datos_parcela: Diccionario compatible con ``src.schemas.ParcelaInput``. ``parcela`` debe ser
            el código SENASA del lugar de producción (ej. ``016-47000-01``) para usar su ubicación.

    Returns:
        Diccionario compatible con ``src.schemas.PrediccionRendimiento``: rendimiento estimado, MAE
        esperado (error del modelo en la campaña de prueba) e intervalo al 90 % (split conformal).

    Raises:
        DatosInvalidosError: si los datos no cumplen el contrato de entrada.
        ModeloNoDisponibleError: si el modelo entrenado no está disponible.
    """
    try:
        entrada = ParcelaInput(**datos_parcela)
    except ValidationError as exc:
        raise DatosInvalidosError(str(exc)) from exc

    artefacto = _cargar_artefacto()
    pipeline, meta = artefacto["pipeline"], artefacto["meta"]

    registro = registro_parcela(entrada.parcela)
    if registro is None:
        logger.warning("Parcela %s no está en el registro SENASA: se imputan ubicación y altitud.", entrada.parcela)
        registro = {"provincia": PROVINCIA_DESCONOCIDA, "altitud_msnm": None, "lat": None, "lon": None}

    fila = {
        "area_ha": entrada.area_ha,
        "altitud_msnm": registro["altitud_msnm"],
        "lat": registro["lat"],
        "lon": registro["lon"],
        "temperatura_media_c": entrada.temperatura_media_c,
        "precipitacion_mm": entrada.precipitacion_mm,
        "provincia": registro["provincia"],
    }
    X = pd.DataFrame([{k: fila[k] for k in FEATURES}])
    X = X.astype({c: "float64" for c in X.columns if c != "provincia"})

    estimado = max(0.0, float(pipeline.predict(X)[0]))
    q = float(meta["q_conformal_90"])
    salida = {
        "parcela": entrada.parcela,
        "rendimiento_estimado_t_ha": round(estimado, 2),
        "error_esperado_mae": round(float(meta["mae_esperado_t_ha"]), 2),
        "intervalo": [round(max(0.0, estimado - q), 2), round(estimado + q, 2)],
        "modelo_usado": (
            f"{meta['modelo_usado']} (Ica 2023-2024, SENASA+NASA POWER; intervalo 90 % conformal; "
            "no usa riego/fertilización/edad)"
        ),
    }
    PrediccionRendimiento(**salida)  # garantiza el contrato antes de devolver
    logger.info("predecir_rendimiento parcela=%s estimado=%.2f", entrada.parcela, estimado)
    return salida
