"""Estilos editoriales, textura topográfica y animaciones CSS para AgroHass Intelligence."""

import streamlit as st


BG_BEIGE = "#E9DCC3"
BROWN = "#5B3A22"
OLIVE = "#6E7F2E"

INK_PRIMARY = "#5B3A22"
INK_SECONDARY = "#6F5037"
INK_MUTED = "#7A5E46"
OLIVE_INK = "#4D5B1E"
OCHRE = "#B07834"
OCHRE_BG = "#F3E5CF"

CARD_BG = "#F5EEDF"
CARD_SOFT = "#FAF5EA"
SIDEBAR_BG = "#DFCEAE"
HAIRLINE = "rgba(91, 58, 34, 0.12)"
HAIRLINE_STRONG = "rgba(91, 58, 34, 0.25)"

_CONTOUR_SVG_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='360' height='360' viewBox='0 0 360 360' fill='none'%3E"
    "%3Cpath d='M-20 80 C 60 30, 140 130, 220 70 C 290 20, 340 90, 380 60' stroke='%235B3A22' stroke-opacity='0.055' stroke-width='1.1'/%3E"
    "%3Cpath d='M-20 135 C 70 85, 130 185, 225 125 C 295 75, 345 140, 380 115' stroke='%235B3A22' stroke-opacity='0.045' stroke-width='1'/%3E"
    "%3Cpath d='M-20 195 C 55 150, 155 235, 235 180 C 305 135, 340 200, 380 175' stroke='%236E7F2E' stroke-opacity='0.055' stroke-width='1'/%3E"
    "%3Cpath d='M-20 260 C 80 215, 140 300, 240 245 C 310 205, 345 260, 380 235' stroke='%235B3A22' stroke-opacity='0.045' stroke-width='1'/%3E"
    "%3Cpath d='M-20 325 C 70 280, 160 355, 250 305 C 315 270, 345 320, 380 300' stroke='%235B3A22' stroke-opacity='0.04' stroke-width='1'/%3E"
    "%3Ccircle cx='286' cy='72' r='1.5' fill='%236E7F2E' fill-opacity='0.14'/%3E"
    "%3Ccircle cx='96' cy='214' r='1.5' fill='%235B3A22' fill-opacity='0.12'/%3E"
    "%3C/svg%3E"
)


