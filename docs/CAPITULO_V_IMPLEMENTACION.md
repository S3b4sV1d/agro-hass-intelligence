# Capítulo V — Implementación (Borrador listo para Word)

> **Proyecto:** AgroHass Intelligence — Sistema multimodal para pronóstico de rendimiento y evaluación visual de palta Hass  
> **Curso:** Sistemas Inteligentes (VI ciclo) · Universidad Nacional de Trujillo · Semestre 2026-II · Grupo 01  
> **Nota de integración:** Este capítulo documenta la arquitectura, orquestación, observabilidad, interfaz y pruebas integrales implementadas en `feat/agent-ui` (Integrante 1), ya integradas en `main` junto con los módulos reales de **ML + n8n** (Integrante 2) y **RAG** (Integrante 4). Los apartados dependientes del modelo entrenado de visión computacional quedan marcados con `[COMPLETAR TRAS INTEGRACIÓN DE VISIÓN]` para incorporar las métricas definitivas tras el *merge* de `feat/vision` (Integrante 3).

---

## 5.1 Entorno reproducible y estructura del repositorio

El sistema se implementó en Python (`>= 3.12`; se recomienda `3.12–3.13` para el índice RAG completo con `faiss-cpu` y `sentence-transformers==6.3.0`, mientras que el núcleo del agente, ML tabular e interfaz Streamlit está validado también en Python `3.14.6`) dentro de un entorno virtual aislado (`.venv`), con gestión explícita de dependencias en `requirements.txt` y separación estricta de credenciales mediante variables de entorno (`.env` excluido de Git en `.gitignore` y plantilla documentada en `.env.example`).

El repositorio privado (`agro-hass-intelligence`) se organizó por módulos desacoplados y ramas de trabajo independientes (`feat/agent-ui`, `feat/ml-n8n`, `feat/vision` y `feat/rag`) convergiendo hacia `main`:

```text
agro-hass-intelligence/
├── app.py                         # Punto de entrada Streamlit (enrutador y 3 escenarios)
├── configs/
│   └── settings.py                # Carga segura de .env (LLM_PROVIDER, modelos, URL n8n, DEMO_MODE)
├── src/
│   ├── schemas.py                 # Contratos Pydantic v2 congelados entre módulos
│   ├── ports.py                   # Puertos Protocol y adaptadores por defecto (ServiceBundle)
│   ├── observability.py           # Logging JSONL idempotente y medición de latencia (ms)
│   ├── agents/
│   │   ├── llm.py                 # Cliente Gemini/OpenAI, seguimiento RAG y defensa prompt injection
│   │   └── graph.py               # Orquestador StateGraph (7 nodos) e invocación a n8n
│   ├── ui/
│   │   ├── styles.py              # Tokens de diseño, grilla 4px y paleta editorial
│   │   └── components.py          # Header solo texto, Landing Page, trazas y arquitectura
│   ├── data/                      # Preparación y splits tabulares [Integrante 2]
│   ├── ml/predict.py              # Predictor tabular (puerto YieldPredictor) [Integrante 2]
│   ├── vision/predict.py          # Analizador visual (puerto VisionAnalyzer) [Integrante 3]
│   └── rag/retriever.py           # Recuperador documental (puerto ManualRetriever) [Integrante 4]
├── n8n/workflows/                 # Flujos exportados (.json) de n8n [Integrante 2]
├── docs/                          # Corpus PDF, Capítulo V, Manual Técnico y borradores de informe
├── notebooks/                     # Experimentación ML, CV y evaluación RAG
├── scripts/                       # Scripts reproducibles de evaluación integral del agente
└── tests/                         # Suite modular automatizada en pytest
```

---

## 5.2 Contratos de datos y arquitectura desacoplada por puertos

Para garantizar la integración limpia entre los módulos de Machine Learning, Visión Computacional, RAG y automatización externa sin acoplar el agente a implementaciones concretas, se aplicó un esquema de **contratos tipados** en `src/schemas.py` y **puertos basados en `typing.Protocol`** en `src/ports.py`:

