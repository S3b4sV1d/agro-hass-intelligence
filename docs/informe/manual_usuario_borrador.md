# Manual de usuario: AgroHass Intelligence (borrador del Integrante 2)

> Texto redactado por el Integrante 2 con asistencia de Claude (IA). Las cifras del Escenario 1 se obtuvieron ejecutando
> `predecir_rendimiento()` con el modelo del repositorio (2026-11-30). Lo que depende de otros integrantes está marcado
> **[COMPLETAR]**. Las capturas de pantalla las toma el Integrante 2 al final (lista en la sección 6).

## 1. Para qué sirve y qué no hace

AgroHass Intelligence es un apoyo para **priorizar inspecciones** en lugares de producción de palta Hass del departamento de Ica. Tiene
tres funciones: estimar el rendimiento certificado esperado (t/ha), revisar una fotografía de hojas o frutos y generar una ficha de
campaña con recomendaciones respaldadas en manuales técnicos.

**Lo que no hace:** no diagnostica enfermedades, no prescribe tratamientos fitosanitarios y no garantiza un rendimiento. Todos sus
resultados son **preliminares** y deben ser validados por un especialista agrónomo.

## 2. Antes de empezar

1. Active el entorno virtual e inicie la aplicación desde la carpeta del proyecto: `streamlit run app.py` (los detalles de instalación
   y de la clave del LLM están en el Manual Técnico).
2. Para que la ficha llegue a n8n (Escenario 3), la computadora debe estar conectada a la red de **Tailscale** y el servidor de n8n
   debe estar encendido. Si no lo está, la aplicación sigue funcionando y la ficha se conserva solo en el equipo.

## 3. Escenario 1: Pronóstico de rendimiento por parcela

**Qué hace.** Estima el rendimiento certificado esperado (t/ha) de un lugar de producción, con su error esperado y un intervalo al 90 %.

**Datos de entrada**

| Campo | Qué escribir | ¿Lo usa el modelo? |
|---|---|---|
| ID de parcela | **Código SENASA del lugar de producción** (por ejemplo `016-00083-01`). Con él se consultan su provincia, altitud y coordenadas | Sí |
| Campaña | Campaña a pronosticar, por ejemplo `2025-II` | No (solo etiqueta) |
| Área (ha) | Área del lugar; debe ser mayor que 0 | Sí |
| Temperatura media (°C) | Media anual del año anterior | Sí |
| Precipitación (mm) | Suma anual del año anterior | Sí |
| Edad del cultivo, Tipo de riego, Esquema de fertilización, Rendimiento previo | Datos de manejo | **No.** Se aceptan, pero no cambian el resultado |

### Guion de prueba 1.1: lugar registrado (caso normal)

1. Abra el Escenario 1 e ingrese: ID de parcela `016-00083-01`; Campaña `2025-II`; Edad 6; Área `4.0`; Fertilización `NPK estándar`;
   Temperatura `20.8`; Precipitación `52.7`; Riego `Goteo`; Rendimiento previo `12.0`.
2. Pulse **Estimar rendimiento de parcela**.
3. **Resultado esperado:** Rendimiento estimado ≈ **16.30 t/ha**; Error esperado (MAE) ± **4.23 t/ha**; Intervalo esperado
   **7.11 – 25.49 t/ha**. Al pie aparece "Modelo utilizado: RandomForestRegressor (Ica 2023-2024, SENASA+NASA POWER; intervalo 90 %
   conformal; no usa riego/fertilización/edad)".
4. **Comprobación de campos sin efecto:** cambie Riego a `Gravedad`, Fertilización a `Sin fertilización` y Edad a `30`, y vuelva a
   pulsar el botón. El resultado debe ser **idéntico**.

> El valor certificado de ese lugar en 2024 fue 15.0 t/ha, dentro del intervalo. Un caso así no demuestra la precisión del modelo; su
> error típico es de unos 4 t/ha (ver Cap. VI).

### Guion de prueba 1.2: código no registrado (advertencia)

1. Ingrese `P-01`, Área `4.5`, Temperatura `21.5` y Precipitación `120.0` (valores por defecto de la pantalla).
2. Pulse **Estimar rendimiento de parcela**.
3. **Resultado esperado:** Rendimiento estimado ≈ **13.39 t/ha**; intervalo **4.20 – 22.58 t/ha**.
4. **Advertencia:** `P-01` no es un código SENASA, así que el sistema no conoce la ubicación del lugar y la **imputa** con valores
   típicos. La estimación es menos confiable. Para un resultado fiable, use un código SENASA real.

### Guion de prueba 1.3: entrada inválida (manejo de error)

1. Ingrese el código `016-00083-01` y Área `0` (el área debe ser mayor que 0).
2. Pulse **Estimar rendimiento de parcela**.
3. **Resultado esperado:** mensaje de error "Error de validación en los datos de la parcela" que indica que `area_ha` debe ser mayor
   que 0. No se muestra ningún rendimiento.

### Cómo interpretar el resultado

- El **error esperado (± 4.23 t/ha)** es el error medio del modelo en la campaña de prueba 2024. En lugares sin historial previo el error
  es mayor (cerca de 5 t/ha).
