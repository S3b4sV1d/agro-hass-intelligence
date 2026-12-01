"""Componentes editoriales y visuales SVG/CSS para AgroHass Intelligence."""

import base64
import functools
import html
from pathlib import Path
from typing import Any

import streamlit as st


SECTIONS = ["Inicio", "Rendimiento", "Visión", "Asistente y RAG", "Arquitectura"]

_HERO_ASSET_PATH = Path(__file__).resolve().parent / "assets" / "hero_valle.jpg"
_VISION_SAMPLE_PATH = Path(__file__).resolve().parent / "assets" / "vision_hoja_muestra.png"

_BRAND_LEAF_SVG = (
    '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M12 2.5C7.6 5.4 5 10.1 5 14.3C5 18.2 8.1 21.3 12 21.3C15.9 21.3 19 18.2 19 14.3'
    'C19 10.1 16.4 5.4 12 2.5Z" fill="#6E7F2E" fill-opacity="0.16" '
    'stroke="#5B3A22" stroke-width="1.5" stroke-linejoin="round"/>'
    '<circle cx="12" cy="14.2" r="2.7" fill="#6E7F2E" fill-opacity="0.35" '
    'stroke="#5B3A22" stroke-width="1.3"/>'
    '<path d="M12 5.2V11.2" stroke="#6E7F2E" stroke-width="1.4" stroke-linecap="round"/>'
    '</svg>'
)

_BRAND_LEAF_HERO_SVG = (
    '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M12 2.5C7.6 5.4 5 10.1 5 14.3C5 18.2 8.1 21.3 12 21.3C15.9 21.3 19 18.2 19 14.3'
    'C19 10.1 16.4 5.4 12 2.5Z" fill="#8EA33D" fill-opacity="0.42" '
    'stroke="#E9DCC3" stroke-width="1.5" stroke-linejoin="round"/>'
    '<circle cx="12" cy="14.2" r="2.7" fill="#D6B882" fill-opacity="0.55" '
    'stroke="#FAF5EA" stroke-width="1.2"/>'
    '<path d="M12 5.2V11.2" stroke="#FAF5EA" stroke-width="1.4" stroke-linecap="round"/>'
    '</svg>'
)

_HERO_CONTOURS_SVG = (
    '<svg class="agro-cinema-contours" viewBox="0 0 340 460" fill="none" '
    'preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M-20 35 C 75 20, 115 95, 195 72 C 255 55, 290 10, 335 28" '
    'stroke="#E9DCC3" stroke-opacity="0.14" stroke-width="1.1"/>'
    '<path d="M-20 75 C 65 55, 130 135, 205 110 C 260 92, 295 45, 340 62" '
    'stroke="#E9DCC3" stroke-opacity="0.12" stroke-width="1"/>'
    '<path d="M-20 120 C 55 100, 125 180, 210 155 C 265 138, 295 92, 340 105" '
    'stroke="#D6B882" stroke-opacity="0.11" stroke-width="1"/>'
    '<ellipse cx="32" cy="252" rx="46" ry="38" stroke="#E9DCC3" stroke-opacity="0.14" stroke-width="1"/>'
    '<ellipse cx="32" cy="252" rx="28" ry="23" stroke="#E9DCC3" stroke-opacity="0.14" stroke-width="1"/>'
    '<ellipse cx="32" cy="252" rx="12" ry="10" stroke="#D6B882" stroke-opacity="0.16" stroke-width="1"/>'
    '<path d="M-20 325 C 70 305, 135 375, 215 348 C 270 330, 305 290, 340 308" '
    'stroke="#E9DCC3" stroke-opacity="0.12" stroke-width="1"/>'
    '<path d="M-20 375 C 75 352, 145 422, 225 395 C 280 375, 310 340, 340 356" '
    'stroke="#E9DCC3" stroke-opacity="0.11" stroke-width="1"/>'
    '<path d="M-20 420 C 80 400, 150 452, 235 432 C 285 418, 315 385, 340 398" '
    'stroke="#D6B882" stroke-opacity="0.10" stroke-width="1"/>'
    '</svg>'
)


