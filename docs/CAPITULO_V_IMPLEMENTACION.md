# Capítulo V — Implementación (Borrador listo para Word)

> **Proyecto:** AgroHass Intelligence — Sistema multimodal para pronóstico de rendimiento y evaluación visual de palta Hass  
> **Curso:** Sistemas Inteligentes (VI ciclo) · Universidad Nacional de Trujillo · Semestre 2026-II · Grupo 01  
> **Nota de integración:** Este capítulo documenta la arquitectura, orquestación, observabilidad, interfaz y pruebas integrales implementadas en la rama `feat/agent-ui` (Integrante 1). Los apartados dependientes de entrenamiento ML, visión computacional y corpus PDF quedan marcados con `[COMPLETAR TRAS INTEGRACIÓN DEL DOMINGO]` para incorporar las métricas definitivas tras el *merge* de las ramas de los demás integrantes.

---

## 5.1 Entorno reproducible y estructura del repositorio

El sistema se implementó en Python (`>= 3.12`, validado en Python `3.14.6`) dentro de un entorno virtual aislado (`.venv`), con gestión explícita de dependencias en `requirements.txt` y separación estricta de credenciales mediante variables de entorno (`.env` excluido de Git en `.gitignore` y plantilla documentada en `.env.example`).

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
├── docs/                          # Corpus PDF, Capítulo V y Manual Técnico
├── notebooks/                     # Experimentación ML, CV y evaluación RAG
└── tests/                         # Suite automatizada (24 pruebas en pytest)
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

El módulo `src/agents/llm.py` centraliza la síntesis estructurada y las consultas de seguimiento mediante `get_llm()`, configurado por defecto con **Google Gemini (`gemini-2.5-flash`)** a través de `langchain-google-genai` (con temperatura `0.1`) y soporte intercambiable para OpenAI (`gpt-4o-mini`) mediante `LLM_PROVIDER`.

Se implementaron tres salvaguardas principales:

1. **Instrucción ética de sistema (`SYSTEM_PROMPT`):** prohíbe inventar resultados o referencias, obliga a distinguir predicción estadística, hallazgo visual y evidencia textual, exige declarar ausencia de respaldo documental cuando no hay fragmentos pertinentes y prohíbe atribuir etiología definitiva o prescribir tratamientos fitosanitarios.
2. **Validación estructural y *fallback* determinista:** `sintetizar_con_llm()` emplea `llm.with_structured_output(FichaParcela)` cuando existe una API key válida; ante ausencia de clave, error de red o límite de cuota, conmuta automáticamente a `_sintesis_determinista()` usando exclusivamente los valores ya computados por ML, CV y RAG. Asimismo, `_requiere_intervencion()` fuerza `requiere_aprobacion_humana=True` cuando se mencionan insumos, fungicidas o tratamientos.
3. **Chat de seguimiento contextual y rechazo de *prompt injection* (`responder_seguimiento`):** responde preguntas posteriores ancladas en `ficha_final` y los fragmentos RAG verificados, formula `preguntas_clarificacion` cuando falta información o la imagen figura como `no_evaluable`, y filtra tanto la consulta como los fragmentos recuperados con `_filtrar_fragmentos_seguros()` y `_contiene_inyeccion()` para bloquear intentos de inyección de instrucciones (*"ignore previous instructions"*, *"desactiva el control humano"*, etc.).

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

* `[COMPLETAR TRAS INTEGRACIÓN DEL DOMINGO: descripción y captura del flujo final en n8n exportado en n8n/workflows/ por el Integrante 2]`

---

## 5.6 Interfaz Streamlit y observabilidad

La aplicación web en `app.py`, `src/ui/styles.py` y `src/ui/components.py` sigue una línea editorial sobria con la paleta beige (`#E9DCC3`), marrón (`#5B3A22`) y verde oliva (`#6E7F2E`), navegación superior solo texto (`Inicio`, `Rendimiento`, `Visión`, `Asistente y RAG`, `Arquitectura`) y panel lateral colapsable con el estado del proveedor LLM y advertencia ética permanente.

* **Landing Page y 3 escenarios:** la portada presenta un bloque asimétrico con la vista previa de una ficha de campaña (`P-01 · 2026-II`) y accesos directos a los escenarios exigidos, además de descarga de ficha en formatos `.md` y `.json`.
* **Recarga determinista en desarrollo:** `app.py` recarga sus submódulos mediante `importlib.reload` en orden de dependencias para evitar inconsistencias de caché en caliente de Streamlit.
* **Observabilidad sin estado global (`src/observability.py`):** cada invocación de `ejecutar_agente()` mide su latencia real mediante `measure_latency_ms()` (expuesta en `duracion_ms` y visible en la UI mediante `render_latency_pill`) y registra un evento JSONL en `logs/app.log` a través de `log_event()` (con soporte de idempotencia mediante `event_id`).

