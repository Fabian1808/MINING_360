# 05 · Mapa de procesos y cadena de valor

## Enfoque

La cadena de valor modela la operación de **cobre porfídico a tajo abierto con planta concentradora**, desde la exploración hasta la entrega al cliente. Se expone en `GET /api/v1/processes/value-chain` y se visualiza en `/processes` (acepta `?stage=CODIGO`).

- **14 etapas** ordenadas (`sequence` 1–14).
- **39 flujos entre etapas**: 13 `material`, 13 `finanzas`, 13 `informacion`.
- **8 flujos transversales**: logística, mantenimiento, energía, agua, personal, contratos, finanzas e información.
- Cada etapa declara área responsable, instalación vinculada (cuando existe), entradas, salidas, recursos, procesos, sistemas, dependencias, riesgos y costo impulsor.

## Etapas

| # | Código | Etapa | Área responsable | Instalación |
| ---: | --- | --- | --- | --- |
| 1 | `EXP` | Exploración | `GEO-EX` Exploración Geológica | — |
| 2 | `RES` | Recursos y reservas | `GEO-RS` Estimación de Reservas | — |
| 3 | `PLN` | Planeamiento minero | `MIN-PL` Planeamiento Minero | — |
| 4 | `PER` | Perforación y voladura | `MIN-PV` Perforación y Voladura | `INST-PERF-01` |
| 5 | `CAR` | Carguío y acarreo | `MIN-AC` Acarreo | `INST-ACAR-01` |
| 6 | `TRM` | Transporte de mineral | `MIN-TM` Transporte de Mineral | `INST-ACAR-01` |
| 7 | `CHA` | Chancado | `PLA-CH` Chancado | `INST-CHAN-01` |
| 8 | `MOL` | Molienda | `PLA-MO` Molienda | `INST-PLANTA-01` |
| 9 | `PRO` | Procesamiento metalúrgico | `PLA-FL` Flotación | `INST-PLANTA-01` |
| 10 | `CON` | Concentración y recuperación | `PLA-RM` Recuperación Metalúrgica | `INST-PLANTA-01` |
| 11 | `ALM` | Almacenamiento | `COM-PT` Gestión de Producto Terminado | `INST-DESP-01` |
| 12 | `TRP` | Transporte del producto | `LOG-TR` Transporte | — |
| 13 | `COM` | Comercialización | `COM-COM` Comercialización | — |
| 14 | `ENT` | Entrega al cliente | `COM-CL` Gestión de Clientes | — |

Las 14 etapas tienen área, entradas, salidas, recursos, procesos, sistemas, dependencias y riesgos declarados. Diez etapas enlazan a una instalación existente del gemelo digital; `EXP`, `RES`, `PLN`, `TRP`, `COM` y `ENT` no tienen instalación física en la escena y se muestran sin ese enlace.

## Flujos entre etapas

Cada flujo tiene `flow_type`, etapa origen, etapa destino, etiqueta y descripción. La UI permite filtrar por tipo y resalta los flujos entrantes/salientes de la etapa seleccionada.

| Tipo | Cantidad | Qué transporta |
| --- | ---: | --- |
| `material` | 13 | Mineral, estéril, concentrado, insumos y producto entre etapas |
| `finanzas` | 13 | Presupuesto, costos, compromisos y valor entre etapas |
| `informacion` | 13 | Datos técnicos, reportes, modelos y decisiones entre etapas |
| **Total** | **39** | |

Ejemplo: `CHA → MOL` es un flujo `material` (mineral chancado alimenta la molienda). El detalle completo está en la respuesta del API y en la matriz de flujos de la vista.

## Flujos transversales

| Tipo | Actor | Etiqueta | Descripción |
| --- | --- | --- | --- |
| `logistica` | Logística y Abastecimiento | Materiales, repuestos e insumos | Abastece a todas las etapas |
| `mantenimiento` | Mantenimiento y Confiabilidad | Disponibilidad de activos | Sostiene equipos e instalaciones |
| `energia` | Energía y suministro eléctrico | Electricidad y combustibles | Suministro energético transversal |
| `agua` | Gestión de Agua | Agua fresca y recirculada | Balance hídrico y recirculación |
| `personal` | Personas y Servicios Generales | Turnos, competencias y servicios | Fuerza laboral y servicios |
| `contratos` | Contratos y Proyectos | Servicios críticos y CAPEX | Contratos y proyectos transversales |
| `finanzas` | Finanzas y Control de Gestión | Presupuesto, costos y caja | Control económico transversal |
| `informacion` | Tecnología, Datos y Sistemas | Órdenes, datos e indicadores | Sistemas y gobierno de datos |

## Relaciones con otros módulos

- **Áreas:** las etapas referencian un área; el detalle de área lista sus etapas y la cadena enlaza de vuelta a `/areas/{code}`.
- **Gemelo digital:** las etapas con instalación enlazan a `/digital-twin?installation=CODIGO`; también se puede abrir una etapa en `/processes?stage=CODIGO`.
- **Gobernanza:** los datos usados para monitorear etapas provienen de los datasets sintéticos catalogados.
- **Inventario:** las áreas de proceso (`PLA-CH`, `PLA-MO`, etc.) aparecen dentro de `processing` con sus KPI operativos.

## Interpretación para gestión

- El mapa distingue **flujo físico** (`material`), **flujo financiero** (`finanzas`) y **flujo de información** (`informacion`), cumpliendo el requisito de visualizar los tres flujos.
- Los transversales explican dependencias que no pertenecen a una sola etapa (agua, energía, personas, contratos, mantenimiento, logística, finanzas, información).
- Cada etapa documenta riesgos y costo impulsor para conectar la operación con decisiones de gestión.

## Limitaciones

- El mapa es conceptual/operativo de Fase 1: no calcula balances de masa ni costos por etapa; los campos son cualitativos y provienen de la semilla.
- No hay simulación de escenarios ni cuellos de botella dinámicos.
- Los flujos se muestran como lista/matriz y en el panel de detalle; el diagrama completo está disponible como exploración interactiva por etapa, no como grafo SVG de todos los nodos simultáneamente.
