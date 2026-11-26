"""Integración con LLM (Gemini por defecto, OpenAI opcional) y síntesis estructurada."""

from typing import Any

from configs import settings
from src.schemas import FichaParcela

SYSTEM_PROMPT = (
    "Eres un asistente de Agricultura de precisión / agroexportación. "
    "No inventes resultados, procedimientos o referencias; distingue predicción "
    "estadística, hallazgo visual y evidencia textual. Si no existen fuentes "
    "pertinentes, declara que no hay respaldo documental. No atribuir etiología "
    "definitiva a manchas foliares ni prescribir tratamientos fitosanitarios; "
    "el sistema ofrece alertas preliminares."
)

_PLACEHOLDERS = {
    "",
    "your_gemini_api_key_here",
    "your_openai_api_key_here",
}

_INTERVENTION_KEYWORDS = (
    "insumo",
    "fungicida",
    "pesticida",
    "plaguicida",
    "aplicar",
    "tratamiento",
    "intervencion",
    "intervención",
    "fumigar",
    "dosis",
)


def has_valid_api_key(provider: str | None = None) -> bool:
    """Indica si el proveedor indicado tiene una clave API configurada."""
    prov = (provider or settings.LLM_PROVIDER).strip().lower()
    if prov == "gemini":
        return settings.GOOGLE_API_KEY not in _PLACEHOLDERS
    if prov == "openai":
        return settings.OPENAI_API_KEY not in _PLACEHOLDERS
    return False


def get_llm(provider: str | None = None) -> Any | None:
    """Devuelve el cliente ChatModel configurado (Gemini por defecto) o None si no hay clave."""
    prov = (provider or settings.LLM_PROVIDER).strip().lower()
    if not has_valid_api_key(prov):
        return None

    if prov == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError:
            return None
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.1,
        )

    if prov == "openai":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError:
            return None
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.1,
        )

    return None


def _requiere_intervencion(consulta_usuario: str, fragmentos: list[dict[str, Any]]) -> bool:
    """Detecta menciones a insumos o intervenciones agronómicas que exigen control humano."""
    texto_combinado = " ".join(
        [consulta_usuario.lower()] + [str(f.get("texto", "")).lower() for f in fragmentos]
    )
    return any(kw in texto_combinado for kw in _INTERVENTION_KEYWORDS)


def _formatear_fuentes(rag: dict[str, Any]) -> list[str]:
    """Formatea citas verificables documento + página desde los fragmentos RAG."""
    if not rag.get("hay_respaldo"):
        return []
    return [
        f"{frag['documento']} p.{frag['pagina']}"
        for frag in rag.get("fragmentos", [])
        if "documento" in frag and "pagina" in frag
    ]


def _sintesis_determinista(
    prediccion: dict[str, Any],
    hallazgo_visual: dict[str, Any],
    rag: dict[str, Any],
    consulta_usuario: str,
    incertidumbre: str,
    requiere_aprobacion_humana: bool,
) -> FichaParcela:
    """Construye una FichaParcela válida exclusivamente con datos computados."""
    fuentes = _formatear_fuentes(rag)
    fragmentos = rag.get("fragmentos", [])
    clase = str(hallazgo_visual.get("clase", "no_evaluable"))
    confianza = float(hallazgo_visual.get("confianza", 0.0))
    rendimiento = float(prediccion.get("rendimiento_estimado_t_ha", 0.0))
    requiere = requiere_aprobacion_humana or _requiere_intervencion(consulta_usuario, fragmentos)

    if not fuentes:
        recomendacion = (
            "No existe respaldo documental en los manuales cargados para esta consulta. "
            "Se recomienda revisión directa del ingeniero agrónomo antes de tomar decisiones."
        )
    elif clase == "no_evaluable" or not hallazgo_visual.get("es_evaluable", True):
        recomendacion = (
            "Imagen no evaluable o de baja confianza; repetir captura con mejor iluminación "
            "y realizar inspección presencial según " + ", ".join(fuentes) + "."
        )
    elif clase in {"mancha_visible", "dano_mecanico"}:
        recomendacion = (
            f"Alerta preliminar visual ({clase}, confianza {confianza:.0%}). "
            "Priorizar inspección presencial de la parcela con aprobación del especialista "
            f"conforme a {', '.join(fuentes)}."
        )
    else:
        recomendacion = (
            f"Mantener monitoreo periódico de la parcela (rendimiento estimado {rendimiento:.2f} t/ha) "
            f"siguiendo los protocolos de {', '.join(fuentes)}."
        )

    return FichaParcela(
        parcela=str(prediccion.get("parcela", "P-01")),
        rendimiento_estimado_t_ha=rendimiento,
        hallazgo_visual=f"{clase} (confianza {confianza:.0%})",
        incertidumbre=incertidumbre,
        fuentes=fuentes,
        recomendacion_de_monitoreo=recomendacion,
        requiere_aprobacion_humana=requiere,
    )


