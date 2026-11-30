"""Prepara los lugares de producción de palta Hass (SENASA, Ica) y descarga su clima de NASA POWER.

Es autónomo (no importa nada del repo): sirve igual en tu laptop o en Google Colab.

Qué hace:
  1. Lee el CSV de SENASA "Lugar de producción 2023-2024" y se queda con palta Hass.
  2. Convierte las coordenadas UTM zona 18 Sur (EPSG:32718) a WGS84 (lat/lon en grados).
  3. Marca coordenadas inválidas (fuera de la caja geográfica de Ica) sin borrarlas.
  4. Agrupa los lugares válidos en celdas de 0.25° y descarga UNA serie diaria por celda
     (T2M, T2M_MAX, T2M_MIN, PRECTOTCORR) de la API de NASA POWER (comunidad AG).
  5. Guarda dos CSV en la carpeta de salida y puede reanudarse si se corta (caché por celda).

Uso:
    pip install pandas requests pyproj
    python descargar_clima_nasa.py --csv "Lugar_de_producci_n_2023-2024_42612241019.csv"

Colab:
    !pip -q install pyproj
    !python descargar_clima_nasa.py --csv "Lugar_de_producci_n_2023-2024_42612241019.csv"
    (luego descarga la carpeta salida_nasa/ o los 2 CSV de resultados)
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from pyproj import Transformer

API_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETROS = ["T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR"]
LAT_RANGO = (-15.9, -12.8)  # caja geográfica aproximada del departamento de Ica
LON_RANGO = (-76.9, -74.2)
TAM_CELDA = 0.25  # grados (~28 km): evita pedir un punto por lugar
VALOR_FALTANTE = -999.0
PAUSA_SEGUNDOS = 1.5  # trato amable con la API pública


def leer_senasa(ruta: Path) -> pd.DataFrame:
    try:
        df = pd.read_csv(ruta, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(ruta, encoding="latin-1")
    es_palta_hass = (df["NOMBRE CIENTIFICO"].astype(str).str.strip() == "Persea americana") & (
        df["DESCRIPCIÓN CULTIVO"].astype(str).str.strip().str.upper() == "HASS"
    )
    return df[es_palta_hass].copy()


def preparar_lugares(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte UTM -> WGS84, valida y asigna celda climática."""
    utm_a_wgs84 = Transformer.from_crs("EPSG:32718", "EPSG:4326", always_xy=True)
    lon, lat = utm_a_wgs84.transform(df["LONGITUD"].to_numpy(float), df["LATITUD"].to_numpy(float))

    out = pd.DataFrame(
        {
            "cod_lugar_prod": df["COD LUGAR PROD"].astype(str).str.strip().to_numpy(),
            "anio": df["AÑO"].to_numpy(),
            "departamento": df["DEPARTAMENTO"].to_numpy(),
            "provincia": df["PROVINCIA"].to_numpy(),
            "distrito": df["DISTRITO"].to_numpy(),
            "valle": df["VALLE"].to_numpy(),
            "area_total_ha": df["AREA TOTAL (HA)"].to_numpy(),
            "area_certificar_ha": df["AREA CERTIFICAR (HA)"].to_numpy(),
            "rendimiento_t_ha": df["RENDIMIENTO (t/ha)"].to_numpy(),
            "rendimiento_solicitud": df["RENDIMIENTO SOLICITUD"].to_numpy(),
            "rendimiento_certificado": df["RENDIMIENTO CERTIFICADO"].to_numpy(),
            "altitud_msnm": df["ALTITUD"].to_numpy(),
            "estado_certificado": df["ESTADO CERTIFICADO"].to_numpy(),
            "utm_este": df["LONGITUD"].to_numpy(),
            "utm_norte": df["LATITUD"].to_numpy(),
            "lat": lat,
            "lon": lon,
        }
    )
    out["coord_valida"] = out["lat"].between(*LAT_RANGO) & out["lon"].between(*LON_RANGO)
    out["fila_duplicada"] = out.duplicated(["cod_lugar_prod", "anio"], keep="first")

    celda_lat = np.round(out["lat"] / TAM_CELDA) * TAM_CELDA
    celda_lon = np.round(out["lon"] / TAM_CELDA) * TAM_CELDA
    out["celda_lat"] = np.where(out["coord_valida"], celda_lat, np.nan)
    out["celda_lon"] = np.where(out["coord_valida"], celda_lon, np.nan)
    out["celda_id"] = np.where(
        out["coord_valida"],
        "c_" + out["celda_lat"].map("{:.2f}".format) + "_" + out["celda_lon"].map("{:.2f}".format),
        "",
    )
    return out


