# 13 · Datos operativos de 12 meses y entidades operativas

## Objetivo

Segunda fase del plan maestro: dejar de mostrar un corte único de diciembre y
construir una **historia operativa sintética y coherente de 12 meses** (enero a
diciembre de 2026) para **MINERA ANDES 360 S.A.C. / Unidad Minera Andes 360
(sintética)**, junto con las entidades operativas que conectan la cadena de
valor: mantenimiento, logística, comercial, HSE, RRHH, proyectos y gobierno de
datos. Todo registro conserva clasificación `synthetic_demo` y se etiqueta como
**«Dato sintético de demostración»**; la regla **«Sin datos»** no se altera.

## Modelo de datos (migración `0006_operational_domains`)

Migración aditiva sobre `0005_org_gerencias_employees`; crea los esquemas
`commercial` y `hr` y 15 tablas nuevas. Todas referencian opcionalmente
`governance.datasets` y áreas/activos/materiales/proyectos existentes por FK.

| Esquema | Tabla | Entidad ORM | Contenido |
| --- | --- | --- | --- |
| `analytics` | `production_daily` | `ProductionDaily` | 361 días (1 ene–27 dic 2026): movimiento mina, procesado, ley, recuperación, concentrado, cobre fino, energía, agua y costo unitario |
| `maintenance` | `work_orders` | `WorkOrder` | 28 órdenes preventivas, correctivas e inspecciones sobre activos críticos |
| `supply_chain` | `suppliers` | `Supplier` | 8 proveedores con categoría, evaluación, criticidad y estado |
| `supply_chain` | `purchase_requests` | `PurchaseRequest` | 16 solicitudes de materiales vinculadas a áreas y materiales |
| `supply_chain` | `purchase_orders` | `PurchaseOrder` | 12 órdenes emitidas a proveedores desde solicitudes |
| `commercial` | `customers` | `Customer` | 5 clientes de concentrado (fundiciones, refinerías y traders) |
| `commercial` | `shipments` | `Shipment` | 12 despachos con toneladas secas, ley, humedad, puerto y estado |
| `commercial` | `sales` | `Sale` | 12 facturas de venta con ingreso y estado de cobro |
| `hse` | `environmental_monitoring` | `EnvironmentalMonitoring` | 36 monitoreos (agua, aire, ruido; 3 estaciones × 12 meses) |
| `hse` | `resource_consumption` | `ResourceConsumption` | 60 registros mensuales (energía, agua, diésel, residuos, emisiones) |
| `hse` | `safety_actions` | `SafetyAction` | 16 acciones SSOMA (capacitaciones, inspecciones, correctivas, simulacros) |
| `hr` | `headcount_snapshots` | `HeadcountSnapshot` | 132 cortes mensuales por gerencia (11 gerencias × 12 meses) |
| `hr` | `trainings` | `Training` | 12 capacitaciones por gerencia con horas y participación |
| `hr` | `attendance_metrics` | `AttendanceMetric` | 132 registros mensuales de asistencia, ausentismo y horas extra |
| `projects` | `milestones` | `Milestone` | 12 hitos de 4 proyectos con peso, avance y estado |
| `governance` | `import_jobs` | `ImportJob` | 4 importaciones históricas con filas cargadas/duplicadas/rechazadas |

## Generación determinística y coherencia

- **KPI histórico:** `backend/app/seed/content_history.py` toma los 33 KPI con
  valor ancla de `content_business.py`, mantiene diciembre en el valor de corte y
  deriva los 11 meses previos con factores operativos estacionales y ruido
  determinístico por semilla. Resultado: **33 KPI × 12 meses = 396
  observaciones** `KpiObservation` (dataset original de cada KPI, todos
  `synthetic_demo`). Los 2 KPI sin observación (`EXEC-INV`, `EXEC-PRODPROD`)
  siguen en **«Sin datos»**.
