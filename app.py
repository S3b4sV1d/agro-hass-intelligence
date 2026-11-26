"""Punto de entrada principal de Streamlit para AgroHass Intelligence."""

import tempfile
from pathlib import Path

import streamlit as st

from configs.settings import DEMO_MODE
from src.agents.graph import ejecutar_flujo_demo, generar_ficha_parcela


st.set_page_config(page_title="AgroHass Intelligence", layout="wide")
st.title("AgroHass Intelligence")
st.caption("Sistema multimodal para pronóstico de rendimiento y evaluación visual de palta Hass")

with st.sidebar:
    st.header("Estado del sistema")
    st.info(f"DEMO_MODE: {'Activo' if DEMO_MODE else 'Producción'}")
    st.markdown(
        "**Advertencia ética:** Las alertas visuales son preliminares; no "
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
        area = st.number_input("Área (ha)", min_value=0.1, max_value=5000.0, value=4.5)
    with col2:
        temp = st.number_input("Temperatura media (°C)", min_value=-5.0, max_value=50.0, value=21.5)
        precip = st.number_input("Precipitación (mm)", min_value=0.0, max_value=10000.0, value=120.0)
        riego = st.selectbox("Tipo de riego", ["Goteo", "Gravedad", "Aspersión"])
        rend_previo = st.number_input("Rendimiento previo (t/ha)", min_value=0.0, max_value=60.0, value=14.8)

    datos_parcela = {
        "parcela": parcela,
        "campana": campana,
        "variedad": "Hass",
        "edad_cultivo_anios": edad,
        "area_ha": area,
        "temperatura_media_c": temp,
        "precipitacion_mm": precip,
        "riego": riego,
        "fertilizacion": "NPK estándar",
        "rendimiento_previo_t_ha": rend_previo,
    }
    st.session_state["datos_parcela"] = datos_parcela

with tab_esc2:
    st.subheader("Carga de imagen de hoja o fruto")
    archivo_imagen = st.file_uploader("Subir fotografía (JPG/PNG)", type=["jpg", "jpeg", "png"])
    ruta_temporal = "demo_hoja.jpg"
    if archivo_imagen is not None:
        st.image(archivo_imagen, caption="Imagen cargada", width=320)
        tmp = Path(tempfile.gettempdir()) / archivo_imagen.name
        tmp.write_bytes(archivo_imagen.getvalue())
        ruta_temporal = str(tmp)
    st.session_state["ruta_imagen"] = ruta_temporal

with tab_esc3:
    st.subheader("Consulta agronómica, trazas LangGraph y envío a n8n")
    consulta = st.text_input(
        "Consulta para el asistente / RAG",
        value="¿Qué inspección adicional corresponde ante manchas foliares observadas?",
    )
    enviar_n8n = st.checkbox("Enviar ficha al Webhook de n8n", value=False)

    if st.button("Ejecutar análisis integrado"):
        estado = ejecutar_flujo_demo(
            datos_parcela=st.session_state.get("datos_parcela", {}),
            ruta_imagen=st.session_state.get("ruta_imagen", "demo_hoja.jpg"),
            consulta_usuario=consulta,
        )
        resultado_ficha = generar_ficha_parcela(
            prediccion=estado["prediccion"],
            hallazgo_visual=estado["hallazgo_visual"],
            rag=estado["rag"],
            recomendacion_de_monitoreo=estado["recomendacion_de_monitoreo"],
            enviar_a_n8n=enviar_n8n,
        )

        st.success("Análisis ejecutado.")
        st.json({"traza_nodos": estado["traza_nodos"], **resultado_ficha})