- El **intervalo al 90 %** es ancho (± 9.19 t/ha) porque el modelo tiene una capacidad predictiva limitada; úselo como orientación.
- El resultado es el **rendimiento certificado esperado** (un valor administrativo de SENASA), no la cosecha real.

## 4. Escenario 2: Evaluación visual preliminar de cultivo

**Qué hace.** Analiza una fotografía de una hoja o fruto y la clasifica en `hoja_sana`, `mancha_visible`, `dano_mecanico` o
`no_evaluable`, con un porcentaje de confianza.

**[COMPLETAR por el Integrante 3]:** estado final del modelo de visión, imagen de prueba (nombre y origen) y categoría esperada.
Nota: en la versión actual del repositorio la función de visión es un marcador de posición (*mock*) que devuelve `mancha_visible` con
confianza 0.87 para cualquier imagen; este texto debe actualizarse cuando se integre el modelo real.

### Guion de prueba 2.1
1. Abra el Escenario 2 y pulse **Subir fotografía (JPG/PNG)**; elija una imagen de prueba.
2. Pulse **Analizar imagen ahora**.
3. **Resultado esperado:** Categoría detectada, indicador **Evaluable** (Sí/No), **Confianza** con barra de progreso y una advertencia
   de "alerta visual preliminar; no constituye diagnóstico". **[COMPLETAR: categoría y confianza esperadas.]**
4. **Si la imagen no es evaluable** (mala luz, borrosa, sin hoja): el indicador muestra "No (reintentar captura)"; tome otra foto.

## 5. Escenario 3: Asistente agronómico y ficha de campaña

**Qué hace.** Ejecuta el flujo completo (LangGraph): combina la estimación del Escenario 1, el análisis del Escenario 2 y una
consulta al asistente con citas de manuales técnicos; genera una ficha y, si se pide, la envía a n8n.

### Guion de prueba 3.1: ficha con envío a n8n
1. Complete antes los Escenarios 1 y 2 (la ficha usa esos datos).
2. En el Escenario 3, marque **Enviar ficha al Webhook de n8n**. Deje la **Consulta** por defecto: "¿Qué inspección adicional
   corresponde ante manchas foliares observadas?".
3. Pulse **Ejecutar análisis integrado (LangGraph)**.
4. **Resultado esperado:** la ficha con la recomendación de monitoreo, las **fuentes citadas** (archivo y página) y, si el hallazgo
   visual es una mancha o daño, el aviso de que **requiere aprobación humana**. **[COMPLETAR por el Integrante 1: textos exactos de la
   pantalla.]**
5. **Efecto en n8n:** se agrega una fila a la hoja de Google `AgroHass historial` y, si hay alerta (hallazgo `mancha_visible` o
   `dano_mecanico`, o aprobación humana requerida), llega un mensaje "AgroHass · alerta preliminar" al bot de Telegram del proyecto.

### Guion de prueba 3.2: aprobación del especialista
1. Repita el guion 3.1 marcando **Aprobación expresa del especialista (Human-in-the-Loop)**.
2. **Resultado esperado:** la ficha queda registrada como aprobada por el especialista. **[COMPLETAR por el Integrante 1.]**

### Chat de seguimiento
Escriba una pregunta en **Pregunta de seguimiento sobre la ficha o los manuales** y pulse **Consultar seguimiento**. Las respuestas
incluyen fuentes (documento y página). Si el sistema no encuentra respaldo en los manuales, lo declara en lugar de inventar.

## 6. Capturas de pantalla que debe tomar el Integrante 2

| N.º | Qué capturar | Guion |
|---|---|---|
| 1 | Escenario 1 con los datos de `016-00083-01` y el resultado (estimado, MAE e intervalo) | 1.1 |
| 2 | El mismo escenario tras cambiar riego, fertilización y edad, con el resultado idéntico | 1.1 (paso 4) |
| 3 | Resultado con el código `P-01` | 1.2 |
| 4 | Mensaje de error con área `0` | 1.3 |
| 5 | Escenario 2 con la imagen cargada y el resultado | 2.1 |
| 6 | Escenario 3 con la ficha, las fuentes y la casilla de n8n marcada | 3.1 |
| 7 | Hoja de Google `AgroHass historial` con la fila nueva | 3.1 |
| 8 | Mensaje de alerta en Telegram | 3.1 |

> Si las cifras que aparecen en pantalla difieren de las indicadas en más de 0.1 t/ha, avise: significaría que el modelo del equipo
> no es el mismo que el del repositorio.

## 7. Advertencias generales

- **Resultados preliminares.** Ninguna salida es un diagnóstico ni una prescripción; siempre debe revisarla un especialista.
- **Datos de manejo.** Riego, fertilización, edad y rendimiento previo se piden por compatibilidad, pero no modifican la estimación.
- **Alcance geográfico.** El modelo se entrenó solo con lugares de producción de Ica (campañas 2023 y 2024); no use sus estimaciones
  para otras regiones.
- **Privacidad.** No escriba datos personales en los campos de texto ni en las consultas: se envían a servicios externos (modelo de
  lenguaje, Google Sheets y Telegram).
- **Sin conexión.** Si n8n no responde, la ficha se conserva en el equipo y la aplicación sigue funcionando sin la alerta externa.