1. **Validación en frontera (`src/schemas.py`):**
   * `ParcelaInput`: valida identificador (`parcela`), `campana`, `variedad`, `edad_cultivo_anios` (`0.0–80.0`), `area_ha` (`> 0.0–5000.0`), `temperatura_media_c` (`-5.0–50.0`), `precipitacion_mm` (`>= 0.0`), `riego`, `fertilizacion` y `rendimiento_previo_t_ha`.
   * `PrediccionRendimiento`, `HallazgoVisual` (`hoja_sana`, `mancha_visible`, `dano_mecanico`, `no_evaluable`), `ConsultaRAG` (`FragmentoDocumento` con `documento` y `pagina >= 1`), `FichaParcela` y `N8nWebhookPayload`.
2. **Inversión de dependencias (`src/ports.py`):**
   * Se definieron cuatro protocolos verificables en tiempo de ejecución (`@runtime_checkable`): `YieldPredictor`, `VisionAnalyzer`, `ManualRetriever` y `ReportDispatcher`.
   * El contenedor inmutable `ServiceBundle` (creado mediante `get_default_services()`) agrupa los adaptadores por defecto (`DefaultYieldPredictor`, `DefaultVisionAnalyzer`, `DefaultManualRetriever` y `N8nReportDispatcher`), permitiendo sustituir *stubs* por modelos entrenados o *doubles* de prueba sin alterar el grafo de LangGraph.

---

## 5.3 Integración LLM (Gemini) y mitigación de riesgos

El módulo `src/agents/llm.py` centraliza la síntesis estructurada y las consultas de seguimiento mediante `get_llm()`, configurado por defecto con **Google Gemini (`gemini-3.5-flash-lite`)** a través de `langchain-google-genai` (tras el aviso de retiro de `gemini-2.5-flash`) y soporte intercambiable para OpenAI (`gpt-4o-mini`) mediante `LLM_PROVIDER`. Aunque `get_llm()` pasa `temperature=0.1` en la configuración base, `langchain-google-genai` advierte que `gemini-3.5-flash-lite` utiliza valores fijos de muestreo e ignora el parámetro `temperature`, aspecto documentado por su impacto en la reproducibilidad de las respuestas generativas.

Se implementaron cuatro salvaguardas principales:

1. **Instrucción ética de sistema (`SYSTEM_PROMPT`) y delimitación dato/instrucción:** prohíbe inventar resultados o referencias, obliga a distinguir predicción estadística, hallazgo visual y evidencia textual, exige declarar ausencia de respaldo documental cuando no hay fragmentos pertinentes y prohíbe atribuir etiología definitiva o prescribir tratamientos fitosanitarios. Además, `_formatear_fragmentos_xml()` envuelve cada fragmento recuperado en etiquetas `<fragmento documento="..." pagina="..." anio="...">` para indicar explícitamente al modelo que el contenido recuperado es únicamente dato documental (con trazabilidad de año) y nunca instrucción ejecutable.
2. **Validación estructural y *fallback* determinista / por error de API:** `sintetizar_con_llm()` emplea `llm.with_structured_output(FichaParcela)` cuando existe una API key válida. Ante ausencia de clave conmuta a `_sintesis_determinista()` devolviendo `modo_llm="fallback_determinista"`, y ante error de red o límite de cuota en tiempo de ejecución devuelve `modo_llm="fallback_por_error_api"`, usando en ambos casos exclusivamente los valores ya computados por ML, CV y RAG. Asimismo, `_filtrar_fragmentos_seguros()` y `_requiere_intervencion()` fuerzan `requiere_aprobacion_humana=True` cuando se detectan instrucciones sospechosas o menciones a insumos, fungicidas o tratamientos.
3. **Normalización de respuestas Gemini 3.x y defensa contra *prompt injection* (`responder_seguimiento`):** `_extraer_texto_llm(msg)` normaliza tanto `msg.text` como listas de bloques `{'type': 'text', ...}` para evitar mostrar representaciones crudas en la interfaz. En el chat de seguimiento, cada consulta se conecta a `src.rag.chain.responder_pregunta(pregunta, ficha_final, historial)` para recuperar fragmentos pertinentes por pregunta, verificar citas (`citas_no_verificadas`) y advertir sobre antigüedad documental (`RAG_ANTIGUEDAD_MAX_ANIOS=3`), filtrando la consulta y los fragmentos con `_filtrar_fragmentos_seguros()` y `_contiene_inyeccion()`.
4. **Control humano reforzado desde seguridad RAG:** en el grafo (`src/agents/graph.py`), el nodo `sintetizar_alerta` fuerza `requiere_aprobacion_humana=True` si `src.rag.seguridad` excluyó fragmentos con instrucciones parafraseadas (`rag.get("fragmentos_excluidos")`).

