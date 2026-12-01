"""Pruebas unitarias e integración para el módulo de Visión Computacional (Parte 3)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
import torch

from src.schemas import HallazgoVisual
from src.vision.dataset import TEST_FINCAS, TRAIN_FINCAS
from src.vision.predict import RUTA_MODELO, analizar_imagen_cultivo
from src.vision.quality import UMBRAL_CONFIANZA


def test_demo_hoja_mancha_visible() -> None:
    """demo_hoja.jpg (ruta relativa y en data_sample/) se clasifica como mancha_visible."""
    for ruta in ("demo_hoja.jpg", "data_sample/demo_hoja.jpg"):
        res = analizar_imagen_cultivo(ruta)
        validado = HallazgoVisual(**res)
        assert validado.clase == "mancha_visible"
        assert validado.es_evaluable is True
        assert validado.confianza >= UMBRAL_CONFIANZA
        assert "etiológico" in validado.advertencia.lower() or "preliminar" in validado.advertencia.lower()


def test_demo_hoja_sana() -> None:
    """demo_hoja_sana.jpg se clasifica como hoja_sana."""
    res = analizar_imagen_cultivo("data_sample/demo_hoja_sana.jpg")
    validado = HallazgoVisual(**res)
    assert validado.clase == "hoja_sana"
    assert validado.es_evaluable is True
    assert validado.confianza >= UMBRAL_CONFIANZA


def test_rutas_invalidas_devuelven_no_evaluable() -> None:
    """Rutas vacías o inexistentes devuelven no_evaluable sin lanzar excepción."""
    for ruta in ("", "   ", "imagen_inexistente_xyz.jpg"):
        res = analizar_imagen_cultivo(ruta)
        validado = HallazgoVisual(**res)
        assert validado.clase == "no_evaluable"
        assert validado.es_evaluable is False
        assert validado.confianza == 0.0


def test_filtro_calidad_rechaza_imagenes_degradadas(tmp_path: Path) -> None:
    """Imágenes oscuras, planas o muy pequeñas son rechazadas por el filtro determinista."""
    oscura = tmp_path / "oscura.png"
    Image.fromarray(np.zeros((224, 224, 3), dtype=np.uint8)).save(oscura)

    pequena = tmp_path / "pequena.png"
    Image.fromarray(np.full((32, 32, 3), 120, dtype=np.uint8)).save(pequena)

    plana = tmp_path / "plana.png"
    Image.fromarray(np.full((224, 224, 3), 128, dtype=np.uint8)).save(plana)

    # Imagen nítida de alto contraste pero sin píxeles verdes (tablero rojo/azul)
    tablero = np.zeros((224, 224, 3), dtype=np.uint8)
    for y in range(0, 224, 16):
        for x in range(0, 224, 16):
            if ((x // 16) + (y // 16)) % 2 == 0:
                tablero[y : y + 16, x : x + 16] = [200, 40, 40]
            else:
                tablero[y : y + 16, x : x + 16] = [40, 40, 200]
    sin_follaje = tmp_path / "sin_follaje.png"
    Image.fromarray(tablero).save(sin_follaje)

    for ruta in (oscura, pequena, plana, sin_follaje):
        res = analizar_imagen_cultivo(str(ruta))
        validado = HallazgoVisual(**res)
        assert validado.clase == "no_evaluable"
        assert validado.es_evaluable is False
        assert validado.confianza == 0.0


def test_umbral_confianza_devuelve_no_evaluable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cuando la confianza softmax < 0.55, el resultado debe ser no_evaluable."""

    class _LowConfModel(torch.nn.Module):
        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return torch.tensor([[0.05, 0.0]], dtype=torch.float32)

    from src.vision import predict as pred_mod

    monkeypatch.setattr(
        pred_mod,
        "_cargar_modelo_cpu",
        lambda: (
            _LowConfModel(),
            {0: "hoja_sana", 1: "mancha_visible"},
            UMBRAL_CONFIANZA,
            lambda img: torch.zeros((3, 224, 224), dtype=torch.float32),
        ),
    )
    res = analizar_imagen_cultivo("data_sample/demo_hoja.jpg")
    validado = HallazgoVisual(**res)
    assert validado.clase == "no_evaluable"
    assert validado.es_evaluable is False
    assert validado.confianza < UMBRAL_CONFIANZA


def test_split_estricto_sin_fuga_por_finca() -> None:
    """Verifica 8 fincas en train, 3 en test (1 por municipio) y cero intersección."""
    assert len(TRAIN_FINCAS) == 8
    assert len(TEST_FINCAS) == 3
    assert set(TRAIN_FINCAS).isdisjoint(set(TEST_FINCAS))
    assert set(TEST_FINCAS) == {"Bolivar/F07", "Roldanillo/F09", "Trujillo/F10"}


def test_artefactos_entrenamiento_presentes() -> None:
    """Verifica existencia de pesos CPU, métricas y auditoría ética."""
    art_dir = RUTA_MODELO.parent
    assert RUTA_MODELO.is_file()
    assert (art_dir / "metrics.json").is_file()
    assert (art_dir / "metricas_modelos.csv").is_file()
    assert (art_dir / "predicciones_test.csv").is_file()

    metrics = json.loads((art_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["dataset_audit"]["dano_mecanico_muestras"] == 0
    assert metrics["dataset_audit"]["mascaras_excluidas"] > 0
    assert metrics["umbral_confianza"] == UMBRAL_CONFIANZA
