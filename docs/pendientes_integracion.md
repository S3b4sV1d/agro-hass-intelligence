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
  (lun 30/11, por confirmar).

## Contrato y pruebas

- [ ] **`tests/test_contracts.py::test_contrato_rag` exige `hay_respaldo is True`.** Hoy pasa gracias al
  fragmento provisional `[DEMO]`. Con el índice real, el resultado depende del corpus y del umbral, y sin
  índice (por ejemplo, en CI) el modo `indice` devuelve `hay_respaldo=False`. **Pedido:** validar solo el
  contrato (`ConsultaRAG(**salida)`) o fijar `RAG_MODO=demo` dentro de esa prueba.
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
  `RAG_MODO=auto`, `RAG_TOP_K=4`, `RAG_CORPUS_DIR`, `RAG_INDICE_DIR`. En la Fase 3 se sumarán el umbral y el
  modelo de embeddings.
- [ ] Dependencias para la Fase 3 (las versiones se fijarán tras probarlas): `sentence-transformers`
  (embeddings locales multilingües). Se confirmarán en la Fase 3.
- [ ] Python: el `python` del PATH en la máquina de Integrante 4 es 3.14; se usa `.venv` con 3.13. Conviene
  documentar en el README la versión de Python soportada.

## Decisión de arquitectura (Fase 4)

- [ ] **¿`src/agents/llm.py` se mantiene como punto de síntesis?** Acordado: la evaluación del RAG debe ejecutar
  el mismo flujo que la app. Si `llm.py` se mantiene, `src/rag/chain.py` lo importará **sin modificarlo**, en vez
  de replicar el prompt y `FichaParcela`. **Pedido:** confirmar la decisión y avisar si se cambia la firma de
  `sintetizar_con_llm`.
