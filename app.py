"""Aplicación Streamlit integrada para AgroHass Intelligence."""

import importlib
import json
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError
import streamlit as st

import configs.settings as settings
import src.observability as _observability
import src.rag.config as _rag_config
import src.rag.retriever as _rag_retriever
import src.ports as _ports
import src.schemas as _schemas
import src.agents.llm as _agents_llm
import src.rag.chain as _rag_chain
import src.agents.graph as _agents_graph
from src.ml.predict import predecir_rendimiento
import src.ui.components as _ui_components
import src.ui.styles as _ui_styles
from src.vision.predict import analizar_imagen_cultivo

for _mod in (
    settings,
    _schemas,
    _observability,
    _rag_config,
    _rag_retriever,
    _ports,
    _agents_llm,
    _rag_chain,
    _agents_graph,
    _ui_styles,
    _ui_components,
):
    importlib.reload(_mod)

ParcelaInput = _schemas.ParcelaInput
has_valid_api_key = _agents_llm.has_valid_api_key
responder_seguimiento = _agents_llm.responder_seguimiento
responder_pregunta = _rag_chain.responder_pregunta
ejecutar_agente = _agents_graph.ejecutar_agente
render_architecture_section = _ui_components.render_architecture_section
render_header = _ui_components.render_header
render_landing_page = _ui_components.render_landing_page
render_latency_pill = _ui_components.render_latency_pill
render_n8n_status_card = _ui_components.render_n8n_status_card
render_parcel_signature = _ui_components.render_parcel_signature
render_trace_strip = _ui_components.render_trace_strip
render_vision_diagnosis_panel = _ui_components.render_vision_diagnosis_panel
render_yield_interval_card = _ui_components.render_yield_interval_card
render_workspace_intro = _ui_components.render_workspace_intro
render_workspace_card_heading = _ui_components.render_workspace_card_heading
render_workspace_empty = _ui_components.render_workspace_empty
render_yield_summary = _ui_components.render_yield_summary
render_vision_sample = _ui_components.render_vision_sample
render_vision_steps = _ui_components.render_vision_steps
render_assistant_steps = _ui_components.render_assistant_steps
inject_styles = _ui_styles.inject_styles


