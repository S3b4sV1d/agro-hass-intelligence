# AgroHass Intelligence

Sistema multimodal para pronóstico de rendimiento (`t/ha`) y evaluación visual preliminar de **palta Hass**, integrando **ML + Visión Computacional + RAG + LangChain + LangGraph + Streamlit + n8n**.

Proyecto Final Integrador · Sistemas Inteligentes (VI ciclo) · Universidad Nacional de Trujillo (2026-II).

---

## Arquitectura general

```text
Streamlit (app.py)
   │
   ▼
Agente LangGraph (src/agents/graph.py)
   ├── Tool 1: predecir_rendimiento        ──► src/ml/predict.py
   ├── Tool 2: analizar_imagen_cultivo     ──► src/vision/predict.py
   ├── Tool 3: consultar_manual_agronomico ──► src/rag/retriever.py
   └── Tool 4: generar_ficha_parcela       ──► Webhook n8n (Tailscale)
                                                  ├── Bitácora histórica (Sheets / DB)
                                                  └── Alerta preliminar al agrónomo
```

> **Regla ética obligatoria:** El sistema emite alertas preliminares y recomendaciones fundamentadas en manuales. **No** atribuye etiología definitiva a manchas foliares ni prescribe tratamientos fitosanitarios; cualquier intervención requiere aprobación del especialista (*Human-in-the-Loop*).

---

## División de roles y carpetas (4 integrantes)

| Integrante | Rama Git | Carpetas / Archivos propios | Responsabilidad técnica |
| :--- | :--- | :--- | :--- |
| **1. Líder / Integrador** | `feat/agent-ui` | `app.py`, `src/agents/`, `src/ui/`, `tests/`, `configs/` | LangGraph (estado tipado, trazas, control humano), UI Streamlit, modo demo offline y pruebas de sistema. |
| **2. Datos + ML + n8n** | `feat/ml-n8n` | `src/data/`, `src/ml/`, `n8n/workflows/`, `notebooks/` | Dataset tabular, split temporal, Baseline vs RandomForest vs HistGradientBoosting y workflows en n8n. |
| **3. Visión Computacional** | `feat/vision` | `src/vision/`, `notebooks/` | Dataset de imágenes, split sin fuga por parcela/día, MobileNetV3/EfficientNet (o YOLO), macro-F1 y matriz de confusión. |
| **4. RAG + LLM + LangChain** | `feat/rag` | `src/rag/`, `docs/corpus/`, `notebooks/` | Corpus PDF con licencia, pipeline FAISS/Chroma con citas por página, Pydantic y evaluación ≥20 preguntas (+ *prompt injection*). |

---

## Contratos de integración (`src/schemas.py`)

Los formatos de entrada y salida están congelados en [`src/schemas.py`](src/schemas.py). Cada módulo debe devolver exactamente el diccionario esperado para integrarse sin romper el resto del sistema:

1. `src/ml/predict.py` → `predecir_rendimiento(datos_parcela)` (`PrediccionRendimiento`)
2. `src/vision/predict.py` → `analizar_imagen_cultivo(ruta_imagen)` (`HallazgoVisual`)
3. `src/rag/retriever.py` → `consultar_manual_agronomico(consulta, top_k=4)` (`ConsultaRAG`)
4. `src/agents/graph.py` → `generar_ficha_parcela(...)` envía `N8nWebhookPayload` al Webhook de n8n.

---

## Instalación y ejecución local

> **Versión de Python soportada:** se recomienda **Python `3.12–3.13`** para ejecutar el módulo RAG completo (`faiss-cpu`, `pypdf` y `sentence-transformers==6.3.0`). El núcleo del agente, predictor ML tabular e interfaz Streamlit está validado también en **Python `3.14.6`**.

```bash
# 1. Clonar repositorio
git clone https://github.com/S3b4sV1d/agro-hass-intelligence.git
cd agro-hass-intelligence

# 2. Crear entorno virtual e instalar dependencias (preferir python3.13 si está disponible)
python3 -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configurar variables de entorno (sin subir .env a Git)
cp .env.example .env

# 4. Construir el índice vectorial RAG (opcional para demo rápida; obligatorio para citas reales del corpus)
python -m src.rag.index

# 5. Verificar contratos/sistema y ejecutar Streamlit
python -m pytest
python scripts/evaluar_sistema_agente.py
streamlit run app.py
```

---

## Flujo de trabajo en Git (cero conflictos)

1. Cambia a tu rama asignada (nunca hagas push directo de cambios sin probar a `main`):
   ```bash
   git checkout feat/tu-rama
   git pull origin main
   ```
2. Trabaja únicamente dentro de tus carpetas asignadas.
3. Sube tus avances y abre un **Pull Request** hacia `main`:
   ```bash
   git add .
   git commit -m "feat: descripcion breve de tu avance"
   git push -u origin feat/tu-rama
   ```
