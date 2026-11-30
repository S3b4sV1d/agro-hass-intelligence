# Ficha del dataset tabular y diccionario de variables

## 1. Procedencia, licencia y estado
**Datos reales de fuentes oficiales.** No hay datos sintéticos en el modelo final.

| Fuente | Qué aporta | Acceso |
|---|---|---|
| SENASA, *Lugar de producción 2023-2024* (Plataforma Nacional de Datos Abiertos) | 5 617 registros de certificación fitosanitaria del departamento de **Ica** (todos los cultivos); se usan los 2 349 de **palta Hass** (*Persea americana*). Código del lugar, provincia, distrito, valle, área (ha), altitud, coordenadas UTM 18S y `RENDIMIENTO (t/ha)` | CSV descargado por el equipo (enlace del recurso en datosabiertos.gob.pe) |
| NASA POWER (API diaria, comunidad AG) | `T2M`, `T2M_MAX`, `T2M_MIN`, `PRECTOTCORR` diarios 2022-2024 en 30 celdas de 0.25° que cubren los lugares | `src/data/descargar_clima_nasa.py` |
| SIEA/MIDAGRI (anuarios 2016-2023) | Rendimiento regional de palta (kg/ha). **Solo contexto y contraste**; no son filas de entrenamiento | Excel por año aportados por el equipo |
| SENAMHI (`Ica.xlsx`, 9 estaciones) | Comprobación general del clima; **no se usa para entrenar** (las hojas no traen coordenadas de estación) | Descarga del equipo |

- **Licencia/términos:** el catálogo de la Plataforma Nacional de Datos Abiertos indica **"License Not Specified"** (licencia no especificada) para este recurso, con nivel de acceso **Public**. Publicador: Servicio Nacional de Sanidad Agraria – SENASA. Fecha de lanzamiento: 2024-12-27. Fecha modificada: 2026-11-02. Identificador del conjunto: `1549a17f-4d2f-41c2-a904-288e7b4c478b`. Consultado el 2026-11-30. Al no haber licencia explícita, el equipo lo usa solo con fines académicos y cita a SENASA como fuente; el repositorio incluye únicamente el subconjunto de palta Hass necesario para reproducir el trabajo (`data_sample/raw/`). Esto no sustituye una consulta legal. Para NASA POWER, citar el servicio y la fecha de descarga.
- **Qué significa el objetivo:** `RENDIMIENTO (t/ha)` es el rendimiento **certificado estimado** que SENASA registra en la certificación de lugares de producción para exportación. El diccionario oficial solo da su tipo de dato; no define su significado. Convive con `RENDIMIENTO SOLICITUD` (declarado por el productor) y `RENDIMIENTO CERTIFICADO`. **No es cosecha medida.** Tiene valores redondeados (10, 12, 15, 20…).
- **Archivos del repositorio:** `data_sample/raw/` (entradas), `data_sample/parcelas_ica_hass_2023_2024.csv` (maestro), `data_sample/limpieza_log.json` (bitácora), `data_sample/split_info.json` (partición). Reproducir: `python -m src.data.construir_dataset`.

## 2. Limpieza (bitácora de `limpieza_log.json`)
| Regla | Filas que quedan |
|---|---|
| Registros SENASA de palta Hass (Ica, 2023-2024) | 2 349 |
| Coordenadas dentro de Ica (se descartan 17 UTM imposibles, p. ej. latitud −82°) | 2 332 |
| Certificado APROBADO (se descartan RECHAZADO y PENDIENTE) | 2 218 |
| Rendimiento informado (se descartan 0 nulos adicionales) | 2 218 |
| Rendimiento > 0 y ≤ 40 t/ha (se descartan 3 valores nulos/cero/imposibles) | 2 215 |
| Un registro por lugar y año (60 duplicados eliminados, se conserva el primero) | 2 155 |
| Altitud fuera de 0–3 500 m → NaN (3 anulados; 4 ya faltaban; la fila se conserva) | 2 155 |
| Cruce con clima NASA POWER del año anterior (0 filas sin clima) | **2 155** |

Resultado: **2 155 filas** (936 de la campaña 2023 y 1 219 de 2024), **1 359 lugares** distintos; 796 lugares aparecen en ambos años. Los umbrales (40 t/ha, 3 500 m) son criterios del equipo, no normas oficiales.