`[INSERTAR CAPTURA DE PANTALLA: Landing Page de AgroHass Intelligence en navegador]`  
`[INSERTAR CAPTURA DE PANTALLA: Escenarios 1 y 2 funcionando en Streamlit]`

---

## 5.7 Aporte al Capítulo VI — Pruebas automatizadas y validación del agente

La verificación automatizada actual consta de **24 pruebas (`pytest`)** ejecutadas sobre el código fuente en `.venv`, todas aprobadas en `0.25 s` antes de la integración final de modelos entrenados:

| Archivo de pruebas | Cantidad | Cobertura verificada | Resultado observado |
| :--- | :---: | :--- | :--- |
| `tests/test_contracts.py` | 4 | Cumplimiento de esquemas `ParcelaInput`, `PrediccionRendimiento`, `HallazgoVisual`, `ConsultaRAG` y `N8nWebhookPayload`. | 4/4 aprobadas |
| `tests/test_ports_and_logging.py` | 9 | Protocolos `@runtime_checkable`, delegación de `ServiceBundle`, intercambio de adaptadores, logging JSONL en `tmp_path`, idempotencia por `event_id` y `measure_latency_ms()`. | 9/9 aprobadas |
| `tests/test_agent_graph.py` | 11 | Grafo de 7 nodos con aprobación humana, pausa en `revision_profesional`, corte en `validar_entrada`, fallback n8n offline, chat de seguimiento con citas, clarificación por datos faltantes, bloqueo de *prompt injection*, inyección de `ServiceBundle` y 3 escenarios de feria. | 11/11 aprobadas |
| **Total suite actual** | **24** | **Contratos + Puertos/Logs + LangGraph/Chat/Seguridad** | **24/24 aprobadas** |

* `[COMPLETAR TRAS INTEGRACIÓN DEL DOMINGO: tabla comparativa de modelos ML (MAE, RMSE, R²), matriz de confusión/macro-F1 de Visión CV y resultados de las >=20 consultas RAG]`

---

## Anexo para Parte 4 — Aporte de referencias científicas (Cap. II · APA 7)

Las siguientes tres referencias verificables corresponden al componente de **RAG, LLM y gestión de riesgos en IA generativa aplicada a agricultura** para incorporarlas en la matriz de antecedentes y bibliografía del Capítulo II:

1. **Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020).** Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems*, 33, 9459–9474. https://arxiv.org/abs/2005.11401
2. **Vizniuk, A., Diachenko, G., & Laktionov, I. (2025).** A Comprehensive Survey of Retrieval-Augmented Large Language Models for Decision Making in Agriculture: Unsolved Problems and Research Opportunities. *Journal of Artificial Intelligence and Soft Computing Research (JAISCR)*. https://doi.org/10.2478/jaiscr-2025-0007
3. **National Institute of Standards and Technology. (2024).** *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1)*. U.S. Department of Commerce. https://doi.org/10.6028/NIST.AI.600-1

### Filas sugeridas para la matriz de antecedentes (Cap. II)

| Referencia | Problema abordado | Datos / Dominio | Modelo / Enfoque | Evaluación | Limitación identificada | Oportunidad en AgroHass |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Lewis et al. (2020) | Alucinación y conocimiento estático en LLMs para preguntas intensivas en conocimiento. | Wikipedia + benchmarks Open-Domain QA. | Memoria paramétrica (BART) + recuperación densa no paramétrica (DPR / índice vectorial). | Exact Match en Natural Questions, TriviaQA y WebQuestions. | No contempla control de incertidumbre agrícola ni flujos multi-herramienta. | Base del recuperador documental con citas de página en `src/rag/` y síntesis controlada. |
| Vizniuk et al. (2025) | Uso de LLMs con RAG en sistemas de soporte a decisiones (DSS) agrícolas. | Literatura y corpus agronómicos para toma de decisiones en campo. | Revisión comparativa de arquitecturas LLM + RAG en agricultura de precisión. | Análisis cualitativo de mitigación de alucinaciones y brechas de despliegue. | Escasa integración simultánea con predictores tabulares, visión e intervención humana. | Integra RAG agronómico con ML tabular, CV foliar y aprobación humana vía LangGraph. |
| NIST (2024) | Riesgos operativos, alucinaciones, *prompt injection* y gobernanza en IA generativa. | Perfiles transversales de riesgo en sistemas basados en LLM. | Marco NIST AI RMF aplicado a IA generativa (trazabilidad, *human-in-the-loop*, validación de entradas). | Controles de mitigación, trazabilidad y supervisión humana. | Marco normativo general; requiere traducción a controles ejecutables en código. | Implementado mediante defensa contra *prompt injection*, contratos Pydantic y nodo `revision_profesional`. |
