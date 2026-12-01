# Manual Técnico — AgroHass Intelligence

Guía de instalación, configuración, operación, integración de módulos y resolución de fallos para el equipo de desarrollo y despliegue en feria.

---

## 1. Requisitos previos
* **Python:** `3.12–3.13` recomendado para el índice RAG completo (`faiss-cpu`, `pypdf` y `sentence-transformers==6.3.0`); el núcleo del agente, ML tabular e interfaz Streamlit está validado también en `3.14.6`, con soporte para `venv`.
* **Git:** para trabajo por ramas (`feat/agent-ui`, `feat/ml-n8n`, `feat/vision`, `feat/rag`).
* **Opcional (automatización n8n):** Docker + Docker Compose + Tailscale con acceso a la red compartida (`tail21813d.ts.net`).
* **Opcional (LLM en la nube):** clave gratuita de **Google AI Studio** (`GOOGLE_API_KEY`) o **OpenAI** (`OPENAI_API_KEY`). Sin clave, el sistema opera igualmente en modo *fallback* determinista local.

---

## 2. Instalación y entorno virtual

```bash
git clone https://github.com/S3b4sV1d/agro-hass-intelligence.git
cd agro-hass-intelligence

# Cambiar a tu rama asignada (o main para ejecución integrada)
git checkout feat/agent-ui

# Crear entorno virtual e instalar dependencias
python3 -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Configuración de secretos (`.env`)

Nunca publiques archivos `.env` ni claves reales en GitHub (`.env` está excluido en `.gitignore`).

```bash
cp .env.example .env
```

Edita `.env` con tus valores:

```env
# Proveedor de LLM por defecto: gemini (alternativa: openai)
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-3.5-flash-lite
OPENAI_MODEL=gpt-4o-mini

# Obtener GOOGLE_API_KEY en https://aistudio.google.com/apikey
GOOGLE_API_KEY=tu_clave_aqui
OPENAI_API_KEY=your_openai_api_key_here

# Webhook de n8n vía Tailscale HTTPS
N8N_WEBHOOK_URL=https://cachyos-x8664.tail21813d.ts.net/webhook/ficha-parcela

# true permite fallback offline sin romper la demo
DEMO_MODE=true
```

> **Privacidad en la capa gratuita de Gemini:** cuando uses `gemini-3.5-flash-lite` con clave gratuita de Google AI Studio, evita enviar datos personales o información confidencial real de productores.  
> **Nota sobre muestreo (`temperature`):** `langchain_google_genai` advierte que `gemini-3.5-flash-lite` emplea valores de muestreo fijos e ignora `temperature=0.1` configurado en `src/agents/llm.py`, lo cual puede variar ligeramente la redacción entre ejecuciones en vivo.

---

## 4. Ejecución de la aplicación y pruebas

### Construir el índice RAG (primera vez o al cambiar el corpus)
```bash
cd /home/juanv/.gemini/antigravity/scratch/agro-hass-intelligence
.venv/bin/python -m src.rag.index
```

### Iniciar la interfaz Streamlit
```bash
cd /home/juanv/.gemini/antigravity/scratch/agro-hass-intelligence
.venv/bin/streamlit run app.py
```
La aplicación abrirá por defecto en `http://localhost:8501` (si el puerto está ocupado, Streamlit usará el siguiente libre, p. ej. `8502`).

### Ejecutar la suite de pruebas, evaluación integral y compilación
```bash
# Verificación de sintaxis Python
.venv/bin/python -m py_compile app.py configs/settings.py src/schemas.py src/ports.py src/observability.py src/agents/llm.py src/agents/graph.py scripts/evaluar_sistema_agente.py

# Suite modular integrada ejecutable sin índice FAISS local (103 pruebas)
.venv/bin/python -m pytest tests/test_contracts.py tests/test_ports_and_logging.py tests/test_agent_graph.py tests/test_ml.py tests/test_rag_chain.py tests/test_rag_corpus.py tests/test_rag_interfaz.py tests/test_rag_retriever.py tests/test_rag_seguridad.py -v

# Suite completa (incluye tests/test_rag_evaluacion.py y tests/test_rag_pipeline.py tras generar el índice)
.venv/bin/python -m pytest -v

# Evaluación reproducible de 8 escenarios/rutas del sistema y agente (genera logs/evaluacion_sistema.jsonl)
.venv/bin/python scripts/evaluar_sistema_agente.py
```
* `tests/test_contracts.py` (4): contratos de ML, Visión, RAG y payload de n8n.
* `tests/test_ports_and_logging.py` (9): protocolos en `src/ports.py`, latencia y logs JSONL en `src/observability.py`.
* `tests/test_agent_graph.py` (15): LangGraph (7 nodos), control humano, normalización Gemini 3.x, XML con `anio`, *prompt injection*, `fragmentos_excluidos` y *fallback* offline.
* `tests/test_ml.py` (9): dataset real SENASA + NASA POWER, split temporal y `RandomForestRegressor` entrenado.
* `tests/test_rag_chain.py` (18), `test_rag_corpus.py` (9), `test_rag_interfaz.py` (13), `test_rag_retriever.py` (1) y `test_rag_seguridad.py` (25): cadena conversacional RAG, corpus, contrato público y seguridad.
* `tests/test_rag_evaluacion.py` y `tests/test_rag_pipeline.py`: requieren instalar `faiss-cpu`, `pypdf` y `sentence-transformers==6.3.0` y haber construido el índice con `python -m src.rag.index`.

