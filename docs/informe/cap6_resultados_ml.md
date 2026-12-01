# Capítulo VI. Resultados y discusión: componente de aprendizaje automático tabular (borrador del Integrante 2)

> Redacción: Integrante 2, con asistencia de Claude (IA). Fuentes de las cifras: `src/ml/artifacts/metricas_modelos.csv`,
> `metricas_subconjuntos_test.csv`, `errores_por_subgrupo.csv`, `errores_por_distrito.csv`, `errores_por_parcela.csv`,
> `metrics.json` y `data_sample/parcelas_ica_hass_2023_2024.csv`. Numeración provisional (`6.y.N`).

## 6.y.1 Los datos de trabajo

**Tabla 6.y.1.** Rendimiento certificado (t/ha) por campaña

| Campaña | Filas | Media | Desv. estándar | Mediana | Percentil 10 – 90 |
|---|---|---|---|---|---|
| 2023 (entrenamiento) | 936 | 15.2 | 7.4 | 15.0 | 6.0 – 25.0 |
| 2024 (prueba) | 1 219 | 14.1 | 6.4 | 14.0 | 6.0 – 22.0 |

El nivel medio bajó 1.1 t/ha de 2023 a 2024. Con solo dos campañas no es posible saber si el cambio se debe al clima, a la
certificación o al azar.

## 6.y.2 Selección del modelo (validación cruzada por lugar en 2023)

**Tabla 6.y.2.** MAE de validación cruzada (`GroupKFold`, 5 particiones, solo datos de 2023)

| Modelo | MAE (t/ha) |
|---|---|
| Regresión lineal | 5.311 |
| HistGradientBoosting | 5.129 |
| **Random Forest** | **5.092** |

El Random Forest obtuvo el menor MAE y se eligió como modelo desplegado. La diferencia con HistGradientBoosting es de 0.04 t/ha,
es decir, los dos modelos son prácticamente equivalentes.

## 6.y.3 Comparación en la prueba de 2024

**Tabla 6.y.3.** Desempeño en la campaña de prueba 2024 (n = 1 219; modelos entrenados solo con 2023)

| Modelo | MAE (t/ha) | RMSE | R² |
|---|---|---|---|
| Línea base: media global | 5.123 | 6.481 | −0.031 |
| Línea base: media por provincia | 5.138 | 6.541 | −0.051 |
| Regresión lineal | 5.100 | 6.401 | −0.006 |
| HistGradientBoosting | 4.368 | 5.600 | 0.230 |
| **Random Forest** | **4.227** | **5.444** | **0.272** |

- El Random Forest redujo el MAE un **17.5 %** respecto de la media global (de 5.123 a 4.227 t/ha) y el HistGradientBoosting un
  14.7 %. La regresión lineal casi no mejora a la línea base (0.5 %), y la media por provincia no la supera.
- El R² del Random Forest es **0.272**: el modelo explica cerca de la cuarta parte de la variación del rendimiento certificado. Es una
  mejora real, pero modesta.
- En entrenamiento, el Random Forest alcanza MAE 3.531 y R² 0.624, frente a 4.227 y 0.272 en la prueba: hay **sobreajuste moderado**,
  como es habitual en bosques aleatorios con pocos datos.

## 6.y.4 Lugares conocidos y lugares nuevos

**Tabla 6.y.4.** Prueba 2024 según si el lugar ya estaba en 2023

| Modelo | Conocidos (n = 796): MAE | RMSE | R² | Nuevos (n = 423): MAE | RMSE | R² |
|---|---|---|---|---|---|---|
| Línea base: media global | 4.832 | 6.280 | −0.004 | 5.670 | 6.843 | −0.536 |
| Línea base: media por provincia | 4.751 | 6.220 | 0.015 | 5.865 | 7.108 | −0.657 |
| Línea base: persistencia (rendimiento 2023 del lugar) | 4.464 | 5.840 | 0.131 | — | — | — |
| Regresión lineal | 4.606 | 5.845 | 0.130 | 6.030 | 7.333 | −0.764 |
| HistGradientBoosting | 4.066 | 5.229 | 0.303 | 4.937 | 6.237 | −0.276 |
| **Random Forest** | **3.800** | **4.923** | **0.383** | 5.031 | 6.310 | −0.306 |

- **Lugares conocidos:** el Random Forest (MAE 3.800) supera a la persistencia (4.464), una línea base exigente porque usa el valor
  real del año anterior: 14.9 % menos error.
- **Lugares nuevos:** el MAE (5.031) sigue siendo menor que el de la media global (5.670), pero el **R² es negativo** (−0.306) y el
  sesgo es de +2.70 t/ha (el modelo sobreestima). En lugares nuevos el modelo no es mejor que un promedio en términos de R²; debe
  leerse como una orientación y no como una estimación fiable.
- El MAE de validación cruzada en 2023 (5.092, en la que todos los lugares de validación son nuevos para el modelo) es casi igual al
  MAE en lugares nuevos de 2024 (5.031). Esta coincidencia respalda que ~5 t/ha es una estimación honesta del error para un lugar sin
  historial, y que la mejora global (4.227) se apoya sobre todo en los lugares conocidos.
