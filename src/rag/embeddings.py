"""Modelos de embeddings locales (sentence-transformers) con prefijos y revisión fijada."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EspecModelo:
    """Especificación de un modelo de embeddings candidato."""

    clave: str
    repo: str
    prefijo_consulta: str = ""
    prefijo_pasaje: str = ""


# Candidatos multilingües (español incluido). Los e5 requieren prefijos "query:"/"passage:".
MODELOS: dict[str, EspecModelo] = {
    "e5-small": EspecModelo("e5-small", "intfloat/multilingual-e5-small", "query: ", "passage: "),
    "e5-base": EspecModelo("e5-base", "intfloat/multilingual-e5-base", "query: ", "passage: "),
    "minilm-l12": EspecModelo("minilm-l12", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
}


def resolver_snapshot(repo: str, revision: str | None = None) -> tuple[str, str]:
    """Descarga (o reutiliza de caché) el modelo y devuelve (ruta_local, commit_hash)."""
    from huggingface_hub import snapshot_download

    ruta = snapshot_download(repo_id=repo, revision=revision)
    commit = ruta.replace("\\", "/").rstrip("/").split("/")[-1]
    return ruta, commit


class Embebedor:
    """Envuelve un SentenceTransformer y devuelve vectores normalizados (coseno = producto interno)."""

    def __init__(self, clave: str, revision: str | None = None) -> None:
        from sentence_transformers import SentenceTransformer

        if clave not in MODELOS:
            raise ValueError(f"Modelo desconocido: {clave}. Opciones: {sorted(MODELOS)}")
        self.espec = MODELOS[clave]
        ruta, self.revision = resolver_snapshot(self.espec.repo, revision)
        self.modelo = SentenceTransformer(ruta, device="cpu")
        obtener_dim = getattr(self.modelo, "get_embedding_dimension", None) or \
            self.modelo.get_sentence_embedding_dimension
        self.dimension = int(obtener_dim())
        logger.info("Embeddings %s @ %s (dim=%d)", self.espec.repo, self.revision[:10], self.dimension)

    def _codificar(self, textos: list[str], prefijo: str, lote: int = 32) -> np.ndarray:
        vecs = self.modelo.encode(
            [prefijo + t for t in textos],
            batch_size=lote,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype="float32")

    def pasajes(self, textos: list[str]) -> np.ndarray:
        """Codifica fragmentos del corpus."""
        return self._codificar(textos, self.espec.prefijo_pasaje)

    def consultas(self, textos: list[str]) -> np.ndarray:
        """Codifica consultas del usuario."""
        return self._codificar(textos, self.espec.prefijo_consulta)


@lru_cache(maxsize=4)
def obtener_embebedor(clave: str, revision: str | None = None) -> Embebedor:
    """Instancia cacheada (cargar el modelo es costoso)."""
    return Embebedor(clave, revision)
