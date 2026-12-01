"""Extracción, limpieza y segmentación (chunking) del corpus PDF con número de página.

Cada fragmento conserva el documento, la página del PDF (base 1) y un ID estable
``<doc_id>:p<pagina>:c<indice>``. Los fragmentos nunca cruzan páginas, para que la
cita documento+página sea exacta.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from pypdf import PdfReader

logger = logging.getLogger(__name__)
logging.getLogger("pypdf").setLevel(logging.ERROR)  # avisos de fuentes irrelevantes para el texto

# Parámetros de segmentación (en caracteres). Se registran en los metadatos del índice.
TAM_CHUNK = 900
SOLAPE = 150
MIN_CHARS_CHUNK = 80
# Una línea que se repite en >= esta fracción de páginas se considera encabezado/pie.
FRAC_ENCABEZADO = 0.5


@dataclass(frozen=True)
class Fragmento:
    """Unidad indexable con trazabilidad completa."""

    chunk_id: str
    doc_id: str
    archivo: str
    titulo: str
    institucion: str
    anio: str
    pagina: int
    texto: str
    sha1_texto: str


def _normalizar_linea(linea: str) -> str:
    """Clave para detectar encabezados repetidos (ignora dígitos y espacios)."""
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", linea)).strip().lower()


def extraer_paginas(ruta_pdf: Path) -> list[str]:
    """Devuelve el texto crudo de cada página (índice 0 = página 1)."""
    lector = PdfReader(str(ruta_pdf))
    paginas = []
    for i, pagina in enumerate(lector.pages):
        try:
            paginas.append(pagina.extract_text() or "")
        except Exception as exc:  # página corrupta: se deja vacía y se registra
            logger.warning("%s p.%d: error de extracción (%s)", ruta_pdf.name, i + 1, exc)
            paginas.append("")
    return paginas


def _lineas_repetidas(paginas: list[str]) -> set[str]:
    """Detecta encabezados y pies de página que se repiten en muchas páginas."""
    if len(paginas) < 4:
        return set()
    conteo: Counter[str] = Counter()
    for texto in paginas:
        conteo.update({_normalizar_linea(l) for l in texto.splitlines() if l.strip()})
    umbral = max(3, int(FRAC_ENCABEZADO * len(paginas)))
    return {clave for clave, n in conteo.items() if n >= umbral and len(clave) > 3}


def limpiar_texto(texto: str, repetidas: set[str] | None = None) -> str:
    """Normaliza Unicode, quita encabezados repetidos, une guiones de corte y espacios."""
    texto = unicodedata.normalize("NFC", texto).replace("­", "")
    repetidas = repetidas or set()
    lineas = [l for l in texto.splitlines() if _normalizar_linea(l) not in repetidas]
    texto = "\n".join(lineas)
    texto = re.sub(r"(\w)-\n(\w)", r"\1\2", texto)  # palabra cortada con guion al final de línea
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\s*\n\s*", " ", texto)  # el chunking es por caracteres; se aplana
    return texto.strip()


def segmentar(texto: str, tam: int = TAM_CHUNK, solape: int = SOLAPE) -> list[str]:
    """Divide en ventanas de ~tam caracteres con solape, cortando en límite de palabra."""
    if len(texto) <= tam:
        return [texto] if texto else []
    piezas, inicio = [], 0
    while inicio < len(texto):
        fin = min(inicio + tam, len(texto))
        if fin < len(texto):
            corte = texto.rfind(" ", inicio + tam // 2, fin)
            fin = corte if corte > 0 else fin
        piezas.append(texto[inicio:fin].strip())
        if fin >= len(texto):
            break
        siguiente = fin - solape
        espacio = texto.find(" ", siguiente)
        inicio = espacio + 1 if 0 <= espacio < fin else max(siguiente, inicio + 1)
    return [p for p in piezas if p]


def es_tabla_de_contenido(texto: str) -> bool:
    """Detecta fragmentos de índice (muchas líneas con puntos guía '.....')."""
    return len(re.findall(r"\.{5,}", texto)) >= 4


def fragmentar_documento(ruta_pdf: Path, meta: dict) -> list[Fragmento]:
    """Extrae, limpia y segmenta un PDF en fragmentos con ID estable."""
    paginas = extraer_paginas(ruta_pdf)
    repetidas = _lineas_repetidas(paginas)
    fragmentos: list[Fragmento] = []
    vistos: set[str] = set()  # algunos PDFs repiten páginas: se conserva la primera aparición
    duplicados = 0
    for num_pagina, crudo in enumerate(paginas, start=1):
        limpio = limpiar_texto(crudo, repetidas)
        piezas = [
            p for p in segmentar(limpio)
            if len(p) >= MIN_CHARS_CHUNK and not es_tabla_de_contenido(p)
        ]
        for idx, pieza in enumerate(piezas):
            huella = hashlib.sha1(pieza.encode("utf-8")).hexdigest()
            if huella in vistos:
                duplicados += 1
                continue
            vistos.add(huella)
            fragmentos.append(
                Fragmento(
                    chunk_id=f"{meta['id']}:p{num_pagina:03d}:c{idx:02d}",
                    doc_id=meta["id"],
                    archivo=meta["archivo"],
                    titulo=meta["titulo"],
                    institucion=meta["institucion"],
                    anio=str(meta["anio"]),
                    pagina=num_pagina,
                    texto=pieza,
                    sha1_texto=huella,
                )
            )
    logger.info("%s: %d páginas, %d fragmentos, %d duplicados omitidos, %d líneas repetidas eliminadas",
                meta["id"], len(paginas), len(fragmentos), duplicados, len(repetidas))
    return fragmentos


def fragmentar_corpus(carpeta: Path, manifiesto: Path) -> list[Fragmento]:
    """Fragmenta todos los documentos del manifiesto en orden estable."""
    docs = json.loads(manifiesto.read_text(encoding="utf-8"))["documentos"]
    todos: list[Fragmento] = []
    for meta in sorted(docs, key=lambda d: d["id"]):
        ruta = carpeta / meta["archivo"]
        if not ruta.exists():
            raise FileNotFoundError(f"Falta {ruta}. Ejecuta: python -m src.rag.descargar_corpus")
        todos.extend(fragmentar_documento(ruta, meta))
    return todos


def guardar_jsonl(fragmentos: list[Fragmento], ruta: Path) -> None:
    """Persiste los fragmentos en JSON Lines (UTF-8)."""
    with ruta.open("w", encoding="utf-8") as f:
        for frag in fragmentos:
            f.write(json.dumps(asdict(frag), ensure_ascii=False) + "\n")


def cargar_jsonl(ruta: Path) -> list[Fragmento]:
    """Carga los fragmentos guardados con ``guardar_jsonl``."""
    with ruta.open(encoding="utf-8") as f:
        return [Fragmento(**json.loads(linea)) for linea in f if linea.strip()]