def descargar_celda(lat: float, lon: float, inicio: str, fin: str, reintentos: int = 4) -> pd.DataFrame:
    params = {
        "parameters": ",".join(PARAMETROS),
        "community": "AG",
        "longitude": f"{lon:.4f}",
        "latitude": f"{lat:.4f}",
        "start": inicio,
        "end": fin,
        "format": "JSON",
    }
    ultimo_error: Exception | None = None
    for intento in range(1, reintentos + 1):
        try:
            resp = requests.get(API_URL, params=params, timeout=90)
            resp.raise_for_status()
            return _parsear_respuesta(resp.json())
        except (requests.RequestException, KeyError, ValueError) as exc:
            ultimo_error = exc
            time.sleep(3 * intento)
    raise RuntimeError(f"NASA POWER falló para ({lat}, {lon}): {ultimo_error}")


def _parsear_respuesta(payload: dict) -> pd.DataFrame:
    series = payload["properties"]["parameter"]
    df = pd.DataFrame({p: pd.Series(series[p]) for p in PARAMETROS})
    df.index.name = "fecha"
    df = df.reset_index()
    df["fecha"] = pd.to_datetime(df["fecha"], format="%Y%m%d")
    df[PARAMETROS] = df[PARAMETROS].astype(float).replace(VALOR_FALTANTE, np.nan)
    return df


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True, type=Path, help="CSV de SENASA 'Lugar de producción 2023-2024'")
    ap.add_argument("--salida", type=Path, default=Path("salida_nasa"), help="carpeta de salida")
    ap.add_argument("--inicio", default="20220101", help="AAAAMMDD (por defecto 2022-01-01)")
    ap.add_argument("--fin", default="20241231", help="AAAAMMDD (por defecto 2024-12-31)")
    args = ap.parse_args()

    args.salida.mkdir(parents=True, exist_ok=True)
    cache = args.salida / "cache"
    cache.mkdir(exist_ok=True)

    lugares = preparar_lugares(leer_senasa(args.csv))
    lugares.to_csv(args.salida / "lugares_ica_hass.csv", index=False, encoding="utf-8")
    print(
        f"Filas palta Hass: {len(lugares)} | coordenadas válidas: {int(lugares['coord_valida'].sum())} "
        f"| inválidas: {int((~lugares['coord_valida']).sum())} | duplicadas (código, año): {int(lugares['fila_duplicada'].sum())}"
    )

    celdas = (
        lugares.loc[lugares["coord_valida"], ["celda_id", "celda_lat", "celda_lon"]]
        .drop_duplicates()
        .sort_values("celda_id")
        .reset_index(drop=True)
    )
    print(f"Celdas climáticas a descargar: {len(celdas)} ({args.inicio}–{args.fin})")

    fallidas = []
    trozos = []
    for i, c in celdas.iterrows():
        archivo = cache / f"{c.celda_id}.csv"
        if archivo.exists():
            clima = pd.read_csv(archivo, parse_dates=["fecha"])
            print(f"[{i + 1}/{len(celdas)}] {c.celda_id} (caché)")
        else:
            try:
                clima = descargar_celda(c.celda_lat, c.celda_lon, args.inicio, args.fin)
            except RuntimeError as exc:
                print(f"[{i + 1}/{len(celdas)}] {c.celda_id} ERROR: {exc}")
                fallidas.append(c.celda_id)
                continue
            clima.to_csv(archivo, index=False)
            print(f"[{i + 1}/{len(celdas)}] {c.celda_id} OK ({len(clima)} días)")
            time.sleep(PAUSA_SEGUNDOS)
        clima.insert(0, "celda_id", c.celda_id)
        trozos.append(clima)

    if not trozos:
        print("No se descargó ninguna celda. Revisa tu conexión a internet y vuelve a ejecutar.")
        return 1

    diario = pd.concat(trozos, ignore_index=True)
    diario.to_csv(args.salida / "clima_nasa_power_diario.csv", index=False, encoding="utf-8")
    faltantes = diario[PARAMETROS].isna().mean().round(4).to_dict()
    print(f"\nListo: {len(diario)} filas diarias, {diario['celda_id'].nunique()} celdas. Proporción de faltantes: {faltantes}")
    if fallidas:
        print(f"Celdas fallidas ({len(fallidas)}): {fallidas}\nVuelve a ejecutar el mismo comando: reanuda desde la caché.")
        return 2
    print(f"Sube a Claude estos 2 archivos:\n  {args.salida / 'lugares_ica_hass.csv'}\n  {args.salida / 'clima_nasa_power_diario.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
