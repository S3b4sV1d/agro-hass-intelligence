"""Entrenamiento reproducible, validación agrupada por finca y evaluación en test (Parte 3: Visión)."""

from __future__ import annotations

import json
import os
import random
import shutil
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from torchvision import models, transforms

from src.vision.dataset import (
    CLASES_BINARIAS,
    CLASE_TO_IDX,
    DEFAULT_DATASET_ROOT,
    IDX_TO_CLASE,
    cargar_indice_dataset,
)
from src.vision.models import (
    IMAGENET_MEAN,
    IMAGENET_STD,
    INPUT_SIZE,
    build_classifier,
    get_train_transform,
)
from src.vision.quality import UMBRAL_CONFIANZA

SEMILLA = 42
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RUTA_ARTEFACTOS = Path(__file__).resolve().parent / "artifacts"
RUTA_MODELO = RUTA_ARTEFACTOS / "modelo_vision.pt"
RUTA_EJEMPLOS = REPO_ROOT / "docs" / "vision" / "ejemplos"
RUTA_DATA_SAMPLE = REPO_ROOT / "data_sample"


def _fijar_semilla(seed: int = SEMILLA) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _cargar_una_imagen_224(ruta: str) -> np.ndarray:
    with Image.open(ruta) as img:
        img.draft("RGB", (INPUT_SIZE, INPUT_SIZE))
        rgb = img.convert("RGB").resize((INPUT_SIZE, INPUT_SIZE), Image.Resampling.BILINEAR)
        return np.asarray(rgb, dtype=np.uint8).transpose(2, 0, 1)


def _cargar_tensores_224(rutas: list[str]) -> torch.Tensor:
    """Carga y redimensiona imágenes en paralelo a tensores uint8 (N, 3, 224, 224) en RAM."""
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        arrs = list(pool.map(_cargar_una_imagen_224, rutas))
    return torch.from_numpy(np.stack(arrs, axis=0))


def _extraer_features_rgb(tensores_uint8: torch.Tensor) -> np.ndarray:
    """Extrae estadísticas simples de color RGB y verde relativo desde tensores en RAM."""
    arr = tensores_uint8.numpy().astype(np.float32) / 255.0  # (N, 3, H, W)
    r, g, b = arr[:, 0], arr[:, 1], arr[:, 2]
    exg = 2.0 * g - r - b  # Excess Green index
    feats = np.stack(
        [
            r.mean(axis=(1, 2)),
            g.mean(axis=(1, 2)),
            b.mean(axis=(1, 2)),
            r.std(axis=(1, 2)),
            g.std(axis=(1, 2)),
            b.std(axis=(1, 2)),
            exg.mean(axis=(1, 2)),
            exg.std(axis=(1, 2)),
            np.percentile(exg, 10, axis=(1, 2)),
            np.percentile(exg, 90, axis=(1, 2)),
        ],
        axis=1,
    )
    return feats.astype(np.float32)


@torch.no_grad()
def _extraer_features_backbone(
    tensores_uint8: torch.Tensor,
    device: torch.device,
    batch_size: int = 64,
) -> np.ndarray:
    """Extrae embeddings congelados de MobileNetV3-Large preentrenado en ImageNet."""
    backbone = models.mobilenet_v3_large(
        weights=models.MobileNet_V3_Large_Weights.IMAGENET1K_V1
    )
    backbone.classifier = nn.Identity()
    backbone.eval().to(device)
    norm = transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)

    embs: list[np.ndarray] = []
    for i in range(0, len(tensores_uint8), batch_size):
        xb = tensores_uint8[i : i + batch_size].float() / 255.0
        xb = norm(xb).to(device)
        out = backbone(xb)
        embs.append(out.cpu().numpy())
    return np.concatenate(embs, axis=0)


