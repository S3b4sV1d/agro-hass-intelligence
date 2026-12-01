# Model Card — Predictor de rendimiento certificado (ML)

> Generado automáticamente por `python -m src.ml.train` el 2026-11-30 20:03 UTC. No editar a mano: re-ejecutar el entrenamiento.

## Resumen
- **Tarea:** regresión del **rendimiento certificado estimado por SENASA (t/ha)** de lugares de producción de palta Hass, por campaña. No es cosecha medida: es un valor administrativo de la certificación fitosanitaria de exportación.
- **Datos:** REALES: SENASA (lugares de producción de palta Hass, Ica 2023-2024) + NASA POWER. Ámbito: departamento de Ica. 936 filas en 2023 y 1219 en 2024 (936 y 1219 lugares; 796 de los lugares de 2024 ya estaban en 2023).
- **Modelo desplegado:** `RandomForestRegressor` dentro de un `Pipeline` (normalización → imputación/log/escalado/one-hot → estimador), reajustado con 2023+2024.
- **Predictores usados:** area_ha, altitud_msnm, lat, lon, temperatura_media_c, precipitacion_mm, provincia. La ubicación, altitud y provincia se consultan por el código SENASA del lugar (campo `parcela`); si el código no está registrado se imputan.
- **Campos de `ParcelaInput` que el modelo NO usa:** edad_cultivo_anios, riego, fertilizacion, rendimiento_previo_t_ha. No existen datos públicos oficiales de riego, fertilización ni edad del cultivo por lugar, y `rendimiento_previo_t_ha` no existe en la campaña de entrenamiento (2023). Los campos se aceptan por compatibilidad con el contrato, pero no cambian la predicción.
- **Salida:** rendimiento estimado, MAE esperado (4.2269 t/ha, error del modelo en 2024) e intervalo al 90 % (± 9.1936 t/ha, split conformal).
- **Semilla:** 42. **Versiones:** {'sklearn': '1.9.1', 'pandas': '3.0.5', 'numpy': '2.5.3', 'python': '3.13.18'}.

## Validación
- **Partición temporal:** entrenamiento campaña 2023, prueba campaña 2024 (intacta). Solo hay dos campañas en los datos públicos, por lo que no se puede evaluar con más de un paso temporal.
- **Elección del modelo:** `GroupKFold` por lugar dentro de 2023 (`RandomizedSearchCV`, 25 configuraciones). MAE de validación cruzada: {'Regresión lineal': 5.3111, 'RandomForestRegressor': 5.0922, 'HistGradientBoostingRegressor': 5.1293}.
- **Intervalo:** la mitad de los lugares de 2024 calibra el cuantil conformal y la otra mitad mide la cobertura (nominal 90 %): **0.916** (610 lugares).

## Resultados
| Modelo | Conjunto | n | MAE (t/ha) | RMSE | R² |
|---|---|---|---|---|---|
| Baseline: media global (2023) | train 2023 | 936 | 5.891 | 7.410 | 0.000 |
| Baseline: media por provincia (2023) | train 2023 | 936 | 5.687 | 7.143 | 0.071 |
| Regresión lineal | train 2023 | 936 | 5.229 | 6.577 | 0.212 |
| RandomForestRegressor | train 2023 | 936 | 3.531 | 4.543 | 0.624 |
| HistGradientBoostingRegressor | train 2023 | 936 | 4.575 | 5.774 | 0.393 |
| Baseline: media global (2023) | test 2024 | 1219 | 5.123 | 6.481 | -0.031 |
| Baseline: media por provincia (2023) | test 2024 | 1219 | 5.138 | 6.541 | -0.051 |
| Regresión lineal | test 2024 | 1219 | 5.100 | 6.401 | -0.006 |
| RandomForestRegressor | test 2024 | 1219 | 4.227 | 5.444 | 0.272 |
| HistGradientBoostingRegressor | test 2024 | 1219 | 4.368 | 5.599 | 0.230 |