st.set_page_config(
    page_title="AgroHass Intelligence",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource(show_spinner=False)
def _precargar_rag() -> bool:
    """Precarga índice y modelos RAG una sola vez si existe índice local."""
    try:
        return bool(_rag_retriever.precargar())
    except Exception:
        return False


_precargar_rag()

_DEFAULT_PARCELA: dict[str, Any] = {
    "parcela": "P-01",
    "campana": "2026-II",
    "variedad": "Hass",
    "edad_cultivo_anios": 6.0,
    "area_ha": 4.5,
    "temperatura_media_c": 21.5,
    "precipitacion_mm": 120.0,
    "riego": "Goteo",
    "fertilizacion": "NPK estándar",
    "rendimiento_previo_t_ha": 14.8,
}

st.session_state.setdefault("datos_parcela", _DEFAULT_PARCELA.copy())
st.session_state.setdefault("ruta_imagen", "demo_hoja.jpg")
st.session_state.setdefault("chat_history", [])
st.session_state.setdefault("ultimo_estado", None)


def _formatear_reporte_markdown(estado: dict[str, Any]) -> str:
    """Construye un reporte legible en Markdown a partir del estado final de LangGraph."""
    ficha = estado.get("ficha_final") or {}
    fuentes = ficha.get("fuentes") or []
    fuentes_txt = "\n".join(f"- {f}" for f in fuentes) if fuentes else "- Sin respaldo documental"
    traza = " -> ".join(estado.get("traza_nodos") or [])
    tools = ", ".join(estado.get("herramientas_invocadas") or [])
    duracion_ms = estado.get("duracion_ms")
    latencia_linea = (
        f"- **Latencia total:** {float(duracion_ms):.1f} ms\n"
        if duracion_ms is not None
        else ""
    )

    return (
        f"# Ficha de Campaña — Parcela {ficha.get('parcela', 'N/A')}\n\n"
        f"- **Rendimiento estimado:** {ficha.get('rendimiento_estimado_t_ha', 0.0)} t/ha\n"
        f"- **Hallazgo visual:** {ficha.get('hallazgo_visual', 'N/A')}\n"
        f"- **Incertidumbre:** {estado.get('incertidumbre', 'N/A')}\n"
        f"- **Requiere aprobación humana:** {estado.get('requiere_aprobacion_humana', True)}\n"
        f"- **Modo LLM:** {estado.get('modo_llm', 'N/A')}\n"
        f"{latencia_linea}\n"
        f"## Recomendación de monitoreo\n"
        f"{ficha.get('recomendacion_de_monitoreo', '')}\n\n"
        f"## Fuentes documentales (RAG)\n{fuentes_txt}\n\n"
        f"## Trazabilidad LangGraph\n"
        f"- **Nodos ejecutados:** {traza}\n"
        f"- **Herramientas invocadas:** {tools}\n"
    )


def _render_sidebar() -> None:
    """Renderiza el panel lateral colapsable con el estado del proveedor y reglas éticas."""
    with st.sidebar:
        st.header("Configuración e IA")
        modelo_activo = (
            settings.GEMINI_MODEL if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_MODEL
        )
        clave_ok = has_valid_api_key(settings.LLM_PROVIDER)
        st.write(f"**Proveedor LLM:** `{settings.LLM_PROVIDER}`")
        st.write(f"**Modelo:** `{modelo_activo}`")
        st.write(f"**API Key detectada:** {'Sí' if clave_ok else 'No (usará fallback local)'}")
        st.info(f"Modo demo: {'Activo' if settings.DEMO_MODE else 'Producción'}")
        st.warning(
            "Alcance clínico: las alertas visuales son preliminares; no "
            "constituyen diagnóstico etiológico ni prescripción fitosanitaria."
        )


_OPCIONES_RIEGO = ["Goteo", "Gravedad", "Aspersión"]

_PRESETS_PARCELAS: list[tuple[str, dict[str, Any]]] = [
    (
        "SENASA 016-47000-01 · Ica",
        {
            "parcela": "016-47000-01",
            "campana": "2025-II",
            "variedad": "Hass",
            "edad_cultivo_anios": 7.0,
            "area_ha": 1.8,
            "temperatura_media_c": 19.57,
            "precipitacion_mm": 137.3,
            "riego": "Goteo",
            "fertilizacion": "NPK estándar",
            "rendimiento_previo_t_ha": 15.0,
        },
    ),
    (
        "SENASA 016-00079-01 · Chincha",
        {
            "parcela": "016-00079-01",
            "campana": "2025-II",
            "variedad": "Hass",
            "edad_cultivo_anios": 8.0,
            "area_ha": 185.0,
            "temperatura_media_c": 20.80,
            "precipitacion_mm": 52.7,
            "riego": "Goteo",
            "fertilizacion": "NPK exportación",
            "rendimiento_previo_t_ha": 25.0,
        },
    ),
    ("Parcela demo · P-01", _DEFAULT_PARCELA.copy()),
]


def _sync_parcel_widget_keys(datos: dict[str, Any], *, overwrite: bool = False) -> None:
    """Sincroniza session_state para permitir carga rápida de parcelas en 1 clic."""
    riego_val = str(datos.get("riego", "Goteo"))
    valores = {
        "inp_parcela": str(datos.get("parcela", "P-01")),
        "inp_campana": str(datos.get("campana", "2026-II")),
        "inp_edad": float(datos.get("edad_cultivo_anios", 6.0)),
        "inp_area": float(datos.get("area_ha", 4.5)),
        "inp_fertilizacion": str(datos.get("fertilizacion", "NPK estándar")),
        "inp_temp": float(datos.get("temperatura_media_c", 21.5)),
        "inp_precip": float(datos.get("precipitacion_mm", 120.0)),
        "inp_riego": riego_val if riego_val in _OPCIONES_RIEGO else _OPCIONES_RIEGO[0],
        "inp_rend_previo": float(datos.get("rendimiento_previo_t_ha", 14.8)),
    }
    for key, val in valores.items():
        if overwrite or key not in st.session_state:
            st.session_state[key] = val


def _render_rendimiento_section() -> None:
    """Escenario 1: formulario tabular validado, presets SENASA y banda conformal 90 %."""
    actual = st.session_state["datos_parcela"]
    render_workspace_intro(
        "yield",
        "Escenario 01 · Rendimiento",
        "Cada parcela cuenta una historia",
        "Estima el rendimiento de tu parcela de palta Hass y explora su intervalo de confianza.",
        str(actual.get("parcela", "P-01")),
        str(actual.get("campana", "2026-II")),
    )
    _sync_parcel_widget_keys(actual)

    form_col, result_col = st.columns([1, 1.08], gap="large")
    with form_col:
        with st.container(key="agro_yield_form"):
            render_workspace_card_heading(
                "Datos de la parcela", "Ingresa o ajusta la información agronómica."
            )
            preset_cols = st.columns(len(_PRESETS_PARCELAS), gap="small")
            for idx, (col, (etiqueta, preset)) in enumerate(zip(preset_cols, _PRESETS_PARCELAS)):
                with col:
                    short_label = ("Ica", "Chincha", "Parcela demo")[idx]
                    if st.button(short_label, key=f"preset_parcela_{idx}", help=etiqueta):
                        st.session_state["datos_parcela"] = preset.copy()
                        _sync_parcel_widget_keys(preset, overwrite=True)
                        st.rerun()

            fields_left, fields_right = st.columns(2, gap="small")
            with fields_left:
                parcela = st.text_input(
                    "ID de parcela", key="inp_parcela",
                    help="Un código SENASA de Ica permite consultar ubicación y altitud reales.",
                )
                edad = st.number_input("Edad del cultivo (años)", 0.0, 80.0, key="inp_edad")
                temp = st.number_input("Temperatura media (°C)", -5.0, 50.0, key="inp_temp")
                riego = st.selectbox("Tipo de riego", _OPCIONES_RIEGO, key="inp_riego")
                rend_previo = st.number_input(
                    "Rendimiento previo (t/ha)", 0.0, 60.0, key="inp_rend_previo"
                )
            with fields_right:
                campana = st.text_input("Campaña", key="inp_campana")
                area = st.number_input("Área (ha)", 0.0, 5000.0, key="inp_area")
                precip = st.number_input("Precipitación (mm)", 0.0, 10000.0, key="inp_precip")
                fertilizacion = st.text_input("Fertilización", key="inp_fertilizacion")

            datos_parcela = {
                "parcela": parcela,
                "campana": campana,
                "variedad": "Hass",
                "edad_cultivo_anios": edad,
                "area_ha": area,
                "temperatura_media_c": temp,
                "precipitacion_mm": precip,
                "riego": riego,
                "fertilizacion": fertilizacion,
                "rendimiento_previo_t_ha": rend_previo,
            }
            st.session_state["datos_parcela"] = datos_parcela
            signature = json.dumps(datos_parcela, sort_keys=True, ensure_ascii=False)
            if st.button("Estimar rendimiento", type="primary", use_container_width=True):
                try:
                    validado = ParcelaInput(**datos_parcela)
                    st.session_state["yield_prediction"] = predecir_rendimiento(
                        validado.model_dump()
                    )
                    st.session_state["yield_prediction_signature"] = signature
                except ValidationError as exc:
                    st.error(f"Error de validación en los datos de la parcela: {exc}")

    with result_col:
        with st.container(key="agro_yield_result"):
            pred = st.session_state.get("yield_prediction")
            if pred and st.session_state.get("yield_prediction_signature") == signature:
                render_yield_summary(pred)
                render_yield_interval_card(pred)
                st.caption("Estimación orientativa para revisión agronómica.")
            else:
                render_workspace_empty(
                    "yield", "Tu pronóstico aparecerá aquí",
                    "Completa los datos de la parcela y estima para ver el rendimiento y su intervalo conformal.",
                )


def _render_vision_section() -> None:
    """Escenario 2: evaluación visual preliminar de hojas y frutos."""
    actual = st.session_state["datos_parcela"]
    render_workspace_intro(
        "vision",
        "Escenario 02 · Visión computacional",
        "Una mirada más clara al cultivo",
        "Evalúa fotografías de hojas y frutos con una lectura visual preliminar.",
        str(actual.get("parcela", "P-01")),
        str(actual.get("campana", "2026-II")),
    )

    image_col, diagnosis_col = st.columns([1.06, 1], gap="large")
    with image_col:
        with st.container(key="agro_vision_photo"):
            photo_slot = st.empty()
            archivo_imagen = st.file_uploader(
                "Subir fotografía JPG o PNG", type=["jpg", "jpeg", "png"]
            )
            if archivo_imagen is None:
                with photo_slot.container():
                    render_vision_sample()
                ruta_temporal = "demo_hoja.jpg"
                image_signature = "demo_hoja.jpg"
            else:
                with photo_slot.container():
                    st.image(archivo_imagen, caption="Fotografía cargada", use_container_width=True)
                image_bytes = archivo_imagen.getvalue()
                tmp = Path(tempfile.gettempdir()) / Path(archivo_imagen.name).name
                tmp.write_bytes(image_bytes)
                ruta_temporal = str(tmp)
                image_signature = f"{archivo_imagen.name}:{len(image_bytes)}"
            st.session_state["ruta_imagen"] = ruta_temporal
            if st.button("Analizar imagen", type="primary", use_container_width=True):
                st.session_state["vision_result"] = analizar_imagen_cultivo(ruta_temporal)
                st.session_state["vision_result_signature"] = image_signature

    with diagnosis_col:
        with st.container(key="agro_vision_result"):
            result = st.session_state.get("vision_result")
            if result and st.session_state.get("vision_result_signature") == image_signature:
                render_workspace_card_heading(
                    "Resultado del análisis" if archivo_imagen else "Resultado de demostración"
                )
                render_vision_diagnosis_panel(result)
                st.caption(
                    "Evaluación preliminar · requiere revisión profesional en campo."
                    if archivo_imagen else
                    "Modo demo · este resultado no corresponde a la foto de muestra."
                )
            else:
                render_workspace_card_heading("Resultado de ejemplo")
                render_vision_diagnosis_panel(
                    {
                        "clase": "hoja_sana", "confianza": 0.87, "es_evaluable": True,
                        "advertencia": "Vista ilustrativa; analiza una imagen para obtener un resultado real",
                    }
                )
                st.caption("Vista ilustrativa · no corresponde a la fotografía cargada.")
    render_vision_steps()


def _formatear_respuesta_seguimiento(resp: Any) -> str:
    """Formatea la respuesta de seguimiento con sus preguntas aclaratorias, citas y advertencias."""
    data = resp.model_dump() if hasattr(resp, "model_dump") else dict(resp)
    partes = [str(data.get("respuesta") or "").strip()]
    preguntas = data.get("preguntas_clarificacion") or []
    if preguntas:
        bullets = "\n".join(f"- {p}" for p in preguntas)
        partes.append(f"**Preguntas para precisar:**\n{bullets}")
    fuentes = data.get("fuentes") or []
    if fuentes:
        partes.append(f"**Fuentes:** {', '.join(fuentes)}")
    advertencias = data.get("advertencias") or []
    if advertencias:
        avisos = "\n".join(f"- {a}" for a in advertencias)
        partes.append(f"**Advertencias:**\n{avisos}")
    return "\n\n".join(p for p in partes if p)


def _render_asistente_resultado(estado: dict[str, Any], aprobado_especialista: bool) -> None:
    """Renderiza el resultado persistido de LangGraph, latencia, citas y descargas."""
    ficha = estado.get("ficha_final") or {}
    duracion_ms = estado.get("duracion_ms")
    latencia_txt = f"{float(duracion_ms):.1f} ms" if duracion_ms is not None else "N/A"

    st.markdown("### Trazabilidad del análisis")
    render_latency_pill(duracion_ms)

    if estado.get("requiere_aprobacion_humana") and not aprobado_especialista:
        st.warning(
            "Control humano activo: el flujo se detuvo en revision_profesional "
            "esperando aprobación del especialista"
        )

    render_trace_strip(estado.get("traza_nodos") or [])

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        st.write("**Herramientas invocadas:**", estado.get("herramientas_invocadas") or [])
        st.write("**Incertidumbre:**", estado.get("incertidumbre"))
        st.write("**Latencia medida:**", latencia_txt)
        st.markdown("#### Estado Webhook n8n")
        estado_n8n = estado.get("estado_n8n") or {}
        render_n8n_status_card(estado_n8n)
        with st.expander("Ver detalle técnico n8n (JSON)"):
            st.json(estado_n8n)

    with col_b:
        st.markdown("#### Respaldo documental")
        rag = estado.get("rag") or {}
        if rag.get("modo") == "demo_provisional":
            st.info("RAG en modo demo provisional: no hay citas documentales verificables.")
        elif rag.get("hay_respaldo") and rag.get("fragmentos"):
            for frag in rag["fragmentos"]:
                st.info(
                    f"**{frag['documento']} (pág. {frag['pagina']}):** {frag['texto']}"
                )
        else:
            st.warning("Sin respaldo documental pertinente en el corpus")

    st.markdown("### Descargar ficha de campaña")
    d1, d2 = st.columns(2)
    d1.download_button(
        label="Descargar reporte (.md)",
        data=_formatear_reporte_markdown(estado),
        file_name=f"ficha_{ficha.get('parcela', 'parcela')}.md",
        mime="text/markdown",
    )
    d2.download_button(
        label="Descargar ficha (.json)",
        data=json.dumps(ficha, indent=2, ensure_ascii=False),
        file_name=f"ficha_{ficha.get('parcela', 'parcela')}.json",
        mime="application/json",
    )


def _render_asistente_section() -> None:
    """Escenario 3: asistente contextual con LangGraph, citas RAG, control humano y n8n."""
    actual = st.session_state["datos_parcela"]
    render_workspace_intro(
        "assistant",
        "Escenario 03 · Asistente y RAG",
        "Preguntas de campo, respuestas con respaldo",
        "Conecta los datos de la parcela con conocimiento agronómico verificable.",
        str(actual.get("parcela", "P-01")),
        str(actual.get("campana", "2026-II")),
    )
    st.session_state.setdefault(
        "assistant_initial_query",
        "¿Qué inspección adicional corresponde ante manchas foliares observadas?",
    )

    query_col, answer_col = st.columns([0.92, 1.28], gap="large")
    with query_col:
        with st.container(key="agro_assistant_query"):
            render_workspace_card_heading("Consulta agronómica")
            suggestions = (
                ("Inspección foliar", "¿Qué inspección adicional corresponde ante manchas foliares observadas?"),
                ("Monitoreo", "¿Cuántos árboles se deben evaluar para monitorear adultos de Heilipus lauri en 5 hectáreas?"),
                ("Seguimiento", "¿Con qué frecuencia se evalúan las trampas de Stenoma catenifer?"),
            )
            suggestion_cols = st.columns(3, gap="small")
            for idx, (label, prompt) in enumerate(suggestions):
                with suggestion_cols[idx]:
                    if st.button(label, key=f"assistant_prompt_{idx}", use_container_width=True):
                        st.session_state["assistant_initial_query"] = prompt
            consulta = st.text_area(
                "Consulta para el asistente / plan de inspección",
                key="assistant_initial_query", height=126,
            )
            run_analysis = st.button(
                "Analizar consulta", type="primary", use_container_width=True
            )

        with st.container(key="agro_assistant_controls"):
            render_workspace_card_heading("Control humano y automatización")
            aprobado_especialista = st.checkbox(
                "Aprobación expresa del especialista (Human-in-the-Loop)", value=False
            )
            enviar_n8n = st.checkbox("Enviar ficha al Webhook de n8n", value=False)
            st.caption("El envío requiere aprobación expresa cuando el análisis la solicita.")

    if run_analysis:
        estado = ejecutar_agente(
            datos_parcela=st.session_state.get("datos_parcela", {}),
            ruta_imagen=st.session_state.get("ruta_imagen", "demo_hoja.jpg"),
            consulta_usuario=consulta,
            aprobado_por_especialista=aprobado_especialista,
            enviar_a_n8n=enviar_n8n,
        )
        st.session_state["ultimo_estado"] = estado
        if not estado.get("errores"):
            ficha = estado.get("ficha_final") or {}
            st.session_state["chat_history"].append({"role": "user", "content": consulta})
            st.session_state["chat_history"].append(
                {"role": "assistant", "content": ficha.get("recomendacion_de_monitoreo", "")}
            )

    ultimo_estado = st.session_state.get("ultimo_estado")
    with answer_col:
        with st.container(key="agro_assistant_answer"):
            render_workspace_card_heading(
                "Respuesta con respaldo" if ultimo_estado else "Vista de ejemplo"
            )
            if ultimo_estado and not ultimo_estado.get("errores"):
                ficha = ultimo_estado.get("ficha_final") or {}
                st.markdown(ficha.get("recomendacion_de_monitoreo") or "Sin recomendación disponible.")
                if ultimo_estado.get("requiere_aprobacion_humana") and not aprobado_especialista:
                    st.warning("Pendiente de revisión profesional")
                else:
                    st.success("Análisis completado")
                with st.container(key="agro_assistant_sources"):
                    st.markdown("#### Fuentes consultadas")
                    rag = ultimo_estado.get("rag") or {}
                    if rag.get("modo") == "demo_provisional":
                        st.info("Modo demo: sin respaldo documental verificable.")
                    elif rag.get("hay_respaldo") and rag.get("fragmentos"):
                        for frag in rag["fragmentos"]:
                            st.markdown(f"**{frag['documento']} · pág. {frag['pagina']}**")
                            st.caption(str(frag["texto"]))
                    else:
                        st.info("No se encontraron fuentes pertinentes en el corpus.")
            else:
                st.write(
                    "Documenta los síntomas observados, compara hojas de la misma parcela "
                    "y verifica los hallazgos en campo."
                )
                st.caption("Ejemplo visual · la respuesta real aparecerá después del análisis.")
                with st.container(key="agro_assistant_sources"):
                    st.markdown("#### Fuentes consultadas")
                    st.caption("Las citas verificables aparecerán aquí tras analizar la consulta.")

    render_assistant_steps()
    if not ultimo_estado:
        return

    if ultimo_estado.get("errores"):
        st.error("Se detectaron errores en la ejecución")
        for err in ultimo_estado["errores"]:
            st.write(f"- {err}")
        return

    _render_asistente_resultado(ultimo_estado, aprobado_especialista)

    st.markdown("### Chat de seguimiento contextual")
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    with st.form("followup_form", clear_on_submit=True):
        pregunta_seguimiento = st.text_input(
            "Pregunta de seguimiento sobre la ficha o los manuales",
            placeholder="Ej. ¿Con qué frecuencia se debe muestrear el daño de Stenoma catenifer en frutos?",
        )
        enviar_seguimiento = st.form_submit_button("Consultar seguimiento", type="secondary")

    if enviar_seguimiento and pregunta_seguimiento.strip():
        pregunta_limpia = pregunta_seguimiento.strip()
        resp = responder_pregunta(
            pregunta=pregunta_limpia,
            ficha_final=ultimo_estado.get("ficha_final") or {},
            historial=st.session_state["chat_history"],
        )
        st.session_state["chat_history"].append({"role": "user", "content": pregunta_limpia})
        st.session_state["chat_history"].append(
            {
                "role": "assistant",
                "content": _formatear_respuesta_seguimiento(resp),
            }
        )
        st.rerun()


inject_styles()
_render_sidebar()
active_section = render_header()

if active_section == "Inicio":
    render_landing_page()
elif active_section == "Rendimiento":
    _render_rendimiento_section()
elif active_section == "Visión":
    _render_vision_section()
elif active_section == "Asistente y RAG":
    _render_asistente_section()
else:
    render_architecture_section()
