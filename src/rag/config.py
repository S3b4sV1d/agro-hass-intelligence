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
