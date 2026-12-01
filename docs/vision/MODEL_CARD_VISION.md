# Model Card — Clasificador visual preliminar de hojas de palta Hass (Visión)

> Generado a partir de la ejecución reproducible `python -m src.vision.train` sobre GPU (`NVIDIA GeForce RTX 4050 Laptop GPU`) con evaluación en CPU para inferencia portátil.

## 1. Resumen del modelo y uso previsto
- **Tarea:** clasificación binaria visual (`hoja_sana` vs `mancha_visible`) con rechazo determinista y por baja confianza (`no_evaluable`, `es_evaluable=False`) cumpliendo el contrato `src.schemas.HallazgoVisual`.
- **Modelo ganador:** `EfficientNet-B0` (`efficientnet_b0`, transfer learning preentrenado en ImageNet1K con descongelamiento de los últimos 3 bloques convolucionales y cabeza lineal con `Dropout=0.3`).
- **Artefacto de inferencia:** [`src/vision/artifacts/modelo_vision.pt`](../../src/vision/artifacts/modelo_vision.pt) serializado en **CPU** (`map_location="cpu"`, `weights_only=True`) para ejecutarse sin GPU en la demo de Streamlit o cualquier PC.
- **Umbral de confianza y filtro de calidad:** cualquier imagen ilegible, `< 64 px`, relación de aspecto `> 8:1`, brillo medio fuera de `[25, 240]`, contraste `std < 10`, varianza del Laplaciano `< 25`, fracción de follaje verde `< 5 %` (`MIN_GREEN_FRACTION = 0.05`, comprobado con 0 falsos rechazos sobre las 550 imágenes de test donde el mínimo observado fue `10.21 %`) o probabilidad máxima softmax `< 0.55` devuelve `clase="no_evaluable"` y `es_evaluable=False`.
- **Nota de calibración:** las probabilidades softmax **no están calibradas**; en fincas o dispositivos no vistos pueden ocurrir errores con confianza alta, por lo que una predicción positiva nunca sustituye el diagnóstico agronómico.
- **Regla ética obligatoria:** el módulo emite **únicamente una alerta visual preliminar**; no atribuye patógenos específicos ni prescribe fungicidas. Todo hallazgo requiere inspección presencial de un agrónomo.
- **Limitación contractual:** `dano_mecanico` posee **0 muestras** en el dataset de origen y no se predice en esta versión.

## 2. Protocolo de validación y búsqueda de hiperparámetros (sin fuga por finca)
- **Partición externa fija:** 8 fincas en entrenamiento (`1 547` imágenes) vs 3 fincas disjuntas en prueba (`550` imágenes: `Bolivar/F07`, `Roldanillo/F09`, `Trujillo/F10`).
- **Validación interna:** `StratifiedGroupKFold(n_splits=3)` agrupado por `finca_id` ejecutado **exclusivamente dentro de las 8 fincas de entrenamiento**.
- **Criterio de selección:** mayor `Macro-F1` en validación agrupada por finca (desempate por `Recall` de `mancha_visible`).
- **Entrenamiento:** realizado en GPU `NVIDIA GeForce RTX 4050 Laptop GPU` (`cuda`, semilla `42`), función de pérdida `CrossEntropyLoss` ponderada por frecuencia inversa de clase, optimizador `AdamW` y scheduler `CosineAnnealingLR` (8 épocas en CV, 10 épocas en el reentrenamiento final sobre las 8 fincas de `train`).

### Búsqueda de hiperparámetros en CV agrupada (`StratifiedGroupKFold`)
| Modelo | `lr` | `weight_decay` | `dropout` | Bloques descongelados | Accuracy CV | Macro-F1 CV | Recall `mancha_visible` | Recall `hoja_sana` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `MobileNetV3-Large` | 0.0010 | 0.0001 | 0.2 | 2 | 0.9069 | 0.7419 | 0.9778 | 0.4213 |
| `MobileNetV3-Large` | 0.0003 | 0.0001 | 0.2 | 2 | 0.8959 | 0.7202 | 0.9674 | 0.4061 |
| `MobileNetV3-Large` | 0.0003 | 0.0010 | 0.3 | 4 | 0.9037 | 0.7084 | 0.9867 | 0.3350 |
| `EfficientNet-B0` | 0.0010 | 0.0001 | 0.2 | 2 | 0.8597 | 0.7204 | 0.8970 | 0.6041 |
| `EfficientNet-B0` | 0.0003 | 0.0001 | 0.2 | 2 | 0.8526 | 0.7170 | 0.8852 | 0.6294 |
| **`EfficientNet-B0` (elegido)** | **0.0003** | **0.0010** | **0.3** | **3** | **0.8804** | **0.7516** | **0.9170** | **0.6294** |

