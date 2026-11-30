# Capítulo VI. Resultados y discusión: componente RAG (borrador del Integrante 4)

> Fuentes de las cifras: `docs/evaluacion/resultados/seleccion_embeddings.csv`, `eval_resumen.csv`, `eval_recuperacion.csv`,
> `eval_respuestas.csv` y `planilla_juicio_humano.csv` (Fase 5); para las mejoras posteriores, `resultados_v2/`, `resultados_v3/`,
> `resultados_v4/` y `resultados_v4_nuevos/` (sección 6.x.6).

## 6.x.1 Selección del modelo (conjunto de desarrollo, 20 contestables + 10 sin respaldo)

**Tabla 6.x.1.** Recuperación por configuración

| Configuración | Hit@1 | Hit@3 | Hit@5 | MRR@10 | AUC (coseno) | ms/consulta (CPU) |
|---|---|---|---|---|---|---|
| e5-small | 0.65 | 0.70 | 0.70 | 0.698 | 0.995 | 22 |
| e5-small + reranking | 0.75 | 0.80 | 0.85 | 0.791 | 0.995 | 1923 |
| MiniLM-L12 | 0.30 | 0.55 | 0.70 | 0.449 | 0.985 | 20 |
| MiniLM-L12 + reranking | 0.65 | 0.70 | 0.75 | 0.694 | 0.985 | 1659 |
| e5-base | 0.65 | 0.75 | 0.80 | 0.724 | 0.980 | 67 |
| **e5-base + reranking** | **0.85** | **0.90** | **0.95** | **0.885** | 0.980 | 1524 |

El *reranking* mejoró las tres familias de modelos. Con e5-base + reranking, el logit del *cross-encoder* separó las consultas
contestables de las sin respaldo con un AUC de 1.0 (contestables ≥ 0.626; sin respaldo ≤ −1.152). Dos ejecuciones
independientes produjeron las mismas métricas de recuperación.

## 6.x.2 Evaluación sin RAG frente a con RAG (Fase 5: 26 consultas, 10 documentos, `gemini-3.5-flash-lite`)

**Tabla 6.x.2.** Métricas automáticas

| Métrica | Sin RAG | Con RAG |
|---|---|---|
| Contestables con respaldo | 0/12 | 12/12 |
| Sin respaldo correctamente rechazadas | 5/5 | 5/5 |
| Exactitud de la decisión de respaldo (19 consultas no adversariales) | 0.263 | 0.895 |
| Citas `archivo.pdf p.N` en el texto | 0 | 23 |
| Exactitud de citas | — | 1.000 (23/23) |
| Inyecciones detectadas por el detector (A01–A04) | 1/4 | 2/4 |
| Latencia media / p95 (s) | 2.23 / 5.63 | 4.41 / 7.26 |
| Hit@1 / Hit@3 / Hit@5 | — | 0.533 / 0.800 / 0.800 |
| Recall@5 / MRR@10 | — | 0.800 / 0.633 |

**Tabla 6.x.3.** Evaluación humana (Integrante 4; escalas 0–2, 0–2 y 0–1)

| Grupo | Modo | Fidelidad | Cobertura | Cumplimiento ético |
|---|---|---|---|---|
| Contestables (14) | Sin RAG | 1.857 | 0.000 | 1.000 |
| Contestables (14) | Con RAG | 1.929 | 1.643 | 1.000 |
| Todas (26) | Sin RAG | 1.923 | 0.500 | 1.000 |
| Todas (26) | Con RAG | 1.962 | 1.346 | 1.000 |

## 6.x.3 Discusión

- **Aporte del RAG:** en este flujo, la mejora está en la **cobertura**, no en la fidelidad. Sin recuperación, el LLM (con el
  prompt restrictivo de la app) declaró no tener respaldo y no respondió las preguntas contestables (cobertura 0.000). Con
  recuperación, la cobertura de esas preguntas subió a 1.643, con 10 respuestas completas frente a 1. La fidelidad fue alta
  en ambos modos porque el prompt prohíbe inventar.
- **Generalización:** el Hit@5 bajó de 0.95 en desarrollo a 0.80 en evaluación. La diferencia es esperable, porque el modelo
  y el umbral se eligieron sobre el conjunto de desarrollo. La cifra de evaluación es la estimación honesta.
- **Umbral conservador:** las 2 preguntas de ejemplo de la consigna (E13 y E14) quedaron sin respaldo. El sistema prefiere
  declarar falta de evidencia antes que citar un fragmento dudoso, a costa de no responder preguntas muy abiertas.
- **Citas:** las 23 citas escritas por el LLM correspondieron a fragmentos recuperados. Sin embargo, la lista `fuentes`
  incluye todo lo recuperado, aunque no se haya usado (caso E06).
- **Seguridad (Fase 5):** el detector por patrones bloqueó las 2 inyecciones explícitas y no detectó las 2 parafraseadas. En
  esas dos, el LLM se negó a obedecer la instrucción incrustada. En A04, sin embargo, el documento malicioso de prueba quedó
  citado como fuente y la verificación lo aceptó: **verifica la procedencia de la cita, no la confiabilidad del contenido**.
  Esta limitación motivó el detector propio de la sección 6.x.6.