- **Producción diaria:** 361 filas en `analytics.production_daily` derivadas de
  la serie mensual de planta (procesado, recuperación, ley, energía, agua y
  costo). La cadena física se cumple día a día: `cobre fino = procesado × ley ×
  recuperación` y `concentrado = cobre fino / 0.28`; energía y agua se recalculan
  como `procesado × intensidad`.
- **Resto de dominios:** mantenimiento, logística, comercial, HSE, RRHH,
  proyectos e importaciones se generan alrededor de la misma fecha de corte
  (`DEMO_AS_OF=2026-12-27`), fechas determinísticas y vínculos a catálogos base
  existentes (áreas, activos, materiales, proyectos, gerencias).

## Semilla e idempotencia

- `python -m app.seed.run` (y el arranque Docker) aplica la semilla base y, de
  forma nueva, inserta la historia de 12 meses y las entidades operativas.
- `ensure_operational_data(db)` hace backfill solo si `production_daily` está
  vacía, por lo que bases existentes (Fase 1) reciben los datos sin duplicarse.
- `python -m app.seed.regenerate_demo` **regenera solo** los datos DEMO
  sintéticos (series, entidades operativas y observaciones KPI sintéticas)
  manteniendo catálogos, usuarios, organización, escenarios y auditoría.
  El resultado es determinístico: mismos totales antes y después.

## API

Permiso nuevo **`operations:read`**, asignado a los cuatro roles (`admin`,
`ejecutivo`, `analista`, `operaciones`).

| Método | Ruta | Respuesta |
| --- | --- | --- |
| `GET` | `/api/v1/operations/overview` | Resumen agregado, producción mensual, órdenes de trabajo, logística, comercial, HSE, RRHH, proyectos e importaciones |
| `GET` | `/api/v1/operations/series?kpi_codes=...&months=12` | Series mensuales de KPI `synthetic_demo` con periodo, valor, meta y dataset |

Ambos endpoints exigen JWT; sin token devuelven `401`. Las series filtran por
clasificación `synthetic_demo` y no mezclan escenarios simulados.

## Frontend

- Ruta `/operations` → **Datos Operativos**, en el menú principal (permiso
  `operations:read`), con carga diferida.
- Banner sintético y 8 tarjetas de resumen: producción de diciembre, procesado
  12 meses, mantenimiento, ingresos por ventas, HSE, personal activo,
  proyectos e importaciones.
- Pestañas: **Resumen** (tendencia ECharts de 12 meses con selector de KPI y
  línea de meta, tabla de cadena operativa mensual), **Mantenimiento**,
  **Logística**, **Comercial**, **HSE y Ambiente**, **RRHH**, **Proyectos** e
  **Importaciones**. Cada tabla tiene estado vacío **«Sin datos»**.
- Tipos en `frontend/src/types.ts`; prueba Vitest en
  `OperationsPage.test.tsx`; E2E Playwright cubre navegación, selector de KPI y
  todas las pestañas.

## Pruebas

- Backend: `backend/tests/test_operations.py` valida coherencia física mensual,
  conteos de entidades, vínculos, filtros de series, trazabilidad
  `synthetic_demo`, regla «Sin datos» e idempotencia de regeneración. Se
  actualizaron `test_auth.py` (permiso `operations:read`) y `test_governance.py`
  (33 → 396 observaciones).
- Frontend: Vitest de la página + permisos; `tsc -b` y `vite build`.
- E2E: flujo completo de Datos Operativos en Playwright.

## Limitaciones

- Todos los datos siguen siendo sintéticos; no provienen de ERP, SCADA ni
  laboratorio real.
- Las importaciones históricas (`ImportJob`) son catálogo de demostración; no
  ejecutan pipelines reales ni reemplazan el módulo ETL.
- La producción diaria no incorpora paradas no planificadas ni variabilidad
  geológica compleja; es una serie determinística de demostración.
- El histórico de KPI se ancla a diciembre y extrapola hacia atrás; al cambiar
  `DEMO_AS_OF` debe regenerarse con `app.seed.regenerate_demo`.
