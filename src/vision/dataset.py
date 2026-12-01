"""Carga, depuración, deduplicación por MD5 y partición sin fuga por finca del dataset de visión."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image

DEFAULT_DATASET_ROOT = Path(
    r"C:\Users\seba9\.gemini\antigravity\scratch\hass_dataset\extracted\dataset_HASS"
)

FUENTES_IMAGEN = ("conventional_camera", "Android_aplication")
EXTENSIONES_VALIDAS = {".jpg", ".jpeg", ".png"}

CLASE_MAP: dict[str, str] = {
    "Healthy": "hoja_sana",
    "Pecosa_pseudocercospora": "mancha_visible",
    "Boeremia": "mancha_visible",
    "Diaporthe_cladosporium": "mancha_visible",
    "mixed": "mancha_visible",
}

CLASES_BINARIAS: tuple[str, ...] = ("hoja_sana", "mancha_visible")
CLASE_TO_IDX: dict[str, int] = {"hoja_sana": 0, "mancha_visible": 1}
IDX_TO_CLASE: dict[int, str] = {0: "hoja_sana", 1: "mancha_visible"}

TRAIN_FINCAS: tuple[str, ...] = (
    "Bolivar/F04",
    "Bolivar/F05",
    "Bolivar/F06",
    "Roldanillo/F01",
    "Roldanillo/F02",
    "Roldanillo/F08",
    "Trujillo/F03",
    "Trujillo/F11",
)

TEST_FINCAS: tuple[str, ...] = (
    "Bolivar/F07",
    "Roldanillo/F09",
    "Trujillo/F10",
)


def _calcular_md5(ruta: Path) -> str:
    h = hashlib.md5()
    with ruta.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cargar_indice_dataset(
    dataset_root: Path | str = DEFAULT_DATASET_ROOT,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Escanea las imágenes RGB de hojas, depura corruptas, deduplica por MD5 y asigna split por finca.

    Excluye explícitamente máscaras ``*_mascara.png`` y archivos no imagen.
    """
    root = Path(dataset_root)
    if not root.exists():
        raise FileNotFoundError(f"No se encontró la carpeta del dataset: {root}")

    train_set = set(TRAIN_FINCAS)
    test_set = set(TEST_FINCAS)
    if train_set & test_set:
        raise ValueError("Fuga detectada: TRAIN_FINCAS y TEST_FINCAS comparten fincas.")

    filas: list[dict[str, Any]] = []
    vistas_md5: dict[str, str] = {}
    mascaras_excluidas = 0
    corruptas: list[dict[str, str]] = []
    duplicadas: list[dict[str, str]] = []

    for fuente in FUENTES_IMAGEN:
        carpeta_fuente = root / fuente
        if not carpeta_fuente.exists():
            continue
        for ruta in sorted(carpeta_fuente.rglob("*")):
            if not ruta.is_file():
                continue
            if ruta.name.endswith("_mascara.png"):
                mascaras_excluidas += 1
                continue
            if ruta.suffix.lower() not in EXTENSIONES_VALIDAS:
                continue

            partes = ruta.relative_to(carpeta_fuente).parts
            if len(partes) < 4:
                continue
            clase_original, municipio, finca = partes[0], partes[1], partes[2]
            if clase_original not in CLASE_MAP:
                continue

            finca_id = f"{municipio}/{finca}"
            if finca_id in train_set:
                split = "train"
            elif finca_id in test_set:
                split = "test"
            else:
                raise ValueError(f"Finca no asignada a train ni test: {finca_id}")

            try:
                with Image.open(ruta) as img:
                    img.verify()
                with Image.open(ruta) as img:
                    ancho, alto = img.size
            except Exception as exc:  # noqa: BLE001
                corruptas.append({"ruta": str(ruta), "error": str(exc)})
                continue

            md5 = _calcular_md5(ruta)
            if md5 in vistas_md5:
                duplicadas.append({"ruta": str(ruta), "duplicada_de": vistas_md5[md5], "md5": md5})
                continue
            vistas_md5[md5] = str(ruta)

            clase_visual = CLASE_MAP[clase_original]
            filas.append(
                {
                    "ruta": str(ruta),
                    "fuente": fuente,
                    "clase_original": clase_original,
                    "clase_visual": clase_visual,
                    "label": CLASE_TO_IDX[clase_visual],
                    "municipio": municipio,
                    "finca": finca,
                    "finca_id": finca_id,
                    "etapa": partes[3] if len(partes) > 4 else "",
                    "ancho": ancho,
                    "alto": alto,
                    "md5": md5,
                    "split": split,
                }
            )

    df = pd.DataFrame(filas)
    assert set(df.loc[df["split"] == "train", "finca_id"]).isdisjoint(
        set(df.loc[df["split"] == "test", "finca_id"])
    ), "Se detectó fuga de fincas entre train y test."

    audit = {
        "dataset_root": str(root),
        "mascaras_excluidas": mascaras_excluidas,
        "corruptas_descartadas": len(corruptas),
        "duplicadas_md5_descartadas": len(duplicadas),
        "total_imagenes_validas": int(len(df)),
        "train_imagenes": int((df["split"] == "train").sum()),
        "test_imagenes": int((df["split"] == "test").sum()),
        "dano_mecanico_muestras": 0,
        "clases_originales": df["clase_original"].value_counts().to_dict(),
        "clases_visuales": df["clase_visual"].value_counts().to_dict(),
        "train_fincas": sorted(df.loc[df["split"] == "train", "finca_id"].unique().tolist()),
        "test_fincas": sorted(df.loc[df["split"] == "test", "finca_id"].unique().tolist()),
    }
    return df, audit