@functools.lru_cache(maxsize=1)
def _get_hero_valle_data_uri() -> str:
    """Codifica en base64 la fotografía del valle para embeberla en CSS sin dependencias externas."""
    if not _HERO_ASSET_PATH.exists():
        return ""
    encoded = base64.b64encode(_HERO_ASSET_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


@functools.lru_cache(maxsize=1)
def _get_vision_sample_data_uri() -> str:
    """Fotografía editorial de muestra para la vista inicial de Visión."""
    encoded = base64.b64encode(_VISION_SAMPLE_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"

_SPECIMEN_SVG = (
    '<svg width="92" height="80" viewBox="0 0 92 80" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M8 16V8H16M76 8H84V16M8 64V72H16M76 72H84V64" '
    'stroke="#5B3A22" stroke-opacity="0.38" stroke-width="1.3" stroke-linecap="round"/>'
    '<path d="M46 11C33 19 25 32 25 44C25 56.5 34.4 66 46 66C57.6 66 67 56.5 67 44'
    'C67 32 59 19 46 11Z" fill="#6E7F2E" fill-opacity="0.18" '
    'stroke="#5B3A22" stroke-width="1.6" stroke-linejoin="round"/>'
    '<ellipse cx="46" cy="46" rx="9.5" ry="11.5" fill="#B07834" fill-opacity="0.22" '
    'stroke="#5B3A22" stroke-width="1.4"/>'
    '<path d="M46 16V33M46 27L37 33M46 31L55 37" '
    'stroke="#6E7F2E" stroke-width="1.25" stroke-linecap="round"/>'
    '<circle cx="57" cy="41" r="2.4" fill="#B07834"/>'
    '</svg>'
)

_MODULE_ICONS = {
    "01": (
        '<svg width="17" height="17" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M3 16.5H17M4.5 13L8 9.2L11.5 11.4L16 5.5" stroke="currentColor" '
        'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="16" cy="5.5" r="1.5" fill="currentColor"/>'
        '</svg>'
    ),
    "02": (
        '<svg width="17" height="17" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="2.8" y="4.5" width="14.4" height="11" rx="2" stroke="currentColor" stroke-width="1.5"/>'
        '<circle cx="10" cy="10" r="3" stroke="currentColor" stroke-width="1.5"/>'
        '<circle cx="14.2" cy="7.2" r="0.9" fill="currentColor"/>'
        '</svg>'
    ),
    "03": (
        '<svg width="17" height="17" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M4.5 3.5H13.5L16.5 6.5V16.5H4.5V3.5Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M7.5 9.5H13.5M7.5 12.5H12" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'
        '</svg>'
    ),
    "04": (
        '<svg width="17" height="17" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="4.5" cy="10" r="2.2" stroke="currentColor" stroke-width="1.5"/>'
        '<circle cx="15.5" cy="5.5" r="2.2" stroke="currentColor" stroke-width="1.5"/>'
        '<circle cx="15.5" cy="14.5" r="2.2" stroke="currentColor" stroke-width="1.5"/>'
        '<path d="M6.7 9.2L13.3 6.2M6.7 10.8L13.3 13.8" stroke="currentColor" stroke-width="1.4"/>'
        '</svg>'
    ),
}


def _render_html(markup: str) -> None:
    """Normaliza indentación para evitar bloques <pre><code> en CommonMark de Streamlit."""
    compact = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def _navigate_to(section: str) -> None:
    """Actualiza la sección activa en session_state y recarga la vista."""
    st.session_state["active_section"] = section
    st.rerun()


def render_header() -> str:
    """Renderiza el header superior de enlaces solo texto y devuelve la sección activa."""
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "Inicio"

    active = st.session_state["active_section"]
    is_hero = active == "Inicio"
    brand_cls = "agro-brand agro-brand--hero" if is_hero else "agro-brand agro-brand--inner"

    cols = st.columns([2.4, 0.65, 1.0, 0.72, 1.35, 1.05])

    with cols[0]:
        _render_html(f'<div class="{brand_cls}">{_BRAND_LEAF_HERO_SVG}<span>AgroHass Intelligence</span></div>')

    for idx, section in enumerate(SECTIONS, start=1):
        with cols[idx]:
            btn_type = "primary" if active == section else "secondary"
            if st.button(section, key=f"nav_{section}", type=btn_type):
                if active != section:
                    _navigate_to(section)

    return st.session_state["active_section"]


def render_parcel_signature(parcela: str = "P-01", campana: str = "2026-II") -> None:
    """Renderiza el distintivo de firma de parcela en tipografía monoespaciada."""
    safe_p = html.escape(str(parcela))
    safe_c = html.escape(str(campana))
    _render_html(
        f'<span class="agro-sig-id"><span class="agro-sig-dot"></span>{safe_p} · {safe_c}</span>'
    )


def render_workspace_intro(
    section: str, eyebrow: str, title: str, lead: str, parcela: str, campana: str
) -> None:
    """Presenta las vistas internas aprobadas sin alterar Inicio ni Arquitectura."""
    artwork = _get_hero_valle_data_uri() if section == "yield" else ""
    art_markup = (
        f'<div class="agro-workspace-art" style="background-image: url({artwork});"></div>'
        if artwork else ""
    )
    _render_html(
        f'<section class="agro-workspace-intro agro-workspace-intro--{section}">'
        f'<div class="agro-workspace-copy">'
        f'<div class="agro-workspace-eyebrow">{html.escape(eyebrow)}</div>'
        f'<h1>{html.escape(title)}</h1>'
        f'<p>{html.escape(lead)}</p>'
        f'<span class="agro-workspace-parcel">● &nbsp;{html.escape(parcela)} · {html.escape(campana)}</span>'
        f'</div>{art_markup}</section>'
    )


def render_workspace_card_heading(title: str, detail: str = "") -> None:
    """Encabezado compacto para los paneles editoriales de trabajo."""
    detail_markup = f'<p>{html.escape(detail)}</p>' if detail else ""
    _render_html(
        f'<div class="agro-workspace-card-heading"><h3>{html.escape(title)}</h3>{detail_markup}</div>'
    )


def render_workspace_empty(kind: str, title: str, detail: str) -> None:
    """Estado inicial legible antes de ejecutar una herramienta."""
    _render_html(
        f'<div class="agro-workspace-empty agro-workspace-empty--{kind}">'
        f'<span class="agro-workspace-empty-mark">✦</span>'
        f'<h3>{html.escape(title)}</h3><p>{html.escape(detail)}</p></div>'
    )


def render_yield_summary(pred: dict[str, Any]) -> None:
    """Da protagonismo al resultado real de rendimiento sin ocultar su incertidumbre."""
    estimate = float(pred["rendimiento_estimado_t_ha"])
    model = html.escape(str(pred.get("modelo_usado", "Modelo de rendimiento")))
    mae = float(pred["error_esperado_mae"])
    _render_html(
        f'<div class="agro-yield-summary agro-reveal">'
        f'<div class="agro-yield-summary-label">Rendimiento estimado</div>'
        f'<div class="agro-yield-summary-value">{estimate:.2f}<span> t/ha</span></div>'
        f'<div class="agro-yield-summary-meta"><span>Intervalo conformal · 90 %</span>'
        f'<span>Error esperado ± {mae:.2f} t/ha</span></div>'
        f'<div class="agro-yield-summary-model">{model}</div></div>'
    )


def render_vision_sample() -> None:
    """Muestra una imagen ilustrativa sin presentarla como análisis realizado."""
    _render_html(
        f'<figure class="agro-vision-sample">'
        f'<img src="{_get_vision_sample_data_uri()}" alt="Hoja de palta Hass de muestra en un cultivo"/>'
        f'<figcaption>Vista de muestra · Puedes subir tu propia fotografía</figcaption>'
        f'</figure>'
    )


def render_vision_steps() -> None:
    """Explica el flujo de evaluación visual en tres pasos."""
    _render_html(
        '<div class="agro-vision-steps">'
        '<div><strong>01 · Captura</strong><span>Fotografía clara de hoja o fruto</span></div>'
        '<div><strong>02 · Análisis</strong><span>Clase y nivel de confianza</span></div>'
        '<div><strong>03 · Revisión</strong><span>Validación profesional en campo</span></div>'
        '</div>'
    )


def render_assistant_steps() -> None:
    """Expone el recorrido del asistente y su punto de control humano."""
    _render_html(
        '<div class="agro-assistant-steps">'
        '<span>Validar</span><b>→</b><span>Consultar</span><b>→</b>'
        '<span>Sintetizar</span><b>⇢</b><span class="agro-assistant-review">'
        'Si falta aprobación: pausa</span><b>·</b><span>Si procede: registrar</span>'
        '</div>'
    )


def render_trace_strip(nodes: list[str]) -> None:
    """Renderiza la secuencia ejecutada de LangGraph con aparición escalonada."""
    if not nodes:
        return
    parts: list[str] = []
    for i, node in enumerate(nodes):
        if i > 0:
            parts.append('<span class="agro-trace-arrow">→</span>')
        extra = ""
        if node == "revision_profesional":
            extra = " agro-trace-node--hitl"
        elif node == "registrar_reporte":
            extra = " agro-trace-node--ok"
        safe_node = html.escape(str(node))
        delay = i * 75
        parts.append(
            f'<span class="agro-trace-node{extra}" style="animation-delay: {delay}ms;">{safe_node}</span>'
        )
    _render_html(f'<div class="agro-trace-strip">{"".join(parts)}</div>')


def render_latency_pill(duracion_ms: float | None) -> None:
    """Renderiza la latencia medida de ejecución en tipografía monoespaciada."""
    if duracion_ms is None:
        return
    _render_html(
        f'<div class="agro-latency-pill">'
        f'<span class="agro-latency-label">Latencia LangGraph</span>'
        f'<span>{float(duracion_ms):.1f} ms</span>'
        f'</div>'
    )


def render_yield_interval_card(pred: dict[str, Any]) -> None:
    """Muestra un gráfico horizontal calibrado del intervalo conformal al 90 %."""
    intervalo = pred.get("intervalo") or [0.0, 0.0]
    low = float(intervalo[0]) if len(intervalo) >= 1 else 0.0
    high = float(intervalo[1]) if len(intervalo) >= 2 else low
    est = float(pred.get("rendimiento_estimado_t_ha", 0.0))
    scale_max = max(35.0, high * 1.15, est * 1.15, 1.0)

    low_pct = max(0.0, min(100.0, (low / scale_max) * 100.0))
    high_pct = max(low_pct, min(100.0, (high / scale_max) * 100.0))
    span_pct = max(2.0, high_pct - low_pct)
    est_pct = max(2.0, min(98.0, (est / scale_max) * 100.0))

    _render_html(
        f"""
        <div class="agro-interval-card agro-reveal">
            <div class="agro-interval-head">
                <div class="agro-interval-title">Banda de confianza conformal al 90 %</div>
                <div class="agro-interval-sub">{low:.2f} – {high:.2f} t/ha</div>
            </div>
            <div class="agro-interval-track">
                <div class="agro-interval-band" style="left: {low_pct:.1f}%; width: {span_pct:.1f}%;"></div>
                <div class="agro-interval-point" style="left: {est_pct:.1f}%;"></div>
            </div>
            <div class="agro-interval-ticks">
                <span>0.0 t/ha</span>
                <span>Mín: {low:.2f}</span>
                <span>Estimado: {est:.2f} t/ha</span>
                <span>Máx: {high:.2f}</span>
                <span>{scale_max:.0f} t/ha</span>
            </div>
        </div>
        """
    )


def render_vision_diagnosis_panel(vis: dict[str, Any]) -> None:
    """Muestra un medidor circular animado de confianza y el estado de las 4 clases."""
    clase = str(vis.get("clase", "no_evaluable"))
    confianza = max(0.0, min(1.0, float(vis.get("confianza", 0.0))))
    es_evaluable = bool(vis.get("es_evaluable", False))
    advertencia = html.escape(str(vis.get("advertencia", "")).rstrip("."))

    circumference = 251.2
    offset = circumference * (1.0 - confianza)
    pct = round(confianza * 100)
    is_healthy = clase == "hoja_sana" and es_evaluable
    ring_color = "#6E7F2E" if is_healthy else "#B07834"
    active_class = "agro-class-pill--active-ok" if is_healthy else "agro-class-pill--active-warn"

    clases = [
        ("hoja_sana", "Hoja sana"),
        ("mancha_visible", "Mancha visible"),
        ("dano_mecanico", "Daño mecánico"),
        ("no_evaluable", "No evaluable"),
    ]
    pills_html = "".join(
        f'<div class="agro-class-pill {active_class if code == clase else ""}">'
        f'{"● " if code == clase else "○ "}{label}</div>'
        for code, label in clases
    )
    eval_badge = (
        '<span class="agro-n8n-badge agro-n8n-badge--ok">Captura evaluable</span>'
        if es_evaluable
        else '<span class="agro-n8n-badge agro-n8n-badge--warn">Reintentar captura</span>'
    )

    _render_html(
        f"""
        <div class="agro-vision-panel agro-reveal">
            <div class="agro-gauge-wrap">
                <svg width="108" height="108" viewBox="0 0 100 100" aria-hidden="true">
                    <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(91,58,34,0.12)" stroke-width="8"/>
                    <circle class="agro-gauge-ring" cx="50" cy="50" r="40" fill="none"
                        stroke="{ring_color}" stroke-width="8" stroke-linecap="round"
                        stroke-dasharray="{circumference}" stroke-dashoffset="{offset:.1f}"
                        transform="rotate(-90 50 50)"
                        style="--ring-circ: {circumference}; --ring-offset: {offset:.1f};"/>
                </svg>
                <div class="agro-gauge-center">
                    <div class="agro-gauge-pct">{pct}%</div>
                    <div class="agro-gauge-lbl">confianza</div>
                </div>
            </div>
            <div class="agro-class-col">
                <div class="agro-n8n-head">
                    <span class="agro-interval-title">Clasificación visual preliminar</span>
                    {eval_badge}
                </div>
                <div class="agro-class-grid">{pills_html}</div>
                <p class="agro-n8n-detail">{advertencia}.</p>
            </div>
        </div>
        """
    )


def render_n8n_status_card(estado_n8n: dict[str, Any]) -> None:
    """Renderiza una tarjeta legible del estado de despacho n8n en lugar de JSON crudo."""
    modo = str(estado_n8n.get("modo", "desconocido"))
    enviado = bool(estado_n8n.get("enviado", False))
    detalle = html.escape(str(estado_n8n.get("detalle", "Sin detalle adicional.")))

    if modo == "n8n_webhook" and enviado:
        badge_cls = "agro-n8n-badge agro-n8n-badge--ok"
        badge_txt = "Webhook ejecutado (200 OK)"
    elif modo == "pendiente_aprobacion_humana":
        badge_cls = "agro-n8n-badge agro-n8n-badge--warn"
        badge_txt = "Detenido por control humano"
    elif modo == "offline_fallback":
        badge_cls = "agro-n8n-badge agro-n8n-badge--warn"
        badge_txt = "Respaldo local offline"
    else:
        badge_cls = "agro-n8n-badge"
        badge_txt = html.escape(modo)

    _render_html(
        f"""
        <div class="agro-n8n-card">
            <div class="agro-n8n-head">
                <span class="agro-interval-title">Automatización n8n</span>
                <span class="{badge_cls}">{badge_txt}</span>
            </div>
            <div class="agro-n8n-dests">
                <span class="agro-n8n-chip">Google Sheets · historial</span>
                <span class="agro-n8n-chip">Telegram · alerta agrónomo</span>
            </div>
            <p class="agro-n8n-detail">{detalle}</p>
        </div>
        """
    )


def render_architecture_diagram_svg() -> None:
    """Renderiza el diagrama SVG animado del grafo LangGraph de 7 nodos y flujo n8n."""
    _render_html(
        """
        <div class="agro-arch-canvas agro-reveal">
            <svg viewBox="0 0 1040 252" width="100%" xmlns="http://www.w3.org/2000/svg" role="img"
                 aria-label="Diagrama animado de orquestación LangGraph de 7 nodos y webhook n8n">
                <defs>
                    <marker id="agroArrowOlive" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 1 2 L 8 5 L 1 8 z" fill="#6E7F2E"/>
                    </marker>
                    <marker id="agroArrowOchre" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 1 2 L 8 5 L 1 8 z" fill="#B07834"/>
                    </marker>
                </defs>

                <!-- Conectores animados -->
                <path class="agro-svg-flow" d="M 146 126 H 172" stroke="#6E7F2E" stroke-width="2" fill="none" marker-end="url(#agroArrowOlive)"/>
                <path class="agro-svg-flow" d="M 338 126 H 364" stroke="#6E7F2E" stroke-width="2" fill="none" marker-end="url(#agroArrowOlive)"/>
                <path class="agro-svg-flow" d="M 506 126 H 532" stroke="#6E7F2E" stroke-width="2" fill="none" marker-end="url(#agroArrowOlive)"/>
                <path class="agro-svg-flow" d="M 672 126 H 698" stroke="#6E7F2E" stroke-width="2" fill="none" marker-end="url(#agroArrowOlive)"/>

                <!-- Bifurcación desde sintetizar_alerta -->
                <path class="agro-svg-flow" d="M 836 114 C 848 114, 848 55, 860 55" stroke="#B07834" stroke-width="2" fill="none" marker-end="url(#agroArrowOchre)"/>
                <path class="agro-svg-flow" d="M 836 138 C 848 138, 848 196, 860 196" stroke="#6E7F2E" stroke-width="2" fill="none" marker-end="url(#agroArrowOlive)"/>

                <!-- Nodo 1 -->
                <rect x="10" y="96" width="136" height="60" rx="10" fill="#FAF5EA" stroke="#5B3A22" stroke-opacity="0.28"/>
                <text x="22" y="117" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">01 · Pydantic</text>
                <text x="22" y="137" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">validar_entrada</text>

                <!-- Nodo 2 -->
                <rect x="176" y="96" width="162" height="60" rx="10" fill="#FAF5EA" stroke="#5B3A22" stroke-opacity="0.28"/>
                <text x="188" y="117" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">02 · ML Tabular</text>
                <text x="188" y="137" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">estimar_rendimiento</text>

                <!-- Nodo 3 -->
                <rect x="368" y="96" width="138" height="60" rx="10" fill="#FAF5EA" stroke="#5B3A22" stroke-opacity="0.28"/>
                <text x="380" y="117" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">03 · Visión CV</text>
                <text x="380" y="137" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">analizar_imagen</text>

                <!-- Nodo 4 -->
                <rect x="536" y="96" width="136" height="60" rx="10" fill="#FAF5EA" stroke="#5B3A22" stroke-opacity="0.28"/>
                <text x="548" y="117" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">04 · Corpus RAG</text>
                <text x="548" y="137" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">recuperar_docs</text>

                <!-- Nodo 5 -->
                <rect x="702" y="96" width="134" height="60" rx="10" fill="#E9DCC3" stroke="#6E7F2E" stroke-width="1.6"/>
                <text x="714" y="117" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">05 · Gemini / RAG</text>
                <text x="714" y="137" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">sintetizar_alerta</text>

                <!-- Nodo 6 (HITL) -->
                <rect x="864" y="22" width="166" height="66" rx="10" fill="#F3E5CF" stroke="#B07834" stroke-width="1.6"/>
                <text x="876" y="43" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#5B3A22">06 · Human-in-the-Loop</text>
                <text x="876" y="62" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">revision_profesional</text>
                <text x="876" y="78" font-family="DM Sans, sans-serif" font-size="11" fill="#6F5037">Pausa sin aprobación</text>

                <!-- Nodo 7 (n8n) -->
                <rect x="864" y="162" width="166" height="68" rx="10" fill="#EDF0E2" stroke="#6E7F2E" stroke-width="1.6"/>
                <text x="876" y="183" font-family="IBM Plex Mono, monospace" font-size="10.5" fill="#4D5B1E">07 · Webhook n8n HTTPS</text>
                <text x="876" y="202" font-family="DM Sans, sans-serif" font-size="12.5" font-weight="600" fill="#5B3A22">registrar_reporte</text>
                <text x="876" y="218" font-family="DM Sans, sans-serif" font-size="11" fill="#4D5B1E">Sheets + Telegram</text>
            </svg>
        </div>
        """
    )


def _render_module_item(index: str, title: str, body: str, icon_key: str = "") -> None:
    """Renderiza un bloque modular sobrio con ícono SVG editorial."""
    icon_svg = _MODULE_ICONS.get(icon_key, "")
    badge_html = f'<div class="agro-icon-badge">{icon_svg}</div>' if icon_svg else ""
    _render_html(
        f"""
        <div class="agro-module-item">
            <div class="agro-module-top">
                <div class="agro-mono-index">{index}</div>
                {badge_html}
            </div>
            <h3 class="agro-module-title">{title}</h3>
            <p class="agro-module-body">{body}</p>
        </div>
        """
    )


def _render_scenario_card(index: str, title: str, body: str) -> None:
    """Renderiza una tarjeta de escenario de feria con borde fino."""
    _render_html(
        f"""
        <div class="agro-scenario-card">
            <div class="agro-mono-index">{index}</div>
            <h3 class="agro-scenario-title">{title}</h3>
            <p class="agro-scenario-body">{body}</p>
        </div>
        """
    )


def render_landing_page() -> None:
    """Renderiza la Landing Page Propuesta 2 (Valle Peruano Cinemático) y módulos de soporte."""
    hero_uri = _get_hero_valle_data_uri()
    bg_layer = f", url('{hero_uri}')" if hero_uri else ""
    hero_bg_style = (
        "background-image: "
        "linear-gradient(90deg, #472B18 0%, #5B3A22 36%, rgba(91, 58, 34, 0.88) 47%, "
        "rgba(91, 58, 34, 0.34) 63%, rgba(91, 58, 34, 0.05) 82%)"
        f"{bg_layer};"
    )

    _render_html(
        f"""
        <div class="agro-cinema-stage agro-reveal" style="{hero_bg_style}">
            {_HERO_CONTOURS_SVG}
            <div class="agro-cinema-copy">
                <h1 class="agro-cinema-title">
                    Inteligencia agronómica para palta Hass de exportación
                </h1>
                <p class="agro-cinema-lead">
                    Pronóstico productivo con registros SENASA, visión foliar automatizada y
                    copiloto técnico citable sobre manuales agronómicos.
                </p>
            </div>
            <div class="agro-cinema-pin">
                <span class="agro-cinema-pin-dot"></span>
                <span>Parcela 016-47000-01 · Ica</span>
            </div>
        </div>
        """
    )

    cta_cols = st.columns([0.24, 0.22, 0.54])
    with cta_cols[0]:
        if st.button("Estimar rendimiento", key="hero_cta_1", type="primary"):
            _navigate_to("Rendimiento")
    with cta_cols[1]:
        if st.button("Abrir asistente", key="hero_cta_2", type="secondary"):
            _navigate_to("Asistente y RAG")
    with cta_cols[2]:
        _render_html('<span class="agro-cinema-cta-marker"></span>')

    _render_html(
        """
        <div class="agro-telemetry-dock agro-reveal agro-delay-2">
            <div class="agro-telemetry-dock-cell">
                <div class="agro-telemetry-dock-value">16.96 t/ha</div>
                <div class="agro-telemetry-dock-label">Pronóstico SENASA</div>
            </div>
            <div class="agro-telemetry-dock-cell">
                <div class="agro-telemetry-dock-value">87%</div>
                <div class="agro-telemetry-dock-label">Visión foliar</div>
            </div>
            <div class="agro-telemetry-dock-cell">
                <div class="agro-telemetry-dock-value">12 manuales</div>
                <div class="agro-telemetry-dock-label">RAG citable</div>
            </div>
            <div class="agro-telemetry-dock-cell">
                <div class="agro-telemetry-dock-value">7 nodos</div>
                <div class="agro-telemetry-dock-label">LangGraph + n8n</div>
            </div>
        </div>
        """
    )

    _render_html('<div class="agro-section-label">Arquitectura modular</div>')
    _render_html('<h2 class="agro-section-heading">Cómo colaboran los cuatro módulos</h2>')

    modulos = [
        (
            "01 · Regresión tabular",
            "Predicción de rendimiento (ML)",
            "Estima toneladas por hectárea con RandomForestRegressor entrenado en Ica e intervalo conformal al 90 %.",
            "01",
        ),
        (
            "02 · Visión computacional",
            "Evaluación visual preliminar (CV)",
            "Clasifica hojas y frutos en sana, mancha visible o daño mecánico y descarta capturas no evaluables.",
            "02",
        ),
        (
            "03 · Recuperación documental",
            "Conocimiento verificable (RAG)",
            "Consulta manuales agronómicos indexados con citas por documento, página y año sintetizadas con Gemini.",
            "03",
        ),
        (
            "04 · Orquestación y alertas",
            "LangGraph y Webhook n8n",
            "Ejecuta siete nodos con estado tipado, parada por incertidumbre, aprobación humana y registro en n8n.",
            "04",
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

    _render_html('<div class="agro-section-label">Demostración de feria</div>')
    _render_html('<h2 class="agro-section-heading">Escenarios de feria</h2>')

    escenarios = [
        (
            "Escenario 01",
            "Estimación de parcela",
            "Valida variables de campaña y estima rendimiento en t/ha con banda conformal al 90 %.",
            "Abrir rendimiento",
            "Rendimiento",
        ),
        (
            "Escenario 02",
            "Inspección visual foliar",
            "Evalúa fotografías de cultivo con medidor circular de confianza y control de capturas.",
            "Abrir visión",
            "Visión",
        ),
        (
            "Escenario 03",
            "Plan y ficha de campaña",
            "Orquesta citas RAG, aprobación del especialista y envío al Webhook de n8n.",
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

    _render_html(
        """
        <div class="agro-ethics-bar">
            <strong>Alcance y control agronómico:</strong> AgroHass Intelligence emite alertas
            preliminares y recomendaciones de monitoreo con respaldo documental. No atribuye
            etiología definitiva a manchas foliares ni prescribe tratamientos fitosanitarios; toda
            intervención requiere aprobación expresa del especialista.
        </div>
        """
    )


def render_architecture_section() -> None:
    """Muestra el diagrama SVG animado de LangGraph, el enlace con n8n y los módulos."""
    _render_html('<div class="agro-section-label">Diseño del sistema</div>')
    _render_html('<h2 class="agro-section-heading">Orquestación LangGraph y flujo operativo en n8n</h2>')

    render_architecture_diagram_svg()

    c1, c2 = st.columns([1.2, 1.0], gap="medium")
    with c1:
        _render_module_item(
            "Pipeline agéntico",
            "Grafo de siete nodos con control humano",
            "Valida entradas con Pydantic, ejecuta herramientas reales de ML, visión y RAG, "
            "evalúa incertidumbre con Gemini y detiene el flujo en revisión profesional hasta "
            "contar con aprobación expresa del agrónomo.",
            "04",
        )
    with c2:
        _render_module_item(
            "Automatización externa",
            "Webhook n8n sobre Tailscale HTTPS",
            "Registra la ficha aprobada en Google Sheets y dispara alertas por Telegram "
            "con timeout de 5 s y respaldo local offline.",
            "03",
        )

    _render_html('<div class="agro-section-label">Organización del equipo</div>')
    _render_html('<h2 class="agro-section-heading">Responsabilidades por módulo</h2>')

    equipo = [
        (
            "Integrante 01 · feat/agent-ui",
            "LangGraph, interfaz y pruebas",
            "Grafo de siete nodos, síntesis con Gemini, interfaz Streamlit, pruebas de integración y respaldo offline.",
            "04",
        ),
        (
            "Integrante 02 · feat/ml-n8n",
            "Datos tabulares, ML y n8n",
            "Limpieza de campaña SENASA + NASA POWER, split temporal sin fuga, RandomForest y flujo n8n.",
            "01",
        ),
        (
            "Integrante 03 · feat/vision",
            "Visión computacional",
            "Auditoría y partición de imágenes por parcela y día, transfer learning, macro-F1 y casos no evaluables.",
            "02",
        ),
        (
            "Integrante 04 · feat/rag",
            "Corpus documental y RAG",
            "Indexación de 12 manuales con FAISS, reranking, citas por página/año y filtros contra prompt injection.",
            "03",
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
