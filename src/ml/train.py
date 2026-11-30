"""Entrenamiento, comparación y calibración de modelos de rendimiento (Integrante 2).

Uso (desde la raíz del repositorio):
    python -m src.data.construir_dataset   # solo si falta data_sample/parcelas_ica_hass_2023_2024.csv
    python -m src.ml.train

Protocolo (datos reales SENASA + NASA POWER, Ica):
  1. Partición temporal: entrenamiento = campaña 2023, prueba = campaña 2024 (intacta).
  2. Hiperparámetros y elección del modelo con GroupKFold por lugar DENTRO de 2023.
  3. Comparación en el mismo test: baselines vs regresión lineal vs RandomForest vs HGB.
  4. Intervalo al 90 % por split conformal: la mitad de los lugares de 2024 calibra, la otra mitad
     mide la cobertura. El modelo desplegado se reajusta con 2023+2024.
"""

from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sklearn  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.model_selection import GroupKFold, RandomizedSearchCV, cross_val_score  # noqa: E402

from src.data.preparar import (  # noqa: E402
    ANIO_TEST,
    ANIO_TRAIN,
    CAMPOS_CONTRATO_NO_USADOS,
    FEATURES,
    OBJETIVO,
    cargar_dataset,
    escribir_info_split,
    particion_calibracion,
    split_temporal,
    validar_contra_contrato,
)
from src.ml.modelo import (  # noqa: E402
    RUTA_ARTEFACTOS,
    RUTA_MODELO,
    SEMILLA,
    cuantil_conformal,
    metricas,
    pipeline_hgb,
    pipeline_lineal,
    pipeline_rf,
    pred_media_global,
    pred_media_provincia,
)

RAIZ = Path(__file__).resolve().parents[2]
DIR_DOCS_ML = RAIZ / "docs" / "ml"
DIR_FIGURAS = DIR_DOCS_ML / "figuras"
ALPHA = 0.10
N_ITER_BUSQUEDA = 25
N_FOLDS = 5

ESPACIO_RF = {
    "modelo__n_estimators": [200, 300, 500],
    "modelo__max_depth": [None, 4, 6, 8, 12],
    "modelo__min_samples_leaf": [1, 3, 5, 10, 20],
    "modelo__max_features": [0.5, 0.8, 1.0],
}
ESPACIO_HGB = {
    "modelo__learning_rate": [0.02, 0.03, 0.05, 0.08, 0.1],
    "modelo__max_iter": [100, 200, 300],
    "modelo__max_depth": [None, 3, 4, 6],
    "modelo__min_samples_leaf": [10, 20, 40],
    "modelo__l2_regularization": [0.0, 0.1, 1.0, 5.0],
    "modelo__max_leaf_nodes": [8, 15, 31],
}
BASELINE_GLOBAL = "Baseline: media global (2023)"
BASELINE_PROV = "Baseline: media por provincia (2023)"
BASELINE_PERSIST = "Baseline: persistencia (rendimiento 2023 del mismo lugar)"
M_LINEAL = "Regresión lineal"
M_RF = "RandomForestRegressor"
M_HGB = "HistGradientBoostingRegressor"


def _py(v):
    return v.item() if hasattr(v, "item") else v


def _fila(modelo: str, conjunto: str, y, p) -> dict:
    return {"modelo": modelo, "conjunto": conjunto, "n": int(len(y)), **{k: round(v, 4) for k, v in metricas(y, p).items()}}


