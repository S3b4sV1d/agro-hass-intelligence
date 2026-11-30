"""Pipelines scikit-learn y utilidades de evaluación (Integrante 2).

Todo el preprocesamiento (imputación, transformación, escalado, codificación) vive DENTRO del
Pipeline: se ajusta solo con los datos de entrenamiento de cada fold (sin fuga).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.data.preparar import COL_CATEGORICAS, COL_NUMERICAS, PROVINCIA_DESCONOCIDA

SEMILLA = 42
RUTA_ARTEFACTOS = Path(__file__).resolve().parent / "artifacts"
RUTA_MODELO = RUTA_ARTEFACTOS / "modelo_rendimiento.joblib"

_NUM_SIN_AREA = [c for c in COL_NUMERICAS if c != "area_ha"]


def _log1p(X: Any) -> np.ndarray:
    return np.log1p(np.asarray(X, dtype=float))


def _normalizar_provincia(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()
    X["provincia"] = X["provincia"].fillna(PROVINCIA_DESCONOCIDA).astype(str).str.strip().str.upper()
    return X


def _preprocesador(escalar: bool) -> ColumnTransformer:
    area = [("imputar", SimpleImputer(strategy="median")), ("log", FunctionTransformer(_log1p, validate=False))]
    resto: list[tuple[str, Any]] = [("imputar", SimpleImputer(strategy="median", add_indicator=True))]
    if escalar:
        area.append(("escalar", StandardScaler()))
        resto.append(("escalar", StandardScaler()))
    return ColumnTransformer(
        transformers=[
            ("area", Pipeline(area), ["area_ha"]),
            ("num", Pipeline(resto), _NUM_SIN_AREA),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), COL_CATEGORICAS),
        ],
        remainder="drop",
    )


def construir_pipeline(estimador: Any, escalar: bool = False) -> Pipeline:
    return Pipeline(
        [
            ("normalizar", FunctionTransformer(_normalizar_provincia, validate=False)),
            ("prep", _preprocesador(escalar)),
            ("modelo", estimador),
        ]
    )


def pipeline_lineal() -> Pipeline:
    return construir_pipeline(LinearRegression(), escalar=True)


def pipeline_rf(**params: Any) -> Pipeline:
    base = dict(n_estimators=300, random_state=SEMILLA, n_jobs=1)
    base.update(params)
    return construir_pipeline(RandomForestRegressor(**base))


def pipeline_hgb(**params: Any) -> Pipeline:
    base = dict(random_state=SEMILLA)
    base.update(params)
    return construir_pipeline(HistGradientBoostingRegressor(**base))


def pred_media_global(train: pd.DataFrame, objetivo: pd.DataFrame, col: str) -> np.ndarray:
    """Baseline 1: media global de entrenamiento."""
    return np.full(len(objetivo), float(train[col].mean()))


def pred_media_provincia(train: pd.DataFrame, objetivo: pd.DataFrame, col: str) -> np.ndarray:
    """Baseline 2: media por provincia en entrenamiento (media global si la provincia es nueva)."""
    medias = train.groupby("provincia")[col].mean()
    return objetivo["provincia"].map(medias).fillna(float(train[col].mean())).to_numpy(dtype=float)


def metricas(y_real: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "MAE": float(mean_absolute_error(y_real, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_real, y_pred))),
        "R2": float(r2_score(y_real, y_pred)),
    }


def cuantil_conformal(residuos_abs: np.ndarray, alpha: float = 0.10) -> float:
    """Cuantil (1-alpha) con corrección de muestra finita (split conformal)."""
    n = len(residuos_abs)
    nivel = min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)
    return float(np.quantile(residuos_abs, nivel, method="higher"))
