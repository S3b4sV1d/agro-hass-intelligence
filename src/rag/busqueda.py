"""Carga del índice FAISS persistido y búsqueda top-k (con reranking opcional)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np

from src.rag import config
from src.rag.embeddings import obtener_embebedor
from src.rag.index import ARCHIVO_FRAGMENTOS, ARCHIVO_INDICE, ARCHIVO_META
from src.rag.ingesta import Fragmento, cargar_jsonl

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Resultado:
    """Fragmento recuperado con su similitud coseno (y score de reranking si aplica)."""

    fragmento: Fragmento
    score: float
    score_rerank: float | None = None


class IndiceRAG:
    """Índice cargado en memoria junto a sus fragmentos y su modelo de embeddings."""

    def __init__(self, carpeta: Path) -> None:
        self.carpeta = carpeta
        self.meta = json.loads((carpeta / ARCHIVO_META).read_text(encoding="utf-8"))
        self.indice = faiss.read_index(str(carpeta / ARCHIVO_INDICE))
        self.fragmentos = cargar_jsonl(carpeta / ARCHIVO_FRAGMENTOS)
        if self.indice.ntotal != len(self.fragmentos):
            raise ValueError("Índice y fragmentos desalineados; reconstruye el índice.")
        self.embebedor = obtener_embebedor(self.meta["modelo_clave"], self.meta["modelo_revision"])

    def buscar(self, consulta: str, k: int, rerank: bool = False) -> list[Resultado]:
        """Devuelve hasta k resultados ordenados por relevancia."""
        n_candidatos = max(k, config.RAG_CANDIDATOS_RERANK) if rerank else k
        vec = self.embebedor.consultas([consulta])
        scores, ids = self.indice.search(vec, min(n_candidatos, self.indice.ntotal))
        resultados = [
            Resultado(self.fragmentos[i], float(s)) for s, i in zip(scores[0], ids[0]) if i >= 0
        ]
        if rerank and resultados:
            resultados = _rerankear(consulta, resultados)
        return resultados[:k]


@lru_cache(maxsize=2)
def _cross_encoder(nombre: str, revision: str | None):
    from sentence_transformers import CrossEncoder

    from src.rag.embeddings import resolver_snapshot

    ruta, _ = resolver_snapshot(nombre, revision)
    return CrossEncoder(ruta, device="cpu")


def _rerankear(consulta: str, resultados: list[Resultado]) -> list[Resultado]:
    """Reordena con un cross-encoder; conserva el score coseno original para el umbral."""
    modelo = _cross_encoder(config.RAG_RERANK_MODELO, config.RAG_RERANK_REVISION)
    puntajes = modelo.predict([(consulta, r.fragmento.texto) for r in resultados])
    nuevos = [Resultado(r.fragmento, r.score, float(p)) for r, p in zip(resultados, np.ravel(puntajes))]
    return sorted(nuevos, key=lambda r: r.score_rerank, reverse=True)


@lru_cache(maxsize=2)
def cargar_indice(carpeta: str) -> IndiceRAG:
    """Carga cacheada del índice (la primera consulta paga el costo de carga)."""
    return IndiceRAG(Path(carpeta))
