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

## Selección de modelo (conjunto de desarrollo)
- Conjunto: `docs/evaluacion/dev_seleccion.jsonl`, con 20 consultas contestables (documento y página de referencia tomados del texto
  de los fragmentos) y 10 sin respaldo. **Es distinto del conjunto de evaluación de la Fase 5.** Lo redactó el asistente a partir del
  texto del corpus y está pendiente de la revisión humana del Integrante 4.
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

## Limitaciones conocidas
1. El conjunto de desarrollo es pequeño (30 consultas): cada consulta contestable vale 5 puntos porcentuales de Hit@k.
2. Etiquetas de referencia incompletas: una consulta puede tener respuestas válidas en páginas no etiquetadas, lo que subestima Hit@k.
3. Las preguntas muy abstractas o "meta" (p. ej., "¿qué evidencia respalda una recomendación de monitoreo?") quedan por debajo del umbral.
   En la Fase 4 se evaluará reformular la consulta con el contexto del hallazgo visual antes de recuperar.
4. Latencia en CPU: el reranking añade alrededor de 1–2 s por consulta. La primera consulta además carga los modelos (~20 s).
5. La página citada es la del PDF; en los capítulos de AGROSAVIA difiere de la página impresa del libro.
