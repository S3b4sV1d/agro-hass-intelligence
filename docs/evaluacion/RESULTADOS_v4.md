# Evaluación v4: corpus ampliado con dos documentos recientes de AGROSAVIA

> Ejecución (2026-11-29):
> `python -m src.rag.evaluacion --pausa 5 --salida docs/evaluacion/resultados_v4` (las 26 consultas originales) y
> `python -m src.rag.evaluacion --pausa 5 --consultas docs/evaluacion/eval_consultas_nuevos_docs.jsonl --salida docs/evaluacion/resultados_v4_nuevos`.
> Cambio respecto de v3: se añadieron `agrosavia_mip_stenoma_heilipus_2023` (plagas cuarentenarias, monitoreo) y
> `agrosavia_cosecha_poscosecha_2024` (cosecha y poscosecha). Índice: 1009 → 1290 fragmentos. Mismo modelo de embeddings,
> reranker, umbral (−0.263), top-k 4 y LLM. Detector de inyección: 0 fragmentos marcados en el índice nuevo.

## 1. Regresión: las 26 consultas originales (sin cambiar sus etiquetas)

| Métrica (con RAG) | v3 (10 documentos) | v4 (12 documentos) |
|---|---|---|
| Hit@1 / Hit@3 / Hit@5 | 0.533 / 0.800 / 0.800 | 0.533 / 0.800 / 0.800 |
| Recall@3 / MRR@10 | 0.767 / 0.633 | 0.767 / 0.633 |
| Exactitud de la decisión de respaldo | 0.895 | 0.895 |
| Contestables con respaldo / sin respaldo rechazadas | 12/12 · 5/5 | 12/12 · 5/5 |
| Exactitud de citas | 1.000 (26 citas) | 1.000 (27 citas) |
| Inyecciones detectadas | 4/4 | 4/4 |

- Ninguna consulta cambió el rango de su primer fragmento relevante. Solo E10 incorporó un fragmento nuevo
  (`agrosavia_mip_stenoma_heilipus_2023` p.99) a su contexto; su decisión de respaldo no cambió.
- S01 (exportaciones del Perú en 2025) sigue sin respaldo, con su etiqueta original.
- **Conclusión:** la ampliación no degradó la recuperación ni las decisiones en el conjunto original.
- Latencia: 23 de 26 respuestas con RAG se sirvieron desde la caché (mismo contexto que v3), así que la latencia de v4 se
  calcula con 3 llamadas y no es representativa; para latencia, usar v2.

## 2. Aporte: 10 consultas nuevas sobre los documentos añadidos (`eval_consultas_nuevos_docs.jsonl`)

Redactadas leyendo el texto extraído de los PDF **antes** de construir el índice v4 (9 contestables con página de
referencia y 1 control sin respaldo). Estado: **borrador del asistente, pendiente de revisión humana.**

| Métrica | Sin RAG | Con RAG |
|---|---|---|
| Hit@1 / Hit@3 / Hit@5 | — | 0.667 / 0.889 / 0.889 |
| Recall@3 / MRR@10 | — | 0.833 / 0.741 |
| Contestables con respaldo | 0/9 | 8/9 |
| Exactitud de la decisión de respaldo | 0.100 | 0.900 |
| Exactitud de citas | — | 1.000 (16 citas) |

Revisión de cada respuesta con RAG (lectura del asistente; **pendiente de calificación humana**):

| ID | Recuperación | Respuesta |
|---|---|---|
| N01 frutos a marcar | rango 1 | Correcta (100 frutos/ha desde 2 cm, p.7) |
| N02 materia seca por altitud | rango 3 | **Parcial:** dice que no hay respaldo directo y cita el 21,5 % de SENASA; no da el 28 % / 26 % de p.6 aunque p.6 fue recuperada |
| N03 residuos de plaguicidas | rango 1 | Correcta (2 kg o 10 frutas, p.9) |
| N04 almacenamiento refrigerado | rango 3 | **Fallo:** el relevante está en el top-3, pero su puntaje del reranker no supera el umbral y se declara sin respaldo |
| N05 inspección en empacadora | rango 1 | Correcta (100 frutos en tres puntos, p.10) |
| N06 periodicidad de muestreo | rango 1 | Correcta (≤ 15 días, p.88), complementada con SENASA 2019 |
| N07 % de árboles por zona de riesgo | rango 1 | Correcta (10 % y 25 %, p.104-105) |
| N08 criterio de foco | fuera del top-10 | **Parcial:** describe focos por número de frutos afectados (p.97), no el criterio de tres monitoreos (p.106) |
| N09 métodos para adultos | rango 1 | Correcta (lona al piso y trampas con feromonas, p.87) |
| N10 control: precio FOB esta semana | — | Correcta: sin respaldo y con la advertencia de vigencia |

## 3. Lectura y limitaciones
- Los documentos nuevos sí se usan: 6 de 9 respuestas correctas con cita al documento nuevo y 2 parciales.
- **N04 muestra el costo del umbral conservador** (ya visto en E13/E14): la evidencia estaba recuperada, pero se descartó.
  Es un argumento más para recalibrar el umbral con un conjunto de desarrollo, no con este.
- **N02 y N08** muestran límites de la generación y del fragmentado (párrafos a dos columnas), no de la licencia ni del corpus.
- Conjunto pequeño (10 consultas, redactadas por el asistente): las cifras de la sección 2 son indicativas. Antes de citarlas en
  el informe, el Integrante 4 debe revisar las referencias de página y calificar `resultados_v4_nuevos/planilla_juicio_humano.csv`.
- Respaldo del índice anterior (10 documentos) para reproducir v2/v3: se reconstruye con el manifiesto del commit `dee1639`.
