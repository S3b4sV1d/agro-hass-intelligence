"""Selección del modelo de embeddings, del umbral de respaldo y del reranking (conjunto de DESARROLLO).

    python -m src.rag.seleccion_modelo [--modelos e5-small minilm-l12 e5-base] [--rerank]

Usa docs/evaluacion/dev_seleccion.jsonl, que es distinto del conjunto de evaluación final
de la Fase 5, para no ajustar hiperparámetros sobre el test. Los resultados se guardan en
docs/evaluacion/resultados/.

Métricas (todas automáticas, sin juicio humano):
- Hit@k: fracción de consultas contestables con al menos un fragmento relevante
  (documento y página de referencia) entre los k primeros.
- MRR@10: media de 1/rango del primer fragmento relevante (0 si no aparece en el top-10).
- AUC: probabilidad de que una consulta contestable tenga mayor score top-1 que una sin respaldo.
- Umbral: valor de score top-1 que maximiza la exactitud balanceada (contestable / sin respaldo).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import random
import sys
import time
from pathlib import Path

import numpy as np

from src.rag import config
from src.rag.busqueda import IndiceRAG
from src.rag.index import construir_indice

logger = logging.getLogger(__name__)

DEV = config.BASE_DIR / "docs" / "evaluacion" / "dev_seleccion.jsonl"
RESULTADOS = config.BASE_DIR / "docs" / "evaluacion" / "resultados"
INDICES_SELECCION = config.BASE_DIR / "src" / "rag" / "indice_seleccion"
K_MAX = 10


def cargar_dev(ruta: Path = DEV) -> list[dict]:
    """Lee las consultas de desarrollo."""
    with ruta.open(encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def rango_relevante(resultados, relevantes: set[tuple[str, int]]) -> int | None:
    """Posición (1-based) del primer resultado cuyo (doc, página) es relevante."""
    for pos, r in enumerate(resultados, start=1):
        if (r.fragmento.doc_id, r.fragmento.pagina) in relevantes:
            return pos
    return None


def auc(pos: list[float], neg: list[float]) -> float:
    """AUC por comparación de pares (empates cuentan 0.5)."""
    if not pos or not neg:
        return float("nan")
    total = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return total / (len(pos) * len(neg))


def mejor_umbral(pos: list[float], neg: list[float]) -> tuple[float, float]:
    """Umbral (punto medio entre scores consecutivos) que maximiza la exactitud balanceada."""
    candidatos = sorted(set(pos + neg))
    cortes = [(a + b) / 2 for a, b in zip(candidatos, candidatos[1:])] or candidatos
    mejor = (0.0, -1.0)
    for u in cortes:
        tpr = np.mean([p >= u for p in pos])
        tnr = np.mean([n < u for n in neg])
        ba = (tpr + tnr) / 2
        if ba > mejor[1]:
            mejor = (float(u), float(ba))
    return mejor


def evaluar(indice: IndiceRAG, consultas: list[dict], rerank: bool) -> tuple[dict, list[dict]]:
    """Calcula métricas de recuperación y calibración para un índice."""
    detalle, scores_pos, scores_neg, tiempos = [], [], [], []
    rr_pos, rr_neg = [], []  # logit top-1 del cross-encoder (solo con rerank)
    rangos: list[int | None] = []
    for q in consultas:
        t0 = time.perf_counter()
        res = indice.buscar(q["consulta"], K_MAX, rerank=rerank)
        tiempos.append(time.perf_counter() - t0)
        top1 = res[0].score if res else 0.0  # el umbral siempre usa el coseno del bi-encoder
        top1_coseno = max((r.score for r in res), default=0.0) if rerank else top1
        relevantes = {(d, int(p)) for d, p in q["relevantes"]}
        rango = rango_relevante(res, relevantes) if relevantes else None
        rr = res[0].score_rerank if (rerank and res) else None
        if q["tipo"] == "contestable":
            rangos.append(rango)
            scores_pos.append(top1_coseno)
            if rr is not None:
                rr_pos.append(rr)
        else:
            scores_neg.append(top1_coseno)
            if rr is not None:
                rr_neg.append(rr)
        detalle.append({
            "id": q["id"], "tipo": q["tipo"], "rango_relevante": rango if rango else "",
            "score_top1": round(top1_coseno, 4), "rerank_top1": "" if rr is None else round(rr, 4),
            "chunk_top1": res[0].fragmento.chunk_id if res else "",
        })
    n = len(rangos)
    resumen = {
        "hit@1": sum(1 for r in rangos if r and r <= 1) / n,
        "hit@3": sum(1 for r in rangos if r and r <= 3) / n,
        "hit@5": sum(1 for r in rangos if r and r <= 5) / n,
        "mrr@10": sum(1 / r for r in rangos if r) / n,
        "auc_respaldo": auc(scores_pos, scores_neg),
        "score_pos_min": min(scores_pos), "score_pos_mediana": float(np.median(scores_pos)),
        "score_neg_max": max(scores_neg), "score_neg_mediana": float(np.median(scores_neg)),
        "ms_por_consulta": 1000 * float(np.mean(tiempos)),
        "n_contestables": n, "n_sin_respaldo": len(scores_neg),
    }
    resumen["umbral"], resumen["exactitud_balanceada"] = mejor_umbral(scores_pos, scores_neg)
    if rr_pos and rr_neg:
        resumen["auc_rerank"] = auc(rr_pos, rr_neg)
        resumen["rerank_pos_min"], resumen["rerank_neg_max"] = min(rr_pos), max(rr_neg)
        resumen["umbral_rerank"], resumen["exactitud_balanceada_rerank"] = mejor_umbral(rr_pos, rr_neg)
    else:
        resumen.update({"auc_rerank": "", "rerank_pos_min": "", "rerank_neg_max": "",
                        "umbral_rerank": "", "exactitud_balanceada_rerank": ""})
    return resumen, detalle


def _guardar_csv(filas: list[dict], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        for fila in filas:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in fila.items()})


def main() -> int:
    """Compara modelos (y opcionalmente reranking) y guarda los CSV."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--modelos", nargs="+", default=["e5-small", "minilm-l12", "e5-base"])
    parser.add_argument("--rerank", action="store_true", help="evaluar también con cross-encoder")
    args = parser.parse_args()
    random.seed(config.SEMILLA)
    np.random.seed(config.SEMILLA)

    consultas = cargar_dev()
    resumen_filas, detalle_filas = [], []
    for clave in args.modelos:
        carpeta = INDICES_SELECCION / clave
        meta = construir_indice(clave, carpeta)
        indice = IndiceRAG(carpeta)
        variantes = [False, True] if args.rerank else [False]
        for rerank in variantes:
            resumen, detalle = evaluar(indice, consultas, rerank)
            etiqueta = clave + ("+rerank" if rerank else "")
            resumen_filas.append({"configuracion": etiqueta, "modelo_repo": meta["modelo_repo"],
                                  "revision": meta["modelo_revision"], **resumen})
            detalle_filas += [{"configuracion": etiqueta, **d} for d in detalle]
            logger.info("%s: %s", etiqueta, {k: round(v, 3) if isinstance(v, float) else v
                                               for k, v in resumen.items()})

    _guardar_csv(resumen_filas, RESULTADOS / "seleccion_embeddings.csv")
    _guardar_csv(detalle_filas, RESULTADOS / "seleccion_embeddings_detalle.csv")
    print(f"Resultados en {RESULTADOS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
