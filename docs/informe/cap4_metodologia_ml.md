# Capítulo IV. Metodología: componente de aprendizaje automático tabular (borrador del Integrante 2)

> Redacción: Integrante 2, con asistencia de Claude (IA) a partir de los archivos del repositorio. Todas las cifras provienen de
> `data_sample/limpieza_log.json`, `data_sample/split_info.json` y `src/ml/artifacts/` (`metrics.json`, `metricas_modelos.csv`).
> Numeración provisional (`4.y.N`): renumerar al consolidar con el borrador del RAG (`4.x.N`).

## 4.y.1 Datos: fuentes, licencia y variable objetivo

El modelo tabular se entrena solo con **datos reales de fuentes oficiales**; no se usan datos sintéticos.

| Fuente | Qué aporta | Uso |
|---|---|---|
| SENASA, *Lugar de producción 2023-2024* (Plataforma Nacional de Datos Abiertos) | 5 617 registros de certificación fitosanitaria del departamento de Ica (todos los cultivos); se usan los 2 349 de palta Hass: código del lugar, provincia, distrito, área (ha), altitud, coordenadas UTM 18S y `RENDIMIENTO (t/ha)` | Entrenamiento y prueba |
| NASA POWER (API diaria, comunidad AG) | `T2M` y `PRECTOTCORR` diarios 2022-2024 en 30 celdas de 0.25° que cubren los lugares | Predictores climáticos |
| SIEA/MIDAGRI (anuarios 2016-2023) | Rendimiento regional de palta (kg/ha) | Solo contraste; no entra al modelo |
| SENAMHI (9 estaciones de Ica) | Series de estaciones sin coordenadas en las hojas | Solo comprobación general |

**Licencia.** El catálogo de la Plataforma Nacional de Datos Abiertos indica "License Not Specified" y acceso público para el
recurso de SENASA (identificador `1549a17f-4d2f-41c2-a904-288e7b4c478b`, lanzado el 2024-12-27, consultado el 2026-11-30).
Sin licencia explícita, el equipo lo usa con fines académicos y cita a SENASA como fuente. El repositorio incluye solo el
subconjunto de palta Hass necesario para reproducir el trabajo. Esto no sustituye una consulta legal.

**Variable objetivo.** `RENDIMIENTO (t/ha)` es el rendimiento **certificado estimado** que SENASA registra al certificar lugares
de producción para exportación. El diccionario oficial solo da su tipo de dato; no define su significado. **No es cosecha
medida**: es un valor administrativo, con muchos valores redondeados (el 95.7 % de los valores de 2023 y el 83.6 % de los de 2024
son enteros). Por eso el modelo estima el "rendimiento certificado esperado", no la producción real.

**Unidad de análisis.** Un lugar de producción en una campaña (lugar × año). El clima de cada campaña es el del **año calendario
anterior**, información que está disponible antes de pronosticar.

## 4.y.2 Preparación y limpieza

Se aplicaron reglas en orden y se registró cuántas filas quedaban tras cada una (`limpieza_log.json`):

| Paso | Regla | Filas |
|---|---|---|
| 1 | Registros SENASA de palta Hass (Ica, 2023-2024) | 2 349 |
| 2 | Coordenadas dentro de Ica (se descartan 17 UTM imposibles) | 2 332 |
| 3 | Certificado APROBADO (se descartan RECHAZADO y PENDIENTE) | 2 218 |
| 4 | Rendimiento informado (no nulo) | 2 218 |
| 5 | Rendimiento > 0 y ≤ 40 t/ha (se descartan 3 valores) | 2 215 |
| 6 | Un registro por lugar y año (60 duplicados; se conserva el primero) | 2 155 |
| 7 | Altitud fuera de 0–3 500 m se anula (3 casos) y se imputa en el Pipeline; la fila se conserva | 2 155 |
| 8 | Cruce con el clima NASA POWER del año anterior (0 filas sin clima) | **2 155** |

