# Capítulo II. Antecedentes y bases teóricas (borrador del Integrante 4)

> Solo se registra lo leído (resumen o texto completo, ver `00_LEEME.md`). "No indicado en el resumen" significa que el dato
> no se pudo verificar; no implica que el artículo no lo contenga.
> Antecedentes **encontrados** (trabajos de terceros) frente a **propuesta propia**: la última columna es una oportunidad
> formulada por el equipo, no un resultado de los autores.

## 2.1 Antecedentes

### Matriz comparativa

| # | Referencia | Problema | Datos | Técnicas | Métricas y resultados reportados | Limitación | Oportunidad para AgroHass (propuesta propia) |
|---|---|---|---|---|---|---|---|
| 1 | Rahman et al. (2025) | Caracterizar y predecir la alternancia productiva (*alternate bearing*) en huertos de palta | Rendimientos históricos 2018–2024 de 46 bloques Hass (Limpopo, Sudáfrica); índices de vegetación y floración de Sentinel-2; variables climáticas | Random Forest, XGBoost, CatBoost, LightGBM y TabPFN; validación *Leave-One-Year-Out* | TabPFN: exactitud 0.88, AUC 0.95; VPD, Tmin y Tmax en floración fueron las variables más influyentes | Clasifica años "on/off", no estima t/ha; un solo contexto geográfico | Validación temporal por campaña (sin fuga) y uso de variables climáticas en el modelo tabular |
| 2 | Kanwal et al. (2026) | Métodos rápidos para estimar la nutrición foliar y el rendimiento del palto | Imágenes hiperespectrales de dosel y hojas en cuatro etapas de desarrollo; cámaras portátil y de laboratorio | Regresión PLS (PLSR) | Rendimiento desde imágenes del dosel: R² de prueba 0.85 (RMSE 24.9 kg/árbol) seis meses antes de la cosecha; 0.86–0.88 en etapas posteriores | Requiere cámaras hiperespectrales; no indicado en el resumen | Contraste con sensores de bajo costo; justificar el uso de datos tabulares cuando no hay imágenes espectrales |
| 3 | Mohanty et al. (2016) | Diagnóstico de enfermedades de cultivos a partir de imágenes de hojas | PlantVillage: 54 306 imágenes, 14 especies, 38 clases, en ambiente controlado | AlexNet y GoogLeNet (desde cero y por transferencia) | Exactitud 99.35 % en prueba controlada; alrededor del 31 % en imágenes de otras fuentes | Fuerte caída fuera de las condiciones de entrenamiento; hojas individuales con fondo homogéneo | Tratar el hallazgo visual como alerta preliminar; clase "no evaluable" y prueba separada por parcela/día |
| 4 | Campos-Ferreira et al. (2023) | Identificar antracnosis y sarna en frutos de palta | 90 imágenes (30 por clase) de palta Fuerte de Morelos, México, en laboratorio; píxeles HSV | Random Forest, SVM y MLP sobre descriptores cromáticos | RF con BD1: exactitud 98 ± 3 %; con BD2: 84 ± 8 % | Imágenes de laboratorio; el desbalance de clases afectó el desempeño; para muchas clases y miles de imágenes se sugiere *deep learning* | Comparar una línea base clásica con transferencia de aprendizaje en el módulo de visión |
| 5 | Lewis et al. (2020) | El acceso y la manipulación de conocimiento por modelos preentrenados es limitado y no ofrece procedencia | Índice vectorial denso de Wikipedia; tareas de QA de dominio abierto | Generación aumentada por recuperación: modelo seq2seq + recuperador neuronal | Estado del arte en tres tareas de QA de dominio abierto (cifras no indicadas en el resumen) | No indicado en el resumen | Base del componente RAG: recuperación con citas de documento y página |
| 6 | Balaguer et al. (2024)* | Ventajas y desventajas de RAG frente a *fine-tuning* para dar información específica por ubicación a agricultores | Conjunto agrícola generado a partir de PDF (preguntas y respuestas) | Llama 2-13B, GPT-3.5 y GPT-4; *fine-tuning* y RAG; GPT-4 como evaluador | *Fine-tuning*: +6 p. p. de exactitud; RAG: +5 p. p. adicionales | No indicado en el resumen | Elegir RAG sin *fine-tuning* por costo cero y trazabilidad; medir con métricas por etapa |
| 7 | Vizniuk et al. (2025) | Uso de LLM aumentados por recuperación en sistemas de soporte a decisiones agrícolas | Revisión de literatura | Análisis de LLM y RAG en sistemas de soporte a decisiones | No aplica (revisión) | Señala como prioridades la confiabilidad, la explicabilidad y la reducción de sesgos | Verificación de citas por código y declaración explícita de "sin respaldo documental" |

\* Preprint de arXiv; no se encontró indicación de publicación con revisión por pares.

**Síntesis:** los antecedentes tabulares (1, 2) y visuales (3, 4) muestran buen desempeño en condiciones de datos
específicas, pero también limitaciones de generalización. Los trabajos de RAG (5–7) motivan la trazabilidad documental, y
ninguno de los revisados integra en una sola ficha la predicción tabular, la evidencia visual y las citas verificables para
palta Hass. Esa integración es el aporte que propone AgroHass.

## 2.2 Bases teóricas del componente documental

### Generación aumentada por recuperación (RAG)
RAG combina una memoria paramétrica (el modelo generativo) con una memoria no paramétrica (un índice de documentos) desde
la cual se recuperan pasajes que condicionan la generación (Lewis et al., 2020). En agricultura se plantea como respuesta a
la base de conocimiento limitada de los LLM (Vizniuk et al., 2025).

### Representaciones vectoriales (embeddings) y búsqueda por similitud
Los textos se convierten en vectores densos con un modelo de *embeddings*. AgroHass usa la familia multilingüe E5
(Wang et al., 2024), adecuada para consultas y documentos en español. La búsqueda de los vecinos más cercanos se realiza con
FAISS (Johnson et al., 2021); con vectores normalizados, el producto interno equivale a la similitud coseno.

### Reordenamiento (reranking) con *cross-encoder*
Un *bi-encoder* codifica la consulta y el pasaje por separado (es rápido), mientras que un *cross-encoder* los procesa juntos y
estima su relevancia con mayor precisión, a un costo mayor. AgroHass reordena los candidatos con un *cross-encoder*
multilingüe entrenado sobre mMARCO, una versión multilingüe de MS MARCO (Bonifacio et al., 2021).

### LangChain y LangGraph
LangChain provee abstracciones de modelos, mensajes y salidas estructuradas validadas (Pydantic); LangGraph orquesta un
grafo de estados con nodos y rutas condicionales (LangChain, s. f.). **[Detalle a cargo del Integrante 1.]**

### Evaluación de sistemas RAG
- **Recuperación:** Hit@k (al menos un pasaje relevante en el top-k), Recall@k y MRR.
- **Generación:** fidelidad (que lo afirmado esté respaldado por los pasajes), cobertura de la respuesta de referencia y
  exactitud de citas.

Las métricas de generación requieren juicio humano o un evaluador automático. En este proyecto se calificaron por una persona
(ver Cap. VI).

### IA responsable
El perfil de IA generativa del NIST AI RMF (National Institute of Standards and Technology [NIST], 2024) orienta la gestión
de riesgos propios de la IA generativa. **[Completar con la sección que defina el equipo; solo se verificó la existencia
del documento.]** En AgroHass, las medidas son: alertas preliminares sin etiología ni prescripción, aprobación humana para
intervenciones, citas verificables, tratamiento del contenido recuperado como dato y no como instrucción, y no envío de
datos personales al proveedor del LLM.
