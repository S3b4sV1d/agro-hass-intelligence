"""Construye el dataset maestro REAL de lugares de producción de palta Hass (Ica, 2023-2024).

Entradas (en ``data_sample/raw/``):
    lugares_ica_hass.csv          SENASA "Lugar de producción 2023-2024" (palta Hass), con coordenadas
                                  convertidas de UTM 18S a WGS84 por ``descargar_clima_nasa.py``.
    clima_nasa_power_diario.csv   NASA POWER (T2M, T2M_MAX, T2M_MIN, PRECTOTCORR) por celda de 0.25°.

Salidas:
    data_sample/parcelas_ica_hass_2023_2024.csv   dataset maestro (una fila por lugar y campaña)
    data_sample/limpieza_log.json                 bitácora de limpieza (filas antes/después de cada regla)

Uso (desde la raíz del repositorio):
    python -m src.data.construir_dataset

Variable objetivo: ``rendimiento_t_ha`` = rendimiento certificado estimado por SENASA para la
campaña (valor administrativo previo a la exportación; NO es cosecha medida).
Clima: se usa el AÑO CALENDARIO ANTERIOR a la campaña (ej. campaña 2024 -> clima de 2023),
de modo que sea información disponible antes de predecir.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
DIR_RAW = RAIZ / "data_sample" / "raw"
RUTA_SALIDA = RAIZ / "data_sample" / "parcelas_ica_hass_2023_2024.csv"
RUTA_LOG = RAIZ / "data_sample" / "limpieza_log.json"

REND_MAX_T_HA = 40.0  # por encima de esto el valor declarado es físicamente implausible para Hass
ALT_MIN_M, ALT_MAX_M = 0.0, 3500.0


def _clima_por_celda_y_anio(clima: pd.DataFrame) -> pd.DataFrame:
    clima = clima.copy()
    clima["anio_clima"] = clima["fecha"].dt.year
    clima["amplitud"] = clima["T2M_MAX"] - clima["T2M_MIN"]
    agg = clima.groupby(["celda_id", "anio_clima"]).agg(
        temperatura_media_c=("T2M", "mean"),
        precipitacion_mm=("PRECTOTCORR", "sum"),
        amplitud_termica_c=("amplitud", "mean"),
    )
    agg["anio"] = agg.index.get_level_values("anio_clima") + 1  # campaña = año siguiente al clima
    return agg.reset_index().drop(columns="anio_clima")


def construir() -> tuple[pd.DataFrame, list[dict]]:
    lugares = pd.read_csv(DIR_RAW / "lugares_ica_hass.csv")
    clima = pd.read_csv(DIR_RAW / "clima_nasa_power_diario.csv", parse_dates=["fecha"])
    bitacora: list[dict] = []

    def paso(regla: str, df: pd.DataFrame, detalle: str = "") -> pd.DataFrame:
        bitacora.append({"regla": regla, "filas": int(len(df)), "detalle": detalle})
        return df

    df = paso("Registros SENASA de palta Hass (Ica, 2023-2024)", lugares)
    df = paso("Coordenadas dentro de Ica (se descartan UTM imposibles)", df[df["coord_valida"]])
    df = paso("Certificado APROBADO (se descartan RECHAZADO y PENDIENTE)", df[df["estado_certificado"] == "APROBADO"])
    df = paso("Rendimiento informado (no nulo)", df[df["rendimiento_t_ha"].notna()])
    df = paso(f"Rendimiento > 0 y <= {REND_MAX_T_HA:g} t/ha", df[(df["rendimiento_t_ha"] > 0) & (df["rendimiento_t_ha"] <= REND_MAX_T_HA)])
    antes = len(df)
    df = df.drop_duplicates(["cod_lugar_prod", "anio"], keep="first")
    paso("Un registro por lugar y año (se conserva el primero)", df, f"{antes - len(df)} duplicados eliminados")

    df = df.copy()
    alt_invalida = (df["altitud_msnm"] < ALT_MIN_M) | (df["altitud_msnm"] > ALT_MAX_M)
    n_alt_nan = int(df["altitud_msnm"].isna().sum())
    df.loc[alt_invalida, "altitud_msnm"] = np.nan
    paso(
        f"Altitud fuera de {ALT_MIN_M:g}-{ALT_MAX_M:g} m s. n. m. -> NaN (la fila se conserva)",
        df,
        f"{int(alt_invalida.sum())} valores atípicos anulados; {n_alt_nan} ya faltaban; se imputan dentro del Pipeline",
    )

    df = df.merge(_clima_por_celda_y_anio(clima), on=["celda_id", "anio"], how="left")
    sin_clima = int(df["temperatura_media_c"].isna().sum())
    df = paso("Cruce con clima NASA POWER del año anterior", df.dropna(subset=["temperatura_media_c"]), f"{sin_clima} filas sin clima descartadas")

    previo = df.set_index(["cod_lugar_prod", "anio"])["rendimiento_t_ha"]
    claves = list(zip(df["cod_lugar_prod"], df["anio"] - 1))
    df["rendimiento_previo_t_ha"] = [previo.get(k, np.nan) for k in claves]

    maestro = pd.DataFrame(
        {
            "parcela": df["cod_lugar_prod"],
            "campana": df["anio"].astype(int).astype(str) + "-II",
            "anio": df["anio"].astype(int),
            "departamento": df["departamento"],
            "provincia": df["provincia"],
            "distrito": df["distrito"],
            "valle": df["valle"],
            "area_ha": df["area_total_ha"].round(3),
            "altitud_msnm": df["altitud_msnm"],
            "lat": df["lat"].round(5),
            "lon": df["lon"].round(5),
            "celda_id": df["celda_id"],
            "temperatura_media_c": df["temperatura_media_c"].round(2),
            "precipitacion_mm": df["precipitacion_mm"].round(1),
            "amplitud_termica_c": df["amplitud_termica_c"].round(2),
            "rendimiento_previo_t_ha": df["rendimiento_previo_t_ha"],
            "rendimiento_t_ha": df["rendimiento_t_ha"],
        }
    ).sort_values(["anio", "parcela"]).reset_index(drop=True)
    return maestro, bitacora


def main() -> None:
    maestro, bitacora = construir()
    maestro.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")
    resumen = {
        "filas": int(len(maestro)),
        "lugares_unicos": int(maestro["parcela"].nunique()),
        "filas_por_anio": {int(k): int(v) for k, v in maestro.groupby("anio").size().items()},
        "lugares_en_ambos_anios": int((maestro.groupby("parcela")["anio"].nunique() == 2).sum()),
        "filas_con_rendimiento_previo": int(maestro["rendimiento_previo_t_ha"].notna().sum()),
    }
    RUTA_LOG.write_text(json.dumps({"pasos": bitacora, "resultado": resumen}, ensure_ascii=False, indent=2), encoding="utf-8")
    for b in bitacora:
        print(f"{b['filas']:>5}  {b['regla']}  {b['detalle']}")
    print(resumen)


if __name__ == "__main__":
    main()