def sintetizar_con_llm(
    datos_parcela: dict[str, Any],
    prediccion: dict[str, Any],
    hallazgo_visual: dict[str, Any],
    rag: dict[str, Any],
    consulta_usuario: str,
    incertidumbre: str,
    requiere_aprobacion_humana: bool,
) -> tuple[FichaParcela, str]:
    """Sintetiza la ficha estructurada usando Gemini/OpenAI con fallback determinista."""
    fuentes = _formatear_fuentes(rag)
    fragmentos = rag.get("fragmentos", [])
    requiere_forzado = requiere_aprobacion_humana or _requiere_intervencion(
        consulta_usuario, fragmentos
    )

    llm = get_llm()
    if llm is None:
        ficha = _sintesis_determinista(
            prediccion=prediccion,
            hallazgo_visual=hallazgo_visual,
            rag=rag,
            consulta_usuario=consulta_usuario,
            incertidumbre=incertidumbre,
            requiere_aprobacion_humana=requiere_forzado,
        )
        return ficha, "fallback_determinista"

    try:
        from langchain_core.messages import HumanMessage, SystemMessage

        structured_llm = llm.with_structured_output(FichaParcela)
        prompt_usuario = (
            f"Consulta del usuario: {consulta_usuario}\n"
            f"Datos de parcela: {datos_parcela}\n"
            f"Predicción ML: {prediccion}\n"
            f"Hallazgo visual CV: {hallazgo_visual}\n"
            f"Incertidumbre calculada: {incertidumbre}\n"
            f"Fragmentos RAG recuperados: {fragmentos}\n"
            f"Fuentes permitidas (solo usar estas): {fuentes}\n"
            "Genera la FichaParcela estructurada respetando las fuentes permitidas."
        )
        ficha = structured_llm.invoke(
            [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt_usuario)]
        )
        # Garantizar invariantes éticas y trazabilidad de fuentes sobre la salida del LLM.
        ficha_validada = FichaParcela(
            parcela=str(prediccion.get("parcela", ficha.parcela)),
            rendimiento_estimado_t_ha=float(
                prediccion.get("rendimiento_estimado_t_ha", ficha.rendimiento_estimado_t_ha)
            ),
            hallazgo_visual=ficha.hallazgo_visual,
            incertidumbre=incertidumbre,
            fuentes=fuentes,
            recomendacion_de_monitoreo=ficha.recomendacion_de_monitoreo,
            requiere_aprobacion_humana=bool(ficha.requiere_aprobacion_humana or requiere_forzado),
        )
        return ficha_validada, f"{settings.LLM_PROVIDER}:live"
    except Exception:
        ficha = _sintesis_determinista(
            prediccion=prediccion,
            hallazgo_visual=hallazgo_visual,
            rag=rag,
            consulta_usuario=consulta_usuario,
            incertidumbre=incertidumbre,
            requiere_aprobacion_humana=requiere_forzado,
        )
        return ficha, "fallback_por_error_api"
