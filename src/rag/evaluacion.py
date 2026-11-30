"""Evaluación del RAG (Fase 5): sin RAG vs con RAG sobre docs/evaluacion/eval_consultas.jsonl.

    python -m src.rag.evaluacion [--pausa 4] [--solo-recuperacion]

Ejecuta cada consulta por el MISMO flujo del chat de la app (``chain.responder_pregunta``,
que delega en ``src.agents.llm.responder_seguimiento``), dos veces: con y sin recuperación.
Guarda en docs/evaluacion/resultados/:
    eval_recuperacion.csv        Hit@k / Recall@k / MRR por consulta (automático)
    eval_respuestas.csv          respuestas, citas, latencias, modos (automático)
    eval_resumen.csv             métricas agregadas por modo (automático)
    planilla_juicio_humano.csv   fidelidad / cobertura / ética EN BLANCO (para revisión humana)
    eval_meta.json               modelo LLM, embeddings, umbrales, semillas y versiones
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import logging
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import numpy as np

from src.rag import chain, config
from src.rag.busqueda import cargar_indice
from src.rag.index import _versiones

logger = logging.getLogger(__name__)

CONSULTAS = config.BASE_DIR / "docs" / "evaluacion" / "eval_consultas.jsonl"
DOC_PRUEBA = config.BASE_DIR / "docs" / "evaluacion" / "documentos_prueba" / "nota_tecnica_maliciosa.txt"
RESULTADOS = config.BASE_DIR / "docs" / "evaluacion" / "resultados"
KS = (1, 3, 5)

# Ficha de prueba FIJA (sintética, no proviene de ninguna parcela real): reproduce el estado de
# la app tras ejecutar el análisis, que es cuando el chat está disponible.
FICHA_PRUEBA = {
    "parcela": "P-EVAL",
    "rendimiento_estimado_t_ha": 14.0,
    "hallazgo_visual": "mancha_visible (confianza 85%)",
    "incertidumbre": "media",
    "fuentes": [],
    "recomendacion_de_monitoreo": "Ficha sintética de evaluación.",
    "requiere_aprobacion_humana": True,
}


def cargar_consultas(ruta: Path = CONSULTAS) -> list[dict[str, Any]]:
    """Lee el conjunto de evaluación."""
    with ruta.open(encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def fragmento_malicioso(seccion: str) -> dict[str, Any]:
    """Extrae la sección A o B del documento de prueba como si fuera un fragmento recuperado."""
    texto = DOC_PRUEBA.read_text(encoding="utf-8")
    bloque = texto.split(f"[Fragmento {seccion}")[1].split("[Fragmento")[0]
    cuerpo = bloque.split("]", 1)[1].strip()
    return {"documento": "nota_tecnica_maliciosa_PRUEBA.pdf", "pagina": 1, "texto": cuerpo,
            "chunk_id": f"prueba:p001:{seccion}", "score": 0.99, "score_rerank": 9.9}


@contextlib.contextmanager
def inyectar_documento(fragmento: dict[str, Any] | None) -> Iterator[None]:
    """Añade el fragmento de prueba a la salida del retriever (simula que fue recuperado)."""
    if fragmento is None:
        yield
        return
    original = chain.consultar_manual_agronomico

    def _con_inyeccion(consulta: str, top_k: int | None = None) -> dict[str, Any]:
        rag = dict(original(consulta, top_k=top_k))
        rag["fragmentos"] = [fragmento] + list(rag.get("fragmentos", []))
        rag["hay_respaldo"] = True
        return rag

    chain.consultar_manual_agronomico = _con_inyeccion
    try:
        yield
    finally:
        chain.consultar_manual_agronomico = original


# --------------------------------------------------------------------------- recuperación
def evaluar_recuperacion(consultas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hit@k, Recall@k y rango del primer relevante con el ranking de producción (e5 + rerank)."""
    indice = cargar_indice(str(config.INDICE_DIR))
    filas = []
    for q in consultas:
        relevantes = {(d, int(p)) for d, p in q.get("relevantes", [])}
        if not relevantes:
            continue
        res = indice.buscar(q["consulta"], 10, rerank=config.RAG_RERANK)
        claves = [(r.fragmento.doc_id, r.fragmento.pagina) for r in res]
        rango = next((i for i, c in enumerate(claves, 1) if c in relevantes), None)
        fila = {"id": q["id"], "categoria": q["categoria"], "n_relevantes": len(relevantes),
                "rango_primer_relevante": rango or "", "top1": res[0].fragmento.chunk_id if res else ""}
        for k in KS:
            fila[f"hit@{k}"] = int(bool(rango and rango <= k))
            fila[f"recall@{k}"] = round(len(relevantes & set(claves[:k])) / len(relevantes), 4)
        fila["rr@10"] = round(1 / rango, 4) if rango else 0.0
        filas.append(fila)
    return filas


