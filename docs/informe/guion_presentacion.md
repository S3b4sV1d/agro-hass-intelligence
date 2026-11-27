# Guion de la presentación y del video de respaldo

> Estructura exigida por la consigna: problema, necesidad, arquitectura, tecnologías, metodología, resultados, ética y video.
> Las diapositivas de ML, visión y agente usan datos que **debe aportar cada integrante** (marcados **[PEDIR]**). No escribir
> cifras de otros módulos sin su CSV.
> Duración sugerida: 12–15 min de exposición más un video de 3–5 min.

| # | Diapositiva | Contenido clave | Responsable | Tiempo |
|---|---|---|---|---|
| 1 | Portada | AgroHass Intelligence · Grupo 01 · UNT 2026-II · integrantes y roles | Todos | 0:20 |
| 2 | Problema | Producción atomizada: 97 % de la palta Hass proviene de productores con menos de 5 ha; 28 000 productores registrados en SENASA (Agencia Andina, 2025). No hay una plataforma que una historial, imágenes y manuales | I1 / I4 | 1:00 |
| 3 | Necesidad | Rendimiento variable entre campañas (Rahman et al., 2025); la visión pierde precisión fuera del laboratorio (Mohanty et al., 2016); los manuales están dispersos en PDF | I4 | 1:00 |
| 4 | Pregunta y objetivo | Pregunta guía de la consigna; objetivo general; decisión asistida: priorizar inspecciones con revisión agronómica | I1 | 0:45 |
| 5 | Arquitectura | Diagrama: Streamlit → LangGraph (7 nodos) → ML · Visión · RAG · n8n; punto de aprobación humana | I1 | 1:15 |
| 6 | Tecnologías | scikit-learn [PEDIR I2] · CNN con transferencia [PEDIR I3] · e5-base + FAISS + cross-encoder · Gemini 3.5 Flash-Lite · LangChain/LangGraph · Streamlit · n8n | Todos | 0:45 |
| 7 | Metodología | CRISP-DM + iteraciones de software; división temporal (ML) y por parcela/día (visión) [PEDIR I2/I3]; conjunto de desarrollo ≠ conjunto de evaluación (RAG) | I1 | 1:00 |
| 8 | RAG: corpus | 10 documentos (INIA, SENASA, AGRORURAL, AGROSAVIA, INIA Chile); licencias; 5 redistribuibles, 5 por script con SHA-256 | I4 | 0:45 |
| 9 | RAG: pipeline | Página → limpieza → chunks de 900/150 sin cruzar páginas → e5-base → FAISS → reranking → umbral −0.263 → "sin respaldo" si no lo supera | I4 | 1:00 |
| 10 | Resultados ML | [PEDIR I2: MAE, RMSE y R² de la línea base y los modelos A y B en el mismo test] | I2 | 1:00 |
| 11 | Resultados visión | [PEDIR I3: macro-F1, recall de la clase daño, matriz de confusión, errores] | I3 | 1:00 |
| 12 | Resultados RAG | Sin RAG frente a con RAG: contestables con respaldo 0/12 → 12/12; cobertura humana 0.000 → 1.643; citas verificadas 23/23; Hit@5 0.80; latencia 4.4 s | I4 | 1:15 |
| 13 | Resultados del agente | [PEDIR I1: tareas correctas/total, rutas probadas, trazas, control humano] | I1 | 0:45 |
| 14 | Ética y seguridad | Sin etiología ni prescripción; aprobación humana; *prompt injection*: 2/4 detectadas por patrones, el LLM no obedeció las otras 2, pero una quedó citada como fuente (limitación); privacidad en la capa gratuita | I4 / I1 | 1:00 |
| 15 | Limitaciones y trabajo futuro | Conjuntos pequeños, un único revisor, umbral conservador (E13/E14), detector por patrones, corpus parcialmente no vigente [+ las de ML/visión] | Todos | 0:45 |
| 16 | Conclusiones y demo | Una conclusión por objetivo con evidencia [cada integrante] → pasar a la demo o al video | Todos | 0:45 |

## Video de respaldo (3–5 min, sin cortes engañosos)
1. **0:00–0:30:** abrir Streamlit; mostrar el modo LLM y la advertencia ética.
2. **0:30–1:30 · Escenario 1:** datos de la parcela → estimación con intervalo [I2] → traza de nodos.
3. **1:30–2:30 · Escenario 2:** subir una foto de hoja → clase, confianza y limitaciones [I3]; caso "no evaluable".
4. **2:30–4:00 · Escenario 3 (RAG):**
   - Preguntar "¿Cuántos árboles se deben evaluar para monitorear adultos de *Heilipus lauri* en 5 hectáreas?" → respuesta con
     cita `agrosavia_plagas_hass_2021.pdf p.48`. Esta consulta se verificó en vivo el 2026-11-27.
   - Preguntar algo fuera del dominio ("¿cuál es el precio del dólar hoy?") → "sin respaldo documental".
   - Mostrar la ficha descargable y la aprobación humana.
5. **4:00–4:30:** modo sin conexión (sin clave de API) → síntesis determinista.

**Preparación:** antes de grabar, ejecutar `python -m src.rag.index` y una consulta de calentamiento (la primera tarda unos
20 s en cargar los modelos). Verificar que el bug de bloques de Gemini en el chat de la app esté corregido
(ver `docs/pendientes_integracion.md`).

## Preguntas probables del jurado sobre el RAG (respuestas cortas)
- **¿Qué pasa si el LLM inventa una fuente?** Las fuentes se arman por código con lo recuperado, y `verificar_citas` contrasta
  cada cita del texto. En la evaluación, 23/23 citas fueron verificadas.
- **¿Y si recupera algo irrelevante?** Si el logit del *cross-encoder* no supera −0.263, el sistema declara "sin respaldo" y el
  agente lo trata como incertidumbre alta con revisión humana.
- **¿Se reproduce sin claves privadas?** Sí: el corpus se descarga con su hash, el índice se crea con un comando y, sin clave,
  el sistema funciona en modo determinista. La parte que requiere el LLM no es determinista.