> Nota sobre baselines tabulares (`GridSearchCV` agrupado): `RGB + LogReg` obtuvo mejor configuración `C=1.0, class_weight=None` (`Macro-F1 CV = 0.4715`), y `MobileNetV3 congelada + LogReg` obtuvo `C=0.01, class_weight='balanced'` (`Macro-F1 CV = 0.7407`).

## 3. Comparativa de resultados (CV agrupada vs Test disjunto)
| Modelo | Conjunto | Accuracy | Macro-F1 | Recall `mancha_visible` | Precision `mancha_visible` | Recall `hoja_sana` | F1 `hoja_sana` | F1 `mancha_visible` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline: clase mayoritaria | CV (8 fincas) | 0.8727 | 0.4660 | 1.0000 | 0.8727 | 0.0000 | 0.0000 | 0.9320 |
| Baseline: RGB + LogReg | CV (8 fincas) | 0.8604 | 0.4715 | 0.9844 | 0.8720 | 0.0102 | 0.0182 | 0.9248 |
| Baseline: MobileNetV3 congelada + LogReg | CV (8 fincas) | 0.8830 | 0.7407 | 0.9304 | 0.9352 | 0.5584 | 0.5486 | 0.9328 |
| MobileNetV3-Large (fine-tuning) | CV (8 fincas) | 0.9069 | 0.7419 | 0.9778 | 0.9205 | 0.4213 | 0.5355 | 0.9483 |
| **EfficientNet-B0 (fine-tuning)** | **CV (8 fincas)** | **0.8804** | **0.7516** | **0.9170** | **0.9443** | **0.6294** | **0.5727** | **0.9305** |
| Baseline: clase mayoritaria | Test (3 fincas) | 0.8782 | 0.4676 | 1.0000 | 0.8782 | 0.0000 | 0.0000 | 0.9351 |
| Baseline: RGB + LogReg | Test (3 fincas) | 0.8782 | 0.4676 | 1.0000 | 0.8782 | 0.0000 | 0.0000 | 0.9351 |
| Baseline: MobileNetV3 congelada + LogReg | Test (3 fincas) | 0.8709 | 0.7693 | 0.8737 | 0.9769 | 0.8507 | 0.6162 | 0.9224 |
| MobileNetV3-Large (fine-tuning) | Test (3 fincas) | 0.8927 | 0.7261 | 0.9524 | 0.9274 | 0.4627 | 0.5124 | 0.9397 |
| **EfficientNet-B0 (fine-tuning, ganador)** | **Test (3 fincas)** | **0.8964** | **0.7860** | **0.9193** | **0.9610** | **0.7313** | **0.6323** | **0.9397** |

![Comparación de modelos](ejemplos/comparacion_modelos.png)

## 4. Matriz de confusión y desglose por finca en test (550 imágenes)
En la evaluación única sobre las 3 fincas intactas de prueba (`EfficientNet-B0`, sin aplicar todavía el filtro de rechazo por umbral `< 0.55` para medir discriminación cruda):

| Real \\ Predicción | `hoja_sana` | `mancha_visible` | Total real |
|---|---:|---:|---:|
| **`hoja_sana`** | **49** (VN) | **18** (FP) | 67 |
| **`mancha_visible`** | **39** (FN) | **444** (VP) | 483 |
| **Total predicho** | 88 | 462 | **550** |

![Matriz de confusión en test](ejemplos/matriz_confusion.png)

### Desempeño por finca y fuente en test
| Finca (`municipio/finca`) | Fuente | Imágenes | Accuracy | Detalle |
|---|---|---:|---:|---|
| `Bolivar/F07` | `conventional_camera` | 286 | **0.9196** | 10 FP (`hoja_sana`→`mancha`), 13 FN (`mancha`→`hoja_sana`) |
| `Roldanillo/F09` | `conventional_camera` | 144 | **0.9236** | 8 FP (de 11 `hoja_sana`), 3 FN |
| `Trujillo/F10` | `Android_aplication` | 120 | **0.8083** | 0 FP (0 `hoja_sana` en esta finca), 23 FN |