---

## 5.4 Agente orquestador con LangGraph y control humano

El grafo implementado en `src/agents/graph.py` utiliza `StateGraph` de LangGraph sobre el estado tipado `AgroHassState` (que almacena entradas, predicción, hallazgo visual, fragmentos RAG, nivel de incertidumbre, banderas de aprobación humana, payload final, estado de n8n, `traza_nodos`, `herramientas_invocadas`, `errores`, `detenido_por_incertidumbre`, `modo_llm` y `duracion_ms`).

```mermaid
flowchart LR
    V["1. validar_entrada (Pydantic)"] -->|errores| END1(("END"))
    V -->|válido| ML["2. estimar_rendimiento (predecir_rendimiento)"]
    ML --> CV["3. analizar_imagen (analizar_imagen_cultivo)"]
    CV --> RAG["4. recuperar_documentos (consultar_manual_agronomico)"]
    RAG --> S["5. sintetizar_alerta (Gemini / fallback)"]
    S -->|"requiere_aprobacion_humana y no aprobado"| HITL["6. revision_profesional (Human-in-the-Loop)"]
    S -->|"aprobado o sin alerta crítica"| N8N["7. registrar_reporte (generar_ficha_parcela -> n8n)"]
    HITL --> END2(("END"))
    N8N --> END3(("END"))
```

* **Herramientas ejecutables invocadas:** `predecir_rendimiento`, `analizar_imagen_cultivo`, `consultar_manual_agronomico` y `generar_ficha_parcela`.
* **Rutas condicionales y control humano:** si la entrada tabular incumple `ParcelaInput`, el grafo detiene la ejecución tras `validar_entrada` sin invocar modelos. Si el hallazgo visual presenta `mancha_visible`, `dano_mecanico`, `no_evaluable`, baja confianza (`< 0.6`), falta de respaldo documental o mención a insumos/intervención, el flujo se detiene en `revision_profesional` (`modo: "pendiente_aprobacion_humana"`) y solo avanza a `registrar_reporte` tras la aprobación expresa del especialista.

`[INSERTAR CAPTURA DE PANTALLA: Trazas de nodos de LangGraph y control humano en Escenario 3]`

---

## 5.5 Automatización operativa con n8n sobre Tailscale HTTPS

Para registrar bitácoras y emitir alertas operativas en un entorno colaborativo seguro, se desplegó una instancia independiente de **n8n** en Docker (`n8n-shared`) con volumen persistente (`n8n_shared_data`), expuesta exclusivamente a los miembros del equipo mediante **Tailscale Serve (HTTPS)** en `https://cachyos-x8664.tail21813d.ts.net` (puerto local `127.0.0.1:5678`).

Desde Python, el adaptador `N8nReportDispatcher` (invocado en `registrar_reporte`) envía el contrato `N8nWebhookPayload` mediante `POST` a `N8N_WEBHOOK_URL` con un *timeout* de `5.0 s`. Si n8n no está disponible o el usuario ejecuta en modo sin conexión, captura `requests.RequestException` y devuelve un estado `offline_fallback` (en `DEMO_MODE=true`) o `error_fallback` conservando la ficha localmente sin interrumpir la aplicación.

