# Ficha del dataset de Visión Computacional (`DATASET_FICHA_VISION.md`)

## 1. Procedencia, licencia y trazabilidad
- **Dataset público:** *Hass Avocado Leaf Image and Segmentation Mask Data* (versión 1), publicado en Mendeley Data: <https://data.mendeley.com/datasets/kb8gkdpggh/1>.
- **Licencia:** **CC BY 4.0** (Creative Commons Attribution 4.0 International).
- **Origen geográfico:** fincas productoras de aguacate/palta Hass (*Persea americana*) en tres municipios del departamento del Valle del Cauca, Colombia: **Bolívar**, **Roldanillo** y **Trujillo**.
- **Modalidades de captura presentes en el archivo original (`dataset_HASS.rar`):**
  - `conventional_camera`: 1 558 fotografías RGB.
  - `Android_aplication`: 539 fotografías RGB capturadas desde la aplicación móvil del estudio.
  - Máscaras de segmentación (`*_mascara.png`): 2 097 archivos excluidos del pipeline de clasificación.
  - Metadatos auxiliares (`Metadata_raw/*.txt`, `dataset_metadata.xlsx`, `Procesing_scripts/*.m`, `Android_test_application.apk`) no utilizados como entrada del modelo visual.
- **Almacenamiento local:** descargado y descomprimido fuera del repositorio para evitar inflar el historial de Git; el repositorio únicamente incluye dos muestras reales del conjunto de prueba no visto en `data_sample/demo_hoja.jpg` y `data_sample/demo_hoja_sana.jpg` para demostración y pruebas automáticas.

## 2. Depuración y deduplicación (`src/vision/dataset.py`)
| Regla aplicada | Cantidad afectada | Imágenes RGB resultantes |
|---|---|---|
| Imágenes RGB en `conventional_camera` y `Android_aplication` | — | 2 097 |
| Exclusión explícita de máscaras (`*_mascara.png`) | 2 097 excluidas | 2 097 |
| Verificación de integridad con `PIL.Image.verify()` | 0 corruptas / ilegibles | 2 097 |
| Deduplicación exacta por hash `MD5` | 0 duplicadas exactas | **2 097** |

## 3. Mapeo ético al contrato `src.schemas.HallazgoVisual`
El contrato `src.schemas.HallazgoVisual` prohíbe atribuir etiología definitiva (hongos/patógenos específicos) o prescribir fungicidas a partir de una fotografía de campo. Por ello, las 5 carpetas de origen se agrupan en categorías visuales observables:

| Etiqueta original del dataset | Imágenes RGB | Clase `HallazgoVisual` | Descripción operativa |
|---|---:|---|---|
| `Healthy` | 264 | `hoja_sana` | Hoja sin lesiones ni manchas necróticas visibles |
| `Pecosa_pseudocercospora` | 1 038 | `mancha_visible` | Presencia visible de moteado, necrosis o mancha foliar |
| `Boeremia` | 340 | `mancha_visible` | Presencia visible de lesión/mancha foliar |
| `Diaporthe_cladosporium` | 267 | `mancha_visible` | Presencia visible de lesión/mancha foliar |
| `mixed` | 188 | `mancha_visible` | Presencia visible de lesiones múltiples o mixtas |
| *(sin categoría en origen)* | **0** | `dano_mecanico` | **0 muestras en este dataset** (documentado explícitamente) |
| *(filtro determinista + confianza)* | Dinámico en inferencia | `no_evaluable` (`es_evaluable=False`) | Rechaza archivos inválidos, resolución `< 64 px`, relación de aspecto extrema (`> 8:1`), brillo fuera de `[25, 240]`, contraste `std < 10`, desenfoque (varianza Laplaciano `< 25`), fracción de follaje verde `< 5 %` (`MIN_GREEN_FRACTION = 0.05`) o confianza softmax `< 0.55` |

Totales binarios en el dataset limpio: **1 833 `mancha_visible` (87.4 %)** y **264 `hoja_sana` (12.6 %)**; **`dano_mecanico` = 0 muestras**.

