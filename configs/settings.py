"""Configuración centralizada cargada desde variables de entorno."""

from pathlib import Path
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_SAMPLE_DIR = BASE_DIR / "data_sample"
DOCS_CORPUS_DIR = BASE_DIR / "docs" / "corpus"
N8N_WORKFLOWS_DIR = BASE_DIR / "n8n" / "workflows"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
N8N_WEBHOOK_URL = os.getenv(
    "N8N_WEBHOOK_URL",
    "https://cachyos-x8664.tail21813d.ts.net/webhook/ficha-parcela",
)
DEMO_MODE = os.getenv("DEMO_MODE", "true").strip().lower() in {"1", "true", "yes", "si"}
N8N_TIMEOUT_SECONDS = float(os.getenv("N8N_TIMEOUT_SECONDS", "5.0"))
