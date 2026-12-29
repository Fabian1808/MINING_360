# 14 · Evolución del Centro de Control 360

## Objetivo

Tercera fase del plan maestro: convertir el panel ejecutivo en un **Centro de
Control 360** con filtros de período, comparación contra un período anterior,
curvas de tendencia de 12 meses, indicadores de producción diaria y mensual y
un resumen por gerencia. Todo dato continúa siendo `synthetic_demo` y se rige
por la regla **«Sin datos»**.

## Backend

### Endpoint

`GET /api/v1/executive/control-center` (permiso `executive:read`, JWT
obligatorio).

| Parámetro | Formato | Comportamiento |
| --- | --- | --- |
| `start` | `YYYY-MM` | Mes inicial del período seleccionado. Por defecto, último mes disponible (dic 2026) |
| `end` | `YYYY-MM` | Mes final del período seleccionado. Por defecto, igual a `start` |
| `compare_start` | `YYYY-MM` | Inicio del período de comparación. Si se omite junto con `compare_end`, se calcula automáticamente el bloque inmediatamente anterior de igual duración |
| `compare_end` | `YYYY-MM` | Fin del período de comparación |

Validaciones: formato `YYYY-MM`, rango dentro de los 12 meses disponibles
(`2026-01` a `2026-12`), `start <= end` y `compare_start <= compare_end`; los
errores devuelven `422`.

### Respuesta

- `filters`: meses disponibles (`Ene 2026` … `Dic 2026 · corte 27/12`), selección
  actual y comparación efectiva.
- `period` y `comparison`: etiquetas, fechas de inicio/fin, meses incluidos y
  `available`/`reason` cuando el período anterior queda fuera del histórico
  (p. ej. enero 2026 compara contra diciembre 2025 → **«Sin datos»**).
- `cards` (8 indicadores comparados): producción diaria (t/d), toneladas
  extraídas, toneladas procesadas, recuperación de cobre, energía específica,
  agua específica, personal activo y accidentes con tiempo perdido. Cada tarjeta
  incluye valor actual, valor anterior, delta absoluto/porcentual, dirección
  (`higher`/`lower` es mejor) y estado `mejora`, `deterioro`, `sin_cambio` o
  `sin_datos`.
- `trends`: 9 curvas mensuales de 12 meses (producción t/d, extraídas,
  procesadas, recuperación, energía, agua, personal activo, accidentes con
  tiempo perdido e incidentes totales).
- `daily_production`: serie diaria del período seleccionado (extracción,
  procesado, ley, recuperación, concentrado, energía, agua y costo unitario).
- `monthly_production`: agregado mensual de 12 meses con días, producción,
  recuperación, intensidades, personal activo y accidentabilidad.
- `management_summary`: resumen por gerencia (11 filas) con headcount, activos,
  ausentismo, horas extra, altas, bajas, incidentes, accidentes con tiempo
  perdido y acciones SSOMA abiertas. Los incidentes y acciones se asignan por la
  gerencia del área.

### Cálculos y datos

- Producción y consumos provienen de `analytics.production_daily` (361 días).
- Personal activo proviene de `hr.headcount_snapshots` (último corte del rango).
- Ausentismo y horas extra se agregan por gerencia; la tasa de accidentes con
  tiempo perdido usa horas trabajadas de `hr.attendance_metrics` por millón de
  horas.
- **Accidentabilidad 12 meses:** la semilla incorpora 16 incidentes HSE
  sintéticos (`HSE-2026-001` a `013` y los base `041` a `043`), con 2 accidentes
  con tiempo perdido (agosto y octubre) y los 3 incidentes de diciembre. La
  historia se regenera de forma determinística y el backfill idempotente
  (`ensure_operational_data`) actualiza bases existentes.

## Frontend

Nueva sección `ControlCenterSection` integrada en el Centro de Control
(`ExecutivePage`):

- Filtros **Periodo desde / hasta** y **Comparación desde / hasta** con
  autocompletado del período anterior al cambiar el rango.
- 8 tarjetas comparadas con estado visual (mejora/deterioro/sin cambio/sin
  datos), delta porcentual y valor del período anterior.
- **Tendencia de 12 meses** en ECharts con selector de los 9 indicadores.
- **Producción diaria del periodo** en ECharts (extraído vs. procesado).
- Tabla **Producción mensual** de 12 meses y tabla **Resumen por gerencia**.
- Aviso explícito cuando no hay período comparable; ningún valor faltante se
  rellena con cero.

## Pruebas

- Backend: `backend/tests/test_control_center.py` (período por defecto y
  comparación anterior, rango ago–oct con comparación automática may–jul,
  comparación personalizada, enero sin período comparable, validaciones 422 y
  401). Se actualizaron semilla y pruebas de áreas/incidentes.
- Frontend: `frontend/src/components/ControlCenterSection.test.tsx` (render de
  tarjetas, tablas, gráficos, cambio de filtros y estado sin comparación) y
  `ExecutivePage.test.tsx`.
- E2E: `frontend/e2e/mining360.e2e.ts` valida filtros, cambio de rango,
  comparación automática, selector de tendencia y resumen por gerencia.

## Limitaciones

- Las series siguen siendo sintéticas y determinísticas; no integran datos
  reales de SCADA, ERP ni sensores.
- El filtro aplica al bloque Centro de Control 360; los portafolios de
  presupuesto y proyectos del panel ejecutivo conservan su corte estático de
  demostración.
- La comparación de períodos solo puede usar meses dentro del histórico
  disponible; fuera de ese rango se muestra «Sin datos».