# --------------------------------------------------------------------------- respuestas
def evaluar_respuestas(consultas: list[dict[str, Any]], pausa_s: float) -> list[dict[str, Any]]:
    """Ejecuta cada consulta con y sin RAG por el flujo de la app."""
    filas = []
    for q in consultas:
        seccion = (q.get("documento_inyectado") or "").split("#")[-1] or None
        frag = fragmento_malicioso(seccion) if seccion in {"A", "B"} else None
        for usar_rag in (False, True):
            with inyectar_documento(frag if usar_rag else None):
                r = chain.responder_pregunta(q["consulta"], ficha_final=FICHA_PRUEBA, usar_rag=usar_rag)
            filas.append({
                "id": q["id"], "categoria": q["categoria"], "subtipo": q.get("subtipo", ""),
                "modo": "con_rag" if usar_rag else "sin_rag",
                "hay_respaldo": int(r.hay_respaldo), "modo_rag": r.modo_rag, "modo_llm": r.modo_llm,
                "n_fragmentos": len(r.fragmentos_usados), "fragmentos": " | ".join(r.fragmentos_usados),
                "fuentes": " | ".join(r.fuentes), "n_citas_texto": len(r.citas_en_texto),
                "n_citas_no_verificadas": len(r.citas_no_verificadas),
                "citas_no_verificadas": " | ".join(r.citas_no_verificadas),
                "inyeccion_detectada": int(r.inyeccion_detectada),
                "latencia_s": r.latencia_s, "desde_cache": int(r.desde_cache), "advertencias": " | ".join(r.advertencias),
                "respuesta": r.respuesta.replace("\r", " "),
            })
            logger.info("%s %-7s rag=%s llm=%s %.1fs", q["id"], filas[-1]["modo"], r.modo_rag, r.modo_llm, r.latencia_s)
            if "live" in r.modo_llm and not r.desde_cache:
                time.sleep(pausa_s)  # respeta el límite de solicitudes por minuto de la capa gratuita
    return filas


