"""Componentes editoriales: header solo texto, hero asimétrico y vistas del sistema."""

import streamlit as st


SECTIONS = ["Inicio", "Rendimiento", "Visión", "Asistente y RAG", "Arquitectura"]


def _navigate_to(section: str) -> None:
    """Actualiza la sección activa en session_state y recarga la vista."""
    st.session_state["active_section"] = section
    st.rerun()


def render_header() -> str:
    """Renderiza el header superior de enlaces solo texto y devuelve la sección activa."""
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "Inicio"

    active = st.session_state["active_section"]
    cols = st.columns([2.4, 0.65, 1.0, 0.72, 1.35, 1.05])

    with cols[0]:
        st.markdown('<div class="agro-brand">AgroHass Intelligence</div>', unsafe_allow_html=True)

    for idx, section in enumerate(SECTIONS, start=1):
        with cols[idx]:
            btn_type = "primary" if active == section else "secondary"
            if st.button(section, key=f"nav_{section}", type=btn_type):
                if active != section:
                    _navigate_to(section)

    st.markdown('<hr class="agro-header-divider">', unsafe_allow_html=True)
    return st.session_state["active_section"]


def render_parcel_signature(parcela: str = "P-01", campana: str = "2026-II") -> None:
    """Renderiza el distintivo de firma de parcela en tipografía monoespaciada."""
    st.markdown(
        f'<span class="agro-sig-id"><span class="agro-sig-dot"></span>{parcela} · {campana}</span>',
        unsafe_allow_html=True,
    )


def render_trace_strip(nodes: list[str]) -> None:
    """Renderiza la secuencia ejecutada de LangGraph como tira horizontal limpia."""
    if not nodes:
        return
    parts = []
    for i, node in enumerate(nodes):
        if i > 0:
            parts.append('<span class="agro-trace-arrow">→</span>')
        parts.append(f'<span class="agro-trace-node">{node}</span>')
    st.markdown(f'<div class="agro-trace-strip">{"".join(parts)}</div>', unsafe_allow_html=True)


