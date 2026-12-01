# Pipeline RAG · decisiones técnicas (Integrante 4)

> Documento de trabajo para el Cap. IV (Metodología) del informe. Las cifras provienen de
> `docs/evaluacion/resultados/seleccion_embeddings.csv`, generado con `python -m src.rag.seleccion_modelo --rerank`.

## Comandos
```bash
python -m src.rag.descargar_corpus          # descarga y verifica el corpus (SHA-256)
python -m src.rag.index                     # comando único: corpus → fragmentos → embeddings → FAISS
python -m src.rag.seleccion_modelo --rerank # comparación de modelos y calibración del umbral (desarrollo)
```
El índice se guarda en `src/rag/indice/` (no se versiona) con `index.faiss`, `fragmentos.jsonl` y `meta.json`.
`meta.json` registra el modelo, la revisión, los parámetros de chunking, los hashes del corpus y las versiones de las librerías.

## Etapas
| Etapa | Implementación | Archivo |
|---|---|---|
| Extracción | `pypdf`, texto por página; la página es la del PDF (base 1) | `src/rag/ingesta.py` |
| Limpieza | Normalización NFC; eliminación de encabezados y pies repetidos (líneas presentes en ≥50 % de las páginas, con dígitos normalizados); unión de palabras cortadas con guion; espacios | `ingesta.py` |
| Filtrado | Se descartan los fragmentos de índice (≥4 secuencias de puntos guía) y los duplicados exactos dentro de un documento (el manual de AGRORURAL repite cada página) | `ingesta.py` |
| Chunking | Ventanas de 900 caracteres con solape de 150, cortadas en límite de palabra, **sin cruzar páginas**; mínimo de 80 caracteres | `ingesta.py` |
| ID estable | `<doc_id>:p<página>:c<índice>` + SHA-1 del texto; determinista entre ejecuciones (cubierto por pruebas) | `ingesta.py` |
| Embeddings | `intfloat/multilingual-e5-base` (prefijos `query:`/`passage:`), vectores normalizados, CPU | `src/rag/embeddings.py` |
| Índice | FAISS `IndexFlatIP` (búsqueda exacta; coseno sobre vectores normalizados) | `src/rag/index.py` |
| Recuperación | Top-20 candidatos por coseno → reranking con `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` → top-k (4 por defecto) | `src/rag/busqueda.py` |
| Respaldo | `hay_respaldo = True` si el logit del cross-encoder del mejor fragmento es ≥ `RAG_UMBRAL_RERANK` (−0.263); solo se devuelven los fragmentos que superan el umbral | `src/rag/retriever.py` |
| Seguridad | Se excluyen los fragmentos con instrucciones incrustadas (`src/rag/seguridad.py`) y se listan en `fragmentos_excluidos` | `retriever.py` |

## Selección de modelo (conjunto de desarrollo)
- Conjunto: `docs/evaluacion/dev_seleccion.jsonl`, con 20 consultas contestables (documento y página de referencia tomados del texto
  de los fragmentos) y 10 sin respaldo. **Es distinto del conjunto de evaluación de la Fase 5.** Lo redactó el asistente a partir del
  texto del corpus.
- Candidatos: `multilingual-e5-small`, `paraphrase-multilingual-MiniLM-L12-v2` y `multilingual-e5-base`, cada uno con y sin reranking.
- Resultados (dos ejecuciones independientes dieron las mismas métricas de recuperación):

| Configuración | Hit@1 | Hit@3 | Hit@5 | MRR@10 | AUC coseno | AUC rerank | ms/consulta (CPU) |
|---|---|---|---|---|---|---|---|
| e5-small | 0.65 | 0.70 | 0.70 | 0.698 | 0.995 | – | 22 |
| e5-small + rerank | 0.75 | 0.80 | 0.85 | 0.791 | 0.995 | 1.00 | 1923 |
| MiniLM-L12 | 0.30 | 0.55 | 0.70 | 0.449 | 0.985 | – | 20 |
| MiniLM-L12 + rerank | 0.65 | 0.70 | 0.75 | 0.694 | 0.985 | 0.94 | 1659 |
| e5-base | 0.65 | 0.75 | 0.80 | 0.724 | 0.980 | – | 67 |
| **e5-base + rerank** | **0.85** | **0.90** | **0.95** | **0.885** | 0.980 | **1.00** | 1524 |

