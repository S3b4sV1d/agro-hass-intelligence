"""Preparación del dataset de visión (hojas de palta Hass, Valle del Cauca, Colombia).

Lee ``dataset_metadata.xlsx`` (Mendeley Data, DOI 10.17632/kb8gkdpggh.1, CC BY 4.0) y genera:

    data_sample/vision_etiquetas.csv      una fila por imagen: clase del proyecto, finca, fecha, split
    data_sample/vision_split_info.json    criterio del split, conteos y comprobaciones anti-fuga

Uso (desde la raíz del repositorio; ``--raiz`` es la carpeta que contiene ``conventional_camera/``,
``Android_aplication/`` y ``mixed/``):

    python -m src.vision.preparar_dataset --raiz data/raw/dataset_HASS
    python -m src.vision.preparar_dataset --raiz data/raw/dataset_HASS --redimensionar 256

Decisiones de diseño (documentarlas en la ficha del dataset y en el informe):

1. Clases. El dataset etiqueta patrones visuales (pecosa, boeremia, diaporthe...). El proyecto no
   atribuye etiología, así que todo patrón sintomático (incluidas las 188 imágenes mixtas) se
   fusiona en ``mancha_visible`` y las hojas sanas son ``hoja_sana``. Además, la etiqueta de patógeno
   está atada a la finca (boeremia solo en f01-f03, diaporthe solo en f04), por lo que un split por
   finca no permitiría evaluar clases de patógeno por separado.
2. Grupo = ``farm_code`` (11 fincas). Ninguna finca aparece en dos partes, así que no hay fotos casi
   idénticas (mismo árbol, misma luz) entre entrenamiento y prueba. Los DÍAS, en cambio, no son
   disjuntos entre partes: fincas distintas se fotografiaron el mismo día (p. ej. el 9-abr incluye
   f05, f06, f07, f08 y f11). Se reporta en ``comprobaciones.fechas_compartidas_entre_splits``.
   Cada finca quedó casi siempre en un solo día; solo f02 y f06 tienen dos fechas y van juntas.
3. Split fijo por fincas. Se eligió, entre todas las asignaciones posibles, la que iguala la
   proporción de hojas sanas entre entrenamiento, validación y prueba (ver ``FINCAS_POR_SPLIT``).
   Es una limitación conocida: las hojas sanas de validación vienen casi todas de f05 y las de prueba
   de f07. Por eso se añade ``fold_cv`` (validación cruzada por grupos, solo con las fincas de
   entrenamiento y validación) para reportar media y variación entre fincas.
4. El conjunto de prueba no se usa para elegir hiperparámetros ni umbrales.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

BASE_DIR = Path(__file__).resolve().parents[2]
SALIDA_DIR = BASE_DIR / "data_sample"

SEMILLA = 42
N_FOLDS = 4

CLASE_SANA = "hoja_sana"
CLASE_MANCHA = "mancha_visible"

# Asignación de fincas a cada parte (mejor equilibrio de proporción de hojas sanas, 2026-12-01).
FINCAS_POR_SPLIT: dict[str, list[str]] = {
    "train": ["f01", "f04", "f06", "f09", "f10", "f11"],
    "val": ["f03", "f05"],
    "test": ["f02", "f07", "f08"],
}

COLUMNAS_NECESARIAS = [
    "image_id",
    "image_path",
    "acquisition_method",
    "phytosanitary_labels",
    "visual_stage",
    "municipality",
    "farm_code",
    "capture_datetime",
    "phone_model",
]


def _texto_o_vacio(serie: pd.Series) -> pd.Series:
    """Convierte el texto 'missing' (y los vacíos) en cadena vacía."""
    limpia = serie.astype("string").str.strip()
    return limpia.mask(limpia.str.lower().isin(["missing", "nan", "<na>", ""]), "").fillna("")


def cargar_metadatos(ruta_xlsx: Path) -> pd.DataFrame:
    """Lee el xlsx como texto y valida que existan las columnas necesarias."""
    if not ruta_xlsx.is_file():
        raise FileNotFoundError(f"No se encontró el archivo de metadatos: {ruta_xlsx}")
    df = pd.read_excel(ruta_xlsx, dtype=str)
    faltan = [c for c in COLUMNAS_NECESARIAS if c not in df.columns]
    if faltan:
        raise ValueError(f"Faltan columnas en el xlsx: {faltan}")
    if not df["image_id"].is_unique:
        raise ValueError("image_id no es único")
    return df


def construir_etiquetas(meta: pd.DataFrame) -> pd.DataFrame:
    """Transforma los metadatos al formato del proyecto (sin tocar el disco)."""
    etiqueta = _texto_o_vacio(meta["phytosanitary_labels"]).str.lower()
    if (etiqueta == "").any():
        raise ValueError("Hay imágenes sin etiqueta fitosanitaria")
    fecha = pd.to_datetime(meta["capture_datetime"], errors="coerce").dt.strftime("%Y-%m-%d").fillna("")
    modelo = _texto_o_vacio(meta["phone_model"]).str.replace(r"^xiaomi\s+", "", regex=True, case=False)

    out = pd.DataFrame(
        {
            "image_id": meta["image_id"],
            "ruta_relativa": meta["image_path"].str.replace("\\", "/", regex=False),
            "clase": etiqueta.map(lambda e: CLASE_SANA if e == "healthy" else CLASE_MANCHA),
            "etiqueta_original": etiqueta,
            "estado_visual": _texto_o_vacio(meta["visual_stage"]),
            "finca": _texto_o_vacio(meta["farm_code"]).str.lower(),
            "municipio": _texto_o_vacio(meta["municipality"]).str.lower(),
            "fecha": fecha,
            "metodo_captura": _texto_o_vacio(meta["acquisition_method"]),
            "modelo_telefono": modelo,
        }
    )
    if (out["finca"] == "").any():
        raise ValueError("Hay imágenes sin farm_code: no se puede agrupar por finca")
    return out


def asignar_split(df: pd.DataFrame) -> pd.DataFrame:
    """Añade ``split`` (por finca) y ``fold_cv`` (validación cruzada por grupos; -1 en prueba)."""
    finca_a_split = {f: s for s, fincas in FINCAS_POR_SPLIT.items() for f in fincas}
    if len(finca_a_split) != sum(len(v) for v in FINCAS_POR_SPLIT.values()):
        raise ValueError("Una finca aparece en más de un split")
    desconocidas = sorted(set(df["finca"]) - set(finca_a_split))
    if desconocidas:
        raise ValueError(f"Fincas sin split asignado: {desconocidas}")

    df = df.copy()
    df["split"] = df["finca"].map(finca_a_split)
    df["fold_cv"] = -1

    dev = df[df["split"] != "test"]
    sgkf = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEMILLA)
    for k, (_, idx_val) in enumerate(sgkf.split(dev, dev["clase"], groups=dev["finca"])):
        df.loc[dev.index[idx_val], "fold_cv"] = k
    return df


def comprobar_sin_fuga(df: pd.DataFrame) -> dict:
    """Comprobaciones anti-fuga; lanza AssertionError si alguna falla."""
    fincas = {s: set(df.loc[df["split"] == s, "finca"]) for s in ("train", "val", "test")}
    assert fincas["train"].isdisjoint(fincas["val"]), "fincas compartidas entre train y val"
    assert fincas["train"].isdisjoint(fincas["test"]), "fincas compartidas entre train y test"
    assert fincas["val"].isdisjoint(fincas["test"]), "fincas compartidas entre val y test"
    for s in ("train", "val", "test"):
        clases = set(df.loc[df["split"] == s, "clase"])
        assert clases == {CLASE_SANA, CLASE_MANCHA}, f"el split {s} no contiene ambas clases"

    dev = df[df["split"] != "test"]
    folds_ok = True
    for k in range(N_FOLDS):
        en_fold = set(dev.loc[dev["fold_cv"] == k, "finca"])
        fuera = set(dev.loc[dev["fold_cv"] != k, "finca"])
        folds_ok &= en_fold.isdisjoint(fuera)
        assert set(dev.loc[dev["fold_cv"] == k, "clase"]) == {CLASE_SANA, CLASE_MANCHA}, (
            f"el fold {k} no contiene ambas clases"
        )
    assert folds_ok, "una finca aparece en más de un fold"

    # Fechas compartidas entre splits (informativo: f02 y f06 tienen dos fechas pero un solo split).
    fechas = {s: set(df.loc[(df["split"] == s) & (df["fecha"] != ""), "fecha"]) for s in fincas}
    compartidas = {
        f"{a}-{b}": sorted(fechas[a] & fechas[b])
        for a, b in (("train", "val"), ("train", "test"), ("val", "test"))
    }
    return {"fincas": {s: sorted(v) for s, v in fincas.items()}, "fechas_compartidas_entre_splits": compartidas}


def verificar_archivos(df: pd.DataFrame, raiz: Path) -> pd.DataFrame:
    """Añade ``ruta`` (absoluta) y ``existe``."""
    df = df.copy()
    df["ruta"] = [str((raiz / r).resolve()) for r in df["ruta_relativa"]]
    df["existe"] = [Path(r).is_file() for r in df["ruta"]]
    return df


def redimensionar(df: pd.DataFrame, lado_corto: int, destino: Path) -> pd.DataFrame:
    """Crea copias JPG con el lado corto = ``lado_corto`` (conserva proporción y corrige la orientación EXIF)."""
    from PIL import Image, ImageOps

    destino.mkdir(parents=True, exist_ok=True)
    rutas: list[str] = []
    for _, fila in df.iterrows():
        salida = destino / f"{fila['image_id']}.jpg"
        if fila.get("existe", True) and not salida.exists():
            with Image.open(fila["ruta"]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                escala = lado_corto / min(im.size)
                nuevo = (max(1, round(im.width * escala)), max(1, round(im.height * escala)))
                im.resize(nuevo, Image.Resampling.LANCZOS).save(salida, quality=92)
        rutas.append(salida.relative_to(BASE_DIR).as_posix() if salida.exists() else "")
    df = df.copy()
    df[f"ruta_{lado_corto}"] = rutas
    return df


def resumen(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla split x clase con totales (para pegar en el informe)."""
    tabla = pd.crosstab(df["split"], df["clase"]).reindex(["train", "val", "test"])
    tabla["total"] = tabla.sum(axis=1)
    tabla["% hoja_sana"] = (100 * tabla[CLASE_SANA] / tabla["total"]).round(1)
    return tabla


