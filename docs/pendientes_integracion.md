# Pendientes de integración (Integrante 4 → Integrante 1)

Cambios fuera del alcance de `feat/rag` que solicito al Integrante 1. Estado: `[ ]` pendiente · `[x]` resuelto.

## URGENTE

- [ ] **Retiro de `gemini-2.5-flash` el 1 de diciembre de 2026.**
  La página oficial de deprecaciones (https://ai.google.dev/gemini-api/docs/deprecations, que redirige a
  https://aistudio.google.com/docs/deprecations; consultada el 2026-11-26) lista `gemini-2.5-flash` con fecha de
  apagado 1 de diciembre de 2026 y reemplazo recomendado `gemini-3.5-flash-lite` (modelo marcado "Stable").
  La página aclara que las fechas son "las más tempranas posibles". Además, el acceso a los modelos 2.5 está
  limitado a usuarios que ya los usaban.
  **Pedido:** cambiar el valor por defecto de `GEMINI_MODEL` a `gemini-3.5-flash-lite` en `configs/settings.py`
  y `.env.example` (sigue siendo configurable por variable de entorno). Se debe validar antes del video demo
  (lun 30/11, por confirmar). **Sigue pendiente tras `ca22863`: el valor por defecto continúa siendo `gemini-2.5-flash`.**

- [ ] **URGENTE (bug visible en la UI): con Gemini 3.x el chat muestra la `repr` cruda de los bloques de contenido.**
  Verificado en vivo el 2026-11-27 con `gemini-3.5-flash-lite`: `responder_seguimiento` hace
  `str(getattr(msg, "content", msg))`, y `msg.content` es una lista
  `[{'type': 'text', 'text': '...', 'extras': {'signature': '...'}}]`. El usuario vería ese texto literal, con la
  firma incluida. **Arreglo en `src/agents/llm.py`:** usar `msg.text` (propiedad de LangChain que une las partes
  de texto) en lugar de `str(msg.content)`. `src/rag/chain.py` ya lo normaliza (`normalizar_contenido`), pero la app
  llama a `responder_seguimiento` directamente.
- [ ] Aviso de `langchain_google_genai`: "Model 'gemini-3.5-flash-lite' uses fixed sampling defaults; the sampling
  parameter(s) temperature will be ignored". El `temperature=0.1` de `get_llm` no tiene efecto con este modelo; no
  es un error, pero conviene documentarlo (afecta la reproducibilidad de las respuestas del LLM).

## Contrato y pruebas

- [ ] **URGENTE: `tests/test_contracts.py::test_contrato_rag` FALLA con el índice real (verificado el 2026-11-27).**
  La consulta "inspección por manchas foliares" queda correctamente sin respaldo: el mejor fragmento obtiene un logit
  de −1.77 frente al umbral de −0.263. Sin índice (por ejemplo, en CI) la prueba pasa gracias al fragmento `[DEMO]`.
  **Pedido:** que la prueba valide solo el contrato (`ConsultaRAG(**salida)`) o que fije `RAG_MODO=demo` con
  `monkeypatch.setenv`/`setattr`. Las pruebas propias del RAG ya cubren los casos con y sin respaldo.
  **Mismo problema en `tests/test_ports_and_logging.py::test_default_services_delegate_to_existing_stubs`**
  (llegó con `de2c9da`): exige `hay_respaldo is True` para "manchas foliares". Verificado tras el merge de `main`
  (2026-11-27): sin índice pasan 52/52; con el índice real fallan solo estas 2 pruebas. Solución sugerida para ambas:
  `monkeypatch.setattr("src.rag.config.RAG_MODO", "demo")`.
- [ ] **`test_contrato_n8n_payload` usa la cita `Manual_Palta_Hass_INIA.pdf p.24`**, que corresponde a un
  documento inexistente heredado del stub original. **Pedido:** reemplazarla por una cita marcada como ejemplo
  o por una cita real del corpus cuando exista (Fase 2).
- [ ] **Claves extra en la salida RAG (no rompen `ConsultaRAG`):** `modo`, `motivo` y, por fragmento,
  `chunk_id` y `score`. Propuesta opcional: incorporarlas a `schemas.py` como campos opcionales en una futura
  versión del contrato. No es bloqueante.
- [ ] **Mostrar el modo RAG en la UI:** si `rag["modo"] == "demo_provisional"`, indicar en Streamlit que las
  citas son provisionales y no tienen valor documental.

## Configuración y dependencias

- [ ] Añadir a `.env.example` (todas opcionales y con valores por defecto en `src/rag/config.py`):
  ```
  RAG_MODO=auto            # auto | indice | demo
  RAG_TOP_K=4
  RAG_EMBED_MODELO=        # se fija al cerrar la Fase 3
  RAG_EMBED_REVISION=      # commit de Hugging Face fijado
  RAG_UMBRAL=              # calibrado en la Fase 3
  RAG_RERANK=              # true/false según las métricas
  # RAG_CORPUS_DIR / RAG_INDICE_DIR solo si se cambian las rutas por defecto
  ```
- [ ] **Dependencia nueva en `requirements.txt`:** `sentence-transformers==6.3.0` (instala torch; probado con
  torch 2.15.0, transformers 5.24.1, faiss-cpu 1.16.0, pypdf 7.2.0, numpy 2.5.5 en Python 3.13).
- [ ] **Paso de arranque (README / manual técnico):** antes de `streamlit run app.py`, ejecutar una vez
  `python -m src.rag.index`. Este comando descarga y verifica el corpus y construye el índice en `src/rag/indice/`,
  que no se versiona. La primera vez descarga el modelo de embeddings desde Hugging Face; después funciona offline.
- [ ] **Latencia en la app:** la primera consulta RAG carga el modelo (algunos segundos). Sugerencia: llamar a
  `src.rag.busqueda.cargar_indice` al iniciar Streamlit, con `st.cache_resource`.
- [ ] Python: el `python` del PATH en la máquina de Integrante 4 es 3.14; se usa `.venv` con 3.13. Conviene
  documentar en el README la versión de Python soportada.

## Hallazgos de la Fase 4 en el flujo LLM de la app (`app.py`, `src/agents/llm.py`)

- [ ] **IMPORTANTE: el chat de seguimiento no vuelve a recuperar documentos.** `app.py` llama a
  `responder_seguimiento(..., rag=ultimo_estado["rag"], ...)`, es decir, reutiliza los fragmentos de la consulta
  inicial del análisis. Una pregunta de seguimiento sobre otro tema se responde con fragmentos que no le corresponden.
  **Propuesta (un cambio en `app.py`):** usar `src.rag.chain.responder_pregunta(pregunta, ficha_final, historial)`,
  que recupera para cada pregunta, delega en el mismo `responder_seguimiento`, verifica las citas y devuelve
  `RespuestaRAG` (`.respuesta`, `.fuentes`, `.preguntas_clarificacion`, `.inyeccion_detectada`, `.modo_llm`,
  `.advertencias`).
- [ ] **Las citas del texto libre no se verifican.** `sintetizar_con_llm` sobrescribe `fuentes` con las recuperadas
  (correcto), pero el LLM puede escribir otras citas dentro de `recomendacion_de_monitoreo` o de la respuesta del chat.
  `src.rag.chain.verificar_citas(texto, fragmentos)` lo comprueba. Se sugiere mostrar en la UI las
  `citas_no_verificadas` como advertencia.
- [ ] **La síntesis de la ficha no filtra la inyección en los fragmentos.** El filtro `_filtrar_fragmentos_seguros`
  solo se aplica en el chat; `sintetizar_con_llm` recibe los fragmentos sin filtrar. `src.rag.chain.generar_ficha`
  filtra con el mismo detector antes de sintetizar y fuerza la aprobación humana si excluyó alguno. Sugerencia:
  aplicar el filtro también en el nodo `sintetizar_alerta`.
- [ ] **Delimitación dato/instrucción:** los prompts de `llm.py` insertan los fragmentos como `repr` de un diccionario
  dentro del mensaje. Sugerencia: envolverlos en delimitadores explícitos (p. ej., `<fragmento id=...>…</fragmento>`)
  e indicar en el prompt de sistema que su contenido es dato y no instrucción. Es una defensa complementaria al regex.
- [ ] **Privacidad en la capa gratuita de Gemini:** la página de precios oficial (aistudio.google.com/docs/pricing,
  consultada el 2026-11-27) indica para `gemini-3.5-flash-lite` en la capa gratuita: "Used to improve our products: Yes".
  No se deben enviar datos personales ni datos reales de productores; conviene mencionarlo en el manual de usuario y
  en el capítulo de ética.

## Decisión de arquitectura (Fase 4)

- [x] **Resuelto en la Fase 4:** `src/rag/chain.py` importa `src/agents/llm.py` sin modificarlo
  (`responder_seguimiento`, `sintetizar_con_llm`, `_contiene_inyeccion`). Si Integrante 1 cambia esas firmas, hay que avisar.
- [ ] (histórico) **¿`src/agents/llm.py` se mantiene como punto de síntesis?** Acordado: la evaluación del RAG debe ejecutar
  el mismo flujo que la app. Si `llm.py` se mantiene, `src/rag/chain.py` lo importará **sin modificarlo**, en vez
  de replicar el prompt y `FichaParcela`. **Pedido:** confirmar la decisión y avisar si se cambia la firma de
  `sintetizar_con_llm`.