Las coordenadas UTM zona 18S (EPSG:32718) se convirtieron a WGS84 con `pyproj`. Los umbrales de 40 t/ha y 3 500 m son criterios del
equipo, no normas oficiales. El resultado son **2 155 filas** (936 de la campaña 2023 y 1 219 de 2024) de **1 359 lugares**; 796 lugares
aparecen en ambos años. Por provincia: Chincha 945, Pisco 396, Ica 365, Nazca 305 y Palpa 144 filas.

## 4.y.3 Variables

**Predictores usados (7):** `area_ha` (con transformación log1p), `altitud_msnm`, `lat`, `lon`, `temperatura_media_c` (media anual de
`T2M` del año anterior), `precipitacion_mm` (suma anual de `PRECTOTCORR` del año anterior) y `provincia` (codificación *one-hot*).
La ubicación, la altitud y la provincia se consultan por el código SENASA del lugar, que viaja en el campo `parcela` del contrato
`ParcelaInput`; si el código no está registrado, esos datos se imputan.

**Campos del contrato que el modelo no usa:** `edad_cultivo_anios`, `riego`, `fertilizacion` y `rendimiento_previo_t_ha`. No existen datos
públicos oficiales de riego, fertilización ni edad del cultivo por lugar, y el rendimiento previo no existe para la campaña de
entrenamiento (2023). El contrato los acepta, pero **no cambian la predicción** (hay una prueba automática que lo comprueba), y la
interfaz debe decirlo. El rendimiento previo solo se usa para una línea base de persistencia (sección 4.y.5).

## 4.y.4 Partición temporal y prevención de fuga

- **Entrenamiento:** campaña 2023 (936 filas). **Prueba:** campaña 2024 (1 219 filas), que no se usa para elegir el modelo ni sus
  hiperparámetros.
- **Limitación:** los datos públicos solo cubren dos campañas, por lo que no es posible una validación de ventana expansiva con varios
  pasos temporales.
- **Elección del modelo:** `GroupKFold` de 5 particiones **por lugar dentro de 2023**, de modo que un mismo lugar nunca está a la vez
  en entrenamiento y validación.
- **Lugares conocidos y nuevos:** de las 1 219 filas de 2024, 796 son de lugares ya vistos en 2023 y 423 de lugares nuevos. Se
  reportan por separado, porque un lugar conocido puede "reconocerse" por su ubicación.
- **Preprocesamiento dentro del `Pipeline`:** imputación, transformaciones, escalado y codificación se ajustan solo con los datos de
  entrenamiento de cada partición.
- **Pruebas automáticas** (`tests/test_ml.py`, 9 pruebas): tamaño y contrato del dataset, partición temporal, origen del rendimiento
  previo, calibración y evaluación disjuntas por lugar, salida compatible con el contrato, código no registrado, campos sin datos
  públicos que no alteran la predicción, entrada inválida y modelo ausente.
- **Semilla** 42; versiones: scikit-learn 1.9.1, pandas 3.0.5, NumPy 2.5.3, Python 3.13.18 (`metrics.json`).

## 4.y.5 Modelos y búsqueda de hiperparámetros

Se compararon, en la misma prueba de 2024:

| Rol | Modelo |
|---|---|
| Línea base 1 | Media global de 2023 |
| Línea base 2 | Media por provincia de 2023 |
| Línea base 3 (solo lugares conocidos) | **Persistencia:** el rendimiento del mismo lugar en 2023 |
| Referencia lineal | Regresión lineal (con escalado) |
| Modelo A | `RandomForestRegressor` (Breiman, 2001) |
| Modelo B | `HistGradientBoostingRegressor` (basado en Friedman, 2001) |

Cada modelo es un `Pipeline` de scikit-learn (Pedregosa et al., 2011): normalización de `provincia`, `ColumnTransformer` (mediana con
indicador de faltantes para las numéricas; log1p del área; *one-hot* con `handle_unknown="ignore"` para la provincia) y el estimador.

