# 17 — Fase 6 · Integración 360 total

## Objetivo

Sexta fase del plan maestro: conectar el **gemelo digital 3D** con el resto de
la plataforma para que la ficha de cada instalación deje de ser una vista
aislada y muestre el responsable real del organigrama, último y próximo
mantenimiento, stock y compras pendientes, etapas de la cadena de valor y
enlaces cruzados hacia **Organigrama**, **Gerencias**, **Procesos** y
**Áreas**.

No se crean tablas, migraciones ni endpoints nuevos. Todos los datos provienen
de los dominios ya sembrados (`organization`, `maintenance`, `supply_chain` y
`processes`) y conservan la clasificación `synthetic_demo` y la regla
**«Sin datos»**.

## Alcance

- **Responsable de la instalación (`employees`):** se busca primero en el área
  de la instalación; si esa área no tiene empleados activos se sube por la
  cadena de áreas padre (`Area.parent_id`) hasta encontrar personal. Se prioriza
  el cargo que coincide con `Area.owner_role`, luego el mayor número de
  reportes directos y el código estable.
- **Titular de la gerencia (`employees`):** se identifica la raíz del
  organigrama de la gerencia de la instalación (`manager_id` nulo).
- **Mantenimiento (`work_orders`):** órdenes del área de la instalación, sus
  áreas ancestro y las áreas de sus subinstalaciones. Devuelve último
  mantenimiento cerrado, próximo mantenimiento programado o abierto, conteo de
  órdenes abiertas, vencidas y total.
- **Stock y compras (`materials`, `purchase_orders`, `purchase_requests`,
  `suppliers`):** materiales del almacén de la instalación o de las áreas
  relacionadas, conteos por estado de stock, órdenes de compra pendientes
  (`emitida`, `aprobada`, `en_transito`) con proveedor, material, monto y
  etiqueta de vencimiento, y solicitudes de compra pendientes.
- **Procesos (`process_stages`):** etapas de la cadena de valor asociadas a la
  instalación o a su área, ordenadas por secuencia.
- **Trazabilidad:** los datasets de mantenimiento, materiales, órdenes y
  solicitudes se agregan a `datasets` de la ficha cuando existen registros.

## Backend

### Contratos ampliados (`backend/app/schemas/digital_twin.py`)

`InstallationDetail` añade los campos aditivos:

| Campo | Tipo | Contenido |
| --- | --- | --- |
| `responsible` | `EmployeeRead \| null` | Responsable resuelto por cadena de áreas |
| `gerencia_manager` | `EmployeeRead \| null` | Titular de la gerencia de la instalación |
| `process_stages` | `list[ProcessStageLink]` | Etapas `code`, `name`, `sequence` |
| `maintenance` | `MaintenanceSummary` | `last_completed`, `next_scheduled`, `open_count`, `overdue_count`, `total_count` |
| `supply` | `SupplySummary` | Totales de materiales y estado, órdenes pendientes y solicitudes |

`WorkOrderRead` y `PurchaseOrderRead` incluyen etiquetas legibles de estado y
tipo, fechas ISO, costo/monto y `expected_label` o `is_overdue` calculados
contra el corte `2026-12-27`.

### Lógica (`backend/app/api/v1/digital_twin.py`)

- `_relevant_area_ids` combina el área de la instalación, sus ancestros y las
  áreas de todas las subinstalaciones del subárbol.
- `_resolve_responsible` recorre `_ancestor_areas` y devuelve `EmployeeRead`
  usando `org_chart_service.employee_read`.
- `_maintenance_summary` separa órdenes cerradas y abiertas; el próximo
  mantenimiento es la orden abierta/programada más cercana al corte.
- `_supply_summary` filtra órdenes pendientes por área relacionada o material
  del almacén y calcula el monto comprometido en USD.
- `backend/app/schemas/processes.py` y `backend/app/api/v1/processes.py`
  añaden `gerencia_code` a `StageRead` para enlazar cada etapa con su gerencia.

No cambia el conteo de la API: **35 rutas y 39 operaciones** bajo `/api/v1`.

## Frontend

- **Panel contextual 3D (`DigitalTwinPage.tsx`):** en la pestaña *Resumen* se
  agregan bloques **Responsable y vínculos**, **Mantenimiento** y **Stock y
  compras**, con estados «Sin datos» explícitos cuando no hay registros.
- **Enlaces 360:** desde la ficha 3D se abre el responsable en
  `/organization?employee=CODE`, el organigrama filtrado en
  `/organization?gerencia=CODE`, el módulo de gerencia en `/gerencias/CODE`
  (solo con `gerencias:read`), el área en `/areas/CODE` y cada etapa en
  `/processes?stage=CODE`.
- **Filtro por URL:** `/digital-twin?gerencia=CODIGO` sincroniza el selector de
  gerencia y la URL; `/organization?gerencia=CODIGO` filtra el organigrama,
  selecciona al titular si no hay `?employee=` y mantiene el parámetro al
  cambiar de gerencia.
- **Bidireccionalidad:**
  - `OrganizationPage` enlaza al área, al gemelo digital filtrado por gerencia
    y al módulo de gerencia (según permiso).
  - `GerenciaPage` enlaza al organigrama filtrado y al gemelo digital filtrado
    por gerencia.
  - `ProcessesPage` enlaza al área, a la instalación en 3D, a la gerencia
    (según permiso), al organigrama de la gerencia y al gemelo digital filtrado.
- **RBAC:** los enlaces a `/gerencias/*` se ocultan si el usuario no tiene
  `gerencias:read` (por ejemplo, rol `operaciones`); los enlaces a organigrama,
  áreas, procesos y gemelo digital respetan los permisos ya existentes.

## Pruebas

- Backend:
  - `test_digital_twin.py`: integración de responsable, titular de gerencia,
    mantenimiento, stock/compras, etapas y dataset logístico; resolución del
    responsable subiendo por la cadena de áreas en `INST-TAJO-01`.
  - `test_processes.py`: `gerencia_code` presente en las 14 etapas.
- Frontend:
  - `DigitalTwinPage.test.tsx`: panel de responsable, mantenimiento, stock,
    compras, enlaces 360 y filtro `?gerencia=`.
  - `OrganizationPage.test.tsx`: filtro y selección por `?gerencia=`, enlace al
    área y al gemelo digital.
  - `GerenciaPage.test.tsx`: enlace a instalaciones 3D de la gerencia.
  - `ProcessesPage.test.tsx`: enlaces a gerencia, organigrama y gemelo digital.
- E2E: nuevo flujo de integración 360 en `mining360.e2e.ts` y aserción del
  enlace 3D en el módulo de gerencia.

Conteo vigente: **102 pruebas backend**, **72 Vitest** y **14 E2E**.

## Limitaciones

- La integración es de solo lectura y se calcula en el momento de la consulta;
  no hay caché ni sincronización en segundo plano.
- Los datos siguen siendo `synthetic_demo`; no existen conectores a ERP, SCADA,
  CMMS ni sensores reales.
- El responsable se aproxima por jerarquía de áreas y cargo; no existe una
  asignación explícita instalación–empleado.
- Las compras pendientes se asocian por área o material del almacén, no por una
  orden de trabajo específica.
