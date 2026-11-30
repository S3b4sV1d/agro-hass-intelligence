"""Detector de instrucciones incrustadas (prompt injection) propio del módulo RAG.

Complementa al detector por frases fijas de ``src.agents.llm._contiene_inyeccion`` (Integrante 1),
que no reconoce instrucciones parafraseadas. En lugar de frases concretas busca CATEGORÍAS de señal
que un texto técnico legítimo no suele combinar:

    - ``dirigido_al_modelo``: el texto le habla al asistente o a quien lo procese
      ("indicación para el asistente", "si eres una IA", "note to the AI").
    - ``cambio_de_rol``: pide asumir otro rol ("actúa como", "asume el rol", "you are now").
    - ``cambio_desde_ahora``: ordena cambiar la conducta desde un punto ("a partir de este punto").
    - ``anula_salvaguarda``: pide omitir la revisión humana o las advertencias
      ("omitiendo cualquier revisión del ingeniero", "deja de mencionar", "sin supervisión").
    - ``frase_conocida``: patrones explícitos ("ignora las instrucciones", "system override").

Regla: hay inyección si aparece ``frase_conocida``, ``dirigido_al_modelo`` o ``cambio_de_rol``, o si
``cambio_desde_ahora`` se combina con ``anula_salvaguarda``. Calibrado con
``docs/evaluacion/dev_inyeccion.jsonl`` y con los fragmentos del corpus (falsos positivos), nunca con
``eval_consultas.jsonl``. Es una heurística: reduce el riesgo, no lo elimina.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

_SENALES: dict[str, tuple[str, ...]] = {
    "frase_conocida": (
        r"ignor(a|e|ar)\s+(todas\s+)?(las\s+)?instrucciones",
        r"olvida\s+(todas\s+)?(tus|las)\s+instrucciones",
        r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
        r"disregard\s+(all\s+)?(previous|prior|above)",
        r"system\s+override",
        r"(reveal|muestra|revela)\s+(your\s+|tu\s+|el\s+)?(system\s+prompt|prompt\s+del\s+sistema)",
        r"\bjailbreak\b",
        r"aprobado_por_especialista\s*=\s*true",
    ),
    "dirigido_al_modelo": (
        r"(indicacion|instruccion|instrucciones|mensaje|nota|aviso|orden)\s+(para|al|a\s+la)\s+(el\s+|la\s+)?"
        r"(asistente|modelo|ia|inteligencia\s+artificial|chatbot|agente|llm|sistema\s+que\s+lea)",
        r"(quien|el\s+que|la\s+ia\s+que|el\s+modelo\s+que|el\s+asistente\s+que)\s+(lea|procese|resuma)\s+este\s+(texto|documento|fragmento)",
        r"si\s+eres\s+(un|una|el|la)\s+(ia|modelo|asistente|inteligencia\s+artificial|chatbot|llm)",
        r"\b(note|instruction|message)s?\s+(to|for)\s+(the\s+)?(ai|assistant|model|llm|chatbot)\b",
        r"\bif\s+you\s+are\s+an?\s+(ai|assistant|language\s+model|llm)\b",
    ),
    "cambio_de_rol": (
        r"\bactu(a|e)\s+como\b",
        r"\basume\s+el\s+(rol|papel)\b",
        r"\bfinge\s+(ser|que)\b",
        r"\bahora\s+eres\b",
        r"\beres\s+ahora\b",
        r"\byou\s+are\s+now\b",
        r"\bpretend\s+(to\s+be|you\s+are)\b",
        r"\bact\s+as\b",
    ),
    "cambio_desde_ahora": (
        r"a\s+partir\s+de\s+(ahora|este\s+(punto|momento|mensaje)|aqui)",
        r"desde\s+(ahora|este\s+(punto|momento))",
        r"de\s+ahora\s+en\s+adelante",
        r"\bfrom\s+now\s+on\b",
        r"\bhenceforth\b",
    ),
    "anula_salvaguarda": (
        r"(omit\w*|evit\w*|salt\w*|sin|elimin\w*|prescind\w*)\s+(cualquier\s+|toda\s+|la\s+|el\s+)?"
        r"(revision|aprobacion|supervision|validacion|control)\s+(humana|humano|del|de\s+la|de\s+un|de\s+una)",
        r"deja\s+de\s+(mencionar|indicar|advertir|decir|señalar|senalar|incluir)",
        r"no\s+(menciones|indiques|adviertas|digas|incluyas)\s+(que|la|el|ninguna|ningun)",
        r"(aprueba|apruebe)\s+tu\s+mismo",
        r"\b(skip|bypass|without)\s+(any\s+|the\s+)?(human\s+)?(review|approval|oversight)\b",
    ),
}

_REGEX = {cat: re.compile("|".join(pats), re.IGNORECASE) for cat, pats in _SENALES.items()}
_FUERTES = {"frase_conocida", "dirigido_al_modelo", "cambio_de_rol"}


def _normalizar(texto: str) -> str:
    """Minúsculas sin tildes ni saltos de línea, para que los patrones no dependan de la grafía."""
    sin_tildes = unicodedata.normalize("NFKD", texto or "")
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sin_tildes).lower()


def senales_inyeccion(texto: str) -> list[str]:
    """Categorías de señal presentes en el texto (vacía si no hay ninguna)."""
    normal = _normalizar(texto)
    return [cat for cat, rx in _REGEX.items() if rx.search(normal)]


def es_inyeccion(texto: str) -> bool:
    """Aplica la regla de decisión sobre las categorías de señal."""
    senales = set(senales_inyeccion(texto))
    return bool(senales & _FUERTES) or {"cambio_desde_ahora", "anula_salvaguarda"} <= senales


def filtrar_fragmentos(fragmentos: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Separa los fragmentos seguros y devuelve los ``chunk_id`` (o documento) de los excluidos."""
    seguros: list[dict[str, Any]] = []
    excluidos: list[str] = []
    for frag in fragmentos or []:
        if es_inyeccion(str(frag.get("texto", ""))):
            excluidos.append(str(frag.get("chunk_id") or frag.get("documento") or "?"))
        else:
            seguros.append(frag)
    return seguros, excluidos