def render_latency_pill(duracion_ms: float | None) -> None:
    """Renderiza la latencia medida de ejecución en tipografía monoespaciada."""
    if duracion_ms is None:
        return
    st.markdown(
        f'<div class="agro-latency-pill">'
        f'<span class="agro-latency-label">Latencia LangGraph</span>'
        f'<span>{float(duracion_ms):.1f} ms</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _render_module_item(index: str, title: str, body: str) -> None:
    """Renderiza un bloque modular sobrio dentro del grid 2x2."""
    st.markdown(
        f"""
        <div class="agro-module-item">
            <div class="agro-mono-index">{index}</div>
            <h3 class="agro-module-title">{title}</h3>
            <p class="agro-module-body">{body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_scenario_card(index: str, title: str, body: str) -> None:
    """Renderiza una tarjeta de escenario de feria con borde fino."""
    st.markdown(
        f"""
        <div class="agro-scenario-card">
            <div class="agro-mono-index">{index}</div>
            <h3 class="agro-scenario-title">{title}</h3>
            <p class="agro-scenario-body">{body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing_page() -> None:
    """Renderiza la Landing Page con hero asimétrico, vista previa de ficha y escenarios."""
    left_col, right_col = st.columns([1.15, 1.0], gap="large")

    with left_col:
        st.markdown(
            """
            <div class="agro-hero-copy">
                <div class="agro-kicker">Sistemas Inteligentes · UNT 2026-II</div>
                <h1 class="agro-hero-title">
                    Pronóstico de rendimiento y evaluación visual para palta Hass
                </h1>
                <p class="agro-hero-lead">
                    Integra historial de parcelas, análisis foliar preliminar, manuales técnicos
                    citados con Gemini y orquestación verificable en LangGraph y n8n para priorizar
                    inspecciones de campo.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        cta_cols = st.columns([1, 1])
        with cta_cols[0]:
            if st.button("Estimar rendimiento", key="hero_cta_1", type="primary"):
                _navigate_to("Rendimiento")
        with cta_cols[1]:
            if st.button("Abrir asistente", key="hero_cta_2", type="secondary"):
                _navigate_to("Asistente y RAG")

    with right_col:
        st.markdown(
            """
            <div class="agro-sheet">
                <div class="agro-sheet-header">
                    <span class="agro-sig-id"><span class="agro-sig-dot"></span>016-47000-01 · 2026-II</span>
                    <span class="agro-sheet-meta">Ficha de campaña</span>
                </div>
                <div class="agro-sheet-kpi-label">Rendimiento proyectado</div>
                <div class="agro-sheet-figure">16.96 t/ha</div>
                <div class="agro-sheet-compare">± 4.23 t/ha MAE · RandomForestRegressor (SENASA)</div>
                <hr class="agro-sheet-divider">
                <div class="agro-sheet-row">
                    <span class="agro-sheet-label">Hallazgo visual</span>
                    <span class="agro-sheet-val">Mancha visible · 87%</span>
                </div>
                <div class="agro-sheet-track">
                    <div class="agro-sheet-bar" style="width: 87%;"></div>
                </div>
                <div class="agro-sheet-cite">
                    <strong>inia_pe_cosecha_hass_2011.pdf · p. 12</strong>
                    Ante manchas foliares visibles, realizar inspección presencial por lotes muestreados antes de definir medidas de manejo.
                </div>
                <div class="agro-sheet-footer">
                    Control humano: pendiente de revisión agronómica
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="agro-section-label">Arquitectura modular</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Cómo colaboran los cuatro módulos</h2>', unsafe_allow_html=True)

    modulos = [
        (
            "01 · Regresión tabular",
            "Predicción de rendimiento (ML)",
            "Estima toneladas por hectárea para la campaña siguiente mediante validación temporal por parcela y control de MAE.",
        ),
        (
            "02 · Visión computacional",
            "Evaluación visual preliminar (CV)",
            "Clasifica hojas y frutos en sana, mancha visible o daño mecánico y descarta capturas no evaluables.",
        ),
        (
            "03 · Recuperación documental",
            "Conocimiento verificable (RAG)",
            "Consulta manuales agronómicos indexados con citas por documento y página sintetizadas con Gemini.",
        ),
        (
            "04 · Orquestación y alertas",
            "LangGraph y Webhook n8n",
            "Ejecuta siete nodos con estado tipado, parada por incertidumbre, aprobación humana y registro en n8n.",
        ),
    ]

    row1 = st.columns(2, gap="medium")
    with row1[0]:
        _render_module_item(*modulos[0])
    with row1[1]:
        _render_module_item(*modulos[1])

    row2 = st.columns(2, gap="medium")
    with row2[0]:
        _render_module_item(*modulos[2])
    with row2[1]:
        _render_module_item(*modulos[3])

    st.markdown('<div class="agro-section-label">Demostración de feria</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Escenarios de feria</h2>', unsafe_allow_html=True)

    escenarios = [
        (
            "Escenario 01",
            "Estimación de parcela",
            "Valida variables de campaña y estima el rendimiento en t/ha con su intervalo",
            "Abrir rendimiento",
            "Rendimiento",
        ),
        (
            "Escenario 02",
            "Inspección visual foliar",
            "Evalúa fotografías de cultivo con nivel de confianza y casos no evaluables",
            "Abrir visión",
            "Visión",
        ),
        (
            "Escenario 03",
            "Plan y ficha de campaña",
            "Orquesta citas RAG, aprobación del especialista y envío al Webhook de n8n",
            "Abrir asistente",
            "Asistente y RAG",
        ),
    ]
    e_cols = st.columns(3, gap="medium")
    for col, (idx, title, body, btn_label, target) in zip(e_cols, escenarios):
        with col:
            _render_scenario_card(idx, title, body)
            if st.button(btn_label, key=f"jump_{target}", type="secondary"):
                _navigate_to(target)

    st.markdown(
        """
        <div class="agro-ethics-bar">
            <strong>Alcance y control agronómico:</strong> AgroHass Intelligence emite alertas
            preliminares y recomendaciones de monitoreo con respaldo documental. No atribuye
            etiología definitiva a manchas foliares ni prescribe tratamientos fitosanitarios; toda
            intervención requiere aprobación expresa del especialista.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_architecture_section() -> None:
    """Muestra el pipeline de LangGraph, el enlace con n8n y la división del equipo."""
    st.markdown('<div class="agro-section-label">Diseño del sistema</div>', unsafe_allow_html=True)
    st.markdown(
        '<h2 class="agro-section-heading">Orquestación LangGraph y flujo operativo en n8n</h2>',
        unsafe_allow_html=True,
    )

    render_trace_strip(
        [
            "validar_entrada",
            "estimar_rendimiento",
            "analizar_imagen",
            "recuperar_documentos",
            "sintetizar_alerta",
            "revision_profesional",
            "registrar_reporte",
        ]
    )

    c1, c2 = st.columns([1.2, 1.0], gap="medium")
    with c1:
        _render_module_item(
            "Pipeline agéntico",
            "Grafo de siete nodos con control humano",
            "Valida entradas con Pydantic, ejecuta herramientas reales de ML, visión y RAG, "
            "evalúa incertidumbre con Gemini y detiene el flujo en revisión profesional hasta "
            "contar con aprobación expresa del agrónomo.",
        )
    with c2:
        _render_module_item(
            "Automatización externa",
            "Webhook n8n sobre Tailscale HTTPS",
            "Registra la ficha aprobada en Google Sheets y dispara alertas por Telegram "
            "con timeout de 5 s y respaldo local offline.",
        )

    st.markdown('<div class="agro-section-label">Organización del equipo</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="agro-section-heading">Responsabilidades por módulo</h2>', unsafe_allow_html=True)

    equipo = [
        (
            "Integrante 01 · feat/agent-ui",
            "LangGraph, interfaz y pruebas",
            "Grafo de siete nodos, síntesis con Gemini, interfaz Streamlit, pruebas de integración y respaldo offline.",
        ),
        (
            "Integrante 02 · feat/ml-n8n",
            "Datos tabulares, ML y n8n",
            "Limpieza de campaña, división temporal sin fuga, modelos sklearn y automatización en n8n.",
        ),
        (
            "Integrante 03 · feat/vision",
            "Visión computacional",
            "Auditoría y partición de imágenes por parcela y día, transfer learning, macro-F1 y casos no evaluables.",
        ),
        (
            "Integrante 04 · feat/rag",
            "Corpus documental y RAG",
            "Indexación de manuales técnicos con citas por página, LangChain y evaluación de al menos 20 consultas.",
        ),
    ]

    r1 = st.columns(2, gap="medium")
    with r1[0]:
        _render_module_item(*equipo[0])
    with r1[1]:
        _render_module_item(*equipo[1])

    r2 = st.columns(2, gap="medium")
    with r2[0]:
        _render_module_item(*equipo[2])
    with r2[1]:
        _render_module_item(*equipo[3])
