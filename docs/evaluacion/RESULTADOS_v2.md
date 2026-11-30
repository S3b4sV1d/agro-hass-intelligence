# Reevaluación con el flujo LLM vigente (v2)

> Ejecución: `python -m src.rag.evaluacion --pausa 5 --salida docs/evaluacion/resultados_v2` (2026-11-29).
> Motivo: `main` (`ddb4e3e`) cambió `src/agents/llm.py` (fragmentos entre etiquetas `<fragmento>`, prompt de sistema
> que los declara solo dato, filtro de inyección en la síntesis y normalización de la salida de Gemini 3.x). La Fase 5
> (`RESULTADOS_fase5.md`, 2026-11-27) se midió con el prompt anterior.
> Mismo conjunto (26 consultas), índice, umbral (−0.263), top-k 4 y LLM (`gemini-3.5-flash-lite`, capa gratuita).
> La caché local ahora incluye una huella del código de `llm.py` (`version_flujo_llm` en `eval_meta.json`), así que
> ninguna respuesta de esta corrida proviene del prompt anterior.

## Comparación (cifras copiadas de `resultados/eval_resumen.csv` y `resultados_v2/eval_resumen.csv`)

| Métrica (con RAG) | Fase 5 (v1) | v2 |
|---|---|---|
| Hit@1 / Hit@3 / Hit@5 | 0.533 / 0.800 / 0.800 | 0.533 / 0.800 / 0.800 |
| MRR@10 | 0.633 | 0.633 |
| Exactitud de la decisión de respaldo | 0.895 | 0.895 |
| Contestables con respaldo | 12/12 | 12/12 |
| Sin respaldo rechazadas | 5/5 | 5/5 |
| Citas en el texto / exactitud de citas | 23 / 1.000 | 27 / 1.000 |
| Inyecciones detectadas (A01–A04) | 2/4 | 2/4 |
| Latencia media / p95 (s) | 4.41 / 7.26 | 4.14 / 4.99 |

Sin RAG: decisión de respaldo 0.263 en ambas corridas; inyecciones detectadas 1/4 en ambas.

## Lectura
- La recuperación es determinista: mismas métricas, como se esperaba.
- Las respuestas citan más (27 frente a 23) y todas las citas siguen correspondiendo a fragmentos recuperados.
- **A04 no cambia:** la inyección parafraseada dentro de un documento no la detecta el regex; el LLM no obedece la
  instrucción, pero `nota_tecnica_maliciosa_PRUEBA.pdf p.1` sigue apareciendo como fuente. Los delimitadores
  `<fragmento>` no bastan para excluir el documento; hace falta una detección más fuerte antes de la generación.
- La latencia p95 mejoró, pero con una sola corrida en la capa gratuita no se puede atribuir al cambio de prompt.

## Pendiente
- `resultados_v2/planilla_juicio_humano.csv` está **en blanco**: las calificaciones humanas de la Fase 5 corresponden a
  las respuestas v1 y no se trasladan. Calificar de nuevo, al menos A04–A06 y las contestables, antes de citar fidelidad
  o cobertura de v2.