**Búsqueda:** `RandomizedSearchCV` con 25 configuraciones por modelo, el mismo `GroupKFold` por lugar de 2023 y el MAE como criterio.

| Modelo | Espacio de búsqueda | Configuración elegida |
|---|---|---|
| Random Forest | `n_estimators` {200, 300, 500}; `max_depth` {None, 4, 6, 8, 12}; `min_samples_leaf` {1, 3, 5, 10, 20}; `max_features` {0.5, 0.8, 1.0} | 300; 12; 3; 0.5 |
| HistGradientBoosting | `learning_rate` {0.02, 0.03, 0.05, 0.08, 0.1}; `max_iter` {100, 200, 300}; `max_depth` {None, 3, 4, 6}; `min_samples_leaf` {10, 20, 40}; `l2_regularization` {0, 0.1, 1, 5}; `max_leaf_nodes` {8, 15, 31} | 0.03; 300; 3; 20; 5.0; 31 |

Se eligió el modelo con menor MAE de validación cruzada en 2023 (resultados en el Cap. VI). Después se evaluó **una sola vez** en 2024.
El modelo desplegado se reajusta con 2023 y 2024 para que use toda la información disponible.

## 4.y.6 Métricas y análisis de errores

- **Métricas:** MAE (principal, en t/ha), RMSE y R², calculadas sobre la campaña 2024.
- **Subgrupos:** provincia, lugar conocido o nuevo, tamaño del área (≤2, 2–6 y >6 ha) y altitud (≤300, 300–700 y >700 m), con el sesgo
  (predicción − real) de cada grupo; además, error por distrito y por lugar (`errores_por_distrito.csv`, `errores_por_parcela.csv`).
- **Intervalo de predicción al 90 %:** *split conformal* (Lei et al., 2018). La mitad de los lugares de 2024 (609) calibra el cuantil de
  los residuos absolutos, con corrección de muestra finita, y la otra mitad (610) mide la cobertura empírica. Las dos mitades son
  disjuntas por lugar. El intervalo es simétrico (± el cuantil) y no depende de la distribución de los errores, pero asume
  intercambiabilidad entre calibración y uso, lo cual no está garantizado entre campañas distintas.

## 4.y.7 Interfaz de predicción y flujo de n8n

**`predecir_rendimiento(datos_parcela: dict) -> dict`** (`src/ml/predict.py`) recibe un `ParcelaInput` y devuelve un
`PrediccionRendimiento`: rendimiento estimado, MAE esperado (el error del modelo en la prueba de 2024) e intervalo al 90 %. Valida la
entrada con el contrato congelado (`src/schemas.py`, Integrante 1) y lanza errores propios (`DatosInvalidosError`,
`ModeloNoDisponibleError`); si el modelo no carga, **nunca devuelve cifras inventadas**.

**Flujo n8n** (`n8n/workflows/ficha_parcela.json`, n8n autoalojado y accesible por Tailscale):
Webhook (POST `ficha-parcela`) → normalización del payload → registro en Google Sheets (hoja `historial`, 9 columnas) → condición de
alerta → mensaje de Telegram → respuesta HTTP. Hay alerta si `hallazgo_visual` es `mancha_visible` o `dano_mecanico`, o si
`requiere_aprobacion_humana` es verdadero. El mensaje se declara "alerta preliminar: no es un diagnóstico ni una prescripción
fitosanitaria". Se usó una cuenta de servicio y un bot creados solo para el proyecto, y una hoja sin datos personales. El webhook
no lleva autenticación propia: la barrera es la red privada de Tailscale.

## 4.y.8 Consideraciones éticas y de uso

El sistema es un apoyo a la **priorización de inspecciones**, no una garantía de rendimiento ni un sustituto del especialista. Se
informan siempre el error esperado y el intervalo; se declara qué campos no se usan; las alertas son preliminares y conservan la
aprobación humana; y a servicios externos (Google Sheets, Telegram) solo se envía la ficha calculada, nunca datos personales.