## 3. Diccionario de variables (`parcelas_ica_hass_2023_2024.csv`)
| Variable | Tipo | Descripción | Rol |
|---|---|---|---|
| `parcela` | texto | Código SENASA del lugar de producción (ej. `016-00079-01`) | Clave; el predictor consulta con él la ubicación |
| `campana` | texto | `AAAA-II` (campaña a pronosticar) | Clave temporal |
| `anio` | entero | 2023 o 2024 | Partición temporal |
| `departamento`, `provincia`, `distrito`, `valle` | texto | Ubicación administrativa | `provincia` es predictor |
| `area_ha` | num | Área total del lugar (ha), 0.1–391.8 | Predictor (log1p en el Pipeline) |
| `altitud_msnm` | num | Altitud (m s. n. m.); 7 faltantes | Predictor |
| `lat`, `lon` | num | Coordenadas WGS84 convertidas de UTM 18S | Predictor |
| `celda_id` | texto | Celda climática NASA POWER (0.25°) | Auxiliar |
| `temperatura_media_c` | num | Media anual de `T2M` del **año calendario anterior** a la campaña | Predictor |
| `precipitacion_mm` | num | Suma anual de `PRECTOTCORR` del año anterior | Predictor |
| `amplitud_termica_c` | num | Media de (`T2M_MAX` − `T2M_MIN`) del año anterior | Solo exploración |
| `rendimiento_previo_t_ha` | num | Rendimiento certificado del mismo lugar en la campaña anterior; solo existe en 2024 (796 filas) | **No se usa** como predictor; sirve para el baseline de persistencia |
| `rendimiento_t_ha` | num | Rendimiento certificado estimado (SENASA), 0.5–40 t/ha | **Objetivo** |

Campos de `ParcelaInput` sin datos públicos: `edad_cultivo_anios`, `riego`, `fertilizacion`. El contrato los exige, pero el modelo **no los usa**; así se declara en la model card y debe mostrarse en la interfaz.

## 4. Partición temporal y prevención de fuga
- **Entrenamiento:** campaña 2023 (936 filas). **Prueba:** campaña 2024 (1 219 filas, intacta).
- Hay solo dos campañas en los datos públicos, de modo que no es posible una validación de ventana expansiva con varios pasos. La elección del modelo se hace con `GroupKFold` por lugar **dentro de 2023**.
- De las filas de 2024, 796 corresponden a lugares ya vistos en 2023 y 423 a lugares nuevos. Los resultados se reportan por separado porque un lugar conocido puede ser "reconocido" por su ubicación.
- El clima de cada campaña es el del año calendario anterior (información disponible antes de predecir). `rendimiento_previo_t_ha` solo se calcula con la campaña anterior.
- Imputación, transformaciones y codificación están dentro del `Pipeline`. Pruebas automáticas en `tests/test_ml.py`.
- Intervalo al 90 %: la mitad de los lugares de 2024 calibra el cuantil conformal y la otra mitad mide la cobertura (disjuntas por lugar).

## 5. Contraste con SIEA (rendimiento regional de palta en Ica, kg/ha)
| Año | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|
| SIEA/MIDAGRI | 15 368 | 14 378 | 14 508 | 20 178 |

El promedio del rendimiento certificado SENASA en este dataset es 15.2 t/ha en 2023 y 13.9 t/ha en 2024. Son indicadores distintos (estimación certificada por lugar frente a estadística regional de producción) y no se mezclan en el modelo.

## 6. Sesgos y límites
- Una sola región (Ica) y dos campañas: no hay evidencia para otras regiones o años.
- Los lugares certificados para exportación no representan a todos los productores.
- Objetivo redondeado y administrativo; contiene ruido de declaración.
- Clima de reanálisis (celdas ≈ 28 km): suaviza diferencias entre valles y altitudes; la precipitación de reanálisis en la costa desértica no equivale a la medida en estación.
- Provincias con más registros pesan más: Chincha concentra el mayor número de filas.
- No hay datos de manejo (riego, fertilización, edad). Para ampliar el alcance se necesitaría un convenio con empresas agroexportadoras o una encuesta propia.