- En lugares nuevos el HistGradientBoosting tuvo un MAE ligeramente menor (4.937 frente a 5.031). No se cambió el modelo elegido,
  porque la elección se había fijado con la validación cruzada de 2023 antes de mirar 2024; hacerlo con los resultados de la prueba
  sería fuga de información.

## 6.y.5 Errores por subgrupo (Random Forest, prueba 2024)

**Tabla 6.y.5.** MAE y sesgo (predicción − real, t/ha)

| Variable | Grupo | n | MAE | Sesgo |
|---|---|---|---|---|
| Provincia | Chincha | 533 | 3.95 | +0.87 |
| | Ica | 211 | 5.10 | +2.31 |
| | Nazca | 185 | 3.94 | −0.37 |
| | Palpa | 83 | 5.25 | −2.13 |
| | Pisco | 207 | 3.90 | +0.44 |
| Tipo de lugar | Conocido | 796 | 3.80 | −0.43 |
| | Nuevo | 423 | 5.03 | +2.70 |
| Área | ≤ 2 ha | 620 | 4.23 | +0.75 |
| | 2–6 ha | 442 | 4.01 | +0.81 |
| | > 6 ha | 157 | 4.84 | −0.16 |
| Altitud | ≤ 300 m | 445 | 3.77 | +0.20 |
| | 300–700 m | 430 | 4.54 | +0.42 |
| | > 700 m | 340 | 4.41 | +1.62 |

- Las provincias de Palpa (5.25) e Ica (5.10) tienen mayor error que Pisco (3.90), Nazca (3.94) y Chincha (3.95). Palpa subestima
  (−2.13) e Ica sobreestima (+2.31): el error tiene dirección, no es solo ruido.
- Los lugares de mayor tamaño (> 6 ha, n = 157) y los de mayor altitud (> 700 m) tienen más error y, en altitud, más sobreestimación
  (+1.62). En el entrenamiento de 2023 son los grupos con menos ejemplos (161 lugares de más de 6 ha y 267 de más de 700 m, de 936);
  no se comprobó que ese sea el motivo del mayor error.
- **Distritos** (con al menos 20 filas): el mayor MAE está en Yauca del Rosario (5.85; n = 20) y Santa Cruz (5.56; n = 27, con sesgo
  de −4.5) y el menor en Independencia (3.36; n = 63) y Alto Larán (3.64; n = 166). Con tan pocos casos por distrito, estas
  diferencias son orientativas.

## 6.y.6 Distribución de los errores individuales

En los 1 219 lugares de prueba, el error absoluto mediano es de 3.37 t/ha. El 30.4 % de las predicciones queda a ±2 t/ha del valor
certificado, el 67.3 % a ±5 t/ha y el 93.2 % a ±10 t/ha. El sesgo global es de +0.66 t/ha (tendencia a sobreestimar).

**Tabla 6.y.6.** Los cuatro mayores errores de la prueba

| Lugar (código SENASA) | Tipo | Real (t/ha) | Predicho (t/ha) |
|---|---|---|---|
| 016-38754-02 | Nuevo | 2.3 | 28.3 |
| 016-41818-02 | Nuevo | 4.8 | 27.7 |
| 016-50108-01 | Conocido | 34.0 | 12.2 |
| 016-40211-01 | Conocido | 6.0 | 24.0 |

Son valores extremos del objetivo (de 2.3 a 34 t/ha) que el modelo, sin información de manejo, no puede anticipar; podrían
corresponder también a errores de declaración, algo que no se verificó.

## 6.y.7 Intervalo de predicción al 90 %

El cuantil conformal fue de **±9.19 t/ha** (amplitud total 18.39 t/ha). En los 610 lugares reservados para medir la cobertura, el
intervalo contuvo el valor real en el **91.6 %** de los casos, en línea con el 90 % nominal.

La cobertura es buena, pero el intervalo es **ancho**: ±9.19 t/ha equivale al 65 % del rendimiento medio de 2024 (14.1 t/ha). Es una
consecuencia directa de que el modelo tiene poca señal predictiva con los datos disponibles. En la aplicación, por esta razón, la
estimación se muestra siempre junto con el error esperado (MAE 4.23 t/ha) y el intervalo.

## 6.y.8 Figuras

- **Figura 6.y.1.** Rendimiento real frente a predicho en 2024, con los lugares conocidos y nuevos diferenciados
  (`docs/ml/figuras/real_vs_predicho.png`).
- **Figura 6.y.2.** Distribución de los residuos en la prueba (`docs/ml/figuras/residuos_test.png`).
- **Figura 6.y.3.** MAE de cada modelo en la prueba (`docs/ml/figuras/mae_modelos_test.png`).
- **Figura 6.y.4.** Error por provincia (`docs/ml/figuras/error_por_provincia.png`).

Notebook de experimentación y reproducción: `notebooks/01_ml.ipynb`. Reproducción: `python -m src.data.construir_dataset` y
`python -m src.ml.train`.

## 6.y.9 Prueba del flujo de n8n