def _calcular_metricas(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_mancha": float(
            recall_score(y_true, y_pred, pos_label=CLASE_TO_IDX["mancha_visible"], zero_division=0)
        ),
        "precision_mancha": float(
            precision_score(
                y_true, y_pred, pos_label=CLASE_TO_IDX["mancha_visible"], zero_division=0
            )
        ),
        "recall_sana": float(
            recall_score(y_true, y_pred, pos_label=CLASE_TO_IDX["hoja_sana"], zero_division=0)
        ),
        "f1_sana": float(
            f1_score(y_true, y_pred, pos_label=CLASE_TO_IDX["hoja_sana"], zero_division=0)
        ),
        "f1_mancha": float(
            f1_score(y_true, y_pred, pos_label=CLASE_TO_IDX["mancha_visible"], zero_division=0)
        ),
    }


def _entrenar_una_epoca(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    criterion: nn.Module,
    train_tf: transforms.Compose,
    device: torch.device,
) -> float:
    model.train()
    total_loss = 0.0
    n = 0
    for xb_u8, yb in loader:
        xb = xb_u8.float() / 255.0
        xb = torch.stack([train_tf(img) for img in xb], dim=0).to(device)
        yb = yb.to(device)
        optimizer.zero_grad()
        logits = model(xb)
        loss = criterion(logits, yb)
        loss.backward()
        optimizer.step()
        total_loss += float(loss.item()) * len(yb)
        n += len(yb)
    return total_loss / max(n, 1)


@torch.no_grad()
def _predecir_probs(
    model: nn.Module,
    tensores_uint8: torch.Tensor,
    device: torch.device,
    batch_size: int = 64,
) -> np.ndarray:
    model.eval()
    norm = transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)
    probs: list[np.ndarray] = []
    for i in range(0, len(tensores_uint8), batch_size):
        xb = norm(tensores_uint8[i : i + batch_size].float() / 255.0).to(device)
        logits = model(xb)
        p = torch.softmax(logits, dim=1).cpu().numpy()
        probs.append(p)
    return np.concatenate(probs, axis=0)