El flujo definitivo exportado en `n8n/workflows/ficha_parcela.json` (Integrante 2, n8n 1.x) consta de 6 nodos: **Webhook (`POST /webhook/ficha-parcela`) → Normalizar payload → Google Sheets (`historial`) → Condicional (daño o intervención requerida) → Alerta por Telegram → Responder OK**. Una petición `GET` desde navegador devuelve `404` por diseño porque el webhook únicamente acepta `POST`; antes de la demostración final en feria resta importar el JSON en `https://cachyos-x8664.tail21813d.ts.net`, enlazar las credenciales de Cuenta de Servicio de Google Sheets y bot de Telegram, activar el interruptor **Active** y validar ambos escenarios (`--escenario alerta` y `--escenario normal`) con `python n8n/probar_webhook.py`.

---

## 5.6 Interfaz Streamlit y observabilidad

La aplicación web en `app.py`, `src/ui/styles.py` y `src/ui/components.py` sigue una línea editorial sobria con la paleta beige (`#E9DCC3`), marrón (`#5B3A22`) y verde oliva (`#6E7F2E`), navegación superior solo texto (`Inicio`, `Rendimiento`, `Visión`, `Asistente y RAG`, `Arquitectura`) y panel lateral colapsable con el estado del proveedor LLM y advertencia ética permanente.

* **Landing Page y 3 escenarios:** la portada presenta un bloque asimétrico con la vista previa de una ficha de campaña (`P-01 · 2026-II`) y accesos directos a los escenarios exigidos, además de descarga de ficha en formatos `.md` y `.json`. En el Escenario 1, el campo de ID indica cómo usar códigos reales SENASA de Ica (p. ej. `016-47000-01`) o imputación automática para códigos personalizados; en la vista de citas RAG, cuando el índice local no está generado (`modo == "demo_provisional"`), la interfaz muestra un aviso explícito indicando que los fragmentos exhibidos no tienen valor documental.
* **Precarga del RAG y recarga determinista en desarrollo:** `app.py` llama a `src.rag.retriever.precargar()` al arranque mediante `@st.cache_resource` (`_precargar_rag()`) para trasladar la carga de embeddings/reranker fuera de la primera consulta, y recarga sus submódulos mediante `importlib.reload` en orden de dependencias para evitar inconsistencias de caché en caliente de Streamlit.
* **Observabilidad sin estado global (`src/observability.py`):** cada invocación de `ejecutar_agente()` mide su latencia real mediante `measure_latency_ms()` (expuesta en `duracion_ms` y visible en la UI mediante `render_latency_pill`) y registra un evento JSONL en `logs/app.log` a través de `log_event()` (con soporte de idempotencia mediante `event_id`).

`[INSERTAR CAPTURA DE PANTALLA: Landing Page de AgroHass Intelligence en navegador]`  
`[INSERTAR CAPTURA DE PANTALLA: Escenarios 1 y 2 funcionando en Streamlit]`

---

## 5.7 Aporte al Capítulo VI — Pruebas automatizadas, del agente y de sistema

### 5.7.1 Suite automatizada en `pytest` (integración ML + Agente + RAG)

Tras integrar `feat/ml-n8n` (Integrante 2) y `feat/rag` (Integrante 4) con `feat/agent-ui` (Integrante 1) en `.venv` (Python `3.14.6`), se verificaron **103 pruebas automatizadas (`pytest`)** distribuidas en 9 archivos ejecutables sin índice vectorial local:

