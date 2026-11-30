"""Pruebas del módulo ML (Integrante 2): datos reales, anti-fuga, contrato y errores."""

import pytest

from src.data.preparar import (
    ANIO_TEST,
    ANIO_TRAIN,
    cargar_dataset,
    particion_calibracion,
    registro_parcela,
    split_temporal,
    validar_contra_contrato,
)
from src.ml import predict as ml_predict
from src.ml.predict import DatosInvalidosError, ModeloNoDisponibleError, predecir_rendimiento
from src.schemas import PrediccionRendimiento


def _entrada(**cambios) -> dict:
    base = {
        "parcela": cargar_dataset()["parcela"].iloc[0],
        "campana": "2025-II",
        "edad_cultivo_anios": 6.0,
        "area_ha": 3.5,
        "temperatura_media_c": 19.0,
        "precipitacion_mm": 90.0,
        "riego": "Goteo",
        "fertilizacion": "NPK estándar",
        "rendimiento_previo_t_ha": 15.0,
    }
    base.update(cambios)
    return base


def test_dataset_real_cumple_requisitos_y_contrato() -> None:
    df = cargar_dataset()
    resumen = validar_contra_contrato(df)
    assert resumen["filas"] >= 300
    assert resumen["filas_invalidas"] == 0
    assert resumen["duplicados_parcela_campana"] == 0
    assert resumen["nulos_objetivo"] == 0
    assert df["rendimiento_t_ha"].between(0, 40, inclusive="right").all()
    assert (df["altitud_msnm"].dropna().between(0, 3500)).all()


def test_split_temporal_2023_entrena_2024_prueba() -> None:
    train, test = split_temporal(cargar_dataset())
    assert set(train["anio"]) == {ANIO_TRAIN}
    assert set(test["anio"]) == {ANIO_TEST}
    assert train["anio"].max() < test["anio"].min()


def test_rendimiento_previo_solo_viene_del_anio_anterior() -> None:
    df = cargar_dataset()
    assert df.loc[df["anio"] == ANIO_TRAIN, "rendimiento_previo_t_ha"].isna().all()
    con_previo = df[df["rendimiento_previo_t_ha"].notna()]
    assert set(con_previo["anio"]) == {ANIO_TEST}


def test_calibracion_y_evaluacion_son_disjuntas_por_lugar() -> None:
    _, test = split_temporal(cargar_dataset())
    es_calib, es_eval = particion_calibracion(test)
    assert not set(test.loc[es_calib, "parcela"]) & set(test.loc[es_eval, "parcela"])


def test_predecir_rendimiento_cumple_contrato() -> None:
    salida = predecir_rendimiento(_entrada())
    p = PrediccionRendimiento(**salida)
    assert p.intervalo[0] <= p.rendimiento_estimado_t_ha <= p.intervalo[1]
    assert 0.0 <= p.rendimiento_estimado_t_ha <= 60.0
    assert registro_parcela(p.parcela) is not None


def test_codigo_no_registrado_no_falla() -> None:
    salida = predecir_rendimiento(_entrada(parcela="P-99"))
    assert PrediccionRendimiento(**salida).rendimiento_estimado_t_ha >= 0


def test_campos_sin_datos_publicos_no_cambian_la_prediccion() -> None:
    base = predecir_rendimiento(_entrada())["rendimiento_estimado_t_ha"]
    otro = predecir_rendimiento(
        _entrada(riego="Gravedad", fertilizacion="Sin fertilización", edad_cultivo_anios=30.0, rendimiento_previo_t_ha=None)
    )["rendimiento_estimado_t_ha"]
    assert base == otro


def test_datos_invalidos_lanza_error_propio() -> None:
    with pytest.raises(DatosInvalidosError):
        predecir_rendimiento(_entrada(area_ha=-1))


def test_modelo_ausente_lanza_error_propio(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    ml_predict._cargar_artefacto.cache_clear()
    monkeypatch.setattr(ml_predict, "RUTA_MODELO", tmp_path / "no_existe.joblib")
    try:
        with pytest.raises(ModeloNoDisponibleError):
            predecir_rendimiento(_entrada())
        assert ml_predict.modelo_disponible() is False
    finally:
        ml_predict._cargar_artefacto.cache_clear()