### Test 2024 por tipo de lugar
| Modelo | Conjunto | n | MAE (t/ha) | RMSE | R² |
|---|---|---|---|---|---|
| Baseline: media global (2023) | test: lugares conocidos | 796 | 4.832 | 6.280 | -0.004 |
| Baseline: media global (2023) | test: lugares nuevos | 423 | 5.670 | 6.843 | -0.536 |
| Baseline: media por provincia (2023) | test: lugares conocidos | 796 | 4.751 | 6.220 | 0.015 |
| Baseline: media por provincia (2023) | test: lugares nuevos | 423 | 5.865 | 7.108 | -0.657 |
| Regresión lineal | test: lugares conocidos | 796 | 4.606 | 5.845 | 0.130 |
| Regresión lineal | test: lugares nuevos | 423 | 6.030 | 7.333 | -0.764 |
| RandomForestRegressor | test: lugares conocidos | 796 | 3.800 | 4.923 | 0.383 |
| RandomForestRegressor | test: lugares nuevos | 423 | 5.031 | 6.310 | -0.306 |
| HistGradientBoostingRegressor | test: lugares conocidos | 796 | 4.066 | 5.229 | 0.303 |
| HistGradientBoostingRegressor | test: lugares nuevos | 423 | 4.937 | 6.237 | -0.276 |
| Baseline: persistencia (rendimiento 2023 del mismo lugar) | test: lugares conocidos | 796 | 4.464 | 5.840 | 0.131 |

Modelo elegido (`RandomForestRegressor`, entrenado solo con 2023) en test 2024: MAE 4.2269, RMSE 5.4444, R² 0.2722.

### Error del modelo elegido por subgrupo (test 2024)
| Variable | Grupo | n | MAE | Sesgo (pred − real) |
|---|---|---|---|---|
| provincia | CHINCHA | 533 | 3.95 | +0.87 |
| provincia | ICA | 211 | 5.10 | +2.31 |
| provincia | NAZCA | 185 | 3.94 | -0.37 |
| provincia | PALPA | 83 | 5.25 | -2.13 |
| provincia | PISCO | 207 | 3.90 | +0.44 |
| conocido | conocido | 796 | 3.80 | -0.43 |
| conocido | nuevo | 423 | 5.03 | +2.70 |
| grupo_area | ≤2 ha | 620 | 4.23 | +0.75 |
| grupo_area | 2-6 ha | 442 | 4.01 | +0.81 |
| grupo_area | >6 ha | 157 | 4.84 | -0.16 |
| grupo_altitud | ≤300 m | 445 | 3.77 | +0.20 |
| grupo_altitud | 300-700 m | 430 | 4.54 | +0.42 |
| grupo_altitud | >700 m | 340 | 4.41 | +1.62 |

## Limitaciones
- **El objetivo es un rendimiento certificado/estimado**, no cosechado: contiene valores redondeados (10, 12, 15, 20…) y su promedio en Ica es menor que el rendimiento regional medido por SIEA/MIDAGRI. Debe leerse como "rendimiento certificado esperado".
- **Solo Ica y solo dos campañas (2023 y 2024).** No hay evidencia de desempeño en otras regiones ni en otros años; el cambio de nivel entre 2023 y 2024 no puede separarse del efecto del clima con tan pocos años.
- **Sin manejo agronómico:** no hay datos públicos de riego, fertilización ni edad; el modelo no puede responder cómo cambia el rendimiento con ellos.
- **Clima de reanálisis (NASA POWER, celdas de 0.25°):** es un producto modelado; en la costa desértica la precipitación estimada puede no coincidir con la medida en estaciones.
- Coordenadas: 17 registros con UTM imposibles se descartaron; la altitud atípica se anuló (imputada en el Pipeline).
- Uso previsto: apoyo a la priorización de inspecciones. No es una garantía de rendimiento ni sustituye al especialista.
