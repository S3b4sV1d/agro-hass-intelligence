"""Entrenamiento y evaluación del clasificador hoja_sana / mancha_visible (MobileNetV3).

Uso (desde la raíz del repositorio, con el .venv activo):

    # 1) Entrenar con train y elegir época con val (early stopping). Guarda pesos.
    python -m src.vision.train --modo val

    # 2) Validación cruzada por fincas (solo train+val): media y desviación entre folds.
    python -m src.vision.train --modo cv

    # 3) Evaluar en TEST. Una sola vez, al final, sin ajustar nada después.
    python -m src.vision.train --modo test --confirmar-test

Decisiones (ver notebooks/02_vision.ipynb y la ficha del dataset):
- Imagen completa redimensionada a 288x224 (alto x ancho), sin recorte central: las fotos son
  verticales y las lesiones pueden estar en los bordes.
- Aumentos solo en train: color fuerte (luz y celulares distintos), desenfoque y nitidez aleatorios
  (las manchas vienen de equipos más borrosos), rotación y flips.
- Desbalance (~7 a 1): pesos de clase en la pérdida.
- Dos fases: solo la cabeza, luego los últimos bloques con learning rate bajo.
- Métricas principales: recall de hoja_sana y de mancha_visible, F1 macro, balanced accuracy. No accuracy.
- Resultados desglosados por finca y por modelo de celular. Las hojas sanas casi solo existen en el
  equipo 2311DRK48G: si el rendimiento cae en ese subconjunto, el modelo estaba usando el celular.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models
from torchvision import transforms as T

BASE_DIR = Path(__file__).resolve().parents[2]
CSV_ETIQUETAS = BASE_DIR / "data_sample" / "vision_etiquetas.csv"
PESOS_DIR = Path(__file__).resolve().parent / "pesos"
RESULTADOS_DIR = BASE_DIR / "docs" / "vision" / "resultados"

CLASES = ["hoja_sana", "mancha_visible"]  # índice 0 = sana, 1 = mancha
SEMILLA = 42
TAM = (288, 224)  # (alto, ancho)
MEDIA = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
N_FOLDS = 4


# --------------------------------------------------------------------------- utilidades
def fijar_semilla(s: int = SEMILLA) -> None:
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)
    torch.cuda.manual_seed_all(s)


def tf_train() -> T.Compose:
    return T.Compose(
        [
            T.RandomResizedCrop(TAM, scale=(0.7, 1.0), ratio=(0.65, 0.95)),
            T.RandomHorizontalFlip(),
            T.RandomRotation(15),
            T.ColorJitter(brightness=0.4, contrast=0.4, saturation=0.4, hue=0.05),
            T.RandomApply([T.GaussianBlur(kernel_size=5, sigma=(0.1, 2.0))], p=0.3),
            T.RandomAdjustSharpness(sharpness_factor=2.0, p=0.2),
            T.ToTensor(),
            T.Normalize(MEDIA, STD),
        ]
    )


def tf_eval() -> T.Compose:
    return T.Compose([T.Resize(TAM), T.ToTensor(), T.Normalize(MEDIA, STD)])


class HojasDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform: T.Compose):
        self.rutas = [str(BASE_DIR / r) for r in df["ruta_256"]]
        self.y = (df["clase"] == CLASES[1]).astype(int).to_numpy()
        self.transform = transform

    def __len__(self) -> int:
        return len(self.rutas)

    def __getitem__(self, i: int):
        with Image.open(self.rutas[i]) as im:
            x = self.transform(im.convert("RGB"))
        return x, int(self.y[i])


def cargar_df() -> pd.DataFrame:
    df = pd.read_csv(CSV_ETIQUETAS, keep_default_na=False)
    if (df["ruta_256"] == "").any():
        raise ValueError("Hay filas sin ruta_256: repita preparar_dataset con --redimensionar 256")
    df["modelo"] = df["modelo_telefono"].replace("", "sin_dato")
    return df


def crear_modelo(arch: str) -> nn.Module:
    if arch == "large":
        m = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.DEFAULT)
    else:
        m = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, len(CLASES))
    return m


def preparar_fase(m: nn.Module, fase: int) -> list[nn.Parameter]:
    """Fase 1: solo la cabeza. Fase 2: cabeza + últimos 4 bloques de features."""
    for p in m.parameters():
        p.requires_grad = False
    for p in m.classifier.parameters():
        p.requires_grad = True
    if fase == 2:
        for p in m.features[-4:].parameters():
            p.requires_grad = True
    return [p for p in m.parameters() if p.requires_grad]


def poner_modo_train(m: nn.Module, fase: int) -> None:
    """Las capas congeladas quedan en eval para no actualizar sus estadísticas de BatchNorm."""
    m.train()
    if fase == 1:
        m.features.eval()
    else:
        m.features[:-4].eval()


@torch.no_grad()
def predecir(m: nn.Module, df: pd.DataFrame, dispositivo, batch: int = 32) -> np.ndarray:
    """Devuelve P(mancha_visible) para cada fila de df."""
    m.eval()
    dl = DataLoader(HojasDataset(df, tf_eval()), batch_size=batch, shuffle=False, num_workers=0)
    out = []
    for x, _ in dl:
        p = torch.softmax(m(x.to(dispositivo)), dim=1)[:, 1]
        out.append(p.cpu().numpy())
    return np.concatenate(out)


def metricas(y: np.ndarray, p: np.ndarray, umbral: float = 0.5) -> dict:
    pred = (p >= umbral).astype(int)
    kw = dict(zero_division=0)
    return {
        "n": int(len(y)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "f1_macro": float(f1_score(y, pred, average="macro", **kw)),
        "recall_sana": float(recall_score(y, pred, pos_label=0, **kw)),
        "recall_mancha": float(recall_score(y, pred, pos_label=1, **kw)),
        "precision_sana": float(precision_score(y, pred, pos_label=0, **kw)),
        "precision_mancha": float(precision_score(y, pred, pos_label=1, **kw)),
        "matriz_confusion[real][pred]": confusion_matrix(y, pred, labels=[0, 1]).tolist(),
    }


def desglose(df: pd.DataFrame, col: str, umbral: float = 0.5) -> pd.DataFrame:
    """Aciertos por grupo (finca o modelo). recall_sana queda en NaN si el grupo no tiene sanas."""
    filas = []
    for g, sub in df.groupby(col):
        y = (sub["clase"] == CLASES[1]).astype(int).to_numpy()
        pred = (sub["p_mancha"].to_numpy() >= umbral).astype(int)
        n_sana = int((y == 0).sum())
        filas.append(
            {
                col: g,
                "n": len(sub),
                "n_sana": n_sana,
                "recall_mancha": float((pred[y == 1] == 1).mean()) if (y == 1).any() else np.nan,
                "recall_sana": float((pred[y == 0] == 0).mean()) if n_sana else np.nan,
            }
        )
    return pd.DataFrame(filas).round(3)


def bootstrap_ic(y: np.ndarray, p: np.ndarray, n_rep: int = 1000, umbral: float = 0.5) -> dict:
    """IC 95% por bootstrap de imágenes (aproximado: las fotos de una finca no son independientes)."""
    rng = np.random.default_rng(SEMILLA)
    res = {"balanced_accuracy": [], "recall_sana": [], "recall_mancha": []}
    for _ in range(n_rep):
        idx = rng.integers(0, len(y), len(y))
        m = metricas(y[idx], p[idx], umbral)
        for k in res:
            res[k].append(m[k])
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in res.items()}


# --------------------------------------------------------------------------- entrenamiento
def entrenar(
    df_tr: pd.DataFrame,
    df_va: pd.DataFrame | None,
    arch: str,
    ep_cabeza: int,
    ep_ft: int,
    paciencia: int,
    batch: int,
    dispositivo,
) -> tuple[nn.Module, list[dict]]:
    fijar_semilla()
    m = crear_modelo(arch).to(dispositivo)

    y_tr = (df_tr["clase"] == CLASES[1]).astype(int).to_numpy()
    cuentas = np.bincount(y_tr, minlength=2)
    pesos = torch.tensor(len(y_tr) / (2.0 * cuentas), dtype=torch.float32, device=dispositivo)
    print(f"  train: {cuentas[0]} sanas / {cuentas[1]} manchas | pesos de clase: {pesos.tolist()}")
    criterio = nn.CrossEntropyLoss(weight=pesos)

    g = torch.Generator().manual_seed(SEMILLA)
    dl = DataLoader(HojasDataset(df_tr, tf_train()), batch_size=batch, shuffle=True, num_workers=0, generator=g)

    mejor, mejor_estado, historial = -1.0, None, []
    for fase, n_ep, lr in ((1, ep_cabeza, 1e-3), (2, ep_ft, 1e-4)):
        params = preparar_fase(m, fase)
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=1e-4)
        sin_mejora = 0
        for ep in range(n_ep):
            t0 = time.time()
            poner_modo_train(m, fase)
            perdida = 0.0
            for x, y in dl:
                x, y = x.to(dispositivo), y.to(dispositivo)
                opt.zero_grad()
                loss = criterio(m(x), y)
                loss.backward()
                opt.step()
                perdida += loss.item() * len(y)
            fila = {"fase": fase, "epoca": ep + 1, "loss_train": perdida / len(dl.dataset)}
            if df_va is not None:
                yv = (df_va["clase"] == CLASES[1]).astype(int).to_numpy()
                mv = metricas(yv, predecir(m, df_va, dispositivo))
                fila.update({"f1_macro_val": mv["f1_macro"], "recall_sana_val": mv["recall_sana"], "recall_mancha_val": mv["recall_mancha"]})
                if mv["f1_macro"] > mejor:
                    mejor, sin_mejora = mv["f1_macro"], 0
                    mejor_estado = {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}
                else:
                    sin_mejora += 1
            historial.append(fila)
            print(f"  fase {fase} ép {ep + 1}/{n_ep} ({time.time() - t0:.0f}s) " + " ".join(f"{k}={v:.3f}" for k, v in fila.items() if k not in ("fase", "epoca")))
            if df_va is not None and sin_mejora >= paciencia:
                print("  early stopping en esta fase")
                break
    if mejor_estado is not None:
        m.load_state_dict(mejor_estado)
        print(f"  mejor F1 macro en val: {mejor:.3f}")
    return m, historial


def guardar_pesos(m: nn.Module, arch: str) -> Path:
    PESOS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = PESOS_DIR / f"mobilenetv3_{arch}_hass.pt"
    torch.save(m.state_dict(), ruta)
    meta = {"arch": arch, "tam_alto_ancho": list(TAM), "media": MEDIA, "std": STD, "clases": CLASES, "semilla": SEMILLA}
    (PESOS_DIR / f"mobilenetv3_{arch}_hass.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return ruta


def evaluar_y_guardar(m: nn.Module, df: pd.DataFrame, nombre: str, dispositivo, con_bootstrap: bool) -> None:
    RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)
    df = df.copy()
    df["p_mancha"] = predecir(m, df, dispositivo)
    y = (df["clase"] == CLASES[1]).astype(int).to_numpy()
    res = metricas(y, df["p_mancha"].to_numpy())
    if con_bootstrap:
        res["ic95_bootstrap"] = bootstrap_ic(y, df["p_mancha"].to_numpy())
    print(f"\n=== {nombre} ===")
    print(json.dumps(res, indent=2))
    for col in ("finca", "modelo"):
        print(f"\nPor {col}:\n{desglose(df, col).to_string(index=False)}")

    sub = df[df["modelo"] == "2311DRK48G"]
    if len(sub) and (sub["clase"] == CLASES[0]).any():
        ys = (sub["clase"] == CLASES[1]).astype(int).to_numpy()
        res["solo_2311DRK48G"] = metricas(ys, sub["p_mancha"].to_numpy())
        print("\nSolo equipo 2311DRK48G (único con ambas clases):")
        print(json.dumps(res["solo_2311DRK48G"], indent=2))

    cols = ["image_id", "ruta_256", "clase", "finca", "modelo", "metodo_captura", "estado_visual", "etiqueta_original", "p_mancha"]
    df[cols].to_csv(RESULTADOS_DIR / f"predicciones_{nombre}.csv", index=False)
    (RESULTADOS_DIR / f"metricas_{nombre}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado en {RESULTADOS_DIR}")


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modo", choices=["val", "cv", "test"], required=True)
    ap.add_argument("--arch", choices=["large", "small"], default="large")
    ap.add_argument("--ep-cabeza", type=int, default=4)
    ap.add_argument("--ep-ft", type=int, default=10)
    ap.add_argument("--paciencia", type=int, default=3)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--confirmar-test", action="store_true", help="necesario para --modo test")
    args = ap.parse_args()

    dispositivo = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Dispositivo: {dispositivo} | arquitectura: mobilenet_v3_{args.arch}")
    df = cargar_df()

    if args.modo == "val":
        tr, va = df[df.split == "train"], df[df.split == "val"]
        m, hist = entrenar(tr, va, args.arch, args.ep_cabeza, args.ep_ft, args.paciencia, args.batch, dispositivo)
        print("Pesos guardados en", guardar_pesos(m, args.arch))
        RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(hist).to_csv(RESULTADOS_DIR / "historial_entrenamiento.csv", index=False)
        evaluar_y_guardar(m, va, "val", dispositivo, con_bootstrap=False)

    elif args.modo == "cv":
        dev = df[df.split != "test"]
        filas, oof = [], []
        for k in range(N_FOLDS):
            print(f"\n--- Fold {k} (fincas de validación: {sorted(dev[dev.fold_cv == k].finca.unique())}) ---")
            m, _ = entrenar(dev[dev.fold_cv != k], None, args.arch, args.ep_cabeza, args.ep_ft, args.paciencia, args.batch, dispositivo)
            va = dev[dev.fold_cv == k].copy()
            va["p_mancha"] = predecir(m, va, dispositivo)
            oof.append(va)
            y = (va["clase"] == CLASES[1]).astype(int).to_numpy()
            mk = metricas(y, va["p_mancha"].to_numpy())
            filas.append({"fold": k, **{c: mk[c] for c in ("balanced_accuracy", "f1_macro", "recall_sana", "recall_mancha")}})
        tabla = pd.DataFrame(filas)
        print("\n", tabla.round(3).to_string(index=False))
        print("\nMedia ± desviación entre folds:")
        for c in tabla.columns[1:]:
            print(f"  {c}: {tabla[c].mean():.3f} ± {tabla[c].std():.3f}")
        RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)
        tabla.to_csv(RESULTADOS_DIR / "cv_por_fincas.csv", index=False)
        oof = pd.concat(oof)
        cols = ["image_id", "ruta_256", "clase", "finca", "modelo", "metodo_captura", "estado_visual", "etiqueta_original", "fold_cv", "p_mancha"]
        oof[cols].to_csv(RESULTADOS_DIR / "cv_predicciones.csv", index=False)
        print("\nPor finca (fuera de fold):\n" + desglose(oof, "finca").to_string(index=False))
        print("\nPor modelo:\n" + desglose(oof, "modelo").to_string(index=False))

    else:
        if not args.confirmar_test:
            print("El test se usa una sola vez, al final. Repita con --confirmar-test si ya terminó de ajustar todo.")
            return 1
        ruta = PESOS_DIR / f"mobilenetv3_{args.arch}_hass.pt"
        if not ruta.is_file():
            print(f"No existe {ruta}. Entrene primero con --modo val.")
            return 1
        m = crear_modelo(args.arch)
        m.load_state_dict(torch.load(ruta, map_location="cpu"))
        m.to(dispositivo)
        evaluar_y_guardar(m, df[df.split == "test"], "test", dispositivo, con_bootstrap=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())