## 4. Partición estricta sin fuga por finca (`municipio/finca`)
Las fotografías de una misma finca comparten fondo, suelo, iluminación y cámara; una partición aleatoria por imagen filtraría patrones de finca entre entrenamiento y prueba. Se impone una separación disjunta por `municipio/finca` verificada por aserción en código (`set(TRAIN_FINCAS).isdisjoint(set(TEST_FINCAS))`):

### Conjunto de entrenamiento (`train`: 8 fincas, 1 547 imágenes)
| Finca (`municipio/finca`) | Fuente | `hoja_sana` | `mancha_visible` | Total |
|---|---|---:|---:|---:|
| `Bolivar/F04` | `conventional_camera` / `Android_aplication` | 37 | 267 | 304 |
| `Bolivar/F05` | `conventional_camera` | 38 | 161 | 199 |
| `Bolivar/F06` | `conventional_camera` / `Android_aplication` | 90 | 317 | 407 |
| `Roldanillo/F01` | `Android_aplication` / `conventional_camera` | 0 | 79 | 79 |
| `Roldanillo/F02` | `conventional_camera` | 4 | 168 | 172 |
| `Roldanillo/F08` | `conventional_camera` | 0 | 12 | 12 |
| `Trujillo/F03` | `conventional_camera` | 0 | 97 | 97 |
| `Trujillo/F11` | `conventional_camera` | 28 | 249 | 277 |
| **Total train (8 fincas)** | — | **197 (12.7 %)** | **1 350 (87.3 %)** | **1 547** |

### Conjunto de prueba intacto (`test`: 3 fincas, 550 imágenes, 1 finca por municipio)
| Finca (`municipio/finca`) | Fuente principal | `hoja_sana` | `mancha_visible` | Total |
|---|---|---:|---:|---:|
| `Bolivar/F07` | `conventional_camera` | 56 | 230 | 286 |
| `Roldanillo/F09` | `conventional_camera` | 11 | 133 | 144 |
| `Trujillo/F10` | `Android_aplication` | 0 | 120 | 120 |
| **Total test (3 fincas)** | — | **67 (12.2 %)** | **483 (87.8 %)** | **550** |

## 5. Sesgos y limitaciones conocidas
1. **Desbalance de clases (87.4 % vs 12.6 %):** predomina `mancha_visible`. En entrenamiento se compensó mediante pesos inversamente proporcionales a la frecuencia de clase en `CrossEntropyLoss` y selección por `Macro-F1`.
2. **Ausencia de `dano_mecanico`:** el contrato incluye la clase `dano_mecanico`, pero el dataset de Mendeley no contiene ejemplos etiquetados de daño físico/mecánico (0 muestras). El clasificador desplegado no puede emitir esa clase hasta incorporar muestras reales en futuras versiones.
3. **Sesgo de dispositivo EXIF (`2311DRK48G`) y diferencias entre municipios:** al auditar los metadatos EXIF del dataset, **263 de las 264 imágenes `Healthy` (99.6 %)** provienen de un único modelo de teléfono (`2311DRK48G`; solo 1 proviene de `Redmi Note 13 Pro+ 5G`), mientras que `mancha_visible` se reparte entre varios dispositivos (`2311DRK48G`: 939, `Redmi Note 13 Pro+ 5G`: 423, `RKY-LX3`: 364, `23100RN82L`: 102, sin EXIF: 5). Además, en `test`, `Trujillo/F10` proviene íntegramente de `Android_aplication` (120 imágenes, todas `mancha_visible`), y `Roldanillo` apenas cuenta con 4 muestras de `hoja_sana` en `train` (`Roldanillo/F02`).
4. **Fechas de captura compartidas entre fincas:** aunque la partición separa estrictamente las fincas (`0` fincas compartidas), algunas campañas de captura coinciden en fecha entre fincas distintas de `train` y `test` (`2026-04-09`, `2026-04-10`, `2026-06-10`).
5. **Ámbito geográfico y fenológico:** todas las imágenes pertenecen a tres municipios de Colombia; su desempeño en huertos peruanos (p. ej., Ica o La Libertad) debe validarse localmente antes de uso operativo.