Por etapa de severidad en `mancha_visible`: el modelo alcanza **Recall = 0.9536** en etapa `advanced` (`n=302`) frente a **Recall = 0.8190** en etapa `initial` (`n=116`), lo que confirma que los errores se concentran en lesiones incipientes y cambio de dispositivo (`Android_aplication`).

### Intervalos de confianza bootstrap (95 %, 1 000 remuestreos) y control de sesgo EXIF
| Métrica en test (`n=550`) | Estimación puntual | IC 95 % bootstrap |
|---|---:|---|
| `Macro-F1` | 0.7860 | `[0.7321, 0.8332]` |
| `Balanced Accuracy` | 0.8253 | `[0.7721, 0.8767]` |
| `Recall (mancha_visible)` | 0.9193 | `[0.8928, 0.9435]` |
| `Recall (hoja_sana)` | 0.7313 | `[0.6308, 0.8358]` |

- **Evaluación controlada dentro del mismo sensor EXIF (`2311DRK48G`, `n=380` en test):** dado que 263/264 hojas sanas del dataset pertenecen al teléfono `2311DRK48G`, se midió el rendimiento aislado dentro de ese único dispositivo en test para descartar que el modelo dependa del sensor: **Macro-F1 = 0.7780**, **Balanced Accuracy = 0.8082**, **Recall(`mancha_visible`) = 0.8850**, **Recall(`hoja_sana`) = 0.7313**. Esto confirma que el modelo aprende rasgos visuales foliares reales y no solo artefactos de cámara.

## 5. Análisis visual de errores y casos difíciles

### A. Ejemplos bien clasificados
![Ejemplos bien clasificados](ejemplos/bien_clasificadas.png)
- En `hoja_sana` (`Bolivar/F07`, confianza `1.00`), las hojas presentan lámina verde uniforme sin puntos necróticos ni halos cloróticos.
- En `mancha_visible` (`Bolivar/F07` y `Trujillo/F10`, confianza `1.00`), las lesiones marrones o amarillentas están claramente contrastadas sobre la superficie foliar.

### B. Falsos positivos (`hoja_sana` clasificada como `mancha_visible`, 18 casos)
![Falsos positivos](ejemplos/falsos_positivos.png)
- **Causas observadas:**
  1. **Iluminación moteada y reflejos especulares:** sombras proyectadas de ramas vecinas y brillos solares sobre hojas cerosas simulan manchas oscuras o clorosis.
  2. **Fondo texturizado (suelo seco y hojarasca):** en fincas como `Roldanillo/F09`, el fondo de tierra/ramas secas aparece cerca de la hoja; dado que en entrenamiento `Roldanillo` apenas aportó 4 hojas sanas (`Roldanillo/F02`), el modelo asocia parcialmente ese contexto visual con `mancha_visible`.

### C. Falsos negativos (`mancha_visible` clasificada como `hoja_sana`, 39 casos)
![Falsos negativos](ejemplos/falsos_negativos.png)
- **Causas observadas:**
  1. **Lesiones incipientes (`initial`, 21 de 39 FN):** manchas puntuales de `Pecosa_pseudocercospora` muy pequeñas que al redimensionar a `224×224` pierden contraste frente al tejido sano circundante.
  2. **Cambio de dispositivo y ángulo abaxial (`Trujillo/F10`, 23 de 39 FN):** todas las imágenes de `Trujillo/F10` fueron tomadas con `Android_aplication` sujetando con la mano el envés pálido de la hoja; ese cambio de dominio de cámara y perspectiva reduce la sensibilidad frente a manchas tempranas.

### D. Casos difíciles y activación del rechazo `no_evaluable` (`confianza < 0.55`)
![Casos difíciles](ejemplos/casos_dificiles.png)
- En el conjunto de prueba, **3 imágenes** obtuvieron confianza softmax inferior al umbral `0.55` (mínimo `0.5068`, mediana global `0.9922`), y varias otras quedaron en la banda límite `0.55–0.56`.
- Corresponden a hojas en el envés con moteado muy tenue (`Trujillo/F10`, conf. `0.51` y `0.54`), lesiones mixtas acompañadas de residuos/telaraña (`Bolivar/F07`, `mixed`, conf. `0.54`) o reflejos intensos.
- En producción (`src/vision/predict.py`), los casos `< 0.55` son interceptados y devuelven `clase="no_evaluable"` (`es_evaluable=False`), evitando emitir alertas engañosas al productor.