- Elección: **e5-base + rerank**, por tener el mayor Hit@k y MRR. El reranking mejoró las tres familias de modelos, así que se activa.
  El costo es la latencia (≈1.5 s por consulta en CPU, frente a 67 ms sin rerank), aceptable frente al tiempo de una llamada al LLM.
- Con e5-base + rerank, el logit top-1 mínimo de las contestables fue 0.626 y el máximo de las sin respaldo fue −1.152
  (en e5-small + rerank la brecha es mínima: −1.068 frente a −1.089).
- Los ms/consulta con rerank incluyen la carga del cross-encoder en la primera consulta.

## Umbral de respaldo
- Primer intento: umbral sobre la similitud coseno (0.867, el que maximiza la exactitud balanceada en desarrollo). **Se descartó**
  porque rechazaba consultas genéricas legítimas, incluidas las dos preguntas de ejemplo de la consigna (similitud 0.859 y 0.862).
  Las similitudes coseno de e5 se concentran en una franja estrecha (≈0.78–0.93), donde contestables y sin respaldo se solapan.
- Decisión: usar el logit del cross-encoder, que en desarrollo separó contestables de sin respaldo con AUC 1.0
  (sin respaldo ≤ −1.152; contestables ≥ 0.626).
- Valor del umbral: cualquier punto de la brecha (−1.152, 0.626) es igual de bueno en desarrollo. Se probó primero 0.0 (P = 0.5),
  pero rechazaba consultas sobre hojas con fragmentos pertinentes (logits −0.31 y −0.57). Se adoptó el **punto medio de la
  brecha, −0.263**, que calcula el script y no depende de consultas de prueba. Su validez se medirá en la Fase 5.
- **Compromiso conocido:** el sistema prefiere declarar "sin respaldo" antes que citar un fragmento dudoso. Por ejemplo,
  "inspección por manchas foliares" queda sin respaldo (mejor logit −1.77). El agente trata ese caso como incertidumbre alta y
  pide revisión humana.
- Ambos umbrales se configuran por entorno (`RAG_UMBRAL_RERANK` y `RAG_UMBRAL` si `RAG_RERANK=false`).
- **Corpus ampliado (2026-11-30):** con 12 documentos la brecha de desarrollo pasó a (−0.750, 0.626) y su punto medio a −0.062.
  Se mantiene −0.263, que sigue dentro de la brecha; ningún umbral corrige los fallos de evaluación (N04, E13, E14) sin errores
  en desarrollo. Detalle en `docs/evaluacion/RESULTADOS_v4.md`, sección 4.

## Cadena LLM (Fase 4) · `src/rag/chain.py`
Para que la evaluación ejecute el mismo flujo que la app, la generación se **delega** a `src/agents/llm.py`
(Integrante 1), que se importa sin modificarlo:

| Función | Qué hace | Delegación |
|---|---|---|
| `responder_pregunta(pregunta, ficha, historial, usar_rag=True)` | Recupera para **cada** pregunta, genera la respuesta y verifica las citas; devuelve `RespuestaRAG` (Pydantic) | `llm.responder_seguimiento` |
| `generar_ficha(...)` | Excluye los fragmentos con instrucciones incrustadas, sintetiza la `FichaParcela` y verifica las citas de la recomendación | `llm.sintetizar_con_llm` |
| `verificar_citas(texto, fragmentos)` | Extrae citas `archivo.pdf p.N` (también "pág." o "página") y las separa en verificadas y no verificadas según los fragmentos recuperados | — |

- **Prompt de sistema:** el de la consigna, definido en `llm.SYSTEM_PROMPT`.
- **LLM:** Gemini por variable de entorno (`GEMINI_MODEL`; se recomienda `gemini-3.5-flash-lite`, que en la página
  oficial de precios figura como gratuito en la capa gratuita). Sin clave de API, `llm.py` responde con un *fallback*
  determinista (modo demo offline).