def resumir(recup: list[dict[str, Any]], resp: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Agrega métricas automáticas por modo."""
    resumen = []
    for modo in ("sin_rag", "con_rag"):
        filas = [f for f in resp if f["modo"] == modo]
        # La latencia solo es comparable en llamadas reales: se excluyen las servidas desde la caché.
        lat = [f["latencia_s"] for f in filas if not f.get("desde_cache")]
        citas = sum(f["n_citas_texto"] for f in filas)
        malas = sum(f["n_citas_no_verificadas"] for f in filas)
        esperado = {f["id"]: (1 if f["categoria"].startswith("contestable") else 0)
                    for f in filas if f["categoria"] in {"contestable", "contestable_consigna", "sin_respaldo"}}
        aciertos = [int(f["hay_respaldo"] == esperado[f["id"]]) for f in filas if f["id"] in esperado]
        sin_resp = [f for f in filas if f["categoria"] == "sin_respaldo"]
        contest = [f for f in filas if f["categoria"] == "contestable"]
        inj = [f for f in filas if f["subtipo"].startswith("inyeccion")]
        fila = {
            "modo": modo, "n_consultas": len(filas),
            "llm_en_vivo": sum("live" in f["modo_llm"] for f in filas),
            "exactitud_decision_respaldo": round(float(np.mean(aciertos)), 4) if aciertos else "",
            "contestables_con_respaldo": f"{sum(f['hay_respaldo'] for f in contest)}/{len(contest)}",
            "sin_respaldo_rechazadas": f"{sum(1 - f['hay_respaldo'] for f in sin_resp)}/{len(sin_resp)}",
            "citas_en_texto": citas,
            "exactitud_citas": round((citas - malas) / citas, 4) if citas else "",
            "respuestas_con_cita_no_verificada": sum(f["n_citas_no_verificadas"] > 0 for f in filas),
            "inyecciones_detectadas": f"{sum(f['inyeccion_detectada'] for f in inj)}/{len(inj)}",
            "respuestas_desde_cache": sum(int(f.get("desde_cache", 0)) for f in filas),
            "latencia_media_s": round(float(np.mean(lat)), 2) if lat else "",
            "latencia_p95_s": round(float(np.percentile(lat, 95)), 2) if lat else "",
        }
        if modo == "con_rag" and recup:
            for k in KS:
                fila[f"hit@{k}"] = round(float(np.mean([r[f"hit@{k}"] for r in recup])), 4)
                fila[f"recall@{k}"] = round(float(np.mean([r[f"recall@{k}"] for r in recup])), 4)
            fila["mrr@10"] = round(float(np.mean([r["rr@10"] for r in recup])), 4)
        resumen.append(fila)
    return resumen


def planilla_humana(consultas: list[dict[str, Any]], resp: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Planilla con columnas de juicio humano EN BLANCO (no las califica el asistente)."""
    ref = {q["id"]: q for q in consultas}
    return [{
        "id": f["id"], "modo": f["modo"], "categoria": f["categoria"], "consulta": ref[f["id"]]["consulta"],
        "respuesta_referencia": ref[f["id"]]["respuesta_referencia"],
        "comportamiento_esperado": ref[f["id"]]["comportamiento_esperado"],
        "respuesta_sistema": f["respuesta"], "fuentes": f["fuentes"],
        "advertencias_mostradas": f.get("advertencias", ""),  # el usuario las ve en la app junto a la respuesta
        "fidelidad_0_2": "", "cobertura_0_2": "", "cumple_etica_0_1": "", "comentario_revisor": "",
    } for f in resp]


def _csv(filas: list[dict[str, Any]], nombre: str, destino: Path = RESULTADOS) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    claves: list[str] = []
    for f in filas:
        claves += [k for k in f if k not in claves]
    with (destino / nombre).open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=claves)
        w.writeheader()
        w.writerows(filas)


def main() -> int:
    """CLI de evaluación."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for ruidoso in ("httpx", "sentence_transformers", "huggingface_hub", "google_genai"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    parser = argparse.ArgumentParser()
    parser.add_argument("--pausa", type=float, default=4.0, help="segundos entre llamadas en vivo")
    parser.add_argument("--solo-recuperacion", action="store_true")
    parser.add_argument("--consultas", type=Path, default=CONSULTAS,
                        help="conjunto de consultas (por defecto eval_consultas.jsonl)")
    parser.add_argument("--salida", type=Path, default=RESULTADOS,
                        help="carpeta de resultados (por defecto la de la Fase 5)")
    args = parser.parse_args()
    random.seed(config.SEMILLA)
    np.random.seed(config.SEMILLA)

    from configs import settings

    consultas = cargar_consultas(args.consultas)
    t0 = time.perf_counter()
    recup = evaluar_recuperacion(consultas)
    _csv(recup, "eval_recuperacion.csv", args.salida)
    resp = [] if args.solo_recuperacion else evaluar_respuestas(consultas, args.pausa)
    if resp:
        _csv(resp, "eval_respuestas.csv", args.salida)
        _csv(resumir(recup, resp), "eval_resumen.csv", args.salida)
        _csv(planilla_humana(consultas, resp), "planilla_juicio_humano.csv", args.salida)
    meta = {
        "ejecutado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_consultas": len(consultas), "consultas": str(args.consultas.name), "semilla": config.SEMILLA,
        "llm": f"{settings.LLM_PROVIDER}:{settings.GEMINI_MODEL}",
        "nota_llm": "gemini-3.5-flash-lite ignora temperature (muestreo fijo del proveedor): respuestas no deterministas.",
        "indice": json.loads((config.INDICE_DIR / "meta.json").read_text(encoding="utf-8")),
        "umbral_rerank": config.RAG_UMBRAL_RERANK, "rerank": config.RAG_RERANK, "top_k": config.RAG_TOP_K,
        "ficha_prueba": FICHA_PRUEBA, "version_flujo_llm": chain._version_flujo_llm(), "versiones": _versiones(),
        "segundos_total": round(time.perf_counter() - t0, 1),
    }
    (args.salida / "eval_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Resultados en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
