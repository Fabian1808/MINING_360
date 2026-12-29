# 16 · Fase 5 — Módulos dedicados por gerencia

## Objetivo

Quinta fase del plan maestro: exponer **diez módulos de gestión** conectados a
las tablas operativas ya sembradas, con indicadores, gráficos, tablas, áreas y
datasets propios por gerencia. No se crean tablas ni migraciones nuevas: los
módulos reutilizan la base organizacional (`0005`) y los dominios operativos de
12 meses (`0006`). Todo dato continúa siendo `synthetic_demo` y se rige por la
regla **«Sin datos»**.

## Alcance

| Código | Módulo | Tablas y entidades propias |
| --- | --- | --- |
| `GER-OPS` | Operaciones | `monthly_production`, `operations_installations`, `operations_areas` |
| `GER-MNT` | Mantenimiento | `assets`, `work_orders` |
| `GER-LOG` | Logística | `materials`, `purchase_orders`, `purchase_requests`, `suppliers` |
| `GER-FIN` | Finanzas | `budget_lines`, `monthly_cost` |
| `GER-RRHH` | Recursos Humanos | `headcount_by_gerencia`, `trainings`, `attendance` |
| `GER-SSO` | Seguridad y Salud | `incidents`, `safety_actions` |
| `GER-MA` | Medio Ambiente | `monitoring`, `resources` |
| `GER-TI` | Tecnología | `datasets`, `import_jobs` |
| `GER-PRY` | Proyectos e Ingeniería | `projects`, `milestones`, `contracts` |
| `GER-COM` | Comercial | `shipments`, `sales`, `customers` |

Cada módulo entrega:

- Cabecera con nombre, descripción, misión, titular (`employees`), dotación,
  personal activo y número de áreas.
- Cuatro tarjetas de resumen con valores formateados y pista de contexto.
- KPIs formales del catálogo (`KpiDefinition` / `KpiObservation`), incluidos los
  indicadores sin observación para conservar «Sin datos».
- Al menos dos gráficos (`line`, `bar` o `donut`) construidos con las series
  propias de la gerencia.
- Al menos dos tablas con columnas y filas trazables.
- Áreas de la gerencia y datasets que alimentan el módulo.

## Backend

### Endpoints

| Método | Ruta | Permiso | Respuesta |
| --- | --- | --- | --- |
| GET | `/api/v1/gerencias` | `gerencias:read` | Listado de los 10 módulos con estado, KPI count, headcount, áreas y misión |
| GET | `/api/v1/gerencias/{code}` | `gerencias:read` | Detalle completo del módulo (ficha, resumen, KPIs, gráficos, tablas, áreas y datasets) |

- Código desconocido devuelve `404` con `Módulo de gerencia no encontrado.`
- El estado del módulo es el peor estado entre sus KPIs
  (`crítico > alerta > sin datos > en plan`).
- RBAC: `admin`, `ejecutivo` y `analista` tienen `gerencias:read`;
  `operaciones` recibe `403` en ambos endpoints.

### Implementación

- `backend/app/services/gerencias_service.py`: contexto de solo lectura,
  constructores por gerencia y payloads de listado/detalle.
- `backend/app/api/v1/gerencias.py`: router `/gerencias` con autenticación y
  permiso `gerencias:read`.
- `backend/app/schemas/gerencias.py`: contratos Pydantic del listado, ficha,
  tarjetas, gráficos y tablas.
- `backend/app/core/permissions.py`: permiso `GERENCIAS_READ` asignado a los
  roles analíticos y ejecutivos.

## Frontend

- **`/gerencias` (`GerenciasPage`):** vista general con banner sintético,
  contador de gerencias y estados, y tarjetas enlazadas al detalle de cada
  módulo.
- **`/gerencias/:code` (`GerenciaPage`):** ficha de gerencia con misión,
  titular, dotación, tarjetas de resumen, KPIs, gráficos ECharts, tablas de
  registros, áreas enlazadas al inventario (`/areas/{code}`), enlace al
  organigrama filtrado (`/organization?gerencia={code}`) y trazabilidad de
  datasets.
- **Navegación lateral:** sección desplegable **Gerencias** con **Vista
  general** y los 10 accesos directos, visible solo con `gerencias:read`.
- **Estados:** carga, error con reintento, módulo no encontrado con enlace de
  regreso y «Sin datos» cuando faltan KPIs, series, registros, áreas o datasets.

## Pruebas

- Backend (`backend/tests/test_gerencias.py`): 5 pruebas que cubren permiso
  `gerencias:read`, listado de 10 módulos, datos propios por módulo (4 tarjetas,
  KPIs, ≥2 gráficos, ≥2 tablas, áreas y datasets), tablas específicas por
  gerencia y `404` para código desconocido.
- Frontend:
  - `frontend/src/pages/GerenciasPage.test.tsx`: listado, enlaces, conteo de
    estados, error y reintento.
  - `frontend/src/pages/GerenciaPage.test.tsx`: ficha completa, KPIs, gráficos,
    tablas, áreas, organigrama, datasets, estados vacíos y error con reintento.
- E2E (`frontend/e2e/mining360.e2e.ts`): listado de 10 gerencias, navegación
  lateral, detalle de Operaciones y bloqueo de `/gerencias` para el rol
  Operaciones.

## Limitaciones

- Los módulos son de solo lectura: no crean ni editan registros operativos.
- Las series y registros siguen siendo sintéticos y determinísticos; no hay
  integración con ERP, SCADA ni sensores reales.
- El detalle de cada gerencia reutiliza los datos de corte de la unidad; no
  incorpora filtros de período propios por módulo.
