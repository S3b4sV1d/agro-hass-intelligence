"""Inferencia del módulo de visión: ``analizar_imagen_cultivo(ruta_imagen) -> HallazgoVisual``.

Uso desde otros módulos::

    from src.vision.predict import analizar_imagen_cultivo
    hallazgo = analizar_imagen_cultivo("foto.jpg")

Prueba rápida por consola (desde la raíz del repo)::

    python -m src.vision.predict ruta/a/foto.jpg

Qué devuelve (contrato ``HallazgoVisual`` de ``src/schemas.py``):
- ``clase``: ``hoja_sana``, ``mancha_visible`` o ``no_evaluable``. ``dano_mecanico`` existe en el
  contrato pero el modelo NO lo predice: el dataset de entrenamiento no tiene esa clase.
- ``confianza``: probabilidad (softmax) de la clase devuelta; 0.0 si la imagen no es evaluable.
- ``es_evaluable``: False si la foto no pasa los controles de calidad.
- ``advertencia``: texto para mostrar al usuario (nunca vacío: siempre incluye al menos la limitación del modelo).

Limitaciones que conviene conocer (detalle en la ficha del dataset y el notebook 02_vision):
- La confianza NO está calibrada: en validación cruzada por fincas el modelo se equivocó a veces
  con p >= 0.99 (sobre todo con hojas sanas de fincas no vistas y con fotos de la app Android).
- Los umbrales de calidad son PROVISIONALES: en train/val no hay fotos realmente inservibles, así
  que se fijaron fuera del rango observado, solo para rechazar entradas claramente fuera de lo normal
  (foto negra o quemada, borrosa en extremo, sin hoja). Ver ``UMBRALES``.
- La calidad se mide sobre la imagen redimensionada a lado corto 256 px, igual que en el
  entrenamiento (``preparar_dataset.py``), para que los valores sean comparables con el notebook.
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from src.schemas import HallazgoVisual

PESOS_DIR = Path(__file__).resolve().parent / "pesos"
ARQUITECTURA = "large"
LADO_CORTO = 256  # igual que data/processed/256 en el entrenamiento

UMBRAL_CLASE = 0.5  # p(mancha) >= 0.5 -> mancha_visible (se prefirió no subirlo: ver informe)
UMBRAL_CONFIANZA_BAJA = 0.6

# Umbrales de calidad PROVISIONALES (medidos a 256 px). Rango observado en train+val:
# brillo 52-196, nitidez 91-12000+, verde 0.10-0.98; ninguna foto era inservible.
UMBRALES = {
    "lado_min_original": 200,  # px del lado corto de la foto original
    "brillo_min": 40.0,
    "brillo_max": 215.0,
    "nitidez_min": 80.0,  # varianza del Laplaciano; el mínimo observado fue ~91
    "verde_min": 0.05,  # fracción de píxeles verdes; hojas válidas llegaron a 0.10
}

NOTA_MODELO = (
    "Resultado orientativo: en pruebas con fincas no vistas el modelo detectó ~99% de las hojas con "
    "mancha, pero reconoció como sanas solo ~30% de las hojas sanas, por lo que una predicción de "
    "mancha_visible no confirma enfermedad. La confianza no está calibrada."
)


# --------------------------------------------------------------------------- imagen y calidad
def _cargar_imagen(ruta: Path) -> Image.Image:
    with Image.open(ruta) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def _a_lado_corto(im: Image.Image, lado: int = LADO_CORTO) -> Image.Image:
    escala = lado / min(im.size)
    nuevo = (max(1, round(im.width * escala)), max(1, round(im.height * escala)))
    return im.resize(nuevo, Image.Resampling.LANCZOS)


def medir_calidad(im256: Image.Image) -> dict[str, float]:
    """Brillo medio (0-255), nitidez (varianza del Laplaciano) y fracción de píxeles verdes."""
    g = np.asarray(im256.convert("L"), dtype=float)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    hsv = np.asarray(im256.convert("HSV"), dtype=float)
    verde = (hsv[..., 0] >= 30) & (hsv[..., 0] <= 110) & (hsv[..., 1] >= 40) & (hsv[..., 2] >= 40)
    return {"brillo": float(g.mean()), "nitidez": float(lap.var()), "verde": float(verde.mean())}


def motivos_no_evaluable(calidad: dict[str, float], lado_original: int) -> list[str]:
    u = UMBRALES
    motivos = []
    if lado_original < u["lado_min_original"]:
        motivos.append(f"resolución muy baja ({lado_original} px de lado corto)")
    if calidad["brillo"] < u["brillo_min"]:
        motivos.append("imagen demasiado oscura")
    if calidad["brillo"] > u["brillo_max"]:
        motivos.append("imagen sobreexpuesta")
    if calidad["nitidez"] < u["nitidez_min"]:
        motivos.append("imagen muy borrosa")
    if calidad["verde"] < u["verde_min"]:
        motivos.append("casi no se ve vegetación (¿es una hoja?)")
    return motivos


def _no_evaluable(motivos: list[str]) -> HallazgoVisual:
    return HallazgoVisual(
        clase="no_evaluable",
        confianza=0.0,
        es_evaluable=False,
        advertencia="Imagen no evaluable: " + "; ".join(motivos) + ". Tome otra foto de la hoja con buena luz y enfoque.",
    )


# --------------------------------------------------------------------------- modelo
@lru_cache(maxsize=1)
def _cargar_modelo():
    import torch
    from torch import nn
    from torchvision import models
    from torchvision import transforms as T

    base = PESOS_DIR / f"mobilenetv3_{ARQUITECTURA}_hass"
    ruta_pesos, ruta_meta = base.with_suffix(".pt"), base.with_suffix(".json")
    if not ruta_pesos.is_file() or not ruta_meta.is_file():
        raise FileNotFoundError(f"Faltan los pesos del modelo de visión: {ruta_pesos} y {ruta_meta}")
    meta = json.loads(ruta_meta.read_text(encoding="utf-8"))

    constructor = models.mobilenet_v3_large if meta["arch"] == "large" else models.mobilenet_v3_small
    modelo = constructor(weights=None)
    modelo.classifier[-1] = nn.Linear(modelo.classifier[-1].in_features, len(meta["clases"]))
    modelo.load_state_dict(torch.load(ruta_pesos, map_location="cpu", weights_only=True))
    modelo.eval()
    tf = T.Compose([T.Resize(tuple(meta["tam_alto_ancho"])), T.ToTensor(), T.Normalize(meta["media"], meta["std"])])
    return torch, modelo, tf, meta["clases"]


def _probabilidad_mancha(im256: Image.Image) -> float:
    torch, modelo, tf, clases = _cargar_modelo()
    with torch.inference_mode():
        p = torch.softmax(modelo(tf(im256).unsqueeze(0)), dim=1)[0]
    return float(p[clases.index("mancha_visible")])


# --------------------------------------------------------------------------- función pública
def analizar_imagen_cultivo(ruta_imagen: str | Path) -> HallazgoVisual:
    """Clasifica una foto de hoja de palta Hass y decide si la imagen es evaluable.

    Lanza ``FileNotFoundError`` si la ruta no existe (error de programación). Si el archivo existe
    pero no es una imagen legible, devuelve ``no_evaluable`` (error del usuario).
    """
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        raise FileNotFoundError(f"No existe la imagen: {ruta}")
    try:
        original = _cargar_imagen(ruta)
    except (UnidentifiedImageError, OSError, ValueError):
        return _no_evaluable(["el archivo no se pudo leer como imagen"])

    im256 = _a_lado_corto(original)
    motivos = motivos_no_evaluable(medir_calidad(im256), min(original.size))
    if motivos:
        return _no_evaluable(motivos)

    p_mancha = _probabilidad_mancha(im256)
    if p_mancha >= UMBRAL_CLASE:
        clase, confianza = "mancha_visible", p_mancha
    else:
        clase, confianza = "hoja_sana", 1.0 - p_mancha

    aviso = NOTA_MODELO
    if confianza < UMBRAL_CONFIANZA_BAJA:
        aviso = "Confianza baja: el resultado es dudoso, conviene repetir la foto o revisar la hoja en campo. " + aviso
    return HallazgoVisual(clase=clase, confianza=round(confianza, 4), es_evaluable=True, advertencia=aviso)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python -m src.vision.predict ruta/a/imagen.jpg")
        sys.exit(1)
    print(analizar_imagen_cultivo(sys.argv[1]).model_dump_json(indent=2))