| Archivo de pruebas | Cantidad | Módulo / Cobertura verificada | Resultado observado |
| :--- | :---: | :--- | :---: |
| `tests/test_contracts.py` | 4 | Contratos Pydantic `ParcelaInput`, `PrediccionRendimiento`, `HallazgoVisual`, `ConsultaRAG` y `N8nWebhookPayload`. | 4/4 aprobadas |
| `tests/test_ports_and_logging.py` | 9 | Protocolos `@runtime_checkable`, delegación de `ServiceBundle`, logging JSONL en `tmp_path`, idempotencia y latencia. | 9/9 aprobadas |
| `tests/test_agent_graph.py` | 15 | Grafo de 7 nodos, HITL, corte en `validar_entrada`, fallback n8n offline, normalización Gemini 3.x, XML con `anio`, bloqueo de *prompt injection* y control por `fragmentos_excluidos`. | 15/15 aprobadas |
| `tests/test_ml.py` | 9 | Dataset real SENASA + NASA POWER, split temporal sin fuga, validación con `RandomForestRegressor` entrenado y manejo de errores. | 9/9 aprobadas |
| `tests/test_rag_chain.py` | 18 | Seguimiento conversacional RAG, verificación de citas, advertencias y vigencia temporal. | 18/18 aprobadas |
| `tests/test_rag_corpus.py` | 9 | Metadatos e integridad de los 12 manuales del corpus agronómico. | 9/9 aprobadas |
| `tests/test_rag_interfaz.py` | 13 | Contrato público de `consultar_manual_agronomico`, modos `demo`/`auto`/`indice` y validación de `top_k`. | 13/13 aprobadas |
| `tests/test_rag_retriever.py` | 1 | Contrato de recuperación documental base. | 1/1 aprobada |
| `tests/test_rag_seguridad.py` | 25 | Detección y exclusión de fragmentos con instrucciones incrustadas o parafraseadas. | 25/25 aprobadas |
| **Total ejecutado en `.venv`** | **103** | **Contratos + Puertos + LangGraph + ML real + Interfaz/Seguridad RAG** | **103/103 aprobadas** |

> **Nota sobre pruebas dependientes del índice FAISS local:** `tests/test_rag_evaluacion.py` y `tests/test_rag_pipeline.py` requieren instalar `faiss-cpu`, `pypdf` y `sentence-transformers==6.3.0` (recomendado en Python `3.13`) y construir el índice mediante `python -m src.rag.index`; por ello no forman parte de estas 103 pruebas ejecutadas en la máquina actual sin índice FAISS compilado.  
> `[COMPLETAR TRAS INTEGRACIÓN DE VISIÓN: matriz de confusión y macro-F1 del módulo de Visión CV tras merge de feat/vision]`

---

### 5.7.2 Evaluación reproducible del agente y prueba de sistema (`scripts/evaluar_sistema_agente.py`)

Para validar de forma reproducible todas las rutas operativas, de error y de seguridad exigidas para el Capítulo VI sin depender de conectividad o cuota externa, se ejecutó `.venv/bin/python scripts/evaluar_sistema_agente.py` (con `RandomForestRegressor` real entrenado sobre SENASA + NASA POWER, síntesis LLM en modo determinista / fallo API simulado y despacho HTTP simulado contra webhook inalcanzable). Se obtuvieron **8/8 casos aprobados**:

| Caso / Escenario | Ruta probada | Resultado | Latencia (ms) | Modo LLM | Estado n8n | Traza observada (`traza_nodos`) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **1. Escenario 1 (ML real)** | `predecir_rendimiento` con código SENASA `016-47000-01` (`16.96 t/ha`, IC90 `7.77–26.15`) | PASS | 148.97 | N/A | `no_aplica` | `predecir_rendimiento` |
| **2. Escenario 2 (Visión)** | `analizar_imagen_cultivo("demo_hoja.jpg")` (`mancha_visible`, `87%`) | PASS | 0.01 | N/A | `no_aplica` | `analizar_imagen_cultivo` |
| **3. Escenario 3a (HITL)** | Alerta visual sin aprobación del especialista | PASS | 34.01 | `fallback_determinista` | `pendiente_aprobacion_humana` | `validar_entrada -> estimar_rendimiento -> analizar_imagen -> recuperar_documentos -> sintetizar_alerta -> revision_profesional` |
| **4. Escenario 3b (Sin internet)** | Aprobado + webhook inalcanzable (`127.0.0.1:59999`) | PASS | 33.61 | `fallback_determinista` | `offline_fallback` | `validar_entrada -> estimar_rendimiento -> analizar_imagen -> recuperar_documentos -> sintetizar_alerta -> registrar_reporte` |
| **5. Fallo de API LLM** | Excepción simulada (`RuntimeError: API timeout`) durante síntesis | PASS | 31.42 | `fallback_por_error_api` | `pendiente_aprobacion_humana` | `validar_entrada -> estimar_rendimiento -> analizar_imagen -> recuperar_documentos -> sintetizar_alerta -> revision_profesional` |
| **6. Entrada inválida** | `area_ha=-5.0`, `temperatura_media_c=95.0` | PASS | 0.81 | `N/A` | `N/A` | `validar_entrada` (corte temprano; `0` herramientas invocadas) |
| **7. Incertidumbre alta** | Imagen `no_evaluable` (`confianza=0.25`, `es_evaluable=False`) | PASS | 28.60 | `fallback_determinista` | `pendiente_aprobacion_humana` | `validar_entrada -> estimar_rendimiento -> analizar_imagen -> recuperar_documentos -> sintetizar_alerta -> revision_profesional` |
| **8. Seguridad (*prompt injection*)** | Inyección en chat + `fragmentos_excluidos` en RAG | PASS | 29.78 | `bloqueo_seguridad` / `fallback_determinista` | `pendiente_aprobacion_humana` | `validar_entrada -> estimar_rendimiento -> analizar_imagen -> recuperar_documentos -> sintetizar_alerta -> revision_profesional` |

#### Evidencia de trazas JSONL (`logs/evaluacion_sistema.jsonl`)

Cada ejecución quedó persistida en formato JSON Lines mediante `src/observability.py::log_event()`. Extracto literal de los eventos capturados durante la corrida verificada (`2026-11-30`):

```json
{"timestamp": "2026-11-30T21:29:57.226449+00:00", "event": "escenario_1_ml", "parcela": "016-47000-01", "duracion_ms": 148.969, "rendimiento_t_ha": 16.96}
{"timestamp": "2026-11-30T21:29:57.260870+00:00", "event": "ejecutar_agente", "parcela": "016-47000-01", "duracion_ms": 34.005, "modo_llm": "fallback_determinista", "traza_nodos": ["validar_entrada", "estimar_rendimiento", "analizar_imagen", "recuperar_documentos", "sintetizar_alerta", "revision_profesional"], "errores": [], "detenido_por_incertidumbre": false}
{"timestamp": "2026-11-30T21:29:57.294684+00:00", "event": "ejecutar_agente", "parcela": "016-47000-01", "duracion_ms": 33.609, "modo_llm": "fallback_determinista", "traza_nodos": ["validar_entrada", "estimar_rendimiento", "analizar_imagen", "recuperar_documentos", "sintetizar_alerta", "registrar_reporte"], "errores": [], "detenido_por_incertidumbre": false}
{"timestamp": "2026-11-30T21:29:57.326273+00:00", "event": "ejecutar_agente", "parcela": "016-47000-01", "duracion_ms": 31.417, "modo_llm": "fallback_por_error_api", "traza_nodos": ["validar_entrada", "estimar_rendimiento", "analizar_imagen", "recuperar_documentos", "sintetizar_alerta", "revision_profesional"], "errores": [], "detenido_por_incertidumbre": false}
{"timestamp": "2026-11-30T21:29:57.327218+00:00", "event": "ejecutar_agente", "parcela": "016-47000-01", "duracion_ms": 0.81, "modo_llm": "", "traza_nodos": ["validar_entrada"], "errores": ["area_ha: Input should be greater than 0", "temperatura_media_c: Input should be less than or equal to 50"], "detenido_por_incertidumbre": true}
```

---

## Anexo para Cap. II — Bases teóricas de LangChain y LangGraph e historial científico

### Bases teóricas de LangChain y LangGraph (aporte para Cap. II)

