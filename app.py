"""Aplicación Streamlit integrada para los 3 escenarios de feria de AgroHass Intelligence."""

import json
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError
import streamlit as st

from configs import settings
from src.agents.graph import ejecutar_agente
from src.agents.llm import has_valid_api_key
from src.ml.predict import predecir_rendimiento
from src.schemas import ParcelaInput
from src.vision.predict import analizar_imagen_cultivo


st.set_page_config(page_title="AgroHass Intelligence", layout="wide")
st.title("AgroHass Intelligence")
st.caption("Sistema multimodal para pronóstico de rendimiento y evaluación visual de palta Hass")

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []


def _formatear_reporte_markdown(estado: dict[str, Any]) -> str:
    """Construye un reporte legible en Markdown a partir del estado final de LangGraph."""
    ficha = estado.get("ficha_final") or {}
    fuentes = ficha.get("fuentes") or []
    fuentes_txt = "\n".join(f"- {f}" for f in fuentes) if fuentes else "- Sin respaldo documental"
    traza = " -> ".join(estado.get("traza_nodos") or [])
    tools = ", ".join(estado.get("herramientas_invocadas") or [])

    return (
        f"# Ficha de Campaña — Parcela {ficha.get('parcela', 'N/A')}\n\n"
        f"- **Rendimiento estimado:** {ficha.get('rendimiento_estimado_t_ha', 0.0)} t/ha\n"
        f"- **Hallazgo visual:** {ficha.get('hallazgo_visual', 'N/A')}\n"
        f"- **Incertidumbre:** {estado.get('incertidumbre', 'N/A')}\n"
        f"- **Requiere aprobación humana:** {estado.get('requiere_aprobacion_humana', True)}\n"
        f"- **Modo LLM:** {estado.get('modo_llm', 'N/A')}\n\n"
        f"## Recomendación de monitoreo\n"
        f"{ficha.get('recomendacion_de_monitoreo', '')}\n\n"
        f"## Fuentes documentales (RAG)\n{fuentes_txt}\n\n"
        f"## Trazabilidad LangGraph\n"
        f"- **Nodos ejecutados:** {traza}\n"
        f"- **Herramientas invocadas:** {tools}\n"
    )


with st.sidebar:
    st.header("Configuración e IA")
    modelo_activo = (
        settings.GEMINI_MODEL if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_MODEL
    )
    clave_ok = has_valid_api_key(settings.LLM_PROVIDER)
    st.write(f"**Proveedor LLM:** `{settings.LLM_PROVIDER}`")
    st.write(f"**Modelo:** `{modelo_activo}`")
    st.write(f"**API Key detectada:** {'Sí' if clave_ok else 'No (usará fallback local)'}")
    st.info(f"DEMO_MODE: {'Activo' if settings.DEMO_MODE else 'Producción'}")
    st.warning(
        "Advertencia ética: las alertas visuales son preliminares; no "
        "constituyen diagnóstico etiológico ni prescripción fitosanitaria."
    )


tab_esc1, tab_esc2, tab_esc3 = st.tabs(
    [
        "Escenario 1: Rendimiento de parcela",
        "Escenario 2: Evaluación visual",
        "Escenario 3: Asistente, RAG y Ficha n8n",
    ]
)

