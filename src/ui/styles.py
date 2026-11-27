"""Estilos editoriales y tokens de diseño unslop para AgroHass Intelligence."""

import streamlit as st


BG_BEIGE = "#E9DCC3"
BROWN = "#5B3A22"
OLIVE = "#6E7F2E"

INK_PRIMARY = "#5B3A22"
INK_SECONDARY = "#6F5037"
INK_MUTED = "#7A5E46"
OLIVE_INK = "#4D5B1E"

CARD_BG = "#F5EEDF"
SIDEBAR_BG = "#DFCEAE"
HAIRLINE = "rgba(91, 58, 34, 0.12)"
HAIRLINE_STRONG = "rgba(91, 58, 34, 0.25)"


def inject_styles() -> None:
    """Inyecta tipografía, escala de espaciado de 4px y cromo sobrio."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Fraunces:opsz,wght@9..144,400;9..144,500&family=IBM+Plex+Mono:wght@400;500&display=swap');

        .stApp,
        [data-testid="stAppViewContainer"] {{
            background-color: {BG_BEIGE};
            color: {INK_PRIMARY};
            font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            font-weight: 400;
        }}

        [data-testid="stHeader"] {{
            background: transparent !important;
            pointer-events: none !important;
        }}

        [data-testid="stHeader"] button {{
            pointer-events: auto !important;
        }}

        [data-testid="stDecoration"],
        [data-testid="stAppDeployButton"],
        [data-testid="stHeaderActionElements"],
        .stDeployButton,
        #MainMenu,
        footer {{
            display: none !important;
        }}

        [data-testid="stSidebar"] {{
            background-color: {SIDEBAR_BG} !important;
            border-right: 1px solid {HAIRLINE};
            color: {INK_PRIMARY};
        }}

        [data-testid="stSidebar"] * {{
            color: {INK_PRIMARY};
        }}

        .block-container {{
            max-width: 1200px;
            padding-top: 36px;
            padding-bottom: 48px;
        }}

        h1, h2, h3, h4 {{
            color: {INK_PRIMARY} !important;
            font-weight: 500 !important;
        }}

        h1, h2, .agro-serif {{
            font-family: 'Fraunces', Georgia, serif !important;
            font-weight: 500 !important;
        }}

        p, label, span, li {{
            color: {INK_PRIMARY};
        }}

        /* Botones de acción (fuera del header) */
        button[kind="primary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="baseButton-primary"] {{
            background-color: {OLIVE} !important;
            color: #FBF7EE !important;
            border: 1px solid {OLIVE} !important;
            border-radius: 8px !important;
            height: 40px !important;
            min-height: 40px !important;
            padding: 0 16px !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            transition: color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        transform 150ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        button[kind="primary"] p,
        [data-testid="stBaseButton-primary"] p,
        [data-testid="baseButton-primary"] p {{
            color: #FBF7EE !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            margin: 0 !important;
        }}

        button[kind="primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover,
        [data-testid="baseButton-primary"]:hover {{
            background-color: #586624 !important;
            border-color: #586624 !important;
        }}

        button[kind="secondary"],
        [data-testid="stBaseButton-secondary"],
        [data-testid="baseButton-secondary"] {{
            background-color: {CARD_BG} !important;
            color: {INK_PRIMARY} !important;
            border: 1px solid {HAIRLINE_STRONG} !important;
            border-radius: 8px !important;
            height: 40px !important;
            min-height: 40px !important;
            padding: 0 16px !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            transition: color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        transform 150ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        button[kind="secondary"] p,
        [data-testid="stBaseButton-secondary"] p,
        [data-testid="baseButton-secondary"] p {{
            color: {INK_PRIMARY} !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            margin: 0 !important;
        }}

        button[kind="secondary"]:hover,
        [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="baseButton-secondary"]:hover {{
            background-color: #E3D3B4 !important;
            border-color: {OLIVE} !important;
        }}

        button:active {{
            transform: scale(0.98) !important;
        }}

        button:focus-visible,
        a:focus-visible {{
            outline: 2px solid {OLIVE} !important;
            outline-offset: 2px !important;
        }}

        /* Header superior: navegación estrictamente solo texto */
        [data-testid="stHorizontalBlock"]:has(.agro-brand) {{
            align-items: center !important;
            gap: 24px !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) > [data-testid="stColumn"]:first-child {{
            flex: 1 1 auto !important;
            min-width: 180px !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) > [data-testid="stColumn"]:not(:first-child) {{
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: max-content !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-hero-copy) [data-testid="stHorizontalBlock"] {{
            align-items: center !important;
            gap: 12px !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-hero-copy) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: max-content !important;
        }}

        .agro-brand {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 18px;
            font-weight: 500;
            color: {INK_PRIMARY};
            letter-spacing: -0.01em;
            line-height: 1.2;
            white-space: nowrap;
            padding: 4px 0;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) button[kind="secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="stBaseButton-secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="baseButton-secondary"] {{
            background: transparent !important;
            background-color: transparent !important;
            border: none !important;
            border-bottom: 2px solid transparent !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            height: 32px !important;
            min-height: 32px !important;
            padding: 4px 2px !important;
            width: auto !important;
            color: {INK_PRIMARY} !important;
            font-weight: 400 !important;
            transition: color 150ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 150ms cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button p {{
            color: {INK_PRIMARY} !important;
            font-size: 14px !important;
            font-weight: 400 !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button:hover,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) button:hover p {{
            background: transparent !important;
            color: {OLIVE_INK} !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button[kind="primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="stBaseButton-primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="baseButton-primary"] {{
            background: transparent !important;
            background-color: transparent !important;
            border: none !important;
            border-bottom: 2px solid {OLIVE} !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            height: 32px !important;
            min-height: 32px !important;
            padding: 4px 2px !important;
            width: auto !important;
            color: {OLIVE_INK} !important;
            font-weight: 500 !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button[kind="primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="stBaseButton-primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="baseButton-primary"] p {{
            color: {OLIVE_INK} !important;
            font-weight: 500 !important;
        }}

        .agro-header-divider {{
            border: none;
            border-top: 1px solid {HAIRLINE};
            margin: 8px 0 32px 0;
        }}

        /* Hero asimétrico */
        .agro-hero-copy {{
            padding: 12px 0 16px 0;
        }}

        .agro-kicker {{
            color: {OLIVE_INK};
            font-size: 13px;
            font-weight: 500;
            letter-spacing: 0;
            text-transform: none;
            margin-bottom: 12px;
        }}

        .agro-hero-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: clamp(32px, 3.2vw, 44px);
            font-weight: 500;
            line-height: 1.08;
            letter-spacing: -0.02em;
            margin: 0 0 16px 0;
        }}

        .agro-hero-lead {{
            color: {INK_SECONDARY};
            font-size: 16px;
            line-height: 1.55;
            max-width: 540px;
            margin: 0 0 24px 0;
        }}

        /* Momento principal: Ficha de Campaña en código */
        .agro-sheet {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 16px;
            padding: 24px;
            box-shadow: 0 4px 16px rgba(91, 58, 34, 0.05);
        }}

        .agro-sheet-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 20px;
        }}

        .agro-sig-id {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {INK_PRIMARY};
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 6px;
            padding: 4px 8px;
            font-variant-numeric: tabular-nums;
        }}

        .agro-sig-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: {OLIVE};
            display: inline-block;
            flex-shrink: 0;
        }}

        .agro-sheet-meta {{
            font-size: 12px;
            color: {INK_MUTED};
        }}

        .agro-sheet-kpi-label {{
            font-size: 13px;
            color: {INK_SECONDARY};
            margin-bottom: 4px;
        }}

        .agro-sheet-figure {{
            font-family: 'DM Sans', sans-serif;
            font-size: 32px;
            font-weight: 600;
            line-height: 1.1;
            color: {OLIVE_INK};
            font-variant-numeric: tabular-nums;
            margin-bottom: 4px;
        }}

        .agro-sheet-compare {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            color: {INK_MUTED};
            font-variant-numeric: tabular-nums;
        }}

        .agro-sheet-divider {{
            border: none;
            border-top: 1px solid {HAIRLINE};
            margin: 16px 0;
        }}

        .agro-sheet-row {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 8px;
        }}

        .agro-sheet-label {{
            font-size: 13px;
            color: {INK_SECONDARY};
        }}

        .agro-sheet-val {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 13px;
            font-weight: 500;
            color: {INK_PRIMARY};
            font-variant-numeric: tabular-nums;
        }}

        .agro-sheet-track {{
            width: 100%;
            height: 8px;
            background-color: {BG_BEIGE};
            border-radius: 4px;
            overflow: hidden;
            margin-bottom: 16px;
        }}

        .agro-sheet-bar {{
            height: 100%;
            background-color: {OLIVE};
            border-radius: 4px;
        }}

        .agro-sheet-cite {{
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 8px;
            padding: 12px;
            font-size: 13px;
            line-height: 1.45;
            color: {INK_SECONDARY};
        }}

        .agro-sheet-cite strong {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {INK_PRIMARY};
            display: block;
            margin-bottom: 4px;
        }}

        .agro-sheet-footer {{
            margin-top: 16px;
            padding-top: 12px;
            border-top: 1px solid {HAIRLINE};
            font-size: 12px;
            color: {INK_MUTED};
        }}

        /* Encabezados de sección */
        .agro-section-label {{
            color: {OLIVE_INK};
            font-size: 13px;
            font-weight: 500;
            letter-spacing: 0;
            text-transform: none;
            margin: 40px 0 4px 0;
        }}

        .agro-section-heading {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: 28px;
            font-weight: 500;
            line-height: 1.15;
            margin: 0 0 20px 0;
        }}

        /* Grid 2x2 de módulos (limpio, sin barras de color repetidas) */
        .agro-module-item {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 16px;
        }}

        .agro-mono-index {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {OLIVE_INK};
            font-variant-numeric: tabular-nums;
            margin-bottom: 8px;
        }}

        .agro-module-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: 18px;
            font-weight: 500;
            line-height: 1.25;
            margin: 0 0 8px 0;
        }}

        .agro-module-body {{
            color: {INK_SECONDARY};
            font-size: 14px;
            line-height: 1.5;
            margin: 0;
        }}

        /* Tarjetas de escenarios */
        .agro-scenario-card {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 20px;
            height: 168px;
            box-sizing: border-box;
            margin-bottom: 12px;
        }}

        .agro-scenario-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: 18px;
            font-weight: 500;
            line-height: 1.25;
            margin: 0 0 8px 0;
        }}

        .agro-scenario-body {{
            color: {INK_SECONDARY};
            font-size: 14px;
            line-height: 1.5;
            margin: 0;
        }}

        /* Traza horizontal LangGraph */
        .agro-trace-strip {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 12px 16px;
            margin: 8px 0 16px 0;
        }}

        .agro-trace-node {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {INK_PRIMARY};
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 6px;
            padding: 4px 8px;
        }}

        .agro-trace-arrow {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            color: {OLIVE_INK};
        }}

        /* Barra ética inferior */
        .agro-ethics-bar {{
            background-color: {BROWN};
            color: {BG_BEIGE};
            border-radius: 12px;
            padding: 16px 20px;
            margin-top: 40px;
            font-size: 14px;
            line-height: 1.5;
        }}

        .agro-ethics-bar strong {{
            color: #FBF7EE;
            font-weight: 500;
        }}

        /* Métricas, inputs y progreso */
        [data-testid="stMetric"] {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 16px 20px;
        }}

        [data-testid="stMetricLabel"] p {{
            color: {INK_SECONDARY} !important;
            font-size: 13px !important;
            font-weight: 500 !important;
        }}

        [data-testid="stMetricValue"] {{
            color: {INK_PRIMARY} !important;
            font-weight: 500 !important;
            font-variant-numeric: tabular-nums !important;
        }}

        [data-baseweb="input"] > div,
        [data-baseweb="select"] > div,
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {CARD_BG} !important;
            border-color: {HAIRLINE_STRONG} !important;
            border-radius: 8px !important;
            color: {INK_PRIMARY} !important;
        }}

        [data-testid="stProgress"] > div > div > div > div {{
            background-color: {OLIVE} !important;
        }}

        [data-testid="stChatMessage"] {{
            background-color: {CARD_BG} !important;
            border: 1px solid {HAIRLINE} !important;
            border-radius: 12px !important;
            padding: 12px 16px !important;
            margin-bottom: 8px !important;
        }}

        .agro-latency-pill {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {INK_PRIMARY};
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE_STRONG};
            border-radius: 999px;
            padding: 4px 12px;
            margin: 4px 0 12px 0;
            font-variant-numeric: tabular-nums;
        }}

        .agro-latency-label {{
            color: {INK_SECONDARY};
            font-weight: 400;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
