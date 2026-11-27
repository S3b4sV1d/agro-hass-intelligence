"""Estilos editoriales y paleta oficial de AgroHass Intelligence."""

import streamlit as st


BG_BEIGE = "#E9DCC3"
BROWN = "#5B3A22"
OLIVE = "#6E7F2E"
CARD_BG = "#F5EEDF"
SIDEBAR_BG = "#DFCEAE"
BORDER_SOFT = "#CBB795"


def inject_styles() -> None:
    """Inyecta tipografía editorial, paleta oficial y navegación superior solo texto."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');

        .stApp,
        [data-testid="stAppViewContainer"] {{
            background-color: {BG_BEIGE};
            color: {BROWN};
            font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        [data-testid="stHeader"] {{
            background: transparent !important;
        }}

        [data-testid="stDecoration"],
        [data-testid="stAppDeployButton"],
        .stDeployButton,
        #MainMenu,
        footer {{
            display: none !important;
        }}

        [data-testid="stSidebar"] {{
            background-color: {SIDEBAR_BG} !important;
            border-right: 1px solid {BORDER_SOFT};
            color: {BROWN};
        }}

        [data-testid="stSidebar"] * {{
            color: {BROWN};
        }}

        .block-container {{
            max-width: 1180px;
            padding-top: 2.3rem;
            padding-bottom: 3rem;
        }}

        h1, h2, h3, h4 {{
            color: {BROWN} !important;
        }}

        h1, h2, .agro-serif {{
            font-family: 'Fraunces', Georgia, serif !important;
            letter-spacing: -0.015em;
        }}

        p, label, span, li {{
            color: {BROWN};
        }}

        /* Botones de acción generales */
        button[kind="primary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="baseButton-primary"] {{
            background-color: {OLIVE} !important;
            color: #FBF7EE !important;
            border: 1px solid {OLIVE} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            transition: background-color 0.15s ease, border-color 0.15s ease;
        }}

        button[kind="primary"] p,
        [data-testid="stBaseButton-primary"] p,
        [data-testid="baseButton-primary"] p {{
            color: #FBF7EE !important;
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
            color: {BROWN} !important;
            border: 1px solid {BROWN} !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
        }}

        button[kind="secondary"]:hover,
        [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="baseButton-secondary"]:hover {{
            background-color: #E3D3B4 !important;
            border-color: {OLIVE} !important;
            color: {BROWN} !important;
        }}

        /* Header superior: navegación estrictamente solo texto */
        [data-testid="stHorizontalBlock"]:has(.agro-brand) {{
            align-items: center !important;
            gap: 0.4rem !important;
        }}

        .agro-brand {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 1.35rem;
            font-weight: 700;
            color: {BROWN};
            letter-spacing: -0.02em;
            line-height: 1.2;
            padding: 0.2rem 0;
        }}

        .agro-brand-accent {{
            color: {OLIVE};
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
            padding: 0.3rem 0.15rem !important;
            min-height: auto !important;
            width: auto !important;
            color: {BROWN} !important;
            font-weight: 500 !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button p {{
            color: {BROWN} !important;
            font-size: 0.96rem !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button:hover {{
            background: transparent !important;
            color: {OLIVE} !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button:hover p {{
            color: {OLIVE} !important;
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
            padding: 0.3rem 0.15rem !important;
            min-height: auto !important;
            width: auto !important;
            color: {OLIVE} !important;
            font-weight: 700 !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand) button[kind="primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="stBaseButton-primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand) [data-testid="baseButton-primary"] p {{
            color: {OLIVE} !important;
            font-weight: 700 !important;
        }}

        .agro-header-divider {{
            border: none;
            border-top: 1px solid rgba(91, 58, 34, 0.22);
            margin: 0.35rem 0 1.8rem 0;
        }}

        /* Bloques editoriales de Landing Page y Secciones */
        .agro-hero {{
            background: linear-gradient(135deg, {CARD_BG} 0%, #EADDC4 100%);
            border: 1px solid {BORDER_SOFT};
            border-left: 5px solid {OLIVE};
            border-radius: 14px;
            padding: 2.1rem 2.3rem;
            margin-bottom: 1.25rem;
        }}

        .agro-kicker {{
            color: {OLIVE};
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            margin-bottom: 0.55rem;
        }}

        .agro-hero-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {BROWN};
            font-size: clamp(1.85rem, 3vw, 2.55rem);
            font-weight: 700;
            line-height: 1.15;
            margin: 0 0 0.85rem 0;
        }}

        .agro-hero-lead {{
            color: {BROWN};
            opacity: 0.9;
            font-size: 1.03rem;
            line-height: 1.6;
            max-width: 780px;
            margin: 0;
        }}

        .agro-section-label {{
            color: {OLIVE};
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.11em;
            text-transform: uppercase;
            margin: 1.7rem 0 0.25rem 0;
        }}

        .agro-section-heading {{
            font-family: 'Fraunces', Georgia, serif;
            color: {BROWN};
            font-size: 1.55rem;
            font-weight: 700;
            margin: 0 0 1rem 0;
        }}

        .agro-card {{
            background-color: {CARD_BG};
            border: 1px solid {BORDER_SOFT};
            border-top: 3px solid {OLIVE};
            border-radius: 12px;
            padding: 1.25rem 1.3rem;
            min-height: 165px;
            margin-bottom: 0.8rem;
        }}

        .agro-card-tag {{
            color: {OLIVE};
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.4rem;
        }}

        .agro-card-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {BROWN};
            font-size: 1.12rem;
            font-weight: 700;
            margin-bottom: 0.45rem;
        }}

        .agro-card-body {{
            color: {BROWN};
            opacity: 0.88;
            font-size: 0.92rem;
            line-height: 1.5;
        }}

        .agro-ethics-bar {{
            background-color: {BROWN};
            color: {BG_BEIGE};
            border-left: 5px solid {OLIVE};
            border-radius: 10px;
            padding: 1.05rem 1.35rem;
            margin-top: 2rem;
            font-size: 0.92rem;
            line-height: 1.5;
        }}

        .agro-ethics-bar strong {{
            color: #FBF7EE;
        }}

        /* Métricas, tarjetas e inputs */
        [data-testid="stMetric"] {{
            background-color: {CARD_BG};
            border: 1px solid {BORDER_SOFT};
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
        }}

        [data-testid="stMetricLabel"] p {{
            color: {OLIVE} !important;
            font-weight: 600 !important;
        }}

        [data-testid="stMetricValue"] {{
            color: {BROWN} !important;
        }}

        [data-baseweb="input"] > div,
        [data-baseweb="select"] > div,
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {CARD_BG} !important;
            border-color: {BORDER_SOFT} !important;
            color: {BROWN} !important;
        }}

        [data-testid="stProgress"] > div > div > div > div {{
            background-color: {OLIVE} !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