def cargar_etiquetas(ruta_csv: Path | None = None) -> pd.DataFrame:
    """Lee el CSV generado (para usar desde ``train.py`` y los notebooks)."""
    return pd.read_csv(ruta_csv or SALIDA_DIR / "vision_etiquetas.csv", keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", type=Path, required=True, help="carpeta con conventional_camera/, Android_aplication/ y mixed/")
    ap.add_argument("--xlsx", type=Path, default=None, help="por defecto <raiz>/dataset_metadata.xlsx")
    ap.add_argument("--salida", type=Path, default=SALIDA_DIR, help="carpeta de salida (por defecto data_sample/)")
    ap.add_argument("--sin-verificar", action="store_true", help="no comprobar que las imágenes existan")
    ap.add_argument("--redimensionar", type=int, default=0, metavar="N", help="crear copias con lado corto N px en data/processed/N")
    ap.add_argument("--permitir-faltantes", action="store_true", help="continuar aunque falten imágenes")
    args = ap.parse_args()

    xlsx = args.xlsx or args.raiz / "dataset_metadata.xlsx"
    df = construir_etiquetas(cargar_metadatos(xlsx))
    df = asignar_split(df)
    info_fuga = comprobar_sin_fuga(df)

    if not args.sin_verificar:
        df = verificar_archivos(df, args.raiz)
        faltan = df[~df["existe"]]
        if len(faltan):
            print(f"AVISO: faltan {len(faltan)} de {len(df)} imágenes. Primeras rutas relativas:")
            print("\n".join(faltan["ruta_relativa"].head(10)))
            if not args.permitir_faltantes:
                print("Revise --raiz o repita la extracción (use --permitir-faltantes para continuar).")
                return 1
    if args.redimensionar:
        if args.sin_verificar:
            print("--redimensionar requiere verificar las imágenes (quite --sin-verificar).")
            return 1
        df = redimensionar(df, args.redimensionar, BASE_DIR / "data" / "processed" / str(args.redimensionar))

    args.salida.mkdir(parents=True, exist_ok=True)
    columnas = [c for c in df.columns if c not in ("ruta", "existe")]  # columnas locales: no se versionan
    df[columnas].to_csv(args.salida / "vision_etiquetas.csv", index=False, encoding="utf-8")

    tabla = resumen(df)
    info = {
        "fuente": "Mendeley Data, DOI 10.17632/kb8gkdpggh.1 (CC BY 4.0)",
        "criterio": "split fijo por finca (farm_code): ninguna finca en dos partes; los días pueden repetirse entre fincas de partes distintas (ver comprobaciones)",
        "clases": {"hoja_sana": "etiqueta 'healthy'", "mancha_visible": "todo patrón sintomático, incluidas las mixtas"},
        "semilla": SEMILLA,
        "n_folds_cv": N_FOLDS,
        "imagenes": int(len(df)),
        "conteos_split_clase": json.loads(tabla.to_json(orient="index")),
        "comprobaciones": info_fuga,
        "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (args.salida / "vision_split_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")

    print(tabla.to_string())
    print(f"\nFincas por split: {info_fuga['fincas']}")
    print(f"Escrito en {args.salida / 'vision_etiquetas.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())