### Logs de observabilidad
Cada ejecución de `ejecutar_agente()` registra su traza de latencia (`duracion_ms`), estado de incertidumbre y errores en `logs/app.log` (formato JSONL, ignorado por Git).

---

## 5. Integración del domingo (reemplazo de *stubs* / puertos)

El agente LangGraph desacopla los módulos externos mediante `ServiceBundle` y `typing.Protocol` en `src/ports.py`:

| Puerto (`Protocol`) | Adaptador por defecto | Función destino al integrar | Responsable |
| :--- | :--- | :--- | :--- |
| `YieldPredictor` | `DefaultYieldPredictor` | `src/ml/predict.py::predecir_rendimiento` | Integrante 2 |
| `VisionAnalyzer` | `DefaultVisionAnalyzer` | `src/vision/predict.py::analizar_imagen_cultivo` | Integrante 3 |
| `ManualRetriever` | `DefaultManualRetriever` | `src/rag/retriever.py::consultar_manual_agronomico` | Integrante 4 |
| `ReportDispatcher` | `N8nReportDispatcher` | Webhook HTTP `POST` (`N8N_WEBHOOK_URL`) | Integrante 2 |

Para integrar los avances de cada compañero:
1. Cada compañero mantiene la firma y diccionario de retorno exigidos por `src/schemas.py` y hace Pull Request hacia `main`.
2. Si algún adaptador requiere instanciar pesos una sola vez en memoria, puede implementarse como clase que cumpla el `Protocol` correspondiente e inyectarse en `get_default_services()` o mediante `ejecutar_agente(..., services=mi_bundle)`.
3. Tras cada *merge*, ejecutar `.venv/bin/python -m pytest -v`.

---

## 6. Operación de n8n + Tailscale HTTPS

La instancia compartida de n8n corre en Docker (`n8n-shared`) en `/home/juanv/.gemini/antigravity/scratch/n8n-tailscale/compose.yaml`, bindeada a `127.0.0.1:5678` y expuesta por Tailscale Serve únicamente a la tailnet (`https://cachyos-x8664.tail21813d.ts.net`).

```bash
# Levantar o verificar n8n compartido
cd /home/juanv/.gemini/antigravity/scratch/n8n-tailscale
docker compose up -d
docker ps --filter name=n8n-shared

# Verificar proxy HTTPS de Tailscale
tailscale serve status

# Habilitar Docker al arranque del sistema (una sola vez)
sudo systemctl enable docker.service
```

---

## 7. Solución de fallos frecuentes

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| `ImportError` al recargar Streamlit tras editar submódulos | Caché de `sys.modules` en el servidor ya iniciado. | `app.py` ya recarga submódulos vía `importlib.reload`. Si falla por un estado previo en memoria, detén Streamlit (`Ctrl+C`) y vuelve a ejecutar `.venv/bin/streamlit run app.py`. |
| `API Key detectada: No (usará fallback local)` | Falta `.env` o `GOOGLE_API_KEY` conserva el texto de ejemplo. | Copia `.env.example` a `.env`, pega tu clave real de Google AI Studio y reinicia Streamlit. |
| `ModuleNotFoundError: No module named 'src'` al correr `pytest` | Invocar `pytest` directamente sin incluir `.` en `PYTHONPATH`. | Ejecuta siempre `.venv/bin/python -m pytest -v` desde la raíz del repositorio. |
| Webhook n8n responde `offline_fallback` | Contenedor `n8n-shared` apagado, Tailscale desconectado o ruta `/webhook/ficha-parcela` inactiva. | Verifica `docker ps`, `tailscale status` y que el nodo Webhook esté activo en `https://cachyos-x8664.tail21813d.ts.net`. La ficha local igual se conserva sin bloquear Streamlit. |
| Error `HTTP 502` al abrir n8n vía Tailscale | `docker.service` deshabilitado tras reiniciar el equipo o contenedor detenido. | Ejecuta `docker compose up -d` en `n8n-tailscale/` y habilita `sudo systemctl enable docker.service`. |
