# Corpus documental del RAG · Fuentes

> Fecha de acceso y verificación de todas las fuentes: **2026-11-26**.
> Fuente de verdad legible por máquina: [`docs/corpus/manifest.json`](corpus/manifest.json).
> Preparar el corpus (descarga lo que falte y verifica el SHA-256 de todo):
> ```bash
> python -m src.rag.descargar_corpus             # descargar + verificar
> python -m src.rag.descargar_corpus --verificar # solo verificar
> ```

## Verificación realizada
Para cada documento se comprobó la descarga (HTTP 200), la apertura con `pypdf`, el número de páginas y de páginas con texto extraíble
(ninguno requiere OCR) y el SHA-256. Además se buscaron declaraciones de licencia dentro del PDF y, en los repositorios DSpace (INIA Perú, INIA Chile
y AGROSAVIA), se leyeron los metadatos `dc.rights` / `dc.rights.uri` a través de su API.

## Criterio de redistribución
- Se versionan en Git **solo** los PDFs con licencia o permiso de reproducción explícito.
- Si la licencia no está declarada o es contradictoria, el PDF **no se versiona**: se descarga desde la URL oficial y se acepta solo si su SHA-256 coincide
  (lo controla `docs/corpus/.gitignore`).
- Los documentos de entidades públicas sin licencia explícita **no** se consideran de libre redistribución.
- El corpus se usa con fines académicos y no comerciales, lo que es compatible con las licencias CC BY-NC-* de AGROSAVIA. Los PDFs CC BY-NC-ND
  se redistribuyen sin modificar.

## Corpus (12 documentos)

| ID | Documento | Institución · año | Pág. (texto) | Tema | Licencia | En Git |
|---|---|---|---|---|---|---|
| `inia_pe_cosecha_hass_2011` | Técnica adaptada para determinación de momento óptimo de cosecha de palta cv. Hass | INIA Perú · 2011 | 2 (2) | Cosecha | CC BY 4.0 | Sí |
| `agrosavia_enfermedades_antioquia_2024` | Enfermedades en el cultivo del aguacate Hass en Antioquia (cap. VI) | AGROSAVIA · 2024 | 12 (10) | Enfermedades y síntomas | CC BY-NC-SA 4.0 | Sí |
| `agrosavia_enfermedades_cauca_2023` | Estado de las enfermedades que afectan la calidad comercial del aguacate Hass en el Cauca (cap. II) | AGROSAVIA · 2023 | 28 (28) | Enfermedades y calidad del fruto | CC BY-NC-SA 4.0 | Sí |
| `agrosavia_plagas_hass_2021` | Guía para el reconocimiento y manejo de las principales plagas de aguacate cv. Hass en Colombia | AGROSAVIA · 2021 | 136 (124) | Plagas, reconocimiento y monitoreo | CC BY-NC-ND 4.0 | Sí |
| `inia_cl_boletin129_palto_2010` | Cultivo del palto (3.ª ed.), Boletín INIA N.º 129 | INIA Chile · 2010 | 82 (79) | Manejo agronómico | "Permitida su reproducción total o parcial citando la fuente y los autores" | Sí |
| `senasa_monitoreo_palto_2010` | Procedimiento para el monitoreo y prospección de plagas de palto, PRO-SARVF-02 | SENASA Perú · 2010 | 27 (26) | Inspección y monitoreo | No declarada | No (script) |
| `senasa_certificacion_hass_2014` | Certificación fitosanitaria de palta var. Hass destinada a la exportación, PRO-SCV-10 rev. 02 | SENASA Perú · 2014 | 39 (39) | Inspección para exportación | No declarada | No (script) |
| `senasa_stenoma_2019` | Instructivo para el monitoreo preventivo de *Stenoma catenifer*, ITR-SARVF-02 | SENASA Perú · 2019 | 48 (48) | Protocolo de monitoreo | No declarada | No (script) |
| `agrorural_bpa_palto` | Manual técnico de buenas prácticas agrícolas en el cultivo de palto | MINAG/AGRORURAL Perú · ~2010 [PENDIENTE] | 124 (123) | Manejo integral, enfermedades | No declarada | No (script) |
| `agrosavia_mip_stenoma_heilipus_2023` | Manejo integrado de plagas de importancia económica y cuarentenaria del cultivo de aguacate: *Stenoma catenifer*, *Heilipus lauri* y *H. trifasciatus* | AGROSAVIA · 2023 | 122 (116) | Plagas cuarentenarias, monitoreo y muestreo | CC BY-NC-SA 4.0 | Sí |
| `agrosavia_cosecha_poscosecha_2024` | Cosecha, poscosecha y agroindustria del aguacate Hass en Colombia (cap. VII) | AGROSAVIA · 2024 | 16 (15) | Cosecha, poscosecha y exportación | CC BY-NC-SA 4.0 | Sí |
| `inia_pe_cultivo_palto_2012` | Cultivo del palto, Serie Folleto R.I. N.º 5-12 (Pozo Gerardini) | INIA Perú · 2012 | 16 (16) | Manejo general | Contradictoria (repositorio: CC BY-NC-ND 3.0 US; el PDF dice "Prohibida la reproducción total o parcial sin autorización") | No (script) |

Las URLs de descarga, los handles de procedencia y los SHA-256 completos están en `manifest.json`.