- **Línea base sin RAG:** `usar_rag=False` pasa un contexto vacío por el mismo flujo.
- **Fallos:** reintentos con espera exponencial (`RAG_LLM_REINTENTOS=3`, base 4 s) cuando `llm.py` informa
  `fallback_por_error_api`; caché en disco de las respuestas en vivo (`src/rag/cache/`, no versionada) para no
  gastar la cuota en reejecuciones; las consultas vacías no recuperan y piden aclaración; un índice ausente se maneja
  en `retriever.py`.
- **Inyección (dos capas):** el detector por frases de `llm.py` y el detector propio `src/rag/seguridad.py`, que busca
  categorías de señal (texto dirigido al modelo, cambio de rol, "a partir de ahora" + anulación de salvaguardas). Se aplica en
  el retriever y en `chain.py`; una consulta con inyección se bloquea antes de recuperar y no llega al LLM. Calibrado con
  `dev_inyeccion.jsonl` (12/12 detectadas, 0/10 falsos positivos) y 0 falsos positivos en los 1290 fragmentos del índice.
- **Vigencia:** cada fuente lleva su año (`archivo.pdf p.N (2010)`). Si la consulta pide datos actuales (precio, mercado,
  "este año", "vigente") y la fuente más reciente tiene más de `RAG_ANTIGUEDAD_MAX_ANIOS` (3) años, se advierte que el corpus
  no tiene datos actuales.
- **Caché versionada:** la clave incluye una huella del código de `llm.py`; si cambia el prompt, no se sirven respuestas
  viejas. `RespuestaRAG.desde_cache` permite excluir esas respuestas de la latencia.
- **Precarga:** `retriever.precargar()` carga índice y modelos al iniciar (primera consulta: ~38 s → ~2 s).
- **Privacidad:** en la capa gratuita de Gemini, Google usa el contenido para mejorar sus productos ("Used to improve
  our products: Yes"). Solo se envían la pregunta, los fragmentos públicos del corpus y la ficha calculada; nunca
  datos personales.

## Limitaciones conocidas
1. El conjunto de desarrollo es pequeño (30 consultas): cada consulta contestable vale 5 puntos porcentuales de Hit@k.
2. Etiquetas de referencia incompletas: una consulta puede tener respuestas válidas en páginas no etiquetadas, lo que subestima Hit@k.
3. Las preguntas muy abstractas o "meta" (p. ej., "¿qué evidencia respalda una recomendación de monitoreo?") quedan por debajo del umbral.
   En la Fase 4 se evaluará reformular la consulta con el contexto del hallazgo visual antes de recuperar.
4. Latencia en CPU: el reranking añade alrededor de 1–2 s por consulta. La primera consulta además carga los modelos (~20 s).
5. La página citada es la del PDF; en los capítulos de AGROSAVIA difiere de la página impresa del libro.
6. La verificación de citas solo reconoce el formato `archivo.pdf p.N`. Una cita en prosa ("según el manual de
   SENASA") no se detecta; esas respuestas se revisan a mano en la Fase 5 (fidelidad).
7. El *fallback* determinista de `llm.py` transcribe el fragmento completo y, sin ficha, siempre pide "ejecutar
   primero el análisis", incluso para preguntas puramente documentales.
8. La defensa contra inyección es heurística: detecta categorías de señal, no cualquier paráfrasis. En la evaluación detectó
   4/4, pero el diseño conocía esos casos (no es una prueba ciega; ver `RESULTADOS_v3.md`).

## Historial de evaluaciones
| Versión | Cambio | Documento |
|---|---|---|
| Fase 5 | Primera evaluación (26 consultas, 10 documentos) | `docs/evaluacion/RESULTADOS_fase5.md` |
| v2 | Mismo sistema con el prompt vigente de `llm.py` (delimitadores `<fragmento>`) | `RESULTADOS_v2.md` |
| v3 | Detector de inyección propio: 2/4 → 4/4 | `RESULTADOS_v3.md` |
| v4 | Corpus de 12 documentos; 10 consultas nuevas revisadas y calificadas por el Integrante 4 | `RESULTADOS_v4.md` |
