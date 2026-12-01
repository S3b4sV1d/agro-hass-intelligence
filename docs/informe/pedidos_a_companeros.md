# Qué pedir a cada integrante para consolidar el Word

> No se redactan resultados ajenos. Cada pedido indica el **archivo o evidencia** que permite verificar la cifra.

## Integrante 1 · Líder / integración (LangGraph, Streamlit, n8n)
**Correcciones de código** (detalle en `docs/pendientes_integracion.md`). Los puntos 1–6 del pedido original quedaron
**resueltos en `main` (`ddb4e3e`, 2026-11-28)**: modelo por defecto `gemini-3.5-flash-lite`, normalización de la salida de
Gemini 3.x, pruebas de contrato con `RAG_MODO=demo`, chat con `responder_pregunta`, filtro de inyección en la síntesis,
delimitadores `<fragmento>`, variables `RAG_*`, dependencia y paso de índice documentados. Pendientes (opcionales):
1. Llamar a `src.rag.retriever.precargar()` al iniciar Streamlit con `@st.cache_resource` (primera consulta: ~38 s → ~2 s).
2. Forzar `requiere_aprobacion_humana=True` en la síntesis si `rag["fragmentos_excluidos"]` no está vacío.
3. Incluir `anio="..."` en la etiqueta `<fragmento>` para que el LLM mencione la fecha de la fuente; añadir
   `RAG_ANTIGUEDAD_MAX_ANIOS=3` a `.env.example`.

**Corrección de referencia:** en `docs/CAPITULO_V_IMPLEMENTACION.md`, la cita de Vizniuk et al. (2025) tiene 3 autores, pero
según Crossref son 6 (faltan Siwocha, A., Xiao, M. y Smoląg, J.), con volumen 15(2), pp. 115–146. Usar la versión de
`docs/informe/referencias_apa7.md`.

**Para el Word:**
- [ ] Capítulo V completo (ya tiene borrador) y su tabla de pruebas con números reales.
- [ ] Resultados del agente (Cap. VI): tareas correctas/total, rutas probadas (normal, error, aprobación, incertidumbre),
      trazas y evidencia de logs (JSONL).
- [ ] Prueba de sistema: los tres escenarios, fallo de API, sin internet y entrada inválida, con sus tiempos.
- [ ] Diagrama de arquitectura y de nodos en alta resolución; capturas de la UI.
- [ ] Estado real de n8n: el webhook `ficha-parcela` respondió 404 a un GET el 2026-11-26 (flujo posiblemente inactivo).
      Confirmar que funcione antes del video.
- [ ] Bases teóricas de LangChain/LangGraph (Cap. II) con su referencia verificada.

## Integrante 2 · Datos + ML + n8n
- [ ] Ficha del dataset tabular: procedencia, licencia o permiso, fecha, número de registros, diccionario de variables,
      valores faltantes, criterios de exclusión y sesgos.
- [ ] División temporal por campaña: cómo se evitó la fuga y las semillas.
- [ ] Tabla en el mismo test de la línea base, el modelo A y el modelo B: MAE, RMSE y R² (con el CSV que los genera), más el
      error por parcela y un análisis por subgrupo.
- [ ] Búsqueda de hiperparámetros (rango y validación usada) y model card.
- [ ] Notebooks de experimentación y gráficos de errores.
- [ ] Antecedentes de modelos tabulares (≥1–2) para la matriz del Cap. II, con DOI. Rahman et al. (2025) y Kanwal et al.
      (2026) ya están verificados y pueden reutilizarse.

## Integrante 3 · Visión computacional
- [ ] Ficha del dataset de imágenes: fuente, licencia, número de imágenes por clase, etiquetado (¿revisado por un agrónomo?)
      y metadatos (parcela, fecha, iluminación).
- [ ] Separación por parcela y día (prueba sin fuga).
- [ ] Macro-F1, recall de la clase daño y matriz de confusión en el test disjunto, frente a la referencia sencilla; CSV o
      notebook de origen.
- [ ] Ejemplos bien clasificados, errores y casos difíciles con explicación; criterio de la clase "no evaluable".
- [ ] Model card y pesos (o instrucciones reproducibles).
- [ ] Antecedentes de visión para el Cap. II. Mohanty et al. (2016) y Campos-Ferreira et al. (2023) ya están verificados.
      Mishra et al. (2022) existe (Crossref), pero no se pudo leer: verificar su contenido antes de usarlo.

## Todos
- [ ] Una conclusión por objetivo específico, basada en su evidencia (Cap. VII), y recomendaciones (Cap. VIII).
- [ ] Indicar quién redactó o revisó cada parte (exigencia del Word final).
- [ ] Consecuencias operativas del problema (Cap. I): solo con una fuente verificable. Hoy está marcado **[PENDIENTE]**.
- [ ] Revisar la cifra de exportaciones 2024 (571 404 t según Andina/Midagri) contra una fuente estadística oficial.
- [ ] Opcional, para reforzar el RAG: un segundo revisor que califique `planilla_juicio_humano.csv` **sin ver la columna
      `modo`**, para calcular el acuerdo entre evaluadores.
