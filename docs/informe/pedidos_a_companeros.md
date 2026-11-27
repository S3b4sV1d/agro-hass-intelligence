# Qué pedir a cada integrante para consolidar el Word

> No se redactan resultados ajenos. Cada pedido indica el **archivo o evidencia** que permite verificar la cifra.

## Integrante 1 · Líder / integración (LangGraph, Streamlit, n8n)
**Correcciones de código** (detalle en `docs/pendientes_integracion.md`):
1. **URGENTE:** `GEMINI_MODEL` por defecto a `gemini-3.5-flash-lite` (`gemini-2.5-flash` se apaga el 1/12/2026).
2. **URGENTE:** en `responder_seguimiento`, usar `msg.text` en lugar de `str(msg.content)`. Con Gemini 3.x, el chat muestra la
   representación cruda de los bloques.
3. **URGENTE:** las pruebas `test_contrato_rag` y `test_default_services_delegate_to_existing_stubs` fallan con el índice
   real; deben fijar `RAG_MODO=demo` o validar solo el contrato.
4. Que el chat de seguimiento use `src.rag.chain.responder_pregunta`, que recupera para cada pregunta.
5. Filtrar la inyección también en `sintetizar_alerta`; delimitar los fragmentos en el prompt.
6. `.env.example`: variables `RAG_*`; `requirements.txt`: `sentence-transformers==6.3.0`; README: `python -m src.rag.index`.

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
