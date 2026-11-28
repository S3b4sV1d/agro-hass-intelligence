# Manual Técnico — AgroHass Intelligence

Guía de instalación, configuración, operación, integración de módulos y resolución de fallos para el equipo de desarrollo y despliegue en feria.

---

## 1. Requisitos previos
* **Python:** `3.12+` (validado en `3.14.6`) con soporte para `venv`.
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

### Ejecutar la suite de pruebas y compilación
```bash
# Verificación de sintaxis Python
.venv/bin/python -m py_compile app.py configs/settings.py src/schemas.py src/ports.py src/observability.py src/agents/llm.py src/agents/graph.py

# Suite completa (24 pruebas)
.venv/bin/python -m pytest -v
```
* `tests/test_contracts.py` (4 pruebas): valida los contratos de ML, Visión, RAG y payload de n8n.
* `tests/test_ports_and_logging.py` (9 pruebas): valida los protocolos en `src/ports.py`, latencia y logs JSONL en `src/observability.py`.
* `tests/test_agent_graph.py` (11 pruebas): valida LangGraph (7 nodos), control humano, chat de seguimiento, *prompt injection*, 3 escenarios y *fallback* offline.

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
