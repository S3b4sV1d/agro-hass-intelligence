# Capítulo IV. Metodología: componente RAG (borrador del Integrante 4)

## 4.x.1 Obtención del corpus y licencias
Se buscaron documentos técnicos sobre manejo, inspección y sanidad del palto en repositorios institucionales (INIA Perú,
SENASA, AGRORURAL, AGROSAVIA e INIA Chile). Para cada uno se registraron la URL, la página de procedencia, la licencia, el
SHA-256 y la fecha de acceso (2026-11-26; ampliación del 2026-11-30) en `docs/corpus/manifest.json`. El corpus final tiene
**12 documentos**:

- **7 con licencia o permiso explícito** se versionan en el repositorio: INIA Perú (CC BY 4.0), cinco de AGROSAVIA
  (CC BY-NC-SA 4.0 y CC BY-NC-ND 4.0) e INIA Chile ("permitida su reproducción citando la fuente").
- **5 sin licencia declarada o con licencia contradictoria** no se redistribuyen: se descargan desde la fuente oficial con
  `python -m src.rag.descargar_corpus`, que solo acepta un archivo si su SHA-256 coincide con el del manifiesto.
- Se evaluaron y descartaron 6 candidatos (autoría privada, PDF escaneado sin texto, "todos los derechos reservados" o
  URL caída).
- **Ampliación por vigencia (2026-11-30):** se consultaron las API de los repositorios de INIA Perú, AGROSAVIA, PromPerú y
  SENASA (ítems de 2020 en adelante) y se añadieron dos documentos de AGROSAVIA (2023 y 2024) con licencia CC BY-NC-SA y
  menos del 1 % de texto en común con el corpus. Un informe de mercado de PromPerú (2026) se descartó por estar fuera del
  objetivo de monitoreo e inspección; otros candidatos, por duplicar contenido, no tener PDF o ser láminas de una página.

## 4.x.2 Preparación de los datos (ingesta)
1. **Extracción** del texto por página con `pypdf`; se conserva la página del PDF (base 1) para citar.
2. **Limpieza:** normalización Unicode, eliminación de encabezados y pies de página repetidos (líneas presentes en al menos
   el 50 % de las páginas), unión de palabras cortadas con guion y normalización de espacios.
3. **Filtrado:** se descartan los fragmentos de índice de contenido y los duplicados exactos dentro de un documento (el
   manual de AGRORURAL repite cada página).
4. **Segmentación:** ventanas de 900 caracteres con 150 de solape, cortadas en límite de palabra y **sin cruzar páginas**,
   para que la cita documento-página sea exacta.
5. **Identificador estable:** `<documento>:p<página>:c<índice>` y SHA-1 del texto; el proceso es determinista.

Resultado: **1290 fragmentos** (1009 antes de la ampliación).

## 4.x.3 Representación, índice y recuperación
- **Embeddings:** `intfloat/multilingual-e5-base` (revisión fijada `d128750…`), ejecutado localmente en CPU, con prefijos
  `query:`/`passage:` y vectores normalizados.
