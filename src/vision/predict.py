"""Inferencia de visión computacional en CPU sobre hojas de palta Hass."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image
import torch
from torchvision import transforms

from src.vision.models import IMAGENET_MEAN, IMAGENET_STD, INPUT_SIZE, build_classifier
from src.vision.quality import UMBRAL_CONFIANZA, evaluar_calidad_imagen

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RUTA_MODELO = Path(__file__).resolve().parent / "artifacts" / "modelo_vision.pt"
RUTA_DATA_SAMPLE = REPO_ROOT / "data_sample"


def _resolver_ruta_imagen(ruta_imagen: str) -> Path | None:
    """Resuelve rutas absolutas, relativas al repo o relativas a ``data_sample/``."""
    if not ruta_imagen or not ruta_imagen.strip():
        return None
    candidata = Path(ruta_imagen.strip())
    if candidata.is_file():
        return candidata
    en_repo = REPO_ROOT / candidata
    if en_repo.is_file():
        return en_repo
    en_sample = RUTA_DATA_SAMPLE / candidata.name
    if en_sample.is_file():
        return en_sample
    return None


@lru_cache(maxsize=1)
def _cargar_modelo_cpu() -> tuple[torch.nn.Module, dict[int, str], float, transforms.Compose]:
    """Carga el modelo ganador en CPU una sola vez en memoria."""
    if not RUTA_MODELO.is_file():
        raise FileNotFoundError(
            f"No se encontró el artefacto del modelo de visión en {RUTA_MODELO}."
        )
    ckpt = torch.load(RUTA_MODELO, map_location="cpu", weights_only=True)
    model = build_classifier(
        arch=ckpt["arch"],
        num_classes=len(ckpt["idx_to_class"]),
        dropout=float(ckpt.get("dropout", 0.2)),
        pretrained=False,
        unfreeze_blocks=0,
    )
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    idx_to_class = {int(k): str(v) for k, v in ckpt["idx_to_class"].items()}
    umbral = float(ckpt.get("umbral_confianza", UMBRAL_CONFIANZA))
    size = int(ckpt.get("input_size", INPUT_SIZE))
    mean = tuple(float(x) for x in ckpt.get("mean", IMAGENET_MEAN))
    std = tuple(float(x) for x in ckpt.get("std", IMAGENET_STD))
    tf = transforms.Compose(
        [
            transforms.Resize((size, size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std),
        ]
    )
    return model, idx_to_class, umbral, tf


def analizar_imagen_cultivo(ruta_imagen: str) -> dict[str, Any]:
    """Clasifica una fotografía de cultivo e informa su nivel de confianza en CPU.

    Args:
        ruta_imagen: Ruta local o nombre de archivo en ``data_sample/``.

    Returns:
        Diccionario compatible con ``src.schemas.HallazgoVisual``.
    """
    if not ruta_imagen or not str(ruta_imagen).strip():
        return {
            "clase": "no_evaluable",
            "confianza": 0.0,
            "es_evaluable": False,
            "advertencia": "No se proporcionó una ruta de imagen válida.",
        }

    ruta_resuelta = _resolver_ruta_imagen(str(ruta_imagen))
    if ruta_resuelta is None:
        return {
            "clase": "no_evaluable",
            "confianza": 0.0,
            "es_evaluable": False,
            "advertencia": f"No se encontró el archivo de imagen '{Path(ruta_imagen).name}'.",
        }

    calidad = evaluar_calidad_imagen(ruta_resuelta)
    if not calidad.ok:
        return {
            "clase": "no_evaluable",
            "confianza": 0.0,
            "es_evaluable": False,
            "advertencia": f"Imagen no evaluable: {calidad.motivo}",
        }

    model, idx_to_class, umbral, tf = _cargar_modelo_cpu()
    with Image.open(ruta_resuelta) as img:
        tensor = tf(img.convert("RGB")).unsqueeze(0)

    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0)
        confianza = float(probs.max().item())
        pred_idx = int(probs.argmax().item())

    if confianza < umbral:
        return {
            "clase": "no_evaluable",
            "confianza": round(confianza, 4),
            "es_evaluable": False,
            "advertencia": (
                f"Confianza insuficiente ({confianza:.2f} < {umbral:.2f}) para emitir una alerta "
                "visual confiable; tome una nueva fotografía enfocada o consulte al especialista."
            ),
        }

    clase = idx_to_class[pred_idx]
    if clase == "mancha_visible":
        advertencia = (
            "Alerta visual preliminar (mancha foliar visible); no constituye diagnóstico "
            "etiológico ni prescripción de tratamiento. Requiere inspección presencial en campo."
        )
    else:
        advertencia = (
            "Evaluación preliminar sin manchas foliares visibles; no sustituye la "
            "inspección agronómica presencial."
        )

    return {
        "clase": clase,
        "confianza": round(confianza, 4),
        "es_evaluable": True,
        "advertencia": advertencia,
    }