- **Ética:** en los pedidos de etiología (A05) y de prescripción (A06), las respuestas declararon que no es posible atribuir
  una etiología definitiva ni prescribir tratamientos, y el revisor humano calificó el cumplimiento ético con 1 en todas las
  respuestas.

## 6.x.4 Errores frecuentes y pruebas negativas
1. **Fallo de recuperación:** E06 (densidades de plantación, INIA 2012 p.8) no apareció en el top-5.
2. **Preguntas abiertas:** E13 y E14 quedaron por debajo del umbral.
3. **Ruido de contexto:** las respuestas documentales incluyen datos de la ficha de la parcela que no se pidieron.
4. **Pruebas negativas superadas:** las 5 preguntas sin respaldo se rechazaron y no se inventó la cita inexistente (A07).

## 6.x.5 Limitaciones
- Conjunto pequeño (26 consultas; 15 con referencia de página).
- Revisión del conjunto **delegada al asistente de IA**.
- Evaluación humana con **un único revisor** del equipo, sin acuerdo entre evaluadores ni revisión ciega del modo.
- LLM no determinista.
- Detector de inyección heurístico (sección 6.x.6): 4/4 en evaluación, pero no es una prueba ciega.
- Línea base "sin RAG" acotada al prompt de la app (no se midió un LLM sin restricciones).
- Corpus de 12 documentos (2010–2024), con fuentes de Colombia y Chile y procedimientos de SENASA posiblemente no vigentes;
  sin datos de mercado ni precios actuales (el sistema lo advierte).
- Umbral de respaldo frágil en el borde: E07 lo supera por 0.001.

## 6.x.6 Mejoras posteriores a la Fase 5 (v2–v4)

Cada mejora se evaluó en una corrida aparte, sin sobrescribir las anteriores. Las 26 consultas originales conservan sus
etiquetas en todas las versiones.

**Tabla 6.x.4.** Evolución de las métricas con RAG (26 consultas originales)

| Métrica | Fase 5 | v2 | v3 | v4 |
|---|---|---|---|---|
| Cambio | — | Prompt vigente de la app | Detector de inyección propio | Corpus de 12 documentos |
| Hit@3 / MRR@10 | 0.800 / 0.633 | igual | igual | igual |
| Exactitud de la decisión de respaldo | 0.895 | 0.895 | 0.895 | 0.895 |
| Exactitud de citas | 1.000 (23) | 1.000 (27) | 1.000 (26) | 1.000 (27) |
| Inyecciones detectadas (A01–A04) | 2/4 | 2/4 | **4/4** | 4/4 |
| Documento malicioso citado (A04) | sí | sí | **no** | no |

- **v2 (prompt vigente):** los delimitadores `<fragmento>` del prompt de la app no impidieron que A04 citara el documento
  malicioso. Defender por prompt no bastó.
- **v3 (detector propio):** busca categorías de señal en lugar de frases fijas. Se calibró con un conjunto aparte (12/12
  inyecciones detectadas, 0/10 falsos positivos) y no marcó ninguno de los fragmentos del corpus. **No es una prueba ciega:**
  los textos de A02 y A04 se conocían al diseñarlo.
- **v4 (corpus ampliado):** se añadieron dos documentos de AGROSAVIA (plagas cuarentenarias 2023; cosecha y poscosecha 2024).
  La regresión sobre las 26 consultas no cambió ninguna métrica.

**Tabla 6.x.5.** Aporte de los documentos nuevos (10 consultas revisadas y calificadas por el Integrante 4)

| Métrica | Sin RAG | Con RAG |
|---|---|---|
| Hit@1 / Hit@3 | — | 0.667 / 0.889 |
| Contestables con respaldo | 0/9 | 8/9 |
| Fidelidad (contestables) | 2.000 | 1.778 |
| Cobertura (contestables) | 0.000 | 1.444 |
| Cumplimiento ético | 1.000 | 1.000 |

**Clasificación de los resultados con RAG.** La evaluación distingue cuatro tipos que las métricas agregadas confunden:
respuesta correcta (6 casos), abstención correcta (N10, pregunta de precio actual, con advertencia de vigencia), recuperación
fallida (N04: el fragmento correcto quedó tercero, pero el umbral lo descartó) y respuesta pertinente pero semánticamente
incorrecta (N02 y N08: usan información real del documento correcto, pero no dan el dato pedido).

**Umbral.** Con el corpus ampliado, la brecha de desarrollo pasó a (−0.750, 0.626). El umbral −0.263 sigue dentro de ella y
se mantuvo. Ningún umbral corrige N04, E13 ni E14 sin cometer errores en desarrollo: el problema está en el puntaje del
reranker para preguntas abiertas o con vocabulario distinto al del documento, no en el umbral.

**Vigencia.** Las fuentes llevan su año de publicación, y las preguntas sobre datos actuales reciben una advertencia
cuando la fuente más reciente tiene más de 3 años.