def inject_styles() -> None:
    """Inyecta tipografía, fondo topográfico agrícola, animaciones CSS y cromo editorial."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Fraunces:opsz,wght@9..144,400;9..144,500&family=IBM+Plex+Mono:wght@400;500&display=swap');

        @keyframes agroFadeUp {{
            from {{
                opacity: 0;
                transform: translateY(12px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes agroBarGrow {{
            from {{
                transform: scaleX(0);
            }}
            to {{
                transform: scaleX(1);
            }}
        }}

        @keyframes agroScanSweep {{
            0% {{
                transform: translateY(6px);
                opacity: 0.25;
            }}
            50% {{
                transform: translateY(72px);
                opacity: 0.85;
            }}
            100% {{
                transform: translateY(6px);
                opacity: 0.25;
            }}
        }}

        @keyframes agroBreath {{
            0%, 100% {{
                opacity: 1;
                transform: scale(1);
            }}
            50% {{
                opacity: 0.55;
                transform: scale(0.88);
            }}
        }}

        @keyframes agroFlowDash {{
            from {{
                stroke-dashoffset: 24;
            }}
            to {{
                stroke-dashoffset: 0;
            }}
        }}

        @keyframes agroRingFill {{
            from {{
                stroke-dashoffset: var(--ring-circ, 251.2);
            }}
            to {{
                stroke-dashoffset: var(--ring-offset, 0);
            }}
        }}

        .agro-reveal {{
            animation: agroFadeUp 420ms cubic-bezier(0.22, 1, 0.36, 1) both;
        }}
        .agro-delay-1 {{ animation-delay: 60ms; }}
        .agro-delay-2 {{ animation-delay: 130ms; }}
        .agro-delay-3 {{ animation-delay: 200ms; }}
        .agro-delay-4 {{ animation-delay: 270ms; }}

        .stApp,
        [data-testid="stAppViewContainer"] {{
            background-color: {BG_BEIGE};
            background-image:
                radial-gradient(ellipse at 78% 14%, rgba(110, 127, 46, 0.08) 0%, transparent 52%),
                url("{_CONTOUR_SVG_URI}");
            background-repeat: no-repeat, repeat;
            background-size: 100% 100%, 360px 360px;
            color: {INK_PRIMARY};
            font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            font-weight: 400;
        }}

        [data-testid="stHeader"],
        [data-testid="stHeader"] * {{
            background: transparent !important;
            pointer-events: none !important;
        }}

        [data-testid="stHeader"] button,
        [data-testid="stHeader"] button * {{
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
            padding-top: 32px;
            padding-bottom: 52px;
        }}

        /* Las vistas internas comparten un header de ancho completo y contenido editorial. */
        .block-container:has(.agro-brand--inner),
        [data-testid="stMainBlockContainer"]:has(.agro-brand--inner) {{
            max-width: 100% !important;
            padding: 0 0 56px 0 !important;
        }}

        .stApp:has(.agro-brand--inner) {{
            overflow-x: hidden;
        }}

        .block-container:has(.agro-brand--inner) > [data-testid="stVerticalBlock"] > :not(:has(.agro-brand--inner)),
        [data-testid="stMainBlockContainer"]:has(.agro-brand--inner) > [data-testid="stVerticalBlock"] > :not(:has(.agro-brand--inner)) {{
            width: 100% !important;
            max-width: 1200px !important;
            padding-left: 48px !important;
            padding-right: 48px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            box-sizing: border-box !important;
        }}

        /* Modo pantalla completa de borde a borde exclusivamente en Inicio (Propuesta 2) */
        .stApp:has(.agro-cinema-stage) {{
            overflow-x: hidden;
        }}

        [data-testid="stMain"]:has(.agro-cinema-stage) {{
            padding-left: 0 !important;
            padding-right: 0 !important;
        }}

        .block-container:has(.agro-cinema-stage),
        [data-testid="stMainBlockContainer"]:has(.agro-cinema-stage) {{
            position: relative !important;
            max-width: 100% !important;
            padding-top: 0 !important;
            padding-left: 0 !important;
            padding-right: 0 !important;
            padding-bottom: 56px !important;
        }}

        .block-container:has(.agro-cinema-stage) [data-testid="stElementContainer"]:has(.agro-section-label),
        .block-container:has(.agro-cinema-stage) [data-testid="stElementContainer"]:has(.agro-section-heading),
        .block-container:has(.agro-cinema-stage) [data-testid="stHorizontalBlock"]:has(.agro-module-item),
        .block-container:has(.agro-cinema-stage) [data-testid="stHorizontalBlock"]:has(.agro-scenario-card),
        .block-container:has(.agro-cinema-stage) [data-testid="stElementContainer"]:has(.agro-ethics-bar) {{
            max-width: 1200px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            padding-left: 48px !important;
            padding-right: 48px !important;
            box-sizing: border-box !important;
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
            padding: 0 18px !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            box-shadow: 0 2px 8px rgba(110, 127, 46, 0.18) !important;
            transition: color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        box-shadow 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        transform 160ms cubic-bezier(0.22, 1, 0.36, 1) !important;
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
            box-shadow: 0 4px 14px rgba(110, 127, 46, 0.25) !important;
            transform: translateY(-1px) !important;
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
            transition: color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 160ms cubic-bezier(0.22, 1, 0.36, 1),
                        transform 160ms cubic-bezier(0.22, 1, 0.36, 1) !important;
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
            transform: translateY(-1px) !important;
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
            min-width: 190px !important;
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
            display: inline-flex;
            align-items: center;
            gap: 10px;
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
            transform: none !important;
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
            transform: none !important;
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
            transform: none !important;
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
            margin: 8px 0 28px 0;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) {{
            width: 100vw !important;
            max-width: 100vw !important;
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            scrollbar-width: none;
            background: linear-gradient(180deg, #472B18 0%, #5B3A22 100%) !important;
            border-bottom: 1px solid rgba(233, 220, 195, 0.16) !important;
            border-radius: 0 !important;
            padding: 18px 64px 16px 64px !important;
            margin-top: -16px !important;
            margin-bottom: 24px !important;
            box-sizing: border-box !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner)::-webkit-scrollbar {{
            display: none;
        }}

        @media (max-width: 700px) {{
            .stApp:has(.agro-brand--inner) [data-testid="stExpandSidebarButton"] {{
                transform: translateY(68px) !important;
            }}
        }}

        .agro-brand.agro-brand--inner,
        .agro-brand.agro-brand--inner span,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button p {{
            color: #FBF7EE !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button:hover,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button:hover p {{
            color: #FAF5EA !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button[kind="primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) [data-testid="stBaseButton-primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) [data-testid="baseButton-primary"] {{
            border-bottom: 2px solid #D6BA8A !important;
            color: #FBF7EE !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) button[kind="primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) [data-testid="stBaseButton-primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--inner) [data-testid="baseButton-primary"] p {{
            color: #FBF7EE !important;
        }}

        .stApp:has(.agro-brand--hero) [data-testid="stExpandSidebarButton"],
        .stApp:has(.agro-brand--hero) [data-testid="stExpandSidebarButton"] svg {{
            color: rgba(245, 238, 223, 0.85) !important;
            fill: rgba(245, 238, 223, 0.85) !important;
        }}

        /* Header flotante semitransparente sobre la foto del valle (Propuesta 2) */
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) {{
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            right: 0 !important;
            width: 100% !important;
            height: 68px !important;
            background: linear-gradient(90deg, rgba(58, 35, 20, 0.72) 0%, rgba(58, 35, 20, 0.34) 54%, rgba(32, 19, 10, 0.22) 100%) !important;
            backdrop-filter: blur(4px);
            -webkit-backdrop-filter: blur(4px);
            border: none !important;
            border-bottom: 1px solid rgba(250, 245, 234, 0.12) !important;
            border-radius: 0 !important;
            padding: 18px 64px 16px 64px !important;
            margin: 0 !important;
            z-index: 20 !important;
        }}

        .agro-brand.agro-brand--hero,
        .agro-brand.agro-brand--hero span,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) .agro-brand--hero,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) .agro-brand--hero span {{
            color: #FBF7EE !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button[kind="secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="stBaseButton-secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="baseButton-secondary"] {{
            color: rgba(250, 245, 234, 0.86) !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button p {{
            color: rgba(250, 245, 234, 0.88) !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button:hover,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button:hover p {{
            color: #FAF5EA !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button[kind="primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="stBaseButton-primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="baseButton-primary"] {{
            border-bottom: 2px solid #D6BA8A !important;
            color: #E9DCC3 !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) button[kind="primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="stBaseButton-primary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-brand--hero) [data-testid="baseButton-primary"] p {{
            color: #E9DCC3 !important;
        }}

        /* Hero cinemático: Valle Peruano */
        [data-testid="stElementContainer"]:has(.agro-cinema-stage) {{
            margin-top: -32px !important;
        }}

        .agro-cinema-stage {{
            position: relative;
            overflow: hidden;
            min-height: calc(100vh - 99px);
            padding: 150px 64px 164px 64px;
            background-color: #482C19;
            background-size: cover;
            background-position: center right;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
        }}

        .agro-cinema-contours {{
            position: absolute;
            left: 0;
            top: 0;
            width: 380px;
            height: 100%;
            pointer-events: none;
            z-index: 1;
            opacity: 0.72;
        }}

        .agro-cinema-copy {{
            position: relative;
            z-index: 2;
            max-width: 600px;
        }}

        .stApp h1.agro-cinema-title,
        .stApp [data-testid="stMarkdownContainer"] h1.agro-cinema-title,
        .stApp [data-testid="stMarkdownContainer"] h1.agro-cinema-title span,
        .stApp [data-testid="stMarkdownContainer"] h1.agro-cinema-title *,
        .agro-cinema-stage h1.agro-cinema-title,
        .agro-cinema-stage h1.agro-cinema-title span,
        .agro-cinema-stage h1.agro-cinema-title *,
        h1.agro-cinema-title,
        h1.agro-cinema-title span,
        h1.agro-cinema-title * {{
            font-family: 'Fraunces', Georgia, serif !important;
            color: #FBF7EE !important;
            font-size: clamp(38px, 4.1vw, 56px) !important;
            font-weight: 500 !important;
            line-height: 1.06 !important;
            letter-spacing: -0.02em;
            margin: 0 0 20px 0 !important;
            text-shadow: 0 2px 16px rgba(32, 18, 9, 0.36);
        }}

        [data-testid="stMarkdownContainer"] p.agro-cinema-lead,
        [data-testid="stMarkdownContainer"] p.agro-cinema-lead *,
        .agro-cinema-stage p.agro-cinema-lead,
        .agro-cinema-stage p.agro-cinema-lead *,
        .agro-cinema-lead {{
            color: rgba(233, 220, 195, 0.93) !important;
            font-size: 17px;
            line-height: 1.56;
            max-width: 500px;
            margin: 0 !important;
        }}

        .agro-cinema-pin {{
            position: absolute;
            right: 72px;
            top: 52%;
            z-index: 3;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            border-radius: 999px;
            background: rgba(233, 220, 195, 0.88);
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            border: 1px solid rgba(250, 245, 234, 0.65);
            box-shadow: 0 8px 22px rgba(34, 19, 10, 0.28);
            font-family: 'DM Sans', sans-serif;
            font-size: 13px;
            font-weight: 500;
            color: #462B18;
            white-space: nowrap;
        }}

        .agro-cinema-pin-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: #9C7847;
            display: inline-block;
            flex-shrink: 0;
        }}

        /* Botones CTA posicionados dentro del hero cinemático */
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) {{
            position: relative;
            z-index: 6;
            margin-top: -124px !important;
            margin-bottom: 64px !important;
            padding-left: 64px !important;
            padding-right: 64px !important;
            gap: 14px !important;
            align-items: center !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) > [data-testid="stColumn"]:nth-child(1),
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) > [data-testid="stColumn"]:nth-child(2) {{
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: max-content !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) > [data-testid="stColumn"]:nth-child(3) {{
            flex: 1 1 auto !important;
            pointer-events: none;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) button[kind="primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="stBaseButton-primary"],
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="baseButton-primary"] {{
            height: 44px !important;
            min-height: 44px !important;
            padding: 0 22px !important;
            border-radius: 8px !important;
            box-shadow: 0 4px 14px rgba(24, 14, 7, 0.28) !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) button[kind="secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="stBaseButton-secondary"],
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="baseButton-secondary"] {{
            background-color: rgba(45, 27, 15, 0.56) !important;
            color: #FAF5EA !important;
            border: 1px solid rgba(250, 245, 234, 0.58) !important;
            border-radius: 8px !important;
            height: 44px !important;
            min-height: 44px !important;
            padding: 0 22px !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) button[kind="secondary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="stBaseButton-secondary"] p,
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="baseButton-secondary"] p {{
            color: #FAF5EA !important;
        }}

        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) button[kind="secondary"]:hover,
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) [data-testid="baseButton-secondary"]:hover {{
            background-color: rgba(250, 245, 234, 0.14) !important;
            border-color: #FAF5EA !important;
        }}

        /* Dock de telemetría beige anclado al pie del hero */
        .agro-telemetry-dock {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            background-color: {BG_BEIGE};
            border: none !important;
            border-top: 1px solid rgba(91, 58, 34, 0.14) !important;
            border-bottom: 1px solid rgba(91, 58, 34, 0.14) !important;
            border-radius: 0 !important;
            padding: 22px 48px;
            margin: -16px 0 12px 0;
            position: relative;
            z-index: 4;
            box-shadow: none !important;
        }}

        .agro-telemetry-dock-cell {{
            text-align: center;
            padding: 2px 14px;
            border-left: 1px solid rgba(91, 58, 34, 0.22);
        }}

        .agro-telemetry-dock-cell:first-child {{
            border-left: none;
        }}

        .agro-telemetry-dock-value {{
            font-family: 'DM Sans', sans-serif;
            font-size: 23px;
            font-weight: 600;
            color: {INK_PRIMARY};
            line-height: 1.18;
            letter-spacing: -0.01em;
            font-variant-numeric: tabular-nums;
            margin-bottom: 4px;
        }}

        .agro-telemetry-dock-label {{
            font-family: 'DM Sans', sans-serif;
            font-size: 13.5px;
            font-weight: 400;
            color: {INK_SECONDARY};
            line-height: 1.3;
        }}

        @media (max-width: 860px) {{
            .agro-cinema-stage {{
                padding: 40px 24px 128px 24px;
            }}
            .agro-cinema-pin {{
                right: 20px;
                top: auto;
                bottom: 20px;
            }}
            [data-testid="stHorizontalBlock"]:has(.agro-cinema-cta-marker) {{
                padding-left: 24px !important;
            }}
            .agro-telemetry-dock {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
                row-gap: 16px;
            }}
            .agro-telemetry-dock-cell:nth-child(3) {{
                border-left: none;
            }}
        }}

        /* Hero asimétrico */
        .agro-hero-copy {{
            padding: 12px 0 12px 0;
        }}

        .agro-kicker {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            color: {OLIVE_INK};
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            letter-spacing: 0.01em;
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
            line-height: 1.58;
            max-width: 540px;
            margin: 0 0 24px 0;
        }}

        /* Tarjeta insignia del hero: Ficha de Campaña con espécimen botánico */
        .agro-sheet {{
            background: linear-gradient(180deg, {CARD_SOFT} 0%, {CARD_BG} 100%);
            border: 1px solid {HAIRLINE_STRONG};
            border-top: 3px solid {OLIVE};
            border-radius: 16px;
            padding: 22px 24px;
            box-shadow: 0 10px 28px rgba(91, 58, 34, 0.08);
        }}

        .agro-sheet-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 16px;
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
            padding: 4px 10px;
            font-variant-numeric: tabular-nums;
        }}

        .agro-sig-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: {OLIVE};
            display: inline-block;
            flex-shrink: 0;
            animation: agroBreath 3.2s ease-in-out infinite;
        }}

        .agro-sheet-meta {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            color: {INK_MUTED};
        }}

        .agro-sheet-hero-grid {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }}

        .agro-sheet-kpi-col {{
            flex: 1 1 auto;
            min-width: 0;
        }}

        .agro-specimen-box {{
            position: relative;
            width: 108px;
            height: 92px;
            flex-shrink: 0;
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
        }}

        .agro-scan-line {{
            position: absolute;
            top: 0;
            left: 8px;
            right: 8px;
            height: 2px;
            background: linear-gradient(90deg, transparent, {OLIVE}, transparent);
            pointer-events: none;
            animation: agroScanSweep 4.4s ease-in-out infinite;
        }}

        .agro-sheet-kpi-label {{
            font-size: 13px;
            color: {INK_SECONDARY};
            margin-bottom: 2px;
        }}

        .agro-sheet-figure {{
            font-family: 'DM Sans', sans-serif;
            font-size: 32px;
            font-weight: 600;
            line-height: 1.08;
            color: {OLIVE_INK};
            font-variant-numeric: tabular-nums;
            margin-bottom: 4px;
        }}

        .agro-sheet-compare {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11.5px;
            color: {INK_MUTED};
            font-variant-numeric: tabular-nums;
            margin-bottom: 10px;
        }}

        .agro-mini-range-wrap {{
            margin-top: 4px;
        }}

        .agro-mini-range {{
            position: relative;
            height: 6px;
            background-color: {BG_BEIGE};
            border-radius: 999px;
            overflow: hidden;
        }}

        .agro-mini-range-span {{
            position: absolute;
            top: 0;
            bottom: 0;
            left: 22%;
            width: 52%;
            background: rgba(110, 127, 46, 0.35);
            border-radius: 999px;
            transform-origin: left center;
            animation: agroBarGrow 700ms cubic-bezier(0.22, 1, 0.36, 1) 180ms both;
        }}

        .agro-mini-range-dot {{
            position: absolute;
            top: -1px;
            left: 48%;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: {OLIVE};
        }}

        .agro-mini-range-labels {{
            display: flex;
            justify-content: space-between;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 10.5px;
            color: {INK_MUTED};
            margin-top: 4px;
            font-variant-numeric: tabular-nums;
        }}

        .agro-sheet-divider {{
            border: none;
            border-top: 1px solid {HAIRLINE};
            margin: 14px 0;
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
            margin-bottom: 14px;
        }}

        .agro-sheet-bar {{
            height: 100%;
            background: linear-gradient(90deg, {OLIVE} 0%, #86993D 100%);
            border-radius: 4px;
            transform-origin: left center;
            animation: agroBarGrow 750ms cubic-bezier(0.22, 1, 0.36, 1) 240ms both;
        }}

        .agro-sheet-cite {{
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-left: 3px solid {OLIVE};
            border-radius: 8px;
            padding: 10px 12px;
            font-size: 13px;
            line-height: 1.45;
            color: {INK_SECONDARY};
        }}

        .agro-sheet-cite strong {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11.5px;
            font-weight: 500;
            color: {INK_PRIMARY};
            display: block;
            margin-bottom: 4px;
        }}

        .agro-sheet-footer {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-top: 14px;
            padding-top: 10px;
            border-top: 1px solid {HAIRLINE};
            font-size: 12px;
            color: {INK_MUTED};
        }}

        .agro-pill-warn {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            font-weight: 500;
            color: {BROWN};
            background-color: {OCHRE_BG};
            border: 1px solid rgba(176, 120, 52, 0.28);
            border-radius: 999px;
            padding: 2px 8px;
        }}

        /* Franja de respaldo técnico de alto contraste */
        .agro-telemetry-band {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 16px;
            background-color: {BROWN};
            color: {BG_BEIGE};
            border-radius: 14px;
            padding: 18px 22px;
            margin: 26px 0 8px 0;
            box-shadow: 0 8px 22px rgba(91, 58, 34, 0.12);
        }}

        .agro-telemetry-cell {{
            border-left: 1px solid rgba(233, 220, 195, 0.18);
            padding-left: 16px;
        }}

        .agro-telemetry-cell:first-child {{
            border-left: none;
            padding-left: 0;
        }}

        .agro-telemetry-value {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 20px;
            font-weight: 500;
            color: #FBF7EE;
            line-height: 1.2;
            margin-bottom: 3px;
        }}

        .agro-telemetry-label {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11.5px;
            color: rgba(233, 220, 195, 0.84);
            line-height: 1.35;
        }}

        /* Encabezados de sección */
        .agro-section-label {{
            color: {OLIVE_INK};
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            letter-spacing: 0.01em;
            text-transform: none;
            margin: 36px 0 4px 0;
        }}

        .agro-section-heading {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: 28px;
            font-weight: 500;
            line-height: 1.15;
            margin: 0 0 20px 0;
        }}

        /* Espacios de trabajo editoriales: Rendimiento, Visión y Asistente. */
        .agro-workspace-intro {{
            position: relative;
            min-height: 178px;
            display: flex;
            align-items: center;
            overflow: hidden;
            border-bottom: 1px solid {HAIRLINE_STRONG};
            margin: 0 0 24px 0;
            padding: 12px 0 20px 0;
        }}

        .agro-workspace-copy {{
            position: relative;
            z-index: 2;
            max-width: 780px;
        }}

        .agro-workspace-eyebrow {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {OLIVE_INK};
            margin-bottom: 8px;
        }}

        .agro-workspace-intro h1 {{
            font-family: 'Fraunces', Georgia, serif !important;
            font-size: clamp(32px, 3.2vw, 44px) !important;
            line-height: 1.08 !important;
            letter-spacing: -0.025em;
            margin: 0 0 8px 0 !important;
        }}

        .agro-workspace-intro p {{
            font-size: 15px;
            line-height: 1.5;
            color: {INK_SECONDARY};
            margin: 0 0 12px 0;
        }}

        .agro-workspace-parcel {{
            display: inline-block;
            border: 1px solid {HAIRLINE_STRONG};
            border-radius: 999px;
            background: rgba(245, 238, 223, 0.86);
            color: {OLIVE_INK};
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            padding: 5px 11px;
        }}

        .agro-workspace-art {{
            position: absolute;
            top: 0;
            right: 0;
            width: 42%;
            height: 100%;
            background-size: cover;
            background-position: center;
            opacity: 0.86;
            -webkit-mask-image: linear-gradient(90deg, transparent, #000 42%);
            mask-image: linear-gradient(90deg, transparent, #000 42%);
        }}

        .agro-workspace-intro--assistant::after,
        .agro-workspace-intro--vision::after {{
            content: '';
            position: absolute;
            top: -70px;
            right: -42px;
            width: 300px;
            height: 300px;
            border: 1px solid rgba(110, 127, 46, 0.20);
            border-radius: 44% 56% 58% 42%;
            transform: rotate(-28deg);
            box-shadow: 0 0 0 28px rgba(110, 127, 46, 0.035),
                        0 0 0 58px rgba(110, 127, 46, 0.025);
            pointer-events: none;
        }}

        .st-key-agro_yield_form,
        .st-key-agro_yield_result,
        .st-key-agro_vision_result,
        .st-key-agro_assistant_query,
        .st-key-agro_assistant_controls,
        .st-key-agro_assistant_answer {{
            background: rgba(250, 245, 234, 0.88);
            border: 1px solid {HAIRLINE_STRONG};
            border-radius: 16px;
            padding: 22px 24px;
            box-shadow: 0 10px 26px rgba(91, 58, 34, 0.06);
        }}

        .st-key-agro_yield_result {{
            border-color: rgba(110, 127, 46, 0.55);
            min-height: 460px;
        }}

        .st-key-agro_vision_result {{
            min-height: 480px;
            border-color: rgba(176, 120, 52, 0.32);
        }}

        .st-key-agro_assistant_answer {{
            min-height: 430px;
        }}

        .st-key-agro_assistant_controls {{
            margin-top: 12px;
        }}

        .agro-workspace-card-heading h3 {{
            font-family: 'Fraunces', Georgia, serif !important;
            font-size: 25px !important;
            line-height: 1.15;
            color: {INK_PRIMARY};
            margin: 0 0 8px 0 !important;
        }}

        .agro-workspace-card-heading p {{
            font-size: 13px;
            color: {INK_SECONDARY};
            margin: 0 0 14px 0;
        }}

        .st-key-agro_yield_form [data-testid="stHorizontalBlock"]:has(button[key^="preset_parcela_"]) {{
            gap: 6px !important;
        }}

        .st-key-agro_yield_form [data-testid="stWidgetLabel"] p,
        .st-key-agro_vision_photo [data-testid="stWidgetLabel"] p,
        .st-key-agro_assistant_query [data-testid="stWidgetLabel"] p {{
            font-size: 12px !important;
            font-weight: 600 !important;
        }}

        .st-key-agro_yield_form button[kind="primary"],
        .st-key-agro_vision_photo button[kind="primary"],
        .st-key-agro_assistant_query button[kind="primary"] {{
            min-height: 44px !important;
            font-weight: 600 !important;
        }}

        .agro-yield-summary-label {{
            font-family: 'IBM Plex Mono', monospace;
            color: {OLIVE_INK};
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 0.06em;
            margin-bottom: 6px;
        }}

        .agro-yield-summary-value {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: clamp(56px, 5vw, 76px);
            line-height: 1;
            color: {OLIVE_INK};
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}

        .agro-yield-summary-value span {{
            font-size: 30px;
            color: {OLIVE_INK};
        }}

        .agro-yield-summary-meta {{
            display: flex;
            justify-content: space-between;
            gap: 14px;
            border-top: 1px solid {HAIRLINE};
            margin-top: 22px;
            padding-top: 13px;
            font-size: 12px;
            color: {INK_SECONDARY};
        }}

        .agro-yield-summary-model {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 10px;
            color: {INK_MUTED};
            margin-top: 10px;
        }}

        .agro-workspace-empty {{
            min-height: 315px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 30px;
        }}

        .agro-workspace-empty-mark {{
            color: {OLIVE};
            font-size: 40px;
            line-height: 1;
            margin-bottom: 14px;
        }}

        .agro-workspace-empty h3 {{
            font-family: 'Fraunces', Georgia, serif !important;
            font-size: 25px !important;
            margin: 0 0 8px 0 !important;
        }}

        .agro-workspace-empty p {{
            color: {INK_SECONDARY};
            font-size: 13px;
            max-width: 320px;
        }}

        .agro-vision-sample {{
            position: relative;
            overflow: hidden;
            border-radius: 14px;
            margin: 0 0 10px 0;
            box-shadow: 0 10px 24px rgba(33, 49, 18, 0.15);
        }}

        .agro-vision-sample img {{
            display: block;
            width: 100%;
            aspect-ratio: 1.65;
            object-fit: cover;
        }}

        .agro-vision-sample figcaption {{
            position: absolute;
            left: 16px;
            bottom: 15px;
            background: rgba(33, 49, 18, 0.72);
            color: #FBF7EE;
            font-size: 11px;
            padding: 6px 10px;
            border-radius: 999px;
        }}

        .agro-vision-steps,
        .agro-assistant-steps {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            border-top: 1px solid {HAIRLINE_STRONG};
            margin-top: 26px;
            padding-top: 18px;
        }}

        .agro-vision-steps > div {{
            display: flex;
            flex-direction: column;
            gap: 4px;
            flex: 1;
        }}

        .agro-vision-steps strong,
        .agro-assistant-steps span {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 17px;
            font-weight: 500;
            color: {INK_PRIMARY};
        }}

        .agro-vision-steps span {{
            color: {INK_SECONDARY};
            font-size: 12px;
        }}

        .agro-assistant-steps b {{
            color: {OLIVE};
        }}

        .agro-assistant-steps .agro-assistant-review {{
            color: {OCHRE};
        }}

        .st-key-agro_assistant_query [data-testid="stHorizontalBlock"] button {{
            font-size: 11px !important;
            padding-left: 8px !important;
            padding-right: 8px !important;
        }}

        .st-key-agro_assistant_sources {{
            background: rgba(233, 220, 195, 0.42);
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 16px;
            margin-top: 18px;
        }}

        @media (max-width: 860px) {{
            .agro-workspace-intro {{ min-height: 190px; }}
            .agro-workspace-art {{ opacity: 0.22; width: 65%; }}
            .agro-workspace-intro h1 {{ font-size: 31px !important; }}
            .agro-vision-steps,
            .agro-assistant-steps {{ flex-wrap: wrap; }}
        }}

        /* Tarjetas modulares y escenarios con micro-interacción táctil */
        .agro-module-item {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 16px;
            transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
                        box-shadow 180ms cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .agro-module-item:hover {{
            transform: translateY(-3px);
            border-color: rgba(110, 127, 46, 0.45);
            box-shadow: 0 8px 20px rgba(91, 58, 34, 0.08);
        }}

        .agro-module-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 10px;
        }}

        .agro-icon-badge {{
            width: 32px;
            height: 32px;
            border-radius: 8px;
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            display: inline-flex;
            align-items: center;
            justify-content: center;
            color: {OLIVE_INK};
            flex-shrink: 0;
        }}

        .agro-mono-index {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            font-weight: 500;
            color: {OLIVE_INK};
            font-variant-numeric: tabular-nums;
            margin-bottom: 0;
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

        .agro-scenario-card {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 20px;
            height: 184px;
            box-sizing: border-box;
            margin-bottom: 12px;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            gap: 8px;
            transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1),
                        border-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
                        box-shadow 180ms cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .agro-scenario-card:hover {{
            transform: translateY(-3px);
            border-color: rgba(110, 127, 46, 0.45);
            box-shadow: 0 8px 20px rgba(91, 58, 34, 0.08);
        }}

        .agro-scenario-title {{
            font-family: 'Fraunces', Georgia, serif;
            color: {INK_PRIMARY};
            font-size: 18px;
            font-weight: 500;
            line-height: 1.25;
            margin: 0;
        }}

        .agro-scenario-body {{
            color: {INK_SECONDARY};
            font-size: 14px;
            line-height: 1.5;
            margin: 0;
        }}

        /* Gráfico calibrado de intervalo conformal (Escenario 1) */
        .agro-interval-card {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 18px 20px;
            margin: 14px 0 8px 0;
        }}

        .agro-interval-head {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 12px;
        }}

        .agro-interval-title {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 16px;
            font-weight: 500;
            color: {INK_PRIMARY};
        }}

        .agro-interval-sub {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            color: {INK_MUTED};
            font-variant-numeric: tabular-nums;
        }}

        .agro-interval-track {{
            position: relative;
            height: 14px;
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 999px;
            margin: 8px 0;
            overflow: visible;
        }}

        .agro-interval-band {{
            position: absolute;
            top: 1px;
            bottom: 1px;
            background: linear-gradient(90deg, rgba(110, 127, 46, 0.28), rgba(110, 127, 46, 0.48));
            border-radius: 999px;
            transform-origin: left center;
            animation: agroBarGrow 700ms cubic-bezier(0.22, 1, 0.36, 1) both;
        }}

        .agro-interval-point {{
            position: absolute;
            top: -3px;
            width: 18px;
            height: 18px;
            margin-left: -9px;
            border-radius: 50%;
            background-color: {OLIVE};
            border: 3px solid {CARD_BG};
            box-shadow: 0 2px 6px rgba(91, 58, 34, 0.25);
        }}

        .agro-interval-ticks {{
            display: flex;
            justify-content: space-between;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            color: {INK_MUTED};
            margin-top: 8px;
            font-variant-numeric: tabular-nums;
        }}

        /* Panel visual circular y clases (Escenario 2) */
        .agro-vision-panel {{
            display: flex;
            align-items: center;
            gap: 24px;
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 14px;
            padding: 20px 22px;
            margin: 12px 0;
        }}

        .agro-gauge-wrap {{
            position: relative;
            width: 108px;
            height: 108px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .agro-gauge-center {{
            position: absolute;
            text-align: center;
        }}

        .agro-gauge-pct {{
            font-family: 'DM Sans', sans-serif;
            font-size: 22px;
            font-weight: 600;
            color: {INK_PRIMARY};
            line-height: 1.05;
            font-variant-numeric: tabular-nums;
        }}

        .agro-gauge-lbl {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 10px;
            color: {INK_MUTED};
        }}

        .agro-gauge-ring {{
            animation: agroRingFill 820ms cubic-bezier(0.22, 1, 0.36, 1) both;
        }}

        .agro-class-col {{
            flex: 1 1 auto;
            min-width: 0;
        }}

        .agro-class-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 8px;
            margin-bottom: 10px;
        }}

        .agro-class-pill {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            padding: 8px 10px;
            border-radius: 8px;
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            color: {INK_MUTED};
        }}

        .agro-class-pill--active-ok {{
            background-color: rgba(110, 127, 46, 0.14);
            border-color: {OLIVE};
            color: {OLIVE_INK};
            font-weight: 500;
        }}

        .agro-class-pill--active-warn {{
            background-color: {OCHRE_BG};
            border-color: {OCHRE};
            color: {BROWN};
            font-weight: 500;
        }}

        /* Traza horizontal LangGraph animada */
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
            padding: 4px 9px;
            animation: agroFadeUp 320ms cubic-bezier(0.22, 1, 0.36, 1) both;
        }}

        .agro-trace-node--hitl {{
            background-color: {OCHRE_BG};
            border-color: {OCHRE};
            color: {BROWN};
        }}

        .agro-trace-node--ok {{
            background-color: rgba(110, 127, 46, 0.14);
            border-color: {OLIVE};
            color: {OLIVE_INK};
        }}

        .agro-trace-arrow {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 12px;
            color: {OLIVE_INK};
        }}

        /* Tarjeta visual n8n (Escenario 3) */
        .agro-n8n-card {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE};
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 8px;
        }}

        .agro-n8n-head {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            margin-bottom: 8px;
        }}

        .agro-n8n-badge {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11.5px;
            font-weight: 500;
            padding: 3px 9px;
            border-radius: 999px;
            border: 1px solid {HAIRLINE_STRONG};
            background-color: {BG_BEIGE};
            color: {INK_PRIMARY};
        }}

        .agro-n8n-badge--ok {{
            background-color: rgba(110, 127, 46, 0.15);
            border-color: {OLIVE};
            color: {OLIVE_INK};
        }}

        .agro-n8n-badge--warn {{
            background-color: {OCHRE_BG};
            border-color: {OCHRE};
            color: {BROWN};
        }}

        .agro-n8n-dests {{
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin: 6px 0 8px 0;
        }}

        .agro-n8n-chip {{
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            color: {INK_SECONDARY};
            background-color: {BG_BEIGE};
            border: 1px solid {HAIRLINE};
            border-radius: 6px;
            padding: 3px 8px;
        }}

        .agro-n8n-detail {{
            font-size: 13px;
            line-height: 1.45;
            color: {INK_SECONDARY};
            margin: 0;
        }}

        /* Diagrama SVG animado de Arquitectura */
        .agro-arch-canvas {{
            background-color: {CARD_BG};
            border: 1px solid {HAIRLINE_STRONG};
            border-radius: 16px;
            padding: 18px 20px;
            margin: 8px 0 22px 0;
            box-shadow: 0 6px 18px rgba(91, 58, 34, 0.05);
            overflow-x: auto;
        }}

        .agro-svg-flow {{
            stroke-dasharray: 6 6;
            animation: agroFlowDash 1.4s linear infinite;
        }}

        /* Barra ética inferior */
        .agro-ethics-bar {{
            background-color: {BROWN};
            color: {BG_BEIGE};
            border-radius: 12px;
            padding: 16px 20px;
            margin-top: 36px;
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

        @media (prefers-reduced-motion: reduce) {{
            .agro-reveal,
            .agro-sig-dot,
            .agro-scan-line,
            .agro-mini-range-span,
            .agro-sheet-bar,
            .agro-interval-band,
            .agro-gauge-ring,
            .agro-trace-node,
            .agro-svg-flow {{
                animation: none !important;
                transform: none !important;
                opacity: 1 !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