def _ajustar_y_evaluar_red(
    arch: str,
    X_train_u8: torch.Tensor,
    y_train: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
    param_grid: list[dict[str, Any]],
    device: torch.device,
    epochs: int = 5,
    batch_size: int = 64,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Evalúa configuraciones de hiperparámetros con StratifiedGroupKFold en train."""
    train_tf = get_train_transform()
    resultados_grid: list[dict[str, Any]] = []
    mejor_cfg: dict[str, Any] | None = None
    mejor_score = (-1.0, -1.0)

    for cfg in param_grid:
        oof_preds = np.zeros(len(y_train), dtype=int)
        t0 = time.time()
        for fold_idx, (tr_idx, va_idx) in enumerate(splits):
            _fijar_semilla(SEMILLA + fold_idx)
            y_tr = y_train[tr_idx]
            counts = np.bincount(y_tr, minlength=2)
            weights = torch.tensor(
                [len(y_tr) / (2.0 * max(c, 1)) for c in counts],
                dtype=torch.float32,
                device=device,
            )
            criterion = nn.CrossEntropyLoss(weight=weights)
            model = build_classifier(
                arch=arch,
                num_classes=2,
                dropout=cfg["dropout"],
                pretrained=True,
                unfreeze_blocks=cfg["unfreeze_blocks"],
            ).to(device)
            params_opt = [p for p in model.parameters() if p.requires_grad]
            optimizer = torch.optim.AdamW(
                params_opt, lr=cfg["lr"], weight_decay=cfg["weight_decay"]
            )
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
            ds_tr = TensorDataset(X_train_u8[tr_idx], torch.from_numpy(y_tr).long())
            loader_tr = DataLoader(ds_tr, batch_size=batch_size, shuffle=True)

            for _ in range(epochs):
                _entrenar_una_epoca(model, loader_tr, optimizer, criterion, train_tf, device)
                scheduler.step()

            va_probs = _predecir_probs(model, X_train_u8[va_idx], device=device, batch_size=batch_size)
            oof_preds[va_idx] = va_probs.argmax(axis=1)

        m = _calcular_metricas(y_train, oof_preds)
        dur = round(time.time() - t0, 1)
        fila = {"arch": arch, **cfg, **m, "cv_seconds": dur}
        resultados_grid.append(fila)
        score = (m["macro_f1"], m["recall_mancha"])
        if score > mejor_score:
            mejor_score = score
            mejor_cfg = fila
        print(
            f"[CV {arch}] lr={cfg['lr']} wd={cfg['weight_decay']} "
            f"unfreeze={cfg['unfreeze_blocks']} -> Macro-F1={m['macro_f1']:.4f}, "
            f"Recall(mancha)={m['recall_mancha']:.4f}, Recall(sana)={m['recall_sana']:.4f} ({dur}s)"
        )

    assert mejor_cfg is not None
    return mejor_cfg, resultados_grid


def _entrenar_modelo_final(
    arch: str,
    cfg: dict[str, Any],
    X_train_u8: torch.Tensor,
    y_train: np.ndarray,
    device: torch.device,
    epochs: int = 7,
    batch_size: int = 64,
) -> nn.Module:
    _fijar_semilla(SEMILLA)
    counts = np.bincount(y_train, minlength=2)
    weights = torch.tensor(
        [len(y_train) / (2.0 * max(c, 1)) for c in counts],
        dtype=torch.float32,
        device=device,
    )
    criterion = nn.CrossEntropyLoss(weight=weights)
    model = build_classifier(
        arch=arch,
        num_classes=2,
        dropout=cfg["dropout"],
        pretrained=True,
        unfreeze_blocks=cfg["unfreeze_blocks"],
    ).to(device)
    params_opt = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params_opt, lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    train_tf = get_train_transform()
    ds_tr = TensorDataset(X_train_u8, torch.from_numpy(y_train).long())
    loader_tr = DataLoader(ds_tr, batch_size=batch_size, shuffle=True)

    for _ in range(epochs):
        _entrenar_una_epoca(model, loader_tr, optimizer, criterion, train_tf, device)
        scheduler.step()
    return model


def _guardar_mosaico(
    df_sub: pd.DataFrame,
    titulo: str,
    ruta_salida: Path,
    max_imgs: int = 6,
) -> None:
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    n = min(len(df_sub), max_imgs)
    if n == 0:
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.text(0.5, 0.5, f"{titulo}\n(0 casos en el conjunto de prueba)", ha="center", va="center")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(ruta_salida, dpi=140)
        plt.close(fig)
        return

    cols = min(3, n)
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 4.0 * rows))
    axes_arr = np.atleast_1d(axes).ravel()
    for ax, (_, row) in zip(axes_arr, df_sub.iloc[:n].iterrows()):
        with Image.open(row["ruta"]) as img:
            ax.imshow(img.convert("RGB").resize((256, 256)))
        ax.set_title(
            f"Real: {row['clase_visual']} ({row['clase_original']})\n"
            f"Pred: {row['pred_clase']} ({row['confianza']:.2f}) · {row['finca_id']}",
            fontsize=8.5,
        )
        ax.axis("off")
    for ax in axes_arr[n:]:
        ax.axis("off")
    fig.suptitle(titulo, fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=140)
    plt.close(fig)


def _generar_figuras(
    df_metricas: pd.DataFrame,
    df_test_pred: pd.DataFrame,
    cm: np.ndarray,
) -> None:
    RUTA_EJEMPLOS.mkdir(parents=True, exist_ok=True)

    # 1. Comparación de modelos
    df_cv = df_metricas[df_metricas["conjunto"] == "cv_train_fincas"].copy()
    df_te = df_metricas[df_metricas["conjunto"] == "test_3_fincas"].copy()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = np.arange(len(df_cv))
    w = 0.36
    ax.bar(x - w / 2, df_cv["macro_f1"], width=w, label="CV agrupada (8 fincas train)", color="#3b82f6")
    ax.bar(x + w / 2, df_te["macro_f1"], width=w, label="Test disjunto (3 fincas)", color="#10b981")
    ax.set_xticks(x)
    ax.set_xticklabels(df_cv["modelo"], rotation=18, ha="right", fontsize=8.5)
    ax.set_ylim(0.0, 1.05)
    ax.set_ylabel("Macro-F1")
    ax.set_title("Comparación de modelos por Macro-F1 (CV sin fuga vs Test disjunto)")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(RUTA_EJEMPLOS / "comparacion_modelos.png", dpi=150)
    plt.close(fig)

    # 2. Matriz de confusión del modelo ganador en test
    fig, ax = plt.subplots(figsize=(5.2, 4.5))
    im = ax.imshow(cm, cmap="Blues")
    fig.colorbar(im, ax=ax)
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(CLASES_BINARIAS)
    ax.set_yticklabels(CLASES_BINARIAS)
    ax.set_xlabel("Predicción")
    ax.set_ylabel("Etiqueta real")
    ax.set_title("Matriz de confusión en test (3 fincas no vistas)")
    thresh = cm.max() / 2.0
    for i in range(2):
        for j in range(2):
            ax.text(
                j,
                i,
                str(cm[i, j]),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=12,
                fontweight="bold",
            )
    fig.tight_layout()
    fig.savefig(RUTA_EJEMPLOS / "matriz_confusion.png", dpi=150)
    plt.close(fig)

    # 3. Mosaicos de ejemplos
    ok_sana = df_test_pred[
        (df_test_pred["clase_visual"] == "hoja_sana")
        & (df_test_pred["pred_clase"] == "hoja_sana")
    ].sort_values("confianza", ascending=False)
    ok_mancha = df_test_pred[
        (df_test_pred["clase_visual"] == "mancha_visible")
        & (df_test_pred["pred_clase"] == "mancha_visible")
    ].sort_values("confianza", ascending=False)
    bien = pd.concat([ok_sana.head(3), ok_mancha.head(3)], ignore_index=True)
    _guardar_mosaico(
        bien,
        "Ejemplos bien clasificados en test (hoja_sana y mancha_visible)",
        RUTA_EJEMPLOS / "bien_clasificadas.png",
    )

    fp = df_test_pred[
        (df_test_pred["clase_visual"] == "hoja_sana")
        & (df_test_pred["pred_clase"] == "mancha_visible")
    ].sort_values("confianza", ascending=False)
    _guardar_mosaico(
        fp,
        "Falsos positivos (hoja_sana clasificada como mancha_visible)",
        RUTA_EJEMPLOS / "falsos_positivos.png",
    )

    fn = df_test_pred[
        (df_test_pred["clase_visual"] == "mancha_visible")
        & (df_test_pred["pred_clase"] == "hoja_sana")
    ].sort_values("confianza", ascending=False)
    _guardar_mosaico(
        fn,
        "Falsos negativos (mancha_visible clasificada como hoja_sana)",
        RUTA_EJEMPLOS / "falsos_negativos.png",
    )

    dificiles = df_test_pred.assign(
        dist_umbral=(df_test_pred["confianza"] - UMBRAL_CONFIANZA).abs()
    ).sort_values(["confianza", "dist_umbral"], ascending=[True, True])
    _guardar_mosaico(
        dificiles.head(6),
        f"Casos difíciles / baja confianza (cercanos o < {UMBRAL_CONFIANZA})",
        RUTA_EJEMPLOS / "casos_dificiles.png",
    )


def entrenar_vision(dataset_root: Path | str = DEFAULT_DATASET_ROOT) -> dict[str, Any]:
    """Ejecuta el pipeline completo de entrenamiento, selección y evaluación."""
    _fijar_semilla(SEMILLA)
    os.environ.setdefault("OMP_NUM_THREADS", "8")
    torch.set_num_threads(min(8, os.cpu_count() or 4))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    gpu_nombre = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    print(f"Dispositivo de entrenamiento: {device}" + (f" ({gpu_nombre})" if gpu_nombre else ""))

    RUTA_ARTEFACTOS.mkdir(parents=True, exist_ok=True)
    RUTA_DATA_SAMPLE.mkdir(parents=True, exist_ok=True)

    df, audit = cargar_indice_dataset(dataset_root)
    df_tr = df[df["split"] == "train"].reset_index(drop=True)
    df_te = df[df["split"] == "test"].reset_index(drop=True)
    y_tr = df_tr["label"].to_numpy()
    y_te = df_te["label"].to_numpy()
    grupos_tr = df_tr["finca_id"].to_numpy()

    sgkf = StratifiedGroupKFold(n_splits=3)
    splits = list(sgkf.split(df_tr, y_tr, grupos_tr))

    print(f"Train: {len(df_tr)} imgs ({len(df_tr['finca_id'].unique())} fincas) | Test: {len(df_te)} imgs ({len(df_te['finca_id'].unique())} fincas)")
    print("Cargando tensores 224x224 en RAM...")
    X_tr_u8 = _cargar_tensores_224(df_tr["ruta"].tolist())
    X_te_u8 = _cargar_tensores_224(df_te["ruta"].tolist())

    filas_metricas: list[dict[str, Any]] = []

    # 1. Baseline A: Clase mayoritaria
    oof_dummy = np.zeros(len(y_tr), dtype=int)
    for tr_i, va_i in splits:
        d = DummyClassifier(strategy="most_frequent")
        d.fit(np.zeros((len(tr_i), 1)), y_tr[tr_i])
        oof_dummy[va_i] = d.predict(np.zeros((len(va_i), 1)))
    m_dummy_cv = _calcular_metricas(y_tr, oof_dummy)
    d_full = DummyClassifier(strategy="most_frequent").fit(np.zeros((len(y_tr), 1)), y_tr)
    m_dummy_te = _calcular_metricas(y_te, d_full.predict(np.zeros((len(y_te), 1))))
    filas_metricas.append({"modelo": "Baseline: clase mayoritaria", "conjunto": "cv_train_fincas", **m_dummy_cv})
    filas_metricas.append({"modelo": "Baseline: clase mayoritaria", "conjunto": "test_3_fincas", **m_dummy_te})

    # 2. Baseline B: Estadísticas RGB + LogisticRegression (GridSearchCV agrupado)
    print("Tensores cargados en RAM. Ejecutando baselines y extracción de embeddings en GPU...")
    X_rgb_tr = _extraer_features_rgb(X_tr_u8)
    X_rgb_te = _extraer_features_rgb(X_te_u8)
    gs_rgb = GridSearchCV(
        Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=SEMILLA))]),
        param_grid={"clf__C": [0.1, 1.0, 10.0], "clf__class_weight": [None, "balanced"]},
        cv=splits,
        scoring="f1_macro",
        n_jobs=1,
    )
    gs_rgb.fit(X_rgb_tr, y_tr)
    oof_rgb = np.zeros(len(y_tr), dtype=int)
    for tr_i, va_i in splits:
        est = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=SEMILLA, C=gs_rgb.best_params_["clf__C"], class_weight=gs_rgb.best_params_["clf__class_weight"]))])
        est.fit(X_rgb_tr[tr_i], y_tr[tr_i])
        oof_rgb[va_i] = est.predict(X_rgb_tr[va_i])
    m_rgb_cv = _calcular_metricas(y_tr, oof_rgb)
    m_rgb_te = _calcular_metricas(y_te, gs_rgb.predict(X_rgb_te))
    filas_metricas.append({"modelo": "Baseline: RGB + LogReg", "conjunto": "cv_train_fincas", **m_rgb_cv})
    filas_metricas.append({"modelo": "Baseline: RGB + LogReg", "conjunto": "test_3_fincas", **m_rgb_te})

    # 3. Baseline C: Backbone congelado MobileNetV3-Large + LogisticRegression
    X_emb_tr = _extraer_features_backbone(X_tr_u8, device=device)
    X_emb_te = _extraer_features_backbone(X_te_u8, device=device)
    gs_emb = GridSearchCV(
        Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=SEMILLA))]),
        param_grid={"clf__C": [0.01, 0.1, 1.0], "clf__class_weight": ["balanced"]},
        cv=splits,
        scoring="f1_macro",
        n_jobs=1,
    )
    gs_emb.fit(X_emb_tr, y_tr)
    oof_emb = np.zeros(len(y_tr), dtype=int)
    for tr_i, va_i in splits:
        est = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=SEMILLA, C=gs_emb.best_params_["clf__C"], class_weight="balanced"))])
        est.fit(X_emb_tr[tr_i], y_tr[tr_i])
        oof_emb[va_i] = est.predict(X_emb_tr[va_i])
    m_emb_cv = _calcular_metricas(y_tr, oof_emb)
    m_emb_te = _calcular_metricas(y_te, gs_emb.predict(X_emb_te))
    filas_metricas.append({"modelo": "Baseline: MobileNetV3 congelada + LogReg", "conjunto": "cv_train_fincas", **m_emb_cv})
    filas_metricas.append({"modelo": "Baseline: MobileNetV3 congelada + LogReg", "conjunto": "test_3_fincas", **m_emb_te})

    # 4. Candidato 1: MobileNetV3-Large fine-tuning
    grid_mnv3 = [
        {"lr": 1e-3, "weight_decay": 1e-4, "dropout": 0.2, "unfreeze_blocks": 2},
        {"lr": 3e-4, "weight_decay": 1e-4, "dropout": 0.2, "unfreeze_blocks": 2},
        {"lr": 3e-4, "weight_decay": 1e-3, "dropout": 0.3, "unfreeze_blocks": 4},
    ]
    best_mnv3, hist_mnv3 = _ajustar_y_evaluar_red(
        "mobilenet_v3_large", X_tr_u8, y_tr, splits, grid_mnv3, device=device, epochs=8, batch_size=64
    )
    model_mnv3 = _entrenar_modelo_final("mobilenet_v3_large", best_mnv3, X_tr_u8, y_tr, device=device, epochs=10, batch_size=64)
    probs_mnv3_te = _predecir_probs(model_mnv3, X_te_u8, device=device)
    m_mnv3_te = _calcular_metricas(y_te, probs_mnv3_te.argmax(axis=1))
    filas_metricas.append({"modelo": "MobileNetV3-Large (fine-tuning)", "conjunto": "cv_train_fincas", **{k: best_mnv3[k] for k in m_dummy_cv}})
    filas_metricas.append({"modelo": "MobileNetV3-Large (fine-tuning)", "conjunto": "test_3_fincas", **m_mnv3_te})

    # 5. Candidato 2: EfficientNet-B0 fine-tuning
    grid_eff = [
        {"lr": 1e-3, "weight_decay": 1e-4, "dropout": 0.2, "unfreeze_blocks": 2},
        {"lr": 3e-4, "weight_decay": 1e-4, "dropout": 0.2, "unfreeze_blocks": 2},
        {"lr": 3e-4, "weight_decay": 1e-3, "dropout": 0.3, "unfreeze_blocks": 3},
    ]
    best_eff, hist_eff = _ajustar_y_evaluar_red(
        "efficientnet_b0", X_tr_u8, y_tr, splits, grid_eff, device=device, epochs=8, batch_size=64
    )
    model_eff = _entrenar_modelo_final("efficientnet_b0", best_eff, X_tr_u8, y_tr, device=device, epochs=10, batch_size=64)
    probs_eff_te = _predecir_probs(model_eff, X_te_u8, device=device)
    m_eff_te = _calcular_metricas(y_te, probs_eff_te.argmax(axis=1))
    filas_metricas.append({"modelo": "EfficientNet-B0 (fine-tuning)", "conjunto": "cv_train_fincas", **{k: best_eff[k] for k in m_dummy_cv}})
    filas_metricas.append({"modelo": "EfficientNet-B0 (fine-tuning)", "conjunto": "test_3_fincas", **m_eff_te})

    # Selección estrictamente por Macro-F1 en CV (desempate por Recall de mancha_visible)
    candidatos = [
        ("mobilenet_v3_large", "MobileNetV3-Large (fine-tuning)", best_mnv3, model_mnv3, probs_mnv3_te, m_mnv3_te),
        ("efficientnet_b0", "EfficientNet-B0 (fine-tuning)", best_eff, model_eff, probs_eff_te, m_eff_te),
    ]
    ganador = max(candidatos, key=lambda c: (c[2]["macro_f1"], c[2]["recall_mancha"]))
    win_arch, win_nombre, win_cv, win_model, win_probs_te, win_te = ganador

    win_pred_te = win_probs_te.argmax(axis=1)
    cm = confusion_matrix(y_te, win_pred_te, labels=[0, 1])

    # Guardar artefactos CPU-compatibles
    win_model_cpu = win_model.to("cpu").eval()
    checkpoint = {
        "arch": win_arch,
        "nombre_modelo": win_nombre,
        "dropout": float(win_cv["dropout"]),
        "unfreeze_blocks": int(win_cv["unfreeze_blocks"]),
        "class_to_idx": CLASE_TO_IDX,
        "idx_to_class": IDX_TO_CLASE,
        "input_size": INPUT_SIZE,
        "mean": IMAGENET_MEAN,
        "std": IMAGENET_STD,
        "umbral_confianza": UMBRAL_CONFIANZA,
        "state_dict": win_model_cpu.state_dict(),
    }
    torch.save(checkpoint, RUTA_MODELO)

    df_metricas = pd.DataFrame(filas_metricas)
    df_metricas.to_csv(RUTA_ARTEFACTOS / "metricas_modelos.csv", index=False)

    df_test_pred = df_te.copy()
    df_test_pred["prob_hoja_sana"] = win_probs_te[:, 0]
    df_test_pred["prob_mancha_visible"] = win_probs_te[:, 1]
    df_test_pred["pred_idx"] = win_pred_te
    df_test_pred["pred_clase"] = [IDX_TO_CLASE[int(i)] for i in win_pred_te]
    df_test_pred["confianza"] = win_probs_te.max(axis=1)
    df_test_pred.to_csv(RUTA_ARTEFACTOS / "predicciones_test.csv", index=False)

    # Copiar 2 fotos reales del conjunto de test no visto a data_sample/
    demo_mancha = df_test_pred[
        (df_test_pred["clase_visual"] == "mancha_visible")
        & (df_test_pred["pred_clase"] == "mancha_visible")
        & (df_test_pred["confianza"] >= 0.85)
    ].sort_values("confianza", ascending=False)
    demo_sana = df_test_pred[
        (df_test_pred["clase_visual"] == "hoja_sana")
        & (df_test_pred["pred_clase"] == "hoja_sana")
        & (df_test_pred["confianza"] >= 0.85)
    ].sort_values("confianza", ascending=False)

    ruta_demo_mancha = demo_mancha.iloc[0]["ruta"] if len(demo_mancha) else df_test_pred[df_test_pred["clase_visual"] == "mancha_visible"].iloc[0]["ruta"]
    ruta_demo_sana = demo_sana.iloc[0]["ruta"] if len(demo_sana) else df_test_pred[df_test_pred["clase_visual"] == "hoja_sana"].iloc[0]["ruta"]
    shutil.copy2(ruta_demo_mancha, RUTA_DATA_SAMPLE / "demo_hoja.jpg")
    shutil.copy2(ruta_demo_sana, RUTA_DATA_SAMPLE / "demo_hoja_sana.jpg")

    _generar_figuras(df_metricas, df_test_pred, cm)

    resumen = {
        "device_entrenamiento": str(device),
        "gpu_nombre": gpu_nombre,
        "cuda_available": bool(torch.cuda.is_available()),
        "semilla": SEMILLA,
        "umbral_confianza": UMBRAL_CONFIANZA,
        "dataset_audit": audit,
        "ganador": {
            "arch": win_arch,
            "nombre": win_nombre,
            "hiperparametros": {
                "lr": win_cv["lr"],
                "weight_decay": win_cv["weight_decay"],
                "dropout": win_cv["dropout"],
                "unfreeze_blocks": win_cv["unfreeze_blocks"],
            },
            "cv_metrics": {k: win_cv[k] for k in m_dummy_cv},
            "test_metrics": win_te,
            "confusion_matrix": cm.tolist(),
        },
        "grid_search": {
            "rgb_logreg_best": gs_rgb.best_params_,
            "mobilenet_frozen_best": gs_emb.best_params_,
            "mobilenet_v3_large": hist_mnv3,
            "efficientnet_b0": hist_eff,
        },
        "demo_imagenes": {
            "demo_hoja.jpg": ruta_demo_mancha,
            "demo_hoja_sana.jpg": ruta_demo_sana,
        },
    }
    (RUTA_ARTEFACTOS / "metrics.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Modelo ganador guardado en: {RUTA_MODELO}")
    print(f"Test Macro-F1={win_te['macro_f1']:.4f}, Accuracy={win_te['accuracy']:.4f}, Recall(mancha)={win_te['recall_mancha']:.4f}")
    return resumen


if __name__ == "__main__":
    entrenar_vision()
