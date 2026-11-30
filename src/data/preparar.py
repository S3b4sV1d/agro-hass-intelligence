"""Carga, validación y partición TEMPORAL del dataset real de palta Hass (Ica, SENASA + NASA POWER).

Partición: entrenamiento = campaña 2023, prueba = campaña 2024 (nunca se mezclan filas al azar).
Los predictores solo contienen información disponible antes de la campaña (ubicación, área,
altitud y clima del año calendario anterior).

Uso (desde la raíz):
    python -m src.data.preparar     # valida el CSV y escribe data_sample/split_info.json
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pydantic import ValidationError

from src.schemas import ParcelaInput

RAIZ = Path(__file__).resolve().parents[2]
RUTA_CSV = RAIZ / "data_sample" / "parcelas_ica_hass_2023_2024.csv"
RUTA_SPLIT = RAIZ / "data_sample" / "split_info.json"

OBJETIVO = "rendimiento_t_ha"
COL_NUMERICAS = ["area_ha", "altitud_msnm", "lat", "lon", "temperatura_media_c", "precipitacion_mm"]
COL_CATEGORICAS = ["provincia"]
FEATURES = COL_NUMERICAS + COL_CATEGORICAS

# Campos del contrato ParcelaInput que NO se usan en el modelo (no hay datos públicos para aprenderlos).
CAMPOS_CONTRATO_NO_USADOS = ["edad_cultivo_anios", "riego", "fertilizacion", "rendimiento_previo_t_ha"]

ANIO_TRAIN = 2023
ANIO_TEST = 2024
PROVINCIA_DESCONOCIDA = "DESCONOCIDA"


def anio_de_campana(campana: str) -> int:
    """Extrae el año de una campaña con formato 'AAAA-II'."""
    m = re.match(r"^\s*(\d{4})", str(campana))
    if not m:
        raise ValueError(f"Campaña con formato inválido: {campana!r} (se espera 'AAAA-II')")
    return int(m.group(1))


def cargar_dataset(ruta: Path | str = RUTA_CSV) -> pd.DataFrame:
    df = pd.read_csv(ruta, encoding="utf-8")
    return df.sort_values(["anio", "parcela"]).reset_index(drop=True)


def validar_contra_contrato(df: pd.DataFrame) -> dict[str, int]:
    """Valida los campos que el dataset comparte con ``ParcelaInput`` (rangos y tipos).

    Los campos no disponibles en datos públicos (edad, riego, fertilización) se rellenan con
    marcadores neutros solo para esta validación.
    """
    invalidas = 0
    for fila in df.to_dict(orient="records"):
        datos = {
            "parcela": fila["parcela"],
            "campana": fila["campana"],
            "edad_cultivo_anios": 0.0,
            "area_ha": fila["area_ha"],
            "temperatura_media_c": fila["temperatura_media_c"],
            "precipitacion_mm": fila["precipitacion_mm"],
            "riego": "No disponible",
            "fertilizacion": "No disponible",
        }
        try:
            ParcelaInput(**datos)
        except ValidationError:
            invalidas += 1
    return {
        "filas": int(len(df)),
        "filas_invalidas": invalidas,
        "duplicados_parcela_campana": int(df.duplicated(["parcela", "campana"]).sum()),
        "nulos_objetivo": int(df[OBJETIVO].isna().sum()),
        "nulos_altitud": int(df["altitud_msnm"].isna().sum()),
    }


def split_temporal(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (train 2023, test 2024)."""
    train = df[df["anio"] == ANIO_TRAIN].copy()
    test = df[df["anio"] == ANIO_TEST].copy()
    assert train["anio"].max() < test["anio"].min(), "fuga temporal"
    return train, test


def particion_calibracion(test: pd.DataFrame, semilla: int = 42) -> tuple[pd.Series, pd.Series]:
    """Divide los lugares de 2024 en calibración (50 %) y evaluación (50 %), disjuntos por lugar."""
    rng = np.random.default_rng(semilla)
    lugares = np.array(sorted(test["parcela"].unique()))
    rng.shuffle(lugares)
    calib = set(lugares[: len(lugares) // 2])
    es_calib = test["parcela"].isin(calib)
    return es_calib, ~es_calib


@lru_cache(maxsize=1)
def _registro() -> pd.DataFrame:
    """Último registro de cada lugar de producción (para consultar ubicación y altitud por código)."""
    try:
        df = cargar_dataset()
    except FileNotFoundError:
        return pd.DataFrame(columns=["parcela", *FEATURES])
    return df.sort_values("anio").drop_duplicates("parcela", keep="last").set_index("parcela")


def registro_parcela(codigo: str) -> dict[str, Any] | None:
    """Datos de ubicación del lugar de producción (código SENASA) o None si no está registrado."""
    reg = _registro()
    if codigo not in reg.index:
        return None
    fila = reg.loc[codigo]
    return {c: (None if pd.isna(fila[c]) else fila[c]) for c in ("provincia", "altitud_msnm", "lat", "lon")}


def escribir_info_split(df: pd.DataFrame, ruta: Path = RUTA_SPLIT) -> dict:
    train, test = split_temporal(df)
    conocidos = int(test["parcela"].isin(train["parcela"]).sum())
    info = {
        "criterio": "separación temporal por campaña (2023 entrena, 2024 prueba); sin mezcla aleatoria",
        "campana_train": f"{ANIO_TRAIN}-II",
        "campana_test": f"{ANIO_TEST}-II",
        "filas": {"train": int(len(train)), "test": int(len(test))},
        "lugares": {
            "train": int(train["parcela"].nunique()),
            "test": int(test["parcela"].nunique()),
            "test_conocidos_en_train": int(test.loc[test["parcela"].isin(train["parcela"]), "parcela"].nunique()),
            "filas_test_conocidos": conocidos,
            "filas_test_nuevos": int(len(test) - conocidos),
        },
        "validacion_cruzada": "GroupKFold por lugar dentro de train (no hay otra campaña para ventana temporal)",
        "calibracion_intervalo": "50 % de los lugares de 2024 calibran; el otro 50 % evalúa la cobertura",
    }
    ruta.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


if __name__ == "__main__":
    datos = cargar_dataset()
    print(validar_contra_contrato(datos))
    print(json.dumps(escribir_info_split(datos), ensure_ascii=False, indent=2))
