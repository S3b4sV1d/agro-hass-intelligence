"""Orquestador agéntico con LangGraph (7 nodos) e integración con Webhook de n8n."""

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from pydantic import ValidationError
import requests

from configs import settings
from src.agents.llm import sintetizar_con_llm
from src.ml.predict import predecir_rendimiento
from src.observability import log_event, measure_latency_ms
from src.ports import ReportDispatcher, ServiceBundle
from src.rag.retriever import consultar_manual_agronomico
from src.schemas import N8nWebhookPayload, ParcelaInput
from src.vision.predict import analizar_imagen_cultivo


class AgroHassState(TypedDict, total=False):
    """Estado tipado compartido entre los 7 nodos del grafo LangGraph."""

    datos_parcela: dict[str, Any]
    ruta_imagen: str
    consulta_usuario: str
    prediccion: dict[str, Any]
    hallazgo_visual: dict[str, Any]
    rag: dict[str, Any]
    incertidumbre: str
    requiere_aprobacion_humana: bool
    aprobado_por_especialista: bool
    recomendacion_de_monitoreo: str
    ficha_final: dict[str, Any]
    estado_n8n: dict[str, Any]
    enviar_a_n8n: bool
    traza_nodos: list[str]
    herramientas_invocadas: list[str]
    errores: list[str]
    detenido_por_incertidumbre: bool
    modo_llm: str
    duracion_ms: float


def generar_ficha_parcela(
    prediccion: dict[str, Any],
    hallazgo_visual: dict[str, Any],
    rag: dict[str, Any],
    recomendacion_de_monitoreo: str,
    enviar_a_n8n: bool = True,
    webhook_url: str | None = None,
    dispatcher: ReportDispatcher | None = None,
) -> dict[str, Any]:
    """Construye la ficha consolidada y la envía al Webhook de n8n con fallback seguro."""
    clase_visual = str(hallazgo_visual.get("clase", "no_evaluable"))
    requiere_aprobacion = clase_visual in {"mancha_visible", "dano_mecanico", "no_evaluable"}
    fuentes = [
        f"{frag['documento']} p.{frag['pagina']}"
        for frag in rag.get("fragmentos", [])
        if "documento" in frag and "pagina" in frag
    ]

    payload = N8nWebhookPayload(
        parcela=str(prediccion.get("parcela", "P-01")),
        rendimiento_estimado_t_ha=float(prediccion.get("rendimiento_estimado_t_ha", 0.0)),
        hallazgo_visual=clase_visual,
        confianza_visual=float(hallazgo_visual.get("confianza", 0.0)),
        requiere_aprobacion_humana=requiere_aprobacion,
        recomendacion_de_monitoreo=recomendacion_de_monitoreo,
        fuentes=fuentes,
    )
    payload_dict = payload.model_dump()

    if dispatcher is not None:
        estado_n8n = dispatcher.dispatch(
            payload_dict,
            webhook_url=webhook_url,
            enabled=enviar_a_n8n,
        )
        return {"ficha": payload_dict, "n8n": estado_n8n}

    target_url = webhook_url if webhook_url is not None else settings.N8N_WEBHOOK_URL
    estado_n8n: dict[str, Any] = {
        "enviado": False,
        "modo": "local_fallback",
        "detalle": "Envío a n8n desactivado por el usuario.",
    }
    if enviar_a_n8n and target_url:
        try:
            resp = requests.post(
                target_url,
                json=payload_dict,
                timeout=settings.N8N_TIMEOUT_SECONDS,
            )
            estado_n8n = {
                "enviado": resp.ok,
                "modo": "n8n_webhook",
                "status_code": resp.status_code,
                "detalle": "Webhook ejecutado correctamente" if resp.ok else resp.text[:200],
            }
        except requests.RequestException as exc:
            estado_n8n = {
                "enviado": False,
                "modo": "offline_fallback" if settings.DEMO_MODE else "error_fallback",
                "detalle": f"n8n no disponible ({exc}); ficha conservada localmente.",
            }

    return {"ficha": payload_dict, "n8n": estado_n8n}


