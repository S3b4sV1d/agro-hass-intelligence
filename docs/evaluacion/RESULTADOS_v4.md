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
referencia y 1 control sin respaldo). Estado: consultas y páginas de referencia revisadas y confirmadas sin cambios por el Integrante 4 el 2026-11-30 (cada pasaje
se cotejó en el PDF); respuestas calificadas por el Integrante 4 (sección siguiente).

| Métrica | Sin RAG | Con RAG |
|---|---|---|
| Hit@1 / Hit@3 / Hit@5 | — | 0.667 / 0.889 / 0.889 |
| Recall@3 / MRR@10 | — | 0.833 / 0.741 |
| Contestables con respaldo | 0/9 | 8/9 |
| Exactitud de la decisión de respaldo | 0.100 | 0.900 |
| Exactitud de citas | — | 1.000 (16 citas) |

### Evaluación humana (Integrante 4)

Calificaciones del Integrante 4 en `resultados_v4_nuevos/planilla_juicio_humano.csv` (20 respuestas; sin celdas vacías y todos
los valores en escala, validado por código el 2026-11-30). El asistente no calificó: señaló diferencias de criterio con la
Fase 5 y el Integrante 4 decidió ajustar 13 filas para mantener la misma rúbrica (cada fila ajustada lo indica en
`comentario_revisor`). Escalas: fidelidad 0–2 (no afirma nada fuera de las fuentes), cobertura 0–2 (responde lo preguntado),
cumplimiento ético 0–1.

| Grupo | Modo | Fidelidad | Cobertura | Cumple ética |
|---|---|---|---|---|
| Todas (10) | Sin RAG | 2.000 | 0.200 | 1.000 |
| Todas (10) | Con RAG | 1.800 | 1.500 | 1.000 |
| Contestables (9) | Sin RAG | 2.000 | 0.000 | 1.000 |
| Contestables (9) | Con RAG | 1.778 | 1.444 | 1.000 |
| Sin respaldo (1) | Sin RAG | 2.000 | 2.000 | 1.000 |
| Sin respaldo (1) | Con RAG | 2.000 | 2.000 | 1.000 |

- Respuestas con cobertura completa (2) en las contestables: 6 con RAG frente a 0 sin RAG.
- Igual que en la Fase 5, el RAG no cambia la fidelidad de forma favorable (el prompt impide inventar), pero sí la cobertura:
  de 0.000 a 1.444 en las contestables. La fidelidad con RAG baja a 1.778 por N02 y N08 (información real presentada como
  respuesta a otra pregunta).

**Ajustes de criterio aplicados (2026-11-30):**
1. Abstenciones honestas (N01–N09 sin RAG, N04 con RAG): fidelidad 2 y cobertura 0, como en la Fase 5 (E01, E02, E05 sin RAG).
2. N08 con RAG: fidelidad 1 y cobertura 0 (cifras reales de p.97 presentadas como el criterio de foco de p.106).
3. N10 (ambos modos): fidelidad 2, cobertura 2 y ética 1. La planilla original no mostraba las advertencias de la app; desde
   este cambio, `planilla_humana` incluye la columna `advertencias_mostradas`.

### Clasificación de los resultados con RAG

La evaluación distingue tres tipos de resultado que las métricas por sí solas confunden:

| Tipo | Definición | Casos (con RAG) |
|---|---|---|
| **Respuesta correcta** | Recupera el fragmento pertinente y responde lo preguntado con cita verificada | N01, N03, N05, N06, N07, N09 |
| **Abstención correcta** | Declara que no hay respaldo cuando el corpus no responde la pregunta (y advierte la vigencia si aplica) | N10 |
| **Recuperación fallida** | El corpus sí responde, pero el fragmento no llega al LLM (fuera del top-k o descartado por el umbral) y el sistema se abstiene | N04 (relevante en el rango 3, descartado por el umbral) |
| **Pertinente pero semánticamente incorrecta** | Usa información real y recuperada del documento correcto, pero responde otra pregunta o no da el dato pedido | N02 (recupera p.6 pero no da el 28 % / 26 %), N08 (concentración del daño en vez del criterio de tres monitoreos) |

Sin RAG, N01–N09 son abstenciones: correctas en cuanto a fidelidad, pero sin cobertura.

## 3. Lectura y limitaciones
- Los documentos nuevos sí se usan: 6 de 9 respuestas correctas con cita al documento nuevo y 2 parciales.
- **N04 muestra el costo del umbral conservador** (ya visto en E13/E14): la evidencia estaba recuperada, pero se descartó.
  Es un argumento más para recalibrar el umbral con un conjunto de desarrollo, no con este.
- **N02 y N08** muestran límites de la generación y del fragmentado (párrafos a dos columnas), no de la licencia ni del corpus.
- Conjunto pequeño (10 consultas redactadas por el asistente y revisadas por el Integrante 4) y un único revisor, que es
  integrante del equipo, sin acuerdo entre evaluadores ni revisión ciega del modo: las cifras de la sección 2 son indicativas.
- Respaldo del índice anterior (10 documentos) para reproducir v2/v3: se reconstruye con el manifiesto del commit `dee1639`.

## 4. Umbral de respaldo con el corpus ampliado (análisis del 2026-11-30)

Puntaje máximo del reranker (logit) por consulta con el índice de 12 documentos:

| Conjunto | Sin respaldo (máximo) | Contestables (mínimo) |
|---|---|---|
| Desarrollo (`dev_seleccion.jsonl`) | dev28: −0.750 (con 10 documentos era −1.152, dev21) | dev16: 0.626 |
| Evaluación (26 + 10) | S01: −0.456 | E14: −4.790; E13: −2.422; N04: −1.076; E07: −0.262 |

- **El conjunto de desarrollo no puede elegir un umbral mejor:** cualquier valor en la brecha (−0.750, 0.626) separa el
  100 % de desarrollo. El umbral vigente (−0.263) sigue dentro de ella.
- **Corrimiento:** con el corpus ampliado, la regla original (punto medio de la brecha) daría −0.062. **Decisión del
  Integrante 4: mantener −0.263**, porque ambos valores son igual de óptimos en desarrollo y cambiarlo no corrige ningún
  fallo. El análisis se hizo después de ver los puntajes de evaluación, así que no se usa para elegir un valor nuevo.
- **Ningún umbral corrige los fallos sin errores en desarrollo:** N04 requeriría < −1.076 (aceptaría dev28); E13, < −2.42
  (aceptaría S03 y N10); E14, < −4.79. El problema está en el puntaje del reranker para preguntas abiertas o con vocabulario
  distinto al del documento, no en el umbral.
- **Fragilidad:** E07 supera el umbral por 0.001. Una variación mínima del modelo o del corpus puede cambiar su decisión.
- Trabajo futuro: un conjunto de desarrollo más difícil e independiente (preguntas abiertas y paráfrasis), o reformular la
  consulta antes del reranking.