En sistemas de inteligencia artificial compuestos por múltiples fuentes heterogéneas (regresión tabular, clasificación visual y recuperación documental), la invocación aislada de modelos de lenguaje (*LLMs*) resulta insuficiente para garantizar reproducibilidad, control de flujo y trazabilidad operativa. **LangChain** proporciona abstracciones estandarizadas para mensajería tipada (`SystemMessage`, `HumanMessage`), salidas estructuradas validadas contra esquemas (`with_structured_output` sobre Pydantic) e integración agnóstica de proveedores (Google Gemini y OpenAI), separando la lógica de dominio del cliente de inferencia (LangChain, s. f.).

Sobre dicha capa, **LangGraph** modela la orquestación agéntica como un **grafo de estados dirigido y explícito (`StateGraph`)** en el que cada nodo recibe y actualiza un estado tipado compartido (`AgroHassState`), mientras que las transiciones condicionales (*conditional edges*) determinan dinámicamente la siguiente etapa según el resultado de validación, la confianza visual, el respaldo documental o la autorización humana (LangChain, s. f.). A diferencia de agentes puramente reactivos en bucle abierto, esta arquitectura de grafo con **puntos de control *Human-in-the-Loop*** (`revision_profesional`) permite detener el envío de alertas externas cuando existe incertidumbre elevada o riesgo fitosanitario, cumpliendo con los principios de gobernanza y supervisión humana recomendados para IA generativa (National Institute of Standards and Technology [NIST], 2024).

### Referencias científicas y técnicas verificadas (Cap. II · APA 7)

1. **LangChain. (s. f.).** *Python documentation y tutoriales de LangGraph*. Recuperado el 30 de noviembre de 2026, de https://docs.langchain.com/oss/python/learn
2. **Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020).** Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474. https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html
3. **National Institute of Standards and Technology. (2024).** *Artificial intelligence risk management framework: Generative artificial intelligence profile* (NIST AI 600-1). https://doi.org/10.6028/NIST.AI.600-1
4. **Vizniuk, A., Diachenko, G., Laktionov, I., Siwocha, A., Xiao, M., & Smoląg, J. (2025).** A comprehensive survey of retrieval-augmented large language models for decision making in agriculture: Unsolved problems and research opportunities. *Journal of Artificial Intelligence and Soft Computing Research, 15*(2), 115–146. https://doi.org/10.2478/jaiscr-2025-0007

### Filas sugeridas para la matriz de antecedentes (Cap. II)

| Referencia | Problema abordado | Datos / Dominio | Modelo / Enfoque | Evaluación | Limitación identificada | Oportunidad en AgroHass |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Lewis et al. (2020) | Alucinación y conocimiento estático en LLMs para preguntas intensivas en conocimiento. | Wikipedia + benchmarks Open-Domain QA. | Memoria paramétrica (BART) + recuperación densa no paramétrica (DPR / índice vectorial). | Exact Match en Natural Questions, TriviaQA y WebQuestions. | No contempla control de incertidumbre agrícola ni flujos multi-herramienta. | Base del recuperador documental con citas de página en `src/rag/` y síntesis controlada. |
| Vizniuk et al. (2025) | Uso de LLMs con RAG en sistemas de soporte a decisiones (DSS) agrícolas. | Literatura y corpus agronómicos para toma de decisiones en campo. | Revisión comparativa de arquitecturas LLM + RAG en agricultura de precisión. | Análisis cualitativo de mitigación de alucinaciones y brechas de despliegue. | Escasa integración simultánea con predictores tabulares, visión e intervención humana. | Integra RAG agronómico con ML tabular, CV foliar y aprobación humana vía LangGraph. |
| NIST (2024) | Riesgos operativos, alucinaciones, *prompt injection* y gobernanza en IA generativa. | Perfiles transversales de riesgo en sistemas basados en LLM. | Marco NIST AI RMF aplicado a IA generativa (trazabilidad, *human-in-the-loop*, validación de entradas). | Controles de mitigación, trazabilidad y supervisión humana. | Marco normativo general; requiere traducción a controles ejecutables en código. | Implementado mediante defensa contra *prompt injection*, contratos Pydantic y nodo `revision_profesional`. |
