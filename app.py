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
    render_parcel_signature(
        parcela=str(actual.get("parcela", "P-01")),
        campana=str(actual.get("campana", "2026-II")),
    )
    st.markdown('<div class="agro-section-label">Escenario 1 · Regresión tabular</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Pronóstico de rendimiento por parcela</h2>', unsafe_allow_html=True)

    preset_cols = st.columns(len(_PRESETS_PARCELAS), gap="small")
    for idx, (col, (etiqueta, preset)) in enumerate(zip(preset_cols, _PRESETS_PARCELAS)):
        with col:
            if st.button(etiqueta, key=f"preset_parcela_{idx}", type="secondary"):
                st.session_state["datos_parcela"] = preset.copy()
                _sync_parcel_widget_keys(preset, overwrite=True)
                st.rerun()

    _sync_parcel_widget_keys(actual)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        parcela = st.text_input(
            "ID de parcela",
            key="inp_parcela",
            help=(
                "Usa un código SENASA de Ica (ej. 016-47000-01) para consultar su provincia, "
                "altitud y coordenadas reales; otros códigos imputan la ubicación automáticamente."
            ),
        )
        campana = st.text_input("Campaña", key="inp_campana")
        edad = st.number_input(
            "Edad del cultivo (años)",
            min_value=0.0,
            max_value=80.0,
            key="inp_edad",
        )
        area = st.number_input(
            "Área (ha)",
            min_value=0.0,
            max_value=5000.0,
            key="inp_area",
        )
        fertilizacion = st.text_input("Esquema de fertilización", key="inp_fertilizacion")
    with col2:
        temp = st.number_input(
            "Temperatura media (°C)",
            min_value=-5.0,
            max_value=50.0,
            key="inp_temp",
        )
        precip = st.number_input(
            "Precipitación (mm)",
            min_value=0.0,
            max_value=10000.0,
            key="inp_precip",
        )
        riego = st.selectbox("Tipo de riego", _OPCIONES_RIEGO, key="inp_riego")
        rend_previo = st.number_input(
            "Rendimiento previo (t/ha)",
            min_value=0.0,
            max_value=60.0,
            key="inp_rend_previo",
        )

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

    if st.button("Estimar rendimiento de parcela", type="primary"):
        try:
            validado = ParcelaInput(**datos_parcela)
            pred = predecir_rendimiento(validado.model_dump())
            m1, m2, m3 = st.columns(3, gap="medium")
            m1.metric("Rendimiento estimado", f"{pred['rendimiento_estimado_t_ha']:.2f} t/ha")
            m2.metric("Error esperado (MAE)", f"± {pred['error_esperado_mae']:.2f} t/ha")
            m3.metric(
                "Intervalo esperado",
                f"{pred['intervalo'][0]:.2f} - {pred['intervalo'][1]:.2f} t/ha",
            )
            render_yield_interval_card(pred)
            st.caption(f"Modelo utilizado: {pred['modelo_usado']}")
        except ValidationError as exc:
            st.error(f"Error de validación en los datos de la parcela: {exc}")


def _render_vision_section() -> None:
    """Escenario 2: evaluación visual preliminar de hojas y frutos."""
    actual = st.session_state["datos_parcela"]
    render_parcel_signature(
        parcela=str(actual.get("parcela", "P-01")),
        campana=str(actual.get("campana", "2026-II")),
    )
    st.markdown('<div class="agro-section-label">Escenario 2 · Visión computacional</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Evaluación visual preliminar de cultivo</h2>', unsafe_allow_html=True)

    archivo_imagen = st.file_uploader("Subir fotografía (JPG/PNG)", type=["jpg", "jpeg", "png"])
    ruta_temporal = st.session_state.get("ruta_imagen", "demo_hoja.jpg")

    if archivo_imagen is not None:
        st.image(archivo_imagen, caption="Imagen cargada", width=340)
        tmp = Path(tempfile.gettempdir()) / archivo_imagen.name
        tmp.write_bytes(archivo_imagen.getvalue())
        ruta_temporal = str(tmp)
    st.session_state["ruta_imagen"] = ruta_temporal

    if st.button("Analizar imagen ahora", type="primary"):
        vis = analizar_imagen_cultivo(ruta_temporal)
        render_vision_diagnosis_panel(vis)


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

    st.success(
        f"Flujo completado (LLM: {estado.get('modo_llm', 'N/A')} · Latencia: {latencia_txt})"
    )
    render_latency_pill(duracion_ms)

    if estado.get("requiere_aprobacion_humana") and not aprobado_especialista:
        st.warning(
            "Control humano activo: el flujo se detuvo en revision_profesional "
            "esperando aprobación del especialista"
        )

    st.markdown("### Trazas de LangGraph")
    render_trace_strip(estado.get("traza_nodos") or [])

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        st.write("**Herramientas invocadas:**", estado.get("herramientas_invocadas") or [])
        st.write("**Incertidumbre:**", estado.get("incertidumbre"))
        st.write("**Latencia medida:**", latencia_txt)
        st.markdown("### Estado Webhook n8n")
        estado_n8n = estado.get("estado_n8n") or {}
        render_n8n_status_card(estado_n8n)
        with st.expander("Ver detalle técnico n8n (JSON)"):
            st.json(estado_n8n)

    with col_b:
        st.markdown("### Citas documentales (RAG)")
        rag = estado.get("rag") or {}
        if rag.get("modo") == "demo_provisional":
            st.info("RAG en modo demo provisional: los fragmentos mostrados no tienen valor documental")
        if rag.get("hay_respaldo") and rag.get("fragmentos"):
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
    render_parcel_signature(
        parcela=str(actual.get("parcela", "P-01")),
        campana=str(actual.get("campana", "2026-II")),
    )
    st.markdown('<div class="agro-section-label">Escenario 3 · LangGraph, RAG y n8n</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Asistente agronómico y ficha de campaña</h2>', unsafe_allow_html=True)

    col_ctl1, col_ctl2 = st.columns(2)
    with col_ctl1:
        aprobado_especialista = st.checkbox(
            "Aprobación expresa del especialista (Human-in-the-Loop)",
            value=False,
        )
    with col_ctl2:
        enviar_n8n = st.checkbox("Enviar ficha al Webhook de n8n", value=False)

    consulta = st.text_input(
        "Consulta para el asistente / plan de inspección",
        value="¿Qué inspección adicional corresponde ante manchas foliares observadas?",
    )

    if st.button("Ejecutar análisis integrado (LangGraph)", type="primary"):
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
                {
                    "role": "assistant",
                    "content": ficha.get("recomendacion_de_monitoreo", ""),
                }
            )

    ultimo_estado = st.session_state.get("ultimo_estado")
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
            placeholder="Ej. ¿Qué fuentes respaldan el muestreo foliar o qué datos faltan?",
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