with tab_esc1:
    st.subheader("Datos tabulares de parcela")
    col1, col2 = st.columns(2)
    with col1:
        parcela = st.text_input("ID de parcela", value="P-01")
        campana = st.text_input("Campaña", value="2026-II")
        edad = st.number_input("Edad del cultivo (años)", min_value=0.0, max_value=80.0, value=6.0)
        area = st.number_input("Área (ha)", min_value=0.0, max_value=5000.0, value=4.5)
        fertilizacion = st.text_input("Esquema de fertilización", value="NPK estándar")
    with col2:
        temp = st.number_input("Temperatura media (°C)", min_value=-5.0, max_value=50.0, value=21.5)
        precip = st.number_input("Precipitación (mm)", min_value=0.0, max_value=10000.0, value=120.0)
        riego = st.selectbox("Tipo de riego", ["Goteo", "Gravedad", "Aspersión"])
        rend_previo = st.number_input(
            "Rendimiento previo (t/ha)", min_value=0.0, max_value=60.0, value=14.8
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

    if st.button("Estimar rendimiento de parcela"):
        try:
            validado = ParcelaInput(**datos_parcela)
            pred = predecir_rendimiento(validado.model_dump())
            m1, m2, m3 = st.columns(3)
            m1.metric("Rendimiento estimado", f"{pred['rendimiento_estimado_t_ha']:.2f} t/ha")
            m2.metric("Error esperado (MAE)", f"± {pred['error_esperado_mae']:.2f} t/ha")
            m3.metric("Intervalo esperado", f"{pred['intervalo'][0]} - {pred['intervalo'][1]} t/ha")
            st.caption(f"Modelo utilizado: {pred['modelo_usado']}")
        except ValidationError as exc:
            st.error(f"Error de validación en los datos de la parcela: {exc}")

with tab_esc2:
    st.subheader("Carga de imagen de hoja o fruto")
    archivo_imagen = st.file_uploader("Subir fotografía (JPG/PNG)", type=["jpg", "jpeg", "png"])
    ruta_temporal = st.session_state.get("ruta_imagen", "demo_hoja.jpg")

    if archivo_imagen is not None:
        st.image(archivo_imagen, caption="Imagen cargada", width=320)
        tmp = Path(tempfile.gettempdir()) / archivo_imagen.name
        tmp.write_bytes(archivo_imagen.getvalue())
        ruta_temporal = str(tmp)
    st.session_state["ruta_imagen"] = ruta_temporal

    if st.button("Analizar imagen ahora"):
        vis = analizar_imagen_cultivo(ruta_temporal)
        c1, c2 = st.columns(2)
        c1.metric("Categoría detectada", vis["clase"])
        c2.metric("Evaluable", "Sí" if vis["es_evaluable"] else "No (reintentar captura)")
        st.write(f"**Confianza:** {vis['confianza']:.0%}")
        st.progress(min(max(float(vis["confianza"]), 0.0), 1.0))
        st.warning(vis["advertencia"])

with tab_esc3:
    st.subheader("Asistente agronómico con LangGraph, RAG y n8n")

    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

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

    if st.button("Ejecutar análisis integrado (LangGraph)"):
        estado = ejecutar_agente(
            datos_parcela=st.session_state.get("datos_parcela", {}),
            ruta_imagen=st.session_state.get("ruta_imagen", "demo_hoja.jpg"),
            consulta_usuario=consulta,
            aprobado_por_especialista=aprobado_especialista,
            enviar_a_n8n=enviar_n8n,
        )

        if estado.get("errores"):
            st.error("Se detectaron errores en la ejecución:")
            for err in estado["errores"]:
                st.write(f"- {err}")
        else:
            ficha = estado.get("ficha_final") or {}
            st.session_state["chat_history"].append({"role": "user", "content": consulta})
            st.session_state["chat_history"].append(
                {
                    "role": "assistant",
                    "content": ficha.get("recomendacion_de_monitoreo", ""),
                }
            )

            st.success(f"Flujo completado (LLM: {estado.get('modo_llm', 'N/A')})")
            if estado.get("requiere_aprobacion_humana") and not aprobado_especialista:
                st.warning(
                    "Control humano activo: el flujo se detuvo en `revision_profesional` "
                    "esperando aprobación del especialista."
                )

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("### Trazas de LangGraph")
                st.write("**Nodos ejecutados:**", " → ".join(estado.get("traza_nodos") or []))
                st.write("**Herramientas invocadas:**", estado.get("herramientas_invocadas") or [])
                st.write("**Incertidumbre:**", estado.get("incertidumbre"))
                st.markdown("### Estado Webhook n8n")
                st.json(estado.get("estado_n8n") or {})

            with col_b:
                st.markdown("### Citas documentales (RAG)")
                rag = estado.get("rag") or {}
                if rag.get("hay_respaldo") and rag.get("fragmentos"):
                    for frag in rag["fragmentos"]:
                        st.info(
                            f"**{frag['documento']} (pág. {frag['pagina']}):** {frag['texto']}"
                        )
                else:
                    st.warning("Sin respaldo documental pertinente en el corpus.")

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
