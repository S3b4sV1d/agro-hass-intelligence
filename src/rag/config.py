"""Configuración del módulo RAG leída desde variables de entorno (con valores por defecto).

Se mantiene dentro de ``src/rag/`` para no modificar ``configs/`` (Integrante 1).
"""

from pathlib import Path
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv es opcional para este módulo
    pass

BASE_DIR = Path(__file__).resolve().parents[2]

# Carpeta del corpus PDF y del índice vectorial persistido.
CORPUS_DIR = Path(os.getenv("RAG_CORPUS_DIR", str(BASE_DIR / "docs" / "corpus")))
INDICE_DIR = Path(os.getenv("RAG_INDICE_DIR", str(BASE_DIR / "src" / "rag" / "indice")))

# Modo de operación:
#   "auto"   -> usa el índice si existe; si no, cae al modo demo provisional (con aviso en logs).
#   "indice" -> exige el índice; si falta, responde "sin respaldo documental".
#   "demo"   -> siempre devuelve el fragmento provisional marcado [DEMO].
MODOS_VALIDOS = ("auto", "indice", "demo")
RAG_MODO = os.getenv("RAG_MODO", "auto").strip().lower() or "auto"

# Número de fragmentos por defecto y tope máximo permitido.
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))
RAG_TOP_K_MAX = 20

# Modelo de embeddings (clave de src/rag/embeddings.py:MODELOS) y revisión (commit HF) fijada.
# Elegido con `python -m src.rag.seleccion_modelo --rerank` (2026-11-27), ver
# docs/evaluacion/resultados/seleccion_embeddings.csv: e5-base+rerank obtuvo el mayor
# Hit@5 (0.95) y MRR@10 (0.885) en el conjunto de desarrollo (20 contestables + 10 sin respaldo).
RAG_EMBED_MODELO = os.getenv("RAG_EMBED_MODELO", "e5-base").strip() or "e5-base"
RAG_EMBED_REVISION = (
    os.getenv("RAG_EMBED_REVISION", "d128750597153bb5987e10b1c3493a34e5a4502a").strip() or None
)

# Umbral de similitud coseno (bi-encoder) del mejor fragmento para declarar respaldo documental.
# 0.867 = punto que maximiza la exactitud balanceada (0.95) en desarrollo para e5-base.
# Es conservador: prefiere declarar "sin respaldo" antes que citar un fragmento no pertinente.
# Configurable por entorno; se valida en la Fase 5 con el conjunto de evaluación.
RAG_UMBRAL = float(os.getenv("RAG_UMBRAL", "0.867"))

# Reranking con cross-encoder multilingüe: activado porque mejoró Hit@k y MRR en los 3 modelos.
RAG_RERANK = os.getenv("RAG_RERANK", "true").strip().lower() in {"1", "true", "yes", "si"}
RAG_RERANK_MODELO = os.getenv(
    "RAG_RERANK_MODELO", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
).strip()
RAG_RERANK_REVISION = os.getenv(
    "RAG_RERANK_REVISION", "1427fd652930e4ba29e8149678df786c240d8825"
).strip() or None
RAG_CANDIDATOS_RERANK = 20

# Con reranking activo, la decisión de respaldo usa el score (logit) del cross-encoder:
# en desarrollo separó contestables/sin respaldo con AUC 1.0 (sin respaldo <= -1.152;
# contestables >= 0.626), mientras que el coseno tuvo solapamiento. Se usa el punto medio
# de esa brecha (-0.263, columna umbral_rerank de seleccion_embeddings.csv) para no
# sesgar la decisión hacia ninguna de las dos clases.
# Con el corpus ampliado a 12 documentos (2026-11-30) la brecha de desarrollo pasó a (-0.750, 0.626);
# -0.263 sigue dentro de ella y se mantiene (ver docs/evaluacion/RESULTADOS_v4.md, sección 4).
RAG_UMBRAL_RERANK = float(os.getenv("RAG_UMBRAL_RERANK", "-0.263"))

SEMILLA = 42

# Cadena LLM (src/rag/chain.py): reintentos ante fallos de API/cuota y caché local de respuestas.
LLM_REINTENTOS = int(os.getenv("RAG_LLM_REINTENTOS", "3"))
LLM_ESPERA_BASE_S = float(os.getenv("RAG_LLM_ESPERA_BASE_S", "4"))
# Vigencia: si la consulta pide datos actuales y la fuente más reciente supera esta antigüedad, se advierte.
RAG_ANTIGUEDAD_MAX_ANIOS = int(os.getenv("RAG_ANTIGUEDAD_MAX_ANIOS", "3"))
RAG_CACHE = os.getenv("RAG_CACHE", "true").strip().lower() in {"1", "true", "yes", "si"}
CACHE_DIR = Path(os.getenv("RAG_CACHE_DIR", str(BASE_DIR / "src" / "rag" / "cache")))
