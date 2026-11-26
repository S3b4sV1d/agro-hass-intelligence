"""Interfaz de predicción tabular de rendimiento (t/ha) para palta Hass."""

from typing import Any


def predecir_rendimiento(datos_parcela: dict[str, Any]) -> dict[str, Any]:
    """Estima el rendimiento (t/ha) para la campaña siguiente de una parcela.

    Args:
        datos_parcela: Diccionario compatible con ``src.schemas.ParcelaInput``.

    Returns:
        Diccionario compatible con ``src.schemas.PrediccionRendimiento``.
    """
    # TODO [Integrante 2]: Cargar el Pipeline/modelo entrenado (.joblib) y calcular
    # la predicción real usando las variables agronómicas de datos_parcela.
    parcela = str(datos_parcela.get("parcela", "P-01"))
    rendimiento_previo = datos_parcela.get("rendimiento_previo_t_ha")
    base = float(rendimiento_previo) if rendimiento_previo is not None else 14.8
    mae = 1.2

    return {
        "parcela": parcela,
        "rendimiento_estimado_t_ha": round(base, 2),
        "error_esperado_mae": mae,
        "intervalo": [round(max(0.0, base - mae), 2), round(base + mae, 2)],
        "modelo_usado": "MockBaseline (reemplazar por HistGradientBoostingRegressor)",
    }
