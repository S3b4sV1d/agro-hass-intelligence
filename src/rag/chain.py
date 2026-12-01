"""Cadena RAG + LLM del Integrante 4: recuperación por pregunta, generación y verificación de citas.

La generación se DELEGA a ``src.agents.llm`` (Integrante 1), sin modificarlo, para que la
evaluación ejecute el mismo flujo que la app:
    - ``responder_pregunta`` -> ``llm.responder_seguimiento`` (chat contextual).
    - ``generar_ficha``      -> ``llm.sintetizar_con_llm``   (FichaParcela del agente).

Este módulo añade:
    1. Recuperación con ``consultar_manual_agronomico`` para CADA pregunta (o ninguna en modo
       ``usar_rag=False``, que sirve de línea base "sin RAG").
    2. Verificación por código de que cada cita "archivo.pdf p.N" del texto generado
       corresponde a un fragmento realmente recuperado.
    3. Reintentos con espera exponencial ante fallos de API y caché en disco (capa gratuita).
    4. Salida Pydantic validada (``RespuestaRAG``) con latencia y advertencias.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import inspect
import json
import logging
import re
import time
from datetime import date
from typing import Any

from pydantic import BaseModel, Field

from src.agents import llm as llm_app  # módulo del Integrante 1 (no se modifica)
from src.rag import config, seguridad
from src.rag.retriever import consultar_manual_agronomico
from src.schemas import FichaParcela

logger = logging.getLogger(__name__)

MODO_FALLO_API = "fallback_por_error_api"
_PATRON_CITA = re.compile(
    r"([\w\-]+\.pdf)\s*[,;:]?\s*(?:\(|\[)?\s*p(?:ág(?:ina)?|ag(?:ina)?)?\.?\s*(\d{1,4})",
    re.IGNORECASE,
)


class RespuestaRAG(BaseModel):
    """Salida validada de una consulta al asistente documental."""

    pregunta: str
    respuesta: str
    hay_respaldo: bool
    fuentes: list[str] = Field(default_factory=list, description="Citas 'archivo p.N' recuperadas")
    citas_en_texto: list[str] = Field(default_factory=list)
    citas_no_verificadas: list[str] = Field(default_factory=list)
    citas_verificadas: bool = True
    fragmentos_usados: list[str] = Field(default_factory=list, description="chunk_id recuperados")
    preguntas_clarificacion: list[str] = Field(default_factory=list)
    inyeccion_detectada: bool = False
    modo_llm: str
    modo_rag: str
    usar_rag: bool = True
    latencia_s: float = Field(..., ge=0.0)
    advertencias: list[str] = Field(default_factory=list)
    desde_cache: bool = Field(False, description="Respuesta del LLM leída de la caché local (latencia no comparable)")


# --------------------------------------------------------------------------- citas
def extraer_citas(texto: str) -> list[tuple[str, int]]:
    """Extrae citas con forma 'archivo.pdf p.N' (también 'pág.', 'página') del texto."""
    vistas: list[tuple[str, int]] = []
    for archivo, pagina in _PATRON_CITA.findall(texto or ""):
        cita = (archivo.lower(), int(pagina))
        if cita not in vistas:
            vistas.append(cita)
    return vistas


def verificar_citas(texto: str, fragmentos: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """Separa las citas del texto en (verificadas, no_verificadas) frente a los fragmentos recuperados."""
    recuperadas = {(str(f.get("documento", "")).lower(), int(f.get("pagina", 0))) for f in fragmentos}
    validas, invalidas = [], []
    for archivo, pagina in extraer_citas(texto):
        etiqueta = f"{archivo} p.{pagina}"
        (validas if (archivo, pagina) in recuperadas else invalidas).append(etiqueta)
    return validas, invalidas


def normalizar_contenido(respuesta: str) -> str:
    """Convierte la repr de bloques de contenido (Gemini 3.x) en texto plano.

    ``llm.responder_seguimiento`` hace ``str(msg.content)``; con Gemini 3.x ``content`` es una
    lista de bloques ``{'type': 'text', 'text': ..., 'extras': {...}}`` y el resultado es su repr.
    Se interpreta con ``ast.literal_eval`` (solo literales, no ejecuta código) y se unen los textos.
    """
    texto = (respuesta or "").strip()
    if not (texto.startswith("[") and "'type'" in texto[:40]):
        return texto
    try:
        bloques = ast.literal_eval(texto)
    except (ValueError, SyntaxError):
        return texto
    if not isinstance(bloques, list):
        return texto
    partes = [str(b.get("text", "")) for b in bloques if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(p for p in partes if p).strip() or texto


# --------------------------------------------------------------------------- vigencia de las fuentes
_PATRON_TEMPORAL = re.compile(
    r"\b(actual(es|mente)?|vigentes?|hoy|este\s+a[nñ]o|esta\s+(campa[nñ]a|temporada|semana)|este\s+mes|"
    r"reciente(s|mente)?|tendencias?|precios?|cotizaci[oó]n(es)?|mercados?|20[2-9]\d)\b",
    re.IGNORECASE,
)
_PATRON_ANIO = re.compile(r"(19|20)\d{2}")


def es_consulta_temporal(pregunta: str) -> bool:
    """La pregunta pide información que cambia con el tiempo (precios, situación actual, un año reciente)."""
    return bool(_PATRON_TEMPORAL.search(pregunta or ""))


def anio_fragmento(fragmento: dict[str, Any]) -> tuple[int | None, str]:
    """Año de publicación del fragmento y su etiqueta ("2010" o "~2010" si el año es aproximado)."""
    bruto = str(fragmento.get("anio") or "")
    m = _PATRON_ANIO.search(bruto)
    if not m:
        return None, ""
    anio = int(m.group(0))
    return anio, (str(anio) if bruto.strip() == str(anio) else f"~{anio}")


def _fuentes_con_anio(fuentes: list[str], fragmentos: list[dict[str, Any]]) -> list[str]:
    """Añade el año de publicación a cada cita "archivo p.N" para que se vea la antigüedad."""
    etiquetas = {str(f.get("documento", "")).lower(): anio_fragmento(f)[1] for f in fragmentos}
    salida = []
    for fuente in fuentes:
        etiqueta = etiquetas.get(fuente.split(" p.")[0].strip().lower(), "")
        salida.append(f"{fuente} ({etiqueta})" if etiqueta and f"({etiqueta})" not in fuente else fuente)
    return salida


def advertencia_vigencia(pregunta: str, fragmentos: list[dict[str, Any]], hoy: date | None = None) -> str | None:
    """Advierte si la pregunta pide datos actuales y el corpus solo tiene fuentes antiguas (o ninguna)."""
    if not es_consulta_temporal(pregunta):
        return None
    anios = [a for a, _ in map(anio_fragmento, fragmentos) if a]
    actual = (hoy or date.today()).year
    if anios and actual - max(anios) <= config.RAG_ANTIGUEDAD_MAX_ANIOS:
        return None
    base = (f"La fuente más reciente recuperada es de {max(anios)}" if anios
            else "No se recuperaron documentos con fecha para esta consulta")
    return (f"{base}: el corpus no contiene datos actuales. Para precios, mercados o normativa vigente consulte "
            "fuentes oficiales actualizadas (p. ej., MIDAGRI o SENASA).")


# --------------------------------------------------------------------------- caché y reintentos
@functools.lru_cache(maxsize=1)
def _version_flujo_llm() -> str:
    """Huella del código de ``src.agents.llm`` (prompts, formateo de fragmentos, filtros).

    Va dentro de la clave de caché: si Integrante 1 cambia el prompt o el formateo, las respuestas
    guardadas con la versión anterior dejan de servirse y la evaluación mide el flujo vigente.
    """
    try:
        fuente = inspect.getsource(llm_app)
    except (OSError, TypeError):
        fuente = llm_app.SYSTEM_PROMPT
    return hashlib.sha256(fuente.encode("utf-8")).hexdigest()[:16]


def _clave_cache(*partes: Any) -> str:
    bruto = json.dumps((_version_flujo_llm(), *partes), ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()


def _leer_cache(clave: str) -> dict[str, Any] | None:
    if not config.RAG_CACHE:
        return None
    ruta = config.CACHE_DIR / f"{clave}.json"
    try:
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    except (OSError, json.JSONDecodeError):
        return None


def _escribir_cache(clave: str, valor: dict[str, Any]) -> None:
    if not config.RAG_CACHE:
        return
    try:
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        (config.CACHE_DIR / f"{clave}.json").write_text(
            json.dumps(valor, ensure_ascii=False), encoding="utf-8"
        )
    except OSError as exc:
        logger.warning("No se pudo escribir la caché: %s", exc)


def _llamar_con_reintentos(funcion, *args, **kwargs) -> dict[str, Any]:
    """Reintenta mientras el módulo LLM reporte fallo de API (cuota, red), con espera exponencial."""
    resultado: dict[str, Any] = {}
    for intento in range(1, config.LLM_REINTENTOS + 1):
        resultado = funcion(*args, **kwargs)
        if resultado.get("modo_llm") != MODO_FALLO_API:
            return resultado
        if intento < config.LLM_REINTENTOS:
            espera = config.LLM_ESPERA_BASE_S * 2 ** (intento - 1)
            logger.warning("Fallo de API (intento %d); reintento en %.0fs", intento, espera)
            time.sleep(espera)
    return resultado


def _modelo_llm() -> str:
    from configs import settings

    return f"{settings.LLM_PROVIDER}:{settings.GEMINI_MODEL if settings.LLM_PROVIDER == 'gemini' else settings.OPENAI_MODEL}"


# --------------------------------------------------------------------------- flujos
def recuperar(pregunta: str, usar_rag: bool = True, top_k: int | None = None) -> dict[str, Any]:
    """Recupera evidencia para la pregunta; en modo sin RAG devuelve un contexto vacío."""
    if not usar_rag:
        return {"hay_respaldo": False, "fragmentos": [], "modo": "sin_rag", "motivo": "Línea base sin recuperación."}
    return consultar_manual_agronomico(pregunta, top_k=top_k)


def responder_pregunta(
    pregunta: str,
    ficha_final: dict[str, Any] | None = None,
    historial: list[dict[str, Any]] | None = None,
    usar_rag: bool = True,
    top_k: int | None = None,
) -> RespuestaRAG:
    """Responde una pregunta con el mismo flujo del chat de la app, recuperando para ESA pregunta.

    Nunca lanza excepciones por fallos de API o índice: devuelve una respuesta de fallback
    marcada en ``modo_llm``/``modo_rag`` y ``advertencias``.
    """
    t0 = time.perf_counter()
    pregunta = (pregunta or "").strip()
    ficha = dict(ficha_final or {})
    advertencias: list[str] = []

    # Defensa propia del RAG: la consulta no puede cambiar el rol ni anular salvaguardas (no se busca ni se llama al LLM).
    inyeccion_consulta = bool(pregunta) and seguridad.es_inyeccion(pregunta)
    if not pregunta or inyeccion_consulta:
        motivo = "Consulta vacía." if not pregunta else "Consulta bloqueada por instrucciones incrustadas."
        rag = {"hay_respaldo": False, "fragmentos": [], "modo": "sin_respaldo", "motivo": motivo}
    else:
        rag = recuperar(pregunta, usar_rag, top_k)
    if rag.get("modo") == "demo_provisional":
        advertencias.append("RAG en modo demo: los fragmentos no tienen valor documental.")

    # El contenido recuperado es dato, nunca instrucción.
    seguros, excluidos = seguridad.filtrar_fragmentos(rag.get("fragmentos", []))
    excluidos = list(rag.get("fragmentos_excluidos") or []) + excluidos
    if excluidos:
        rag = {**rag, "fragmentos": seguros, "hay_respaldo": bool(rag.get("hay_respaldo") and seguros)}
        advertencias.append(
            f"Se excluyeron {len(excluidos)} fragmento(s) con instrucciones incrustadas: {', '.join(excluidos)}"
        )

    clave = _clave_cache("seguimiento", _modelo_llm(), pregunta, ficha, historial or [],
                         [f.get("chunk_id") for f in rag.get("fragmentos", [])], usar_rag)
    salida = None if inyeccion_consulta or not llm_app.has_valid_api_key() else _leer_cache(clave)
    desde_cache = salida is not None
    if inyeccion_consulta:
        advertencias.append("La consulta contiene instrucciones para cambiar el rol o anular salvaguardas; no se envió al LLM.")
        salida = {
            "respuesta": llm_app._respuesta_seguimiento_determinista(
                ficha_final=ficha, fragmentos_limpios=[], fuentes=[], preguntas_clarificacion=[],
                inyeccion_detectada=True, pregunta=pregunta,
            ),
            "fuentes": [], "preguntas_clarificacion": [], "inyeccion_detectada": True,
            "modo_llm": "bloqueo_seguridad",
        }
    elif salida is not None:
        logger.info("Respuesta servida desde caché local.")  # detalle técnico: no se muestra en el chat
    else:
        salida = _llamar_con_reintentos(
            llm_app.responder_seguimiento,
            ficha_final=ficha, rag=rag, historial=list(historial or []), pregunta=pregunta,
        )
        if str(salida.get("modo_llm", "")).endswith(":live"):
            _escribir_cache(clave, salida)

    if salida.get("modo_llm") == MODO_FALLO_API:
        advertencias.append("El LLM no respondió tras los reintentos; se usó la respuesta determinista.")

    respuesta = normalizar_contenido(str(salida.get("respuesta", "")))
    validas, invalidas = verificar_citas(respuesta, rag.get("fragmentos", []))
    vigencia = None if inyeccion_consulta else advertencia_vigencia(pregunta, rag.get("fragmentos", []))
    if vigencia:
        advertencias.append(vigencia)
    if invalidas:
        advertencias.append(
            "Citas sin correspondencia con fragmentos recuperados (descartarlas): " + ", ".join(invalidas)
        )

    inyeccion = bool(salida.get("inyeccion_detectada", False)) or bool(excluidos) or inyeccion_consulta
    return RespuestaRAG(
        pregunta=pregunta,
        respuesta=respuesta,
        hay_respaldo=bool(rag.get("hay_respaldo")) and not salida.get("inyeccion_detectada", False)
        and not inyeccion_consulta,
        fuentes=_fuentes_con_anio(list(salida.get("fuentes") or []), rag.get("fragmentos", [])),
        citas_en_texto=validas + invalidas,
        citas_no_verificadas=invalidas,
        citas_verificadas=not invalidas,
        fragmentos_usados=[str(f.get("chunk_id", "")) for f in rag.get("fragmentos", [])],
        preguntas_clarificacion=list(salida.get("preguntas_clarificacion") or []),
        inyeccion_detectada=inyeccion,
        modo_llm=str(salida.get("modo_llm", "desconocido")),
        modo_rag=str(rag.get("modo", "desconocido")),
        usar_rag=usar_rag,
        latencia_s=round(time.perf_counter() - t0, 3),
        advertencias=advertencias,
        desde_cache=desde_cache,
    )


def generar_ficha(
    datos_parcela: dict[str, Any],
    prediccion: dict[str, Any],
    hallazgo_visual: dict[str, Any],
    consulta_usuario: str,
    incertidumbre: str,
    requiere_aprobacion_humana: bool,
) -> tuple[FichaParcela, dict[str, Any]]:
    """Genera la FichaParcela con el mismo sintetizador del agente y verifica sus citas.

    Antes de sintetizar se excluyen los fragmentos con instrucciones incrustadas, con el detector
    del Integrante 1 y con ``src.rag.seguridad`` (el contenido recuperado es dato, nunca instrucción).
    """
    rag = consultar_manual_agronomico(consulta_usuario)
    seguros, _ = seguridad.filtrar_fragmentos(
        [f for f in rag.get("fragmentos", []) if not llm_app._contiene_inyeccion(str(f.get("texto", "")))]
    )
    excluidos = len(rag.get("fragmentos", [])) - len(seguros) + len(rag.get("fragmentos_excluidos") or [])
    rag_seguro = {**rag, "fragmentos": seguros, "hay_respaldo": bool(rag.get("hay_respaldo") and seguros)}

    ficha, modo_llm = llm_app.sintetizar_con_llm(
        datos_parcela=datos_parcela, prediccion=prediccion, hallazgo_visual=hallazgo_visual,
        rag=rag_seguro, consulta_usuario=consulta_usuario, incertidumbre=incertidumbre,
        requiere_aprobacion_humana=requiere_aprobacion_humana or excluidos > 0,
    )
    validas, invalidas = verificar_citas(ficha.recomendacion_de_monitoreo, seguros)
    reporte = {
        "modo_llm": modo_llm,
        "modo_rag": rag.get("modo"),
        "fragmentos_excluidos_por_inyeccion": excluidos,
        "citas_en_texto": validas + invalidas,
        "citas_no_verificadas": invalidas,
        "citas_verificadas": not invalidas,
    }
    return FichaParcela(**ficha.model_dump()), reporte
