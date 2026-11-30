# Pendientes de integración (Integrante 4 → Integrante 1)

Cambios fuera del alcance de `feat/rag` que solicito al Integrante 1. Estado: `[ ]` pendiente · `[x]` resuelto.

## URGENTE

- [x] **Retiro de `gemini-2.5-flash` el 1 de diciembre de 2026.**
  La página oficial de deprecaciones (https://ai.google.dev/gemini-api/docs/deprecations, que redirige a
  https://aistudio.google.com/docs/deprecations; consultada el 2026-11-26) lista `gemini-2.5-flash` con fecha de
  apagado 1 de diciembre de 2026 y reemplazo recomendado `gemini-3.5-flash-lite` (modelo marcado "Stable").
  La página aclara que las fechas son "las más tempranas posibles". Además, el acceso a los modelos 2.5 está
  limitado a usuarios que ya los usaban.
  **Resuelto:** cambiado el valor por defecto de `GEMINI_MODEL` a `gemini-3.5-flash-lite` en `configs/settings.py`
  y `.env.example` (sigue siendo configurable por variable de entorno).

- [x] **URGENTE (bug visible en la UI): con Gemini 3.x el chat muestra la `repr` cruda de los bloques de contenido.**
  **Resuelto en `src/agents/llm.py`:** `_extraer_texto_llm(msg)` normaliza `msg.text` y listas de bloques `{'type': 'text', ...}` en `responder_seguimiento`.
- [x] Aviso de `langchain_google_genai`: "Model 'gemini-3.5-flash-lite' uses fixed sampling defaults; the sampling
  parameter(s) temperature will be ignored". El `temperature=0.1` de `get_llm` no tiene efecto con este modelo; no
  es un error, pero conviene documentarlo (afecta la reproducibilidad de las respuestas del LLM).
  **Resuelto:** documentado explícitamente en `docs/CAPITULO_V_IMPLEMENTACION.md` (sección 5.3) y `docs/MANUAL_TECNICO.md` (sección 3).

## Contrato y pruebas

- [x] **URGENTE: `tests/test_contracts.py::test_contrato_rag` FALLA con el índice real (verificado el 2026-11-27).**
  **Resuelto:** fijado `monkeypatch.setattr("src.rag.config.RAG_MODO", "demo")` tanto en `tests/test_contracts.py::test_contrato_rag` como en `tests/test_ports_and_logging.py::test_default_services_delegate_to_existing_stubs`.
- [x] **`test_contrato_n8n_payload` usa la cita `Manual_Palta_Hass_INIA.pdf p.24`**, que corresponde a un
  documento inexistente heredado del stub original. **Resuelto:** reemplazada por `inia_pe_cosecha_hass_2011.pdf p.12` (documento real del corpus).
- [ ] **Claves extra en la salida RAG (no rompen `ConsultaRAG`):** `modo`, `motivo`, `fragmentos_excluidos` (desde 2026-11-29) y, por fragmento,
  `chunk_id` y `score`. Propuesta opcional: incorporarlas a `schemas.py` como campos opcionales en una futura
  versión del contrato. No es bloqueante.
- [x] **Mostrar el modo RAG en la UI:** si `rag["modo"] == "demo_provisional"`, `app.py` ahora muestra un aviso informativo indicando que los fragmentos mostrados no tienen valor documental.

## Configuración y dependencias

- [x] Añadir a `.env.example` (todas opcionales y con valores por defecto en `src/rag/config.py`):
  ```
  RAG_MODO=auto            # auto | indice | demo
  RAG_TOP_K=4
  RAG_EMBED_MODELO=        # se fija al cerrar la Fase 3
  RAG_EMBED_REVISION=      # commit de Hugging Face fijado
  RAG_UMBRAL=              # calibrado en la Fase 3
  RAG_RERANK=              # true/false según las métricas
  # RAG_CORPUS_DIR / RAG_INDICE_DIR solo si se cambian las rutas por defecto
  ```
- [x] **Dependencia nueva en `requirements.txt`:** `sentence-transformers==6.3.0` añadida.
- [x] **Paso de arranque (README / manual técnico):** documentado `python -m src.rag.index` en `docs/MANUAL_TECNICO.md`.
- [x] **Latencia en la app:** la primera consulta RAG tarda **~38 s** (medido el 2026-11-29: carga de embeddings y
  reranker). **Resuelto en `app.py`:** al iniciar Streamlit se llama a `src.rag.retriever.precargar()` dentro de
  `_precargar_rag()` con `@st.cache_resource(show_spinner=False)`.
- [x] Python: el `python` del PATH en la máquina de Integrante 4 es 3.14; se usa `.venv` con 3.13. Conviene
  documentar en el README la versión de Python soportada.
  **Resuelto:** documentada en `README.md`, `docs/MANUAL_TECNICO.md` y `docs/CAPITULO_V_IMPLEMENTACION.md` (`3.12–3.13` recomendada para RAG completo; núcleo validado también en `3.14.6`).

## Hallazgos de la Fase 4 en el flujo LLM de la app (`app.py`, `src/agents/llm.py`)

- [x] **IMPORTANTE: el chat de seguimiento no vuelve a recuperar documentos.**
  **Resuelto en `app.py`:** conectado `src.rag.chain.responder_pregunta(pregunta, ficha_final, historial)` en el chat de seguimiento.
- [x] **Las citas del texto libre no se verifican.**
  **Resuelto en `app.py`:** `_formatear_respuesta_seguimiento` muestra las `advertencias` devueltas por `responder_pregunta` (incluidas `citas_no_verificadas`).
- [x] **La síntesis de la ficha no filtra la inyección en los fragmentos.**
  **Resuelto en `src/agents/llm.py`:** `sintetizar_con_llm` ahora filtra con `_filtrar_fragmentos_seguros` antes de sintetizar y fuerza `requiere_aprobacion_humana=True` si detecta inyección.
- [x] **Delimitación dato/instrucción:** los fragmentos recuperados se envuelven en etiquetas `<fragmento documento="..." pagina="...">` y `SYSTEM_PROMPT` indica tratarlos únicamente como datos.
- [x] **Privacidad en la capa gratuita de Gemini:** nota añadida en `docs/MANUAL_TECNICO.md` advirtiendo no enviar datos personales ni datos reales de productores.

## Decisión de arquitectura (Fase 4)

- [x] **Resuelto en la Fase 4:** `src/rag/chain.py` importa `src/agents/llm.py` sin modificarlo
  (`responder_seguimiento`, `sintetizar_con_llm`, `_contiene_inyeccion`). Si Integrante 1 cambia esas firmas, hay que avisar.
- [x] **Confirmado (Fase 4):** `src/agents/llm.py` se mantiene como punto único de síntesis y se preservaron todas sus firmas públicas.

## Detector propio del RAG (2026-11-29, informativo)

- [x] `src/rag/seguridad.py` excluye en `consultar_manual_agronomico` los fragmentos con instrucciones incrustadas
  parafraseadas (que el regex de `llm._contiene_inyeccion` no detecta) y los lista en `fragmentos_excluidos`. La ficha del
  agente se beneficia sin cambios en `llm.py`. **Resuelto en `src/agents/graph.py`:** `sintetizar_alerta` ahora fuerza
  `requiere_aprobacion_humana=True` cuando `rag.get("fragmentos_excluidos")` no está vacío. Resultados en
  `docs/evaluacion/RESULTADOS_v3.md`.

## Vigencia de las fuentes (2026-11-29, informativo)

- [x] `chain.responder_pregunta` añade el año a cada fuente (`archivo.pdf p.N (2010)`) y una advertencia cuando la
  consulta pide datos actuales (precio, mercado, "este año", "vigente"…) y la fuente más reciente tiene más de
  `RAG_ANTIGUEDAD_MAX_ANIOS` (3) años. **Resuelto:** `_formatear_fragmentos_xml` en `src/agents/llm.py` incluye
  `anio="..."` cuando está presente y se añadió `RAG_ANTIGUEDAD_MAX_ANIOS=3` a `.env.example`.
