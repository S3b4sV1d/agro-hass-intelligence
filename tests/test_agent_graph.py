"""Pruebas automatizadas del grafo LangGraph, rutas condicionales y fallback offline."""

from src.agents.graph import ejecutar_agente, generar_ficha_parcela


def _datos_validos() -> dict:
    return {
        "parcela": "P-01",
        "campana": "2026-II",
        "variedad": "Hass",
        "edad_cultivo_anios": 6.0,
        "area_ha": 4.0,
        "temperatura_media_c": 21.5,
        "precipitacion_mm": 110.0,
        "riego": "Goteo",
        "fertilizacion": "NPK estándar",
        "rendimiento_previo_t_ha": 14.8,
    }


def test_flujo_completo_con_aprobacion_humana() -> None:
    estado = ejecutar_agente(
        datos_parcela=_datos_validos(),
        ruta_imagen="hoja_prueba.jpg",
        consulta_usuario="¿Qué inspección corresponde ante manchas foliares?",
        aprobado_por_especialista=True,
        enviar_a_n8n=False,
    )
    assert estado["errores"] == []
    assert estado["traza_nodos"] == [
        "validar_entrada",
        "estimar_rendimiento",
        "analizar_imagen",
        "recuperar_documentos",
        "sintetizar_alerta",
        "registrar_reporte",
    ]
    assert estado["herramientas_invocadas"] == [
        "predecir_rendimiento",
        "analizar_imagen_cultivo",
        "consultar_manual_agronomico",
        "generar_ficha_parcela",
    ]
    assert estado["ficha_final"]["parcela"] == "P-01"


def test_pausa_human_in_the_loop_sin_aprobacion() -> None:
    estado = ejecutar_agente(
        datos_parcela=_datos_validos(),
        ruta_imagen="hoja_con_mancha.jpg",
        consulta_usuario="¿Qué monitoreo aplicar si hay manchas?",
        aprobado_por_especialista=False,
        enviar_a_n8n=True,
    )
    assert estado["errores"] == []
    assert estado["requiere_aprobacion_humana"] is True
    assert "revision_profesional" in estado["traza_nodos"]
    assert "registrar_reporte" not in estado["traza_nodos"]
    assert estado["estado_n8n"]["modo"] == "pendiente_aprobacion_humana"


def test_entrada_tabular_invalida_detiene_en_validacion() -> None:
    datos_malos = _datos_validos()
    datos_malos["area_ha"] = -2.0

    estado = ejecutar_agente(
        datos_parcela=datos_malos,
        ruta_imagen="hoja_prueba.jpg",
        consulta_usuario="Consulta general",
        aprobado_por_especialista=True,
        enviar_a_n8n=False,
    )
    assert estado["traza_nodos"] == ["validar_entrada"]
    assert len(estado["errores"]) >= 1
    assert estado["herramientas_invocadas"] == []


def test_fallback_seguro_si_n8n_no_responde() -> None:
    resultado = generar_ficha_parcela(
        prediccion={"parcela": "P-02", "rendimiento_estimado_t_ha": 13.5},
        hallazgo_visual={"clase": "hoja_sana", "confianza": 0.94},
        rag={"hay_respaldo": True, "fragmentos": []},
        recomendacion_de_monitoreo="Continuar monitoreo rutinario.",
        enviar_a_n8n=True,
        webhook_url="http://127.0.0.1:59999/webhook-inexistente",
    )
    assert resultado["n8n"]["enviado"] is False
    assert resultado["n8n"]["modo"] in {"offline_fallback", "error_fallback"}
    assert resultado["ficha"]["parcela"] == "P-02"