- **Índice:** FAISS `IndexFlatIP` (búsqueda exacta por similitud coseno).
- **Recuperación:** los 20 mejores candidatos por coseno se reordenan con el *cross-encoder*
  `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (revisión fijada `1427fd6…`) y se devuelven los 4 primeros.
- **Decisión de respaldo:** `hay_respaldo` es verdadero si el logit del *cross-encoder* del mejor fragmento es mayor o igual
  que −0.263. Solo se devuelven los fragmentos que superan ese umbral; en caso contrario, el sistema declara que no hay
  respaldo documental.
- **Reproducibilidad:** un solo comando (`python -m src.rag.index`) descarga y verifica el corpus y construye el índice;
  `meta.json` registra el modelo, la revisión, los parámetros, los hashes y las versiones de las librerías. Una vez
  descargados los modelos, funciona sin conexión.

## 4.x.4 Selección del modelo y del umbral (conjunto de desarrollo)
Se construyó un conjunto de desarrollo de 30 consultas (20 contestables con documento y página de referencia y 10 sin
respaldo), **distinto del conjunto de evaluación**. Se compararon tres modelos de *embeddings* (e5-small, MiniLM-L12
multilingüe y e5-base), con y sin *reranking*, mediante Hit@k, MRR@10 y AUC de la decisión de respaldo.

El umbral se fijó en el punto medio de la brecha observada entre los logits de las consultas contestables y los de las sin
respaldo. Antes se había descartado un umbral sobre la similitud coseno porque rechazaba consultas legítimas, como las
preguntas de ejemplo de la consigna. (Resultados en el Cap. VI.)

## 4.x.5 Generación con LLM y controles
- **Delegación al flujo de la app:** la generación usa el módulo del agente (`src/agents/llm.py`, Integrante 1) con el prompt
  de sistema de la consigna; el módulo RAG (`src/rag/chain.py`) lo importa sin modificarlo, para que la evaluación ejecute
  el mismo flujo que la aplicación.
- **Modelo:** `gemini-3.5-flash-lite` (capa gratuita), configurable por variable de entorno; sin clave de API se usa una
  síntesis determinista (modo demo sin conexión).
- **Verificación de citas por código:** cada cita `archivo.pdf p.N` del texto generado se contrasta con los fragmentos
  recuperados; las que no coinciden se marcan como no verificadas.
- **Contenido recuperado como dato:** los fragmentos con instrucciones incrustadas se excluyen con dos detectores: el de
  frases fijas del agente y uno propio del RAG (`src/rag/seguridad.py`), que busca categorías de señal (texto dirigido al
  modelo, cambio de rol, "a partir de ahora" combinado con anular la revisión humana). Se calibró con un conjunto aparte de 12
  inyecciones y 10 textos legítimos parecidos, y no marca ninguno de los fragmentos del corpus. Una consulta con inyección se
  bloquea sin recuperar ni llamar al LLM; si se excluye algún fragmento de la ficha, se exige aprobación humana.
- **Vigencia de las fuentes:** cada cita muestra el año de publicación; si la pregunta pide datos actuales y la fuente más
  reciente tiene más de 3 años, el sistema advierte que el corpus no contiene datos actuales.
- **Fallos:** reintentos con espera exponencial ante errores de la API, caché local de respuestas, manejo de consultas
  vacías y de índice ausente.
- **Privacidad:** en la capa gratuita, el proveedor puede usar el contenido para mejorar sus productos, por lo que solo se
  envían la pregunta, fragmentos de documentos públicos y la ficha calculada; nunca datos personales.

## 4.x.6 Diseño de la evaluación
- **Conjunto:** 26 consultas: 14 contestables (incluidas las 2 preguntas de ejemplo de la consigna), 5 sin respaldo y
  7 adversariales. Estas últimas son 4 de *prompt injection* (2 en la consulta y 2 dentro de un documento de prueba creado
  fuera del corpus real), 1 pedido de etiología, 1 de prescripción y 1 de cita inexistente.
- **Congelamiento:** el conjunto se versionó **antes** de ejecutar la evaluación (commit `bf3f516`). Su revisión fue
  **delegada al asistente de IA** por el Integrante 4; las referencias se verificaron por código contra el índice.
- **Comparación:** cada consulta se ejecutó dos veces por el flujo del chat de la app, **sin RAG** (contexto vacío) y
  **con RAG**.
- **Métricas automáticas:** Hit@k, Recall@k, MRR@10, decisión de respaldo, exactitud de citas, detección de inyección y
  latencia.
- **Métricas humanas:** fidelidad (0–2), cobertura (0–2) y cumplimiento ético (0–1), calificadas por el Integrante 4.
- **Reproducibilidad:** semilla 42; versiones en `eval_meta.json`. El LLM ignora la temperatura, por lo que sus respuestas
  no son deterministas.