def entrenar() -> dict:
    RUTA_ARTEFACTOS.mkdir(parents=True, exist_ok=True)
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)

    df = cargar_dataset()
    resumen_validacion = validar_contra_contrato(df)
    info_split = escribir_info_split(df)
    train, test = (d.reset_index(drop=True) for d in split_temporal(df))
    X_tr, y_tr = train[FEATURES], train[OBJETIVO]
    conocido = test["parcela"].isin(train["parcela"]).to_numpy()

    # ------------------------------------------------ elección del modelo (solo 2023, por lugar)
    folds = list(GroupKFold(n_splits=N_FOLDS).split(X_tr, y_tr, groups=train["parcela"]))
    busq_rf = RandomizedSearchCV(pipeline_rf(), ESPACIO_RF, n_iter=N_ITER_BUSQUEDA, cv=folds,
                                 scoring="neg_mean_absolute_error", random_state=SEMILLA, n_jobs=1).fit(X_tr, y_tr)
    busq_hgb = RandomizedSearchCV(pipeline_hgb(), ESPACIO_HGB, n_iter=N_ITER_BUSQUEDA, cv=folds,
                                  scoring="neg_mean_absolute_error", random_state=SEMILLA, n_jobs=1).fit(X_tr, y_tr)
    lineal = pipeline_lineal().fit(X_tr, y_tr)
    cv_mae = {
        M_LINEAL: round(float(-cross_val_score(pipeline_lineal(), X_tr, y_tr, cv=folds, scoring="neg_mean_absolute_error").mean()), 4),
        M_RF: round(float(-busq_rf.best_score_), 4),
        M_HGB: round(float(-busq_hgb.best_score_), 4),
    }
    candidatos = {M_LINEAL: lineal, M_RF: busq_rf.best_estimator_, M_HGB: busq_hgb.best_estimator_}
    params = {M_RF: {k: _py(v) for k, v in busq_rf.best_params_.items()},
              M_HGB: {k: _py(v) for k, v in busq_hgb.best_params_.items()}}
    nombre_final = min(cv_mae, key=cv_mae.get)

    # ------------------------------------------------ tabla train / test y subconjuntos de test
    filas, filas_sub = [], []
    y_te = test[OBJETIVO].to_numpy()
    preds_test = {
        BASELINE_GLOBAL: pred_media_global(train, test, OBJETIVO),
        BASELINE_PROV: pred_media_provincia(train, test, OBJETIVO),
        **{n: m.predict(test[FEATURES]) for n, m in candidatos.items()},
    }
    preds_train = {
        BASELINE_GLOBAL: pred_media_global(train, train, OBJETIVO),
        BASELINE_PROV: pred_media_provincia(train, train, OBJETIVO),
        **{n: m.predict(X_tr) for n, m in candidatos.items()},
    }
    for n, p in preds_train.items():
        filas.append(_fila(n, "train 2023", y_tr.to_numpy(), p))
    for n, p in preds_test.items():
        filas.append(_fila(n, "test 2024", y_te, p))
        filas_sub.append(_fila(n, "test: lugares conocidos", y_te[conocido], p[conocido]))
        filas_sub.append(_fila(n, "test: lugares nuevos", y_te[~conocido], p[~conocido]))
    persist = test.loc[conocido, "rendimiento_previo_t_ha"].to_numpy()
    filas_sub.append(_fila(BASELINE_PERSIST, "test: lugares conocidos", y_te[conocido], persist))
    tabla = pd.DataFrame(filas)
    tabla_sub = pd.DataFrame(filas_sub)
    tabla.to_csv(RUTA_ARTEFACTOS / "metricas_modelos.csv", index=False, encoding="utf-8")
    tabla_sub.to_csv(RUTA_ARTEFACTOS / "metricas_subconjuntos_test.csv", index=False, encoding="utf-8")

    # ------------------------------------------------ intervalo conformal (calibra la mitad de 2024)
    pred_final_train = preds_test[nombre_final]
    es_calib, es_eval = particion_calibracion(test)
    res = np.abs(y_te - pred_final_train)
    q = cuantil_conformal(res[es_calib.to_numpy()], ALPHA)
    cobertura = float(np.mean(res[es_eval.to_numpy()] <= q))
    mae_esperado = float(res.mean())

    # ------------------------------------------------ errores por subgrupo (modelo elegido, test)
    ev = test.assign(pred=pred_final_train, err=pred_final_train - y_te, err_abs=res, conocido=np.where(conocido, "conocido", "nuevo"))
    ev["grupo_area"] = pd.cut(ev["area_ha"], [0, 2, 6, 5000], labels=["≤2 ha", "2-6 ha", ">6 ha"], include_lowest=True)
    ev["grupo_altitud"] = pd.cut(ev["altitud_msnm"], [-1, 300, 700, 5000], labels=["≤300 m", "300-700 m", ">700 m"])
    sub = []
    for col in ("provincia", "conocido", "grupo_area", "grupo_altitud"):
        g = ev.groupby(col, observed=True).agg(n=("err_abs", "size"), MAE=("err_abs", "mean"), sesgo=("err", "mean"))
        for nivel, fila in g.round(3).iterrows():
            sub.append({"variable": col, "grupo": str(nivel), **fila.to_dict()})
    por_grupo = pd.DataFrame(sub)
    por_grupo.to_csv(RUTA_ARTEFACTOS / "errores_por_subgrupo.csv", index=False, encoding="utf-8")
    ev[["parcela", "campana", "provincia", "distrito", "conocido", OBJETIVO, "pred", "err", "err_abs"]] \
        .rename(columns={"pred": "rendimiento_predicho_t_ha", "err": "error_pred_menos_real", "err_abs": "error_absoluto"}) \
        .round(3).sort_values("error_absoluto", ascending=False) \
        .to_csv(RUTA_ARTEFACTOS / "errores_por_parcela.csv", index=False, encoding="utf-8")
    ev.groupby("distrito").agg(n=("err_abs", "size"), MAE=("err_abs", "mean"), sesgo=("err", "mean")).round(3) \
        .sort_values("MAE", ascending=False).reset_index().to_csv(RUTA_ARTEFACTOS / "errores_por_distrito.csv", index=False, encoding="utf-8")

    _figuras(ev, tabla, tabla_sub, q)

    # ------------------------------------------------ modelo desplegado: reajuste con 2023 + 2024
    modelo_final = clone(candidatos[nombre_final]).fit(df[FEATURES], df[OBJETIVO])
    met_test = metricas(y_te, pred_final_train)
    meta = {
        "modelo_usado": nombre_final,
        "q_conformal_90": round(q, 4),
        "alpha": ALPHA,
        "mae_esperado_t_ha": round(mae_esperado, 4),
        "metricas_test_2024": {k: round(v, 4) for k, v in met_test.items()},
        "cobertura_empirica_mitad_evaluacion": round(cobertura, 4),
        "n_lugares_calibracion": int(es_calib.pipe(lambda s: test.loc[s, "parcela"].nunique())),
        "n_lugares_evaluacion": int(es_eval.pipe(lambda s: test.loc[s, "parcela"].nunique())),
        "ancho_intervalo_t_ha": round(2 * q, 4),
        "mae_cv_2023_por_modelo": cv_mae,
        "hiperparametros": params,
        "features": FEATURES,
        "campos_contrato_no_usados": CAMPOS_CONTRATO_NO_USADOS,
        "anio_train": ANIO_TRAIN, "anio_test": ANIO_TEST,
        "filas": info_split["filas"],
        "lugares": info_split["lugares"],
        "validacion_contrato": resumen_validacion,
        "semilla": SEMILLA,
        "versiones": {"sklearn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__,
                      "python": platform.python_version()},
        "fecha_entrenamiento_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "datos": "REALES: SENASA (lugares de producción de palta Hass, Ica 2023-2024) + NASA POWER",
    }
    joblib.dump({"pipeline": modelo_final, "meta": meta}, RUTA_MODELO, compress=3)
    (RUTA_ARTEFACTOS / "metrics.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    _escribir_model_card(meta, tabla, tabla_sub, por_grupo)
    return {"meta": meta, "tabla": tabla, "tabla_sub": tabla_sub, "por_grupo": por_grupo, "evaluacion": ev}


def _figuras(ev: pd.DataFrame, tabla: pd.DataFrame, tabla_sub: pd.DataFrame, q: float) -> None:
    plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False})
    verde = "#2f7d4f"
    fig, ax = plt.subplots(figsize=(5, 5))
    colores = np.where(ev["conocido"] == "conocido", verde, "#c9772b")
    ax.scatter(ev[OBJETIVO], ev["pred"], s=10, alpha=0.55, c=colores)
    lim = [0, max(ev[OBJETIVO].max(), ev["pred"].max()) + 1]
    ax.plot(lim, lim, "--", color="#888", lw=1)
    ax.set(xlim=lim, ylim=lim, xlabel="Rendimiento certificado real (t/ha)", ylabel="Predicho (t/ha)", title="Test 2024: real vs predicho")
    ax.scatter([], [], c=verde, s=14, label="lugar conocido (2023)")
    ax.scatter([], [], c="#c9772b", s=14, label="lugar nuevo")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(DIR_FIGURAS / "real_vs_predicho.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    ax.hist(ev["err"], bins=30, color=verde, alpha=0.85)
    ax.axvline(0, color="#444", lw=1)
    ax.set(xlabel="Error (predicho − real) t/ha", ylabel="Registros", title="Distribución de errores en test 2024")
    fig.tight_layout(); fig.savefig(DIR_FIGURAS / "residuos_test.png"); plt.close(fig)

    t = tabla[tabla["conjunto"] == "test 2024"].sort_values("MAE")
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.barh(t["modelo"], t["MAE"], color=verde)
    for y_, v in enumerate(t["MAE"]):
        ax.text(v + 0.02, y_, f"{v:.2f}", va="center", fontsize=8)
    ax.invert_yaxis(); ax.set(xlabel="MAE en test 2024 (t/ha)", title="Comparación de modelos (mismo test)")
    fig.tight_layout(); fig.savefig(DIR_FIGURAS / "mae_modelos_test.png"); plt.close(fig)

    g = ev.groupby("provincia")["err_abs"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.barh(g.index, g.values, color=verde)
    ax.set(xlabel="MAE (t/ha)", title="Error absoluto medio por provincia (test 2024)")
    fig.tight_layout(); fig.savefig(DIR_FIGURAS / "error_por_provincia.png"); plt.close(fig)


def _escribir_model_card(meta: dict, tabla: pd.DataFrame, tabla_sub: pd.DataFrame, por_grupo: pd.DataFrame) -> None:
    DIR_DOCS_ML.mkdir(parents=True, exist_ok=True)

    def fila_md(df: pd.DataFrame) -> str:
        return "\n".join(f"| {r.modelo} | {r.conjunto} | {r.n} | {r.MAE:.3f} | {r.RMSE:.3f} | {r.R2:.3f} |" for r in df.itertuples())

    mt = meta["metricas_test_2024"]
    nuevos = [f"| {r.variable} | {r.grupo} | {int(r.n)} | {r.MAE:.2f} | {r.sesgo:+.2f} |" for r in por_grupo.itertuples()]
    texto = f"""# Model Card — Predictor de rendimiento certificado (ML)

> Generado automáticamente por `python -m src.ml.train` el {meta['fecha_entrenamiento_utc']} UTC. No editar a mano: re-ejecutar el entrenamiento.

## Resumen
- **Tarea:** regresión del **rendimiento certificado estimado por SENASA (t/ha)** de lugares de producción de palta Hass, por campaña. No es cosecha medida: es un valor administrativo de la certificación fitosanitaria de exportación.
- **Datos:** {meta['datos']}. Ámbito: departamento de Ica. {meta['filas']['train']} filas en 2023 y {meta['filas']['test']} en 2024 ({meta['lugares']['train']} y {meta['lugares']['test']} lugares; {meta['lugares']['test_conocidos_en_train']} de los lugares de 2024 ya estaban en 2023).
- **Modelo desplegado:** `{meta['modelo_usado']}` dentro de un `Pipeline` (normalización → imputación/log/escalado/one-hot → estimador), reajustado con 2023+2024.
- **Predictores usados:** {', '.join(meta['features'])}. La ubicación, altitud y provincia se consultan por el código SENASA del lugar (campo `parcela`); si el código no está registrado se imputan.
- **Campos de `ParcelaInput` que el modelo NO usa:** {', '.join(meta['campos_contrato_no_usados'])}. No existen datos públicos oficiales de riego, fertilización ni edad del cultivo por lugar, y `rendimiento_previo_t_ha` no existe en la campaña de entrenamiento (2023). Los campos se aceptan por compatibilidad con el contrato, pero no cambian la predicción.
- **Salida:** rendimiento estimado, MAE esperado ({meta['mae_esperado_t_ha']} t/ha, error del modelo en 2024) e intervalo al 90 % (± {meta['q_conformal_90']} t/ha, split conformal).
- **Semilla:** {meta['semilla']}. **Versiones:** {meta['versiones']}.

## Validación
- **Partición temporal:** entrenamiento campaña 2023, prueba campaña 2024 (intacta). Solo hay dos campañas en los datos públicos, por lo que no se puede evaluar con más de un paso temporal.
- **Elección del modelo:** `GroupKFold` por lugar dentro de 2023 (`RandomizedSearchCV`, {N_ITER_BUSQUEDA} configuraciones). MAE de validación cruzada: {meta['mae_cv_2023_por_modelo']}.
- **Intervalo:** la mitad de los lugares de 2024 calibra el cuantil conformal y la otra mitad mide la cobertura (nominal 90 %): **{meta['cobertura_empirica_mitad_evaluacion']:.3f}** ({meta['n_lugares_evaluacion']} lugares).

## Resultados
| Modelo | Conjunto | n | MAE (t/ha) | RMSE | R² |
|---|---|---|---|---|---|
{fila_md(tabla)}

### Test 2024 por tipo de lugar
{chr(10).join([])}| Modelo | Conjunto | n | MAE (t/ha) | RMSE | R² |
|---|---|---|---|---|---|
{fila_md(tabla_sub)}

Modelo elegido (`{meta['modelo_usado']}`, entrenado solo con 2023) en test 2024: MAE {mt['MAE']}, RMSE {mt['RMSE']}, R² {mt['R2']}.

### Error del modelo elegido por subgrupo (test 2024)
| Variable | Grupo | n | MAE | Sesgo (pred − real) |
|---|---|---|---|---|
""" + "\n".join(nuevos) + f"""

## Limitaciones
- **El objetivo es un rendimiento certificado/estimado**, no cosechado: contiene valores redondeados (10, 12, 15, 20…) y su promedio en Ica es menor que el rendimiento regional medido por SIEA/MIDAGRI. Debe leerse como "rendimiento certificado esperado".
- **Solo Ica y solo dos campañas (2023 y 2024).** No hay evidencia de desempeño en otras regiones ni en otros años; el cambio de nivel entre 2023 y 2024 no puede separarse del efecto del clima con tan pocos años.
- **Sin manejo agronómico:** no hay datos públicos de riego, fertilización ni edad; el modelo no puede responder cómo cambia el rendimiento con ellos.
- **Clima de reanálisis (NASA POWER, celdas de 0.25°):** es un producto modelado; en la costa desértica la precipitación estimada puede no coincidir con la medida en estaciones.
- Coordenadas: 17 registros con UTM imposibles se descartaron; la altitud atípica se anuló (imputada en el Pipeline).
- Uso previsto: apoyo a la priorización de inspecciones. No es una garantía de rendimiento ni sustituye al especialista.
"""
    (DIR_DOCS_ML / "MODEL_CARD_ML.md").write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    r = entrenar()
    print(json.dumps(r["meta"], ensure_ascii=False, indent=2))
    print(r["tabla"].to_string(index=False))
    print(r["tabla_sub"].to_string(index=False))
