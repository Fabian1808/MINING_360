# 06 · Gobernanza de datos

## Principio rector

> Ningún indicador se presenta como dato real de una empresa si no proviene de un dataset clasificado como `public_real` o `authorized_business` con fuente verificable. En Fase 1 todo dato de negocio es `synthetic_demo` y así se etiqueta en la interfaz, en la API y en el catálogo.

La vista `/governance` y el endpoint `GET /api/v1/governance/overview` exponen el estado real del catálogo.

## Resumen del catálogo (semilla Fase 1)

| Indicador | Valor |
| --- | ---: |
| Fuentes registradas | 7 |
| Datasets catalogados | 7 |
| Datasets públicos reales | 0 |
| Datasets empresariales autorizados | 0 |
| Datasets sintéticos de demostración | 7 |
| Escenarios simulados | 0 |
| Observaciones de KPI respaldadas | 33 |

## Fuentes

| Código | Fuente | Estado del conector | Datasets |
| --- | --- | --- | ---: |
| `SRC-INEI` | Instituto Nacional de Estadística e Informática (INEI) | `registered` | 0 |
| `SRC-INGEMMET` | Instituto Geológico, Minero y Metalúrgico (INGEMMET) | `registered` | 0 |
| `SRC-MINEM` | Ministerio de Energía y Minas (MINEM) | `registered` | 0 |
| `SRC-OEFA` | Organismo de Evaluación y Fiscalización Ambiental (OEFA) | `registered` | 0 |
| `SRC-PNDA` | Plataforma Nacional de Datos Abiertos | `registered` | 0 |
| `SRC-SENACE` | Servicio Nacional de Certificación Ambiental para las Inversiones Sostenibles (SENACE) | `registered` | 0 |
| `SRC-DEMO` | Generador de datos sintéticos MINING 360 (`internal_seed`) | `internal_seed` | 7 |

Las seis fuentes oficiales están registradas con institución, URL, licencia y notas de acceso, pero **no tienen conector ETL ni datos cargados**. Sus notas indican que el conector está planificado para la Fase 7. La UI las muestra como «Fuente oficial» y «Registrado · sin conector ETL» para evitar cualquier ambigüedad.

## Datasets sintéticos

Todos tienen clasificación `synthetic_demo`, etiqueta «Dato sintético de demostración», institución «MINING 360 (datos sintéticos de demostración)», período diciembre 2026 y nota de calidad que declara que no representan una operación real.

| Código | Nombre | Observaciones |
| --- | --- | ---: |
| `DS-DEMO-OPS-2026-12` | Operación mina y planta — diciembre 2026 (sintético) | 13 |
| `DS-DEMO-LOG-2026-12` | Logística, inventarios y contratos — diciembre 2026 (sintético) | 5 |
| `DS-DEMO-MNT-2026-12` | Mantenimiento y activos — diciembre 2026 (sintético) | 4 |
| `DS-DEMO-HSE-2026-12` | SSOMA y ambiente — diciembre 2026 (sintético) | 4 |
| `DS-DEMO-FIN-2026-12` | Presupuesto y costos — diciembre 2026 (sintético) | 3 |
| `DS-DEMO-CORP-2026-12` | Riesgos corporativos y servicios TI — diciembre 2026 (sintético) | 2 |
| `DS-DEMO-PRY-2026-12` | Portafolio de proyectos — diciembre 2026 (sintético) | 2 |
| **Total** | | **33** |

Cada dataset documenta: código, nombre, descripción, institución, URL de fuente (si aplica), fecha de publicación, fecha de descarga, período cubierto, transformaciones, nota de calidad, licencia, fuente y conteo de observaciones.

## Trazabilidad en producto

- **Toda observación de KPI** referencia un dataset obligatorio. La API incluye en cada KPI un objeto `dataset` con código, clasificación, etiqueta, institución, fuente, período, calidad y licencia.
- **Activos, materiales, contratos, proyectos, incidentes y líneas de presupuesto** también referencian su dataset.
- **Instalaciones** tienen dataset opcional; su ficha de detalle muestra los datasets de los registros que la alimentan.
- **Centro de Control, detalle de áreas y gemelo digital** muestran la etiqueta «Dato sintético de demostración» junto a los datos.
- **Detalle de área** deduplica los datasets por código y permite rastrear de qué fuente viene cada indicador.
- **Gobierno de Datos** es el catálogo central de fuentes, datasets y notas de política.

## Indicadores sin datos

- Un KPI sin observación (o con `value NULL`) se evalúa como `sin_datos` con motivo «No existe una observación con valor para el periodo de corte.».
- No se rellena con `0`, promedios, metas ni valores de otro período.
- En la UI se muestra «Sin datos», sin badge de dataset y sin porcentaje de cumplimiento.
- En el gemelo digital, las instalaciones sin registros (`INST-BOT-01`, `INST-CAMP-01`, `INST-LAB-01`) muestran estado «Sin datos» y la nota: «No hay indicadores ni registros operativos cargados para esta instalación en el periodo. El panel muestra la entidad y su área responsable; no se inventan valores.».
- Las áreas `GEO-EX` (Exploración), dominios `geology`, `hr_services` y `legal` están sin KPI y se muestran como «Sin indicadores cargados».

## Clasificaciones previstas

| Clasificación | Etiqueta | Estado Fase 1 |
| --- | --- | --- |
| `public_real` | Dato público real | 0 datasets; conectores planificados |
| `authorized_business` | Dato empresarial autorizado | 0 datasets; requiere convenio y carga controlada |
| `synthetic_demo` | Dato sintético de demostración | 7 datasets, 33 observaciones |
| `simulated_scenario` | Escenario simulado | 0 datasets; previsto para planificación |

## Notas de política expuestas por el API

- Los datos públicos reales se incorporarán mediante conectores independientes en la Fase 7.
- Los datos sintéticos se identifican con la etiqueta «Dato sintético de demostración».
- Las cifras de demostración nunca se tratan como presupuesto interno ni como dato oficial de una empresa.
- Las fuentes oficiales registradas no implican datos cargados; el estado del conector lo indica.

## Próximos pasos de gobernanza

1. Implementar el primer conector ETL a un portal público peruano con registro de versión, licencia y fecha de descarga.
2. Añadir validación de esquema y reglas de calidad por dataset (completitud, rangos, frescura).
3. Registrar transformaciones y linaje a nivel de campo/observación.
4. Gestionar permisos por rol y clasificación (público, interno, restringido).
5. Incorporar catálogo de términos de negocio y stewardship por dominio.