### Procedencia (página de registro)
- INIA Perú: https://hdl.handle.net/20.500.12955/1908 · https://hdl.handle.net/20.500.12955/166
- AGROSAVIA: http://hdl.handle.net/20.500.12324/40456 · http://hdl.handle.net/20.500.12324/39497 · http://hdl.handle.net/20.500.12324/36946 ·
  http://hdl.handle.net/20.500.12324/38694 · http://hdl.handle.net/20.500.12324/40457 (añadidos el 2026-11-29)
- INIA Chile: https://hdl.handle.net/20.500.14001/7333
- SENASA: sitio oficial `senasa.gob.pe` (URLs en el manifiesto).
- AGRORURAL: copia en `sioc.minagricultura.gov.co` (Ministerio de Agricultura de Colombia). **URL original peruana [PENDIENTE]**.

## Advertencias y limitaciones
1. **Número de página.** Los capítulos de AGROSAVIA son extractos de libros, así que la página del PDF no coincide con la página impresa
   (Antioquia: impresas 93–103; Cauca: impresas 42–69; cosecha y poscosecha: impresas 104–119). El RAG citará la **página del PDF (base 1)**. Este criterio se documentará en la Fase 3.
2. **Vigencia normativa.** Los procedimientos de SENASA (2010, 2014 y 2019) pueden haber sido actualizados. El de 2019 indica: "Esta versión está
   vigente en tanto esté publicada en la Intranet". El RAG los cita como documentos con fecha y no como norma vigente. **[PENDIENTE: confirmar
   la versión vigente]**
3. **Contexto geográfico.** Cuatro documentos son de Colombia (AGROSAVIA) y Chile (INIA). Son útiles para síntomas y manejo de Hass, pero las condiciones
   agroclimáticas difieren de las de Perú. Las respuestas deben indicar el país de la fuente.
4. **Sanidad, no diagnóstico.** Los documentos de enfermedades describen síntomas y agentes causales. Por la consigna, el sistema **no** atribuye
   etiología ni prescribe tratamientos: estos fragmentos solo respaldan alertas preliminares y recomendaciones de inspección.
5. **Sin FAO.** No se encontró un manual de la FAO sobre palto con licencia abierta verificable.
6. **Disponibilidad.** Si una URL oficial cambia o deja de existir, el script lo reporta como error y no acepta un archivo con otro hash.

## Candidatos evaluados y descartados

| Documento | Motivo |
|---|---|
| "Evaluación de plagas en el cultivo de palto" (diapositivas, Fundo Las Mercedes, Agrokasa; alojado en senasa.gob.pe) | Autoría de una empresa privada, formato de diapositivas y 10 de 44 páginas sin texto extraíble |
| INIA Perú, "Manejo integrado de mosca blanca en el cultivo de palto en Moquegua" (2025, hdl 20.500.12955/2960) | El PDF dice "Todos los derechos reservados. Prohibida la reproducción"; solo 2 páginas |
| INIA Chile, "Principales enfermedades del palto y su manejo" (Torres, 2014, hdl 20.500.14001/4621) | PDF escaneado sin texto extraíble (0 de 4 páginas); requeriría OCR y no tiene licencia en los metadatos |
| SENASICA, "Manual de identificación de las principales plagas del aguacate" v.1 (2018, gob.mx) | Sin licencia declarada; centrado en insectos cuarentenarios de México, no en el manejo de Hass |
| AGROSAVIA, "Manejo fitosanitario del cultivo del aguacate Hass: medidas para la temporada invernal" (hdl 20.500.12324/13508) | Metadatos de licencia y autoría ausentes en la API; no verificado |
| Plegable de cosecha INIA Perú en `inia.gob.pe/wp-content/...` | URL con error 404; se reemplazó por la versión del repositorio (hdl 1908) |

## Ampliación del 2026-11-29 (vigencia)
Búsqueda en las API DSpace de INIA Perú, AGROSAVIA, PromPerú y SENASA (ítems de 2020 en adelante sobre palto/aguacate), con la
misma verificación (descarga, `pypdf`, páginas con texto, `dc.rights.uri`, SHA-256) y medición del solapamiento con el corpus
(fragmentos de 8 palabras compartidos). Se añadieron los dos documentos de AGROSAVIA (2023 y 2024; solapamiento < 1 %).

| Candidato | Decisión |
|---|---|
| PromPerú, "Sesiones de inteligencia: frutas frescas (palta, uva, arándano)", enero 2026 (hdl 20.500.14152/7253) | No añadido por decisión del equipo: datos de mercado, fuera del objetivo de monitoreo e inspección. Acceso abierto sin licencia CC |
| AGROSAVIA, "Identificación y manejo de enfermedades que afectan la calidad comercial del fruto" (2023, hdl 20.500.12324/38691) | 13,7 % de solapamiento con `agrosavia_enfermedades_cauca_2023` (duplicaría la recuperación) |
| AGROSAVIA, "Costos para la producción de aguacate Hass en Antioquia" (2024, hdl 20.500.12324/40458) | Opcional; no añadido (económico, 5 páginas con texto) |
| AGROSAVIA, "Estrategia de manejo integrado de insectos de importancia cuarentenaria" (2026, hdl 20.500.12324/41898) | Lámina de 1 página |
| AGROSAVIA, "Reconocimiento de enfermedades del fruto de aguacate Hass" (2023, hdl 20.500.12324/39546) | Sin PDF en el repositorio |
| INIA Perú, materiales de palto 2020-2021 (hdl 20.500.12955/1267, /1461, /1495) | Son videos (YouTube), sin PDF |