def _append_item(state: AgroHassState, key: str, value: str) -> list[str]:
    """Devuelve una copia de la lista de traza/herramientas con el nuevo elemento."""
    actual = list(state.get(key) or [])
    actual.append(value)
    return actual


def validar_entrada(state: AgroHassState) -> AgroHassState:
    """Nodo 1: valida datos tabulares con Pydantic antes de ejecutar modelos."""
    traza = _append_item(state, "traza_nodos", "validar_entrada")
    errores = list(state.get("errores") or [])
    datos = state.get("datos_parcela") or {}

    try:
        validado = ParcelaInput(**datos)
        return {
            "datos_parcela": validado.model_dump(),
            "traza_nodos": traza,
            "errores": errores,
        }
    except ValidationError as exc:
        mensajes = [
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        ]
        errores.extend(mensajes)
        return {
            "traza_nodos": traza,
            "errores": errores,
            "detenido_por_incertidumbre": True,
        }


def estimar_rendimiento(
    state: AgroHassState,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Nodo 2: invoca la herramienta de predicción tabular ML."""
    traza = _append_item(state, "traza_nodos", "estimar_rendimiento")
    tools = _append_item(state, "herramientas_invocadas", "predecir_rendimiento")
    errores = list(state.get("errores") or [])

    try:
        datos = state.get("datos_parcela") or {}
        pred = (
            services.yield_predictor.predict(datos)
            if services is not None
            else predecir_rendimiento(datos)
        )
    except Exception as exc:
        errores.append(f"Error en predecir_rendimiento: {exc}")
        pred = {
            "parcela": str((state.get("datos_parcela") or {}).get("parcela", "P-01")),
            "rendimiento_estimado_t_ha": 0.0,
            "error_esperado_mae": 0.0,
            "intervalo": [0.0, 0.0],
            "modelo_usado": "Error",
        }
    return {"prediccion": pred, "traza_nodos": traza, "herramientas_invocadas": tools, "errores": errores}


def analizar_imagen(
    state: AgroHassState,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Nodo 3: invoca la herramienta de visión computacional y marca baja confianza."""
    traza = _append_item(state, "traza_nodos", "analizar_imagen")
    tools = _append_item(state, "herramientas_invocadas", "analizar_imagen_cultivo")
    errores = list(state.get("errores") or [])

    try:
        ruta = state.get("ruta_imagen") or ""
        vis = (
            services.vision_analyzer.analyze(ruta)
            if services is not None
            else analizar_imagen_cultivo(ruta)
        )
    except Exception as exc:
        errores.append(f"Error en analizar_imagen_cultivo: {exc}")
        vis = {
            "clase": "no_evaluable",
            "confianza": 0.0,
            "es_evaluable": False,
            "advertencia": f"Fallo al analizar imagen: {exc}",
        }

    baja_confianza = (
        not vis.get("es_evaluable", False)
        or vis.get("clase") == "no_evaluable"
        or float(vis.get("confianza", 0.0)) < 0.6
    )
    return {
        "hallazgo_visual": vis,
        "traza_nodos": traza,
        "herramientas_invocadas": tools,
        "errores": errores,
        "detenido_por_incertidumbre": baja_confianza,
    }


def recuperar_documentos(
    state: AgroHassState,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Nodo 4: consulta el módulo RAG verificable con citas y páginas."""
    traza = _append_item(state, "traza_nodos", "recuperar_documentos")
    tools = _append_item(state, "herramientas_invocadas", "consultar_manual_agronomico")
    errores = list(state.get("errores") or [])

    try:
        consulta = state.get("consulta_usuario") or ""
        rag = (
            services.manual_retriever.retrieve(consulta)
            if services is not None
            else consultar_manual_agronomico(consulta)
        )
    except Exception as exc:
        errores.append(f"Error en consultar_manual_agronomico: {exc}")
        rag = {"hay_respaldo": False, "fragmentos": []}

    return {"rag": rag, "traza_nodos": traza, "herramientas_invocadas": tools, "errores": errores}


def sintetizar_alerta(state: AgroHassState) -> AgroHassState:
    """Nodo 5: calcula incertidumbre, sintetiza respuesta trazable y decide control humano."""
    traza = _append_item(state, "traza_nodos", "sintetizar_alerta")
    pred = state.get("prediccion") or {}
    vis = state.get("hallazgo_visual") or {}
    rag = state.get("rag") or {}
    consulta = state.get("consulta_usuario") or ""

    clase = str(vis.get("clase", "no_evaluable"))
    confianza = float(vis.get("confianza", 0.0))
    es_evaluable = bool(vis.get("es_evaluable", False))
    hay_respaldo = bool(rag.get("hay_respaldo", False))

    if not es_evaluable or clase == "no_evaluable" or confianza < 0.6 or not hay_respaldo:
        incertidumbre = "alta"
    elif confianza < 0.8 or clase in {"mancha_visible", "dano_mecanico"}:
        incertidumbre = "media"
    else:
        incertidumbre = "baja"

    detenido_incertidumbre = bool(
        state.get("detenido_por_incertidumbre", False)
        or (incertidumbre == "alta" and clase == "no_evaluable")
    )
    requiere_aprobacion = (
        clase in {"mancha_visible", "dano_mecanico", "no_evaluable"}
        or not es_evaluable
        or confianza < 0.6
        or not hay_respaldo
        or bool(rag.get("fragmentos_excluidos"))
    )

    ficha, modo_llm = sintetizar_con_llm(
        datos_parcela=state.get("datos_parcela") or {},
        prediccion=pred,
        hallazgo_visual=vis,
        rag=rag,
        consulta_usuario=consulta,
        incertidumbre=incertidumbre,
        requiere_aprobacion_humana=requiere_aprobacion,
    )

    return {
        "incertidumbre": incertidumbre,
        "requiere_aprobacion_humana": ficha.requiere_aprobacion_humana,
        "recomendacion_de_monitoreo": ficha.recomendacion_de_monitoreo,
        "ficha_final": ficha.model_dump(),
        "modo_llm": modo_llm,
        "detenido_por_incertidumbre": detenido_incertidumbre,
        "traza_nodos": traza,
    }


def revision_profesional(state: AgroHassState) -> AgroHassState:
    """Nodo 6 (Human-in-the-Loop): detiene el registro hasta aprobación del especialista."""
    traza = _append_item(state, "traza_nodos", "revision_profesional")
    return {
        "traza_nodos": traza,
        "estado_n8n": {
            "enviado": False,
            "modo": "pendiente_aprobacion_humana",
            "detalle": (
                "Flujo detenido en revisión profesional: requiere aprobación expresa "
                "del ingeniero agrónomo antes de registrar o emitir alerta externa."
            ),
        },
    }


def registrar_reporte(
    state: AgroHassState,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Nodo 7: genera la ficha final y la envía al Webhook de n8n (si está habilitado)."""
    traza = _append_item(state, "traza_nodos", "registrar_reporte")
    tools = _append_item(state, "herramientas_invocadas", "generar_ficha_parcela")

    resultado = generar_ficha_parcela(
        prediccion=state.get("prediccion") or {},
        hallazgo_visual=state.get("hallazgo_visual") or {},
        rag=state.get("rag") or {},
        recomendacion_de_monitoreo=state.get("recomendacion_de_monitoreo") or "",
        enviar_a_n8n=bool(state.get("enviar_a_n8n", True)),
        dispatcher=services.report_dispatcher if services is not None else None,
    )
    ficha_actual = dict(state.get("ficha_final") or {})
    ficha_actual.update(resultado["ficha"])
    return {
        "traza_nodos": traza,
        "herramientas_invocadas": tools,
        "ficha_final": ficha_actual,
        "estado_n8n": resultado["n8n"],
    }


def _ruta_tras_validacion(state: AgroHassState) -> str:
    """Corta la ejecución si la entrada tabular es inválida."""
    return "fin" if state.get("errores") else "estimar_rendimiento"


def _ruta_tras_sintesis(state: AgroHassState) -> str:
    """Exige aprobación humana antes de registrar reporte cuando hay alerta o incertidumbre."""
    if state.get("requiere_aprobacion_humana") and not state.get("aprobado_por_especialista"):
        return "revision_profesional"
    return "registrar_reporte"


def build_graph(services: ServiceBundle | None = None) -> Any:
    """Compila el StateGraph explícito de 7 nodos con rutas condicionales."""
    workflow = StateGraph(AgroHassState)
    workflow.add_node("validar_entrada", validar_entrada)
    workflow.add_node(
        "estimar_rendimiento",
        lambda st: estimar_rendimiento(st, services=services),
    )
    workflow.add_node(
        "analizar_imagen",
        lambda st: analizar_imagen(st, services=services),
    )
    workflow.add_node(
        "recuperar_documentos",
        lambda st: recuperar_documentos(st, services=services),
    )
    workflow.add_node("sintetizar_alerta", sintetizar_alerta)
    workflow.add_node("revision_profesional", revision_profesional)
    workflow.add_node(
        "registrar_reporte",
        lambda st: registrar_reporte(st, services=services),
    )

    workflow.set_entry_point("validar_entrada")
    workflow.add_conditional_edges(
        "validar_entrada",
        _ruta_tras_validacion,
        {"fin": END, "estimar_rendimiento": "estimar_rendimiento"},
    )
    workflow.add_edge("estimar_rendimiento", "analizar_imagen")
    workflow.add_edge("analizar_imagen", "recuperar_documentos")
    workflow.add_edge("recuperar_documentos", "sintetizar_alerta")
    workflow.add_conditional_edges(
        "sintetizar_alerta",
        _ruta_tras_sintesis,
        {
            "revision_profesional": "revision_profesional",
            "registrar_reporte": "registrar_reporte",
        },
    )
    workflow.add_edge("revision_profesional", END)
    workflow.add_edge("registrar_reporte", END)
    return workflow.compile()


_COMPILED_GRAPH = build_graph()


def ejecutar_agente(
    datos_parcela: dict[str, Any],
    ruta_imagen: str,
    consulta_usuario: str,
    aprobado_por_especialista: bool = False,
    enviar_a_n8n: bool = True,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Ejecuta el agente completo de LangGraph sobre las entradas dadas."""
    estado_inicial: AgroHassState = {
        "datos_parcela": datos_parcela,
        "ruta_imagen": ruta_imagen,
        "consulta_usuario": consulta_usuario,
        "aprobado_por_especialista": aprobado_por_especialista,
        "enviar_a_n8n": enviar_a_n8n,
        "traza_nodos": [],
        "herramientas_invocadas": [],
        "errores": [],
        "detenido_por_incertidumbre": False,
    }
    grafo = build_graph(services=services) if services is not None else _COMPILED_GRAPH
    with measure_latency_ms() as timer:
        resultado = grafo.invoke(estado_inicial)
    duracion_ms = round(timer.elapsed_ms, 3)
    resultado["duracion_ms"] = duracion_ms

    log_event(
        "ejecutar_agente",
        parcela=str((resultado.get("datos_parcela") or {}).get("parcela", "")),
        duracion_ms=duracion_ms,
        modo_llm=resultado.get("modo_llm", ""),
        traza_nodos=resultado.get("traza_nodos") or [],
        errores=resultado.get("errores") or [],
        detenido_por_incertidumbre=bool(resultado.get("detenido_por_incertidumbre", False)),
    )
    return resultado


def ejecutar_flujo_demo(
    datos_parcela: dict[str, Any],
    ruta_imagen: str,
    consulta_usuario: str,
    aprobado_por_especialista: bool = False,
    enviar_a_n8n: bool = False,
    services: ServiceBundle | None = None,
) -> AgroHassState:
    """Wrapper de compatibilidad para ejecuciones de demostración."""
    return ejecutar_agente(
        datos_parcela=datos_parcela,
        ruta_imagen=ruta_imagen,
        consulta_usuario=consulta_usuario,
        aprobado_por_especialista=aprobado_por_especialista,
        enviar_a_n8n=enviar_a_n8n,
        services=services,
    )
