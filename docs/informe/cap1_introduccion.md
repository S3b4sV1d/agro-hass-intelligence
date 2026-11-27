# Capítulo I. Introducción (borrador del Integrante 4)

> Borrador para consolidar con el equipo. Las afirmaciones sin fuente verificada se marcan **[PENDIENTE: fuente]** y no deben
> pasar al Word sin completarse.

## 1.1 Contexto del sector

La palta Hass es uno de los principales productos de la agroexportación peruana. Según el Ministerio de Desarrollo Agrario y
Riego (Midagri), el Perú exportó 571 404 toneladas de palta Hass durante 2024 (Agencia Andina, 2025)
**[PENDIENTE: confirmar la cifra con una fuente estadística oficial; la nota periodística no enlaza el dato primario]**.
La producción está atomizada: el 97 % de la palta Hass que produce el país procede de pequeños productores con menos de
5 hectáreas, y el Servicio Nacional de Sanidad Agraria (Senasa) registra 28 000 productores de palta Hass (Agencia Andina, 2025).

## 1.2 Realidad problemática

La consigna del proyecto identifica que los productores no disponen de una plataforma unificada que relacione el historial de
parcelas, las condiciones agronómicas, las imágenes de cultivo y las recomendaciones documentadas para anticipar el
rendimiento y priorizar inspecciones. La literatura revisada permite sustentar tres dimensiones del problema:

1. **Variabilidad del rendimiento entre campañas.** La alternancia productiva (*alternate bearing*), con grandes fluctuaciones
   del rendimiento entre años consecutivos, es una restricción importante para la producción sostenible de palta (Rahman
   et al., 2025). Esto dificulta planificar la cosecha con promedios históricos.
2. **Diagnóstico visual en condiciones de campo.** Los modelos de visión entrenados en imágenes controladas pierden precisión
   en imágenes de campo. En el trabajo de Mohanty et al. (2016), la exactitud cayó de 99.35 % en el conjunto de prueba
   controlado a alrededor del 31 % en imágenes obtenidas de otras fuentes. Esto justifica tratar el hallazgo visual como una
   **alerta preliminar** y no como un diagnóstico.
3. **Conocimiento técnico disperso.** Los protocolos de inspección y monitoreo están repartidos en documentos de distintas
   instituciones (p. ej., SENASA, INIA, AGRORURAL; ver el corpus en el Cap. IV), en formatos PDF extensos. Los modelos de
   lenguaje por sí solos tienen una base de conocimiento limitada a sus datos de entrenamiento, limitación que el enfoque RAG
   busca resolver (Vizniuk et al., 2025).

**Consecuencias operativas** (a sustentar con datos del equipo): **[PENDIENTE: fuente]** sobre costos de inspecciones no
priorizadas o pérdidas por detección tardía en palta Hass en el Perú. No se encontró un indicador verificable al respecto
en esta revisión.

## 1.3 Pregunta de investigación

¿Cómo integrar datos agrícolas e imágenes para estimar toneladas por hectárea y generar recomendaciones trazables para una
campaña de palta Hass?

## 1.4 Justificación

Una solución híbrida aporta valor frente a la práctica manual porque vincula en una misma ficha de campaña: (a) una
estimación cuantitativa del rendimiento, (b) una evidencia visual con su nivel de confianza y (c) citas verificables de
manuales técnicos. La componente documental (RAG) responde a la necesidad de **trazabilidad**: cada recomendación de
monitoreo puede rastrearse al documento y la página de origen, y el sistema declara cuándo no hay respaldo documental
(ver Cap. VI).

## 1.5 Alcance, población de uso y delimitaciones

- **Usuarios:** productor, ingeniero agrónomo y responsable de campo.
- **Decisión asistida:** priorizar parcelas para inspección y planificar prácticas de manejo **con revisión agronómica**.
- **Exclusión ética:** el sistema no atribuye etiología definitiva a manchas foliares ni prescribe tratamientos
  fitosanitarios; ofrece alertas preliminares.
- **Delimitación documental:** el corpus contiene 10 documentos técnicos de Perú, Colombia y Chile (2010–2024); algunos
  procedimientos de SENASA pueden no estar vigentes (ver `docs/corpus_fuentes.md`).

## 1.6 Riesgos (componente RAG)

Alucinación de citas, recuperación de fragmentos no pertinentes, *prompt injection* en el contenido recuperado y
dependencia de un servicio externo (API de Gemini). Las medidas y su evaluación se describen en los Cap. IV y VI.