Se probó el flujo con el script `n8n/probar_webhook.py`, primero con la URL de prueba y después con la URL de producción (flujo
publicado), el 2026-11-30:

**Tabla 6.y.7.** Pruebas del webhook `ficha-parcela`

| Escenario | Carga enviada | Hoja `historial` | Telegram |
|---|---|---|---|
| Normal | P-01, `hoja_sana`, confianza 0.91, sin aprobación humana | Fila nueva, nivel `NORMAL` | No se envía |
| Alerta | P-07, `mancha_visible`, confianza 0.78, requiere aprobación humana | Fila nueva, nivel `REVISAR` | Mensaje de alerta preliminar |

La prueba con la URL de prueba devolvió HTTP 200 con `{"ok": true, "parcela": "P-07", "nivel_alerta": "REVISAR", "registrado": true}`.
En la primera prueba con Telegram, los guiones bajos de textos como `mancha_visible` desaparecían, porque Telegram interpretaba el
mensaje como Markdown; se corrigió cambiando el modo de análisis a HTML. No se midió la latencia del flujo ni se probó con carga
concurrente. El flujo depende de que el servidor de n8n y la red de Tailscale estén encendidos; si no responde, el agente conserva
la ficha localmente (comportamiento implementado por el Integrante 1).

## 6.y.10 Discusión

- **Qué se logró.** El modelo supera de forma consistente a las líneas base: −17.5 % de MAE en 2024 (4.227 frente a 5.123 t/ha) y
  −14.9 % frente a la persistencia en lugares conocidos. Es un resultado positivo pero modesto (R² = 0.272).
- **De dónde viene la mejora.** Los datos sugieren que el modelo gana sobre todo en lugares ya vistos: en lugares nuevos el error
  (5.03) es casi igual al de validación cruzada (5.09) y solo algo inferior al de la media global (5.67). Una explicación plausible es que el
  bosque reconoce las características de cada lugar (ubicación, altitud, área); no se hizo un análisis de importancia de variables,
  por lo que esta explicación queda como hipótesis y no se debe afirmar que el clima explique el rendimiento.
- **Por qué no es mejor.** Hay cuatro límites de los datos: (1) no existen datos públicos de riego, fertilización ni edad, así que
  el modelo no puede responder cómo cambia el rendimiento con el manejo; (2) el objetivo es un valor certificado y redondeado, no una
  cosecha medida; (3) el clima proviene de un reanálisis de celdas de unos 28 km (0.25°), que suaviza las diferencias entre valles;
  (4) solo hay dos campañas, de modo que el modelo no ha visto la variación entre años.
- **Contraste con la literatura.** Rahman et al. (2025) usaron Random Forest, XGBoost, CatBoost, LightGBM y TabPFN con validación
  *Leave-One-Year-Out* sobre rendimientos de 2018 a 2024 de 46 bloques de palta Hass en Sudáfrica, con índices de Sentinel-2 y
  variables climáticas, pero para clasificar años "on/off" (exactitud 0.88 con TabPFN), no para estimar t/ha. Kanwal et al. (2026)
  estimaron el rendimiento con imágenes hiperespectrales (R² de prueba 0.85 y RMSE de 24.9 kg/árbol). Ninguna de esas cifras es comparable
  con la de este trabajo (tarea, unidad y datos distintos), pero muestran que los mejores resultados se logran con series de varios
  años o con sensores que aquí no existen. Esto es coherente con el R² modesto obtenido con datos públicos y tabulares.
- **Implicancias para el sistema.** Por todo lo anterior, la aplicación (a) muestra el MAE y el intervalo con cada estimación,
  (b) declara que riego, fertilización y edad no se usan, (c) trata el resultado como apoyo para priorizar inspecciones y (d) mantiene
  la aprobación humana en las alertas.
- **Limitaciones principales.** Solo Ica y solo dos campañas; no hay evidencia de desempeño en otras regiones o años; el intervalo
  conformal asume que 2024 representa el uso futuro; los umbrales de limpieza (40 t/ha, 3 500 m) son criterios del equipo; y la
  licencia del conjunto de SENASA no está especificada.
- **Trabajo futuro.** Incorporar nuevas campañas de SENASA para una validación de ventana expansiva, obtener datos de manejo
  mediante un convenio con empresas agroexportadoras o una encuesta propia, y comparar el reanálisis con datos de estaciones de
  SENAMHI que incluyan coordenadas.

## 6.y.11 Conclusión para el Capítulo VII (componente de ML)

Con datos oficiales reales de 1 359 lugares de producción de palta Hass de Ica, se construyó un modelo tabular con partición
temporal 2023→2024 y sin fuga de información. El Random Forest redujo el MAE de 5.12 a 4.23 t/ha (R² = 0.27) y, en lugares
conocidos, superó al rendimiento del año anterior (3.80 frente a 4.46 t/ha). En lugares nuevos el error es cercano a 5 t/ha y el R²
es negativo, y el intervalo al 90 % (±9.19 t/ha, cobertura 91.6 %) es ancho. El modelo se integra con el sistema mediante
`predecir_rendimiento()` y con n8n, que registró en Google Sheets y alertó por Telegram en las pruebas del 2026-11-30.
