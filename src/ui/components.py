"""Componentes visuales reutilizables: header solo texto, landing page y arquitectura."""

import streamlit as st


SECTIONS = ["Inicio", "Rendimiento", "Visión", "Asistente y RAG", "Arquitectura"]


def _navigate_to(section: str) -> None:
    """Actualiza la sección activa en session_state y recarga la vista."""
    st.session_state["active_section"] = section
    st.rerun()


def render_header() -> str:
    """Renderiza la barra superior de navegación solo texto y devuelve la sección activa."""
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "Inicio"

    active = st.session_state["active_section"]
    cols = st.columns([2.6, 0.75, 1.1, 0.8, 1.5, 1.2])

    with cols[0]:
        st.markdown(
            '<div class="agro-brand">AgroHass <span class="agro-brand-accent">Intelligence</span></div>',
            unsafe_allow_html=True,
        )

    for idx, section in enumerate(SECTIONS, start=1):
        with cols[idx]:
            btn_type = "primary" if active == section else "secondary"
            if st.button(section, key=f"nav_{section}", type=btn_type):
                if active != section:
                    _navigate_to(section)

    st.markdown('<hr class="agro-header-divider">', unsafe_allow_html=True)
    return st.session_state["active_section"]


def _render_card(tag: str, title: str, body: str) -> None:
    """Renderiza una tarjeta editorial uniforme."""
    st.markdown(
        f"""
        <div class="agro-card">
            <div class="agro-card-tag">{tag}</div>
            <div class="agro-card-title">{title}</div>
            <div class="agro-card-body">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing_page() -> None:
    """Renderiza la Landing Page principal con visión general y acceso a escenarios."""
    st.markdown(
        """
        <div class="agro-hero">
            <div class="agro-kicker">SISTEMAS INTELIGENTES · UNT 2026-II · GRUPO 01</div>
            <h1 class="agro-hero-title">
                Pronóstico de rendimiento y evaluación visual para palta Hass
            </h1>
            <p class="agro-hero-lead">
                Plataforma multimodal que integra historial agronómico de parcelas,
                análisis preliminar de imágenes foliares, manuales técnicos verificables
                con Gemini + RAG y orquestación auditable en LangGraph y n8n para priorizar
                inspecciones de campo.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, _ = st.columns([1.3, 1.4, 3.3])
    with cta1:
        if st.button("Explorar Escenario 1", key="hero_cta_1", type="primary"):
            _navigate_to("Rendimiento")
    with cta2:
        if st.button("Ir al Asistente y RAG", key="hero_cta_2", type="secondary"):
            _navigate_to("Asistente y RAG")

    st.markdown('<div class="agro-section-label">ARQUITECTURA MODULAR</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Cuatro componentes integrados</h2>', unsafe_allow_html=True)

    m_cols = st.columns(4)
    modulos = [
        (
            "Módulo 01 · Tabular ML",
            "Predicción Tabular (ML)",
            "Estimación de rendimiento (t/ha) para la campaña siguiente mediante validación temporal por parcela y control de MAE.",
        ),
        (
            "Módulo 02 · Visión CV",
            "Evaluación Visual (CV)",
            "Clasificación preliminar de hojas y frutos (sana, mancha visible, daño mecánico) con detección de imágenes no evaluables.",
        ),
        (
            "Módulo 03 · Conocimiento",
            "Conocimiento Verificable (RAG)",
            "Recuperación de manuales técnicos de palta Hass con citas exactas por documento y página sintetizadas con Gemini.",
        ),
        (
            "Módulo 04 · Orquestación",
            "Orquestación LangGraph + n8n",
            "Grafo de 7 nodos con trazas observables, parada por incertidumbre, aprobación del especialista y alertas por Webhook.",
        ),
    ]
    for col, (tag, title, body) in zip(m_cols, modulos):
        with col:
            _render_card(tag, title, body)

    st.markdown('<div class="agro-section-label">DEMOSTRACIÓN DE FERIA</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Escenarios interactivos del sistema</h2>', unsafe_allow_html=True)

    e_cols = st.columns(3)
    escenarios = [
        (
            "Escenario 1",
            "Estimación de parcela",
            "Valida variables agronómicas de campaña y estima rendimiento en t/ha junto con su intervalo histórico.",
            "Abrir Rendimiento",
            "Rendimiento",
        ),
        (
            "Escenario 2",
            "Inspección visual de hoja",
            "Evalúa fotografías de cultivo, reporta categoría con nivel de confianza y marca limitaciones ante casos dudosos.",
            "Abrir Visión",
            "Visión",
        ),
        (
            "Escenario 3",
            "Plan de inspección y ficha",
            "Ejecuta el grafo completo de LangGraph con citas RAG, aprobación humana, traza por nodo y envío a n8n.",
            "Abrir Asistente y RAG",
            "Asistente y RAG",
        ),
    ]
    for col, (tag, title, body, btn_label, target) in zip(e_cols, escenarios):
        with col:
            _render_card(tag, title, body)
            if st.button(btn_label, key=f"jump_{target}", type="secondary"):
                _navigate_to(target)

    st.markdown(
        """
        <div class="agro-ethics-bar">
            <strong>Alcance y control agronómico obligatorio:</strong> AgroHass Intelligence
            ofrece alertas preliminares y recomendaciones de monitoreo fundamentadas en manuales.
            No atribuye etiología definitiva a manchas foliares ni prescribe tratamientos
            fitosanitarios; toda intervención requiere aprobación expresa del especialista.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_architecture_section() -> None:
    """Muestra la arquitectura integrada de LangGraph + n8n y división del equipo."""
    st.markdown('<div class="agro-section-label">DISEÑO DEL SISTEMA</div>', unsafe_allow_html=True)
    st.markdown(
        '<h2 class="agro-section-heading">Flujo LangGraph de 7 nodos e integración n8n</h2>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        _render_card(
            "Secuencia en LangGraph",
            "Grafo con estado tipado y control humano",
            "1. validar_entrada (Pydantic) → 2. estimar_rendimiento (ML) → "
            "3. analizar_imagen (CV) → 4. recuperar_documentos (RAG) → "
            "5. sintetizar_alerta (Gemini / fallback) → "
            "6. revision_profesional (Human-in-the-Loop) o 7. registrar_reporte (Webhook n8n).",
        )
    with c2:
        _render_card(
            "Automatización operativa",
            "Webhook n8n sobre Tailscale HTTPS",
            "Cuando el especialista aprueba o la ficha no requiere intervención crítica, "
            "LangGraph envía el payload JSON a n8n con timeout de 5 s y fallback local "
            "offline para mantener disponibilidad en feria.",
        )

    st.markdown('<div class="agro-section-label">ORGANIZACIÓN DEL EQUIPO</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Responsabilidades por módulo (4 integrantes)</h2>', unsafe_allow_html=True)

    team_cols = st.columns(4)
    equipo = [
        ("Integrante 1 · feat/agent-ui", "LangGraph + UI + QA", "Grafo de 7 nodos, integración Gemini, interfaz Streamlit, pruebas de sistema y fallback offline."),
        ("Integrante 2 · feat/ml-n8n", "Datos + ML + n8n", "Dataset tabular, split temporal por campaña, modelos sklearn y flujo Webhook en n8n."),
        ("Integrante 3 · feat/vision", "Visión Computacional", "Dataset etiquetado sin fuga por parcela/día, transfer learning, macro-F1 y casos no evaluables."),
        ("Integrante 4 · feat/rag", "RAG + LLM + Corpus", "PDFs técnicos verificables, índice vectorial con páginas y evaluación de ≥20 preguntas."),
    ]
    for col, (tag, title, body) in zip(team_cols, equipo):
        with col:
            _render_card(tag, title, body)
