# 12 · Organigrama y base organizacional (Fase 1 del plan MINING 360)

**Empresa/unidad:** MINERA ANDES 360 S.A.C. / Unidad Minera Andes 360 (sintética), cobre porfídico, tajo abierto + planta concentradora, capacidad de referencia **50 000 t/d**.
**Estado de datos:** todo el organigrama es `synthetic_demo`; nombres, correos y cargos son ficticios.

## Objetivo

Incorporar la estructura organizacional real de referencia (11 gerencias) como base para filtros por ámbito, páginas por gerencia y el gemelo digital jerárquico de las siguientes fases, sin romper tablas, endpoints, permisos ni pruebas existentes.

## Gerencias y mapeo de áreas

| Código | Gerencia | Dominios/áreas asignadas |
| --- | --- | --- |
| `GER-GG` | Gerencia General | `corporate`, `legal` |
| `GER-OPS` | Gerencia de Operaciones | `geology`, `mining_ops`, `processing` |
| `GER-MNT` | Gerencia de Mantenimiento | `maintenance` |
| `GER-LOG` | Gerencia de Logística y Abastecimiento | `supply_chain` |
| `GER-FIN` | Gerencia de Administración y Finanzas | `finance` |
| `GER-RRHH` | Gerencia de Recursos Humanos | `hr_services` (incluye Servicios Generales) |
| `GER-SSO` | Gerencia de Seguridad y Salud Ocupacional | áreas `HSE-*` del dominio `hse` |
| `GER-MA` | Gerencia de Medio Ambiente | áreas `AMB-*` del dominio `hse` |
| `GER-TI` | Gerencia de Tecnología y Transformación Digital | `technology` |
| `GER-PRY` | Gerencia de Proyectos e Ingeniería | `contracts_projects` |
| `GER-COM` | Gerencia Comercial | `commercial` |

Las 185 áreas del inventario quedan vinculadas a una gerencia mediante `Area.gerencia_code` (FK a `organization.gerencias.code`). Los 13 dominios siguen intactos; el dominio `hse` se divide entre Seguridad y Salud Ocupacional y Medio Ambiente.

## Dotación sintética

- **164 colaboradores determinísticos** en 3 niveles: gerente de gerencia, jefaturas/superintendencias y equipos de apoyo.
- Claves estables `EMP-0001`…`EMP-0164`; `manager_id` autorreferente expresa la jefatura directa.
- Estados: 162 activos y 2 fuera de activo (`licencia`/`cesado`, solo en personal sin reportes directos).
- Distribución por gerencia: GG 16, OPS 24, MNT 15, LOG 15, FIN 15, RRHH 13, SSO 11, MA 12, TI 17, PRY 13, COM 13.
- Correos ficticios únicos `@mineraandes360.demo`; fechas de ingreso y centros de trabajo sintéticos.

## Backend

- **Migración `0005_org_gerencias_employees`** (aditiva, `down_revision=0004_user_password_changed_at`): crea `organization.gerencias`, añade `organization.areas.gerencia_code` con FK e índice, crea `organization.employees` con FK a gerencia/área/manager y renombra la identidad demo existente a MINERA ANDES 360 / Unidad Minera Andes 360.
- **Semilla idempotente:** `app/seed/content_org.py` define gerencias, mapeo y generador determinístico; `app/seed/run.py` siembra en bases nuevas y `ensure_org_reference_data` sincroniza bases ya sembradas (renombre, gerencias, asignación de áreas y empleados si faltan).
- **Endpoints** (permiso `organization:read`):
  - `GET /api/v1/organization/org-chart?gerencia_code=GER-...`: resumen por gerencia con headcount, activos, número de áreas y gerente; árbol de nodos `EmployeeNode` con hijos; banner y etiqueta `synthetic_demo`.
  - `GET /api/v1/organization/employees?q=&gerencia_code=&area_code=&status=&limit=&offset=`: listado paginado con búsqueda normalizada (sin acentos) y filtros.
  - `GET /api/v1/organization/employees/{code}`: ficha con jefe directo y subordinados directos.
- **Búsqueda global ampliada:** además de áreas, instalaciones, KPI, activos, proyectos y contratos, encuentra **colaboradores** (`type=employee`, `href=/organization?employee=EMP-####`) y **etapas de proceso** (`type=process`, `href=/processes?stage=...`).
- **RBAC:** `organization:read` añadido a `ALL_PERMISSIONS`; lo tienen admin, ejecutivo, analista y operaciones. Los tests de autenticación listan permisos exactos y fueron actualizados.

## Frontend

- Ruta `/organization` (permiso `organization:read`) y entrada **Organigrama** en el sidebar.
- `OrganizationPage`:
  - cabecera con identidad de unidad y fecha de corte;
  - banner sintético y 4 métricas (colaboradores, activos, gerencias, áreas organizadas);
  - panel lateral de 11 gerencias con headcount y activos, clicable para filtrar y seleccionar al gerente;
  - árbol expandible/contraer todo, búsqueda instantánea por nombre/cargo/código/área/correo/centro de trabajo con expansión automática de coincidencias;
  - ficha del colaborador con estado, cargo, correo, gerencia, área, centro de trabajo, fecha de ingreso, jefe directo y subordinados directos navegables;
  - soporte de enlace profundo `?employee=EMP-####` y sincronización de la URL al seleccionar.
- `GlobalSearch` muestra tipos `Colaborador` y `Proceso` y navega a la ficha o a la etapa.
- Identidad visual y textos actualizados a MINERA ANDES 360; se conserva el tema oscuro industrial (`#FF5500`).

## Pruebas y validación

- **Backend:** `84 passed` (`pytest`), incluida `tests/test_organization.py` (autenticación, 11 gerencias, árbol coherente, filtros, paginación, ficha, rol operaciones) y `tests/test_search.py` (colaboradores y procesos).
- **Frontend:** `56 passed` (Vitest), incluidos `OrganizationPage.test.tsx` (4 pruebas), `permissions.test.ts` y `App.test.tsx`.
- **Build:** `tsc -b` y `vite build` exitosos; chunk `OrganizationPage` separado por lazy loading.
- **E2E:** `9 passed` (Playwright) contra Docker Compose; el flujo nuevo recorre login → Organigrama → búsqueda/ficha → enlace profundo → búsqueda global.
- **Migración real:** aplicada sobre el volumen PostgreSQL existente (`0002→0003→0004→0005`); semilla sincronizó renombre, gerencias, áreas y 164 empleados sin duplicar datos.

## Decisiones técnicas

1. **Gerencia como tabla explícita** en lugar de derivarla solo del dominio: `hse` se divide entre dos gerencias y los filtros futuros por gerencia necesitan un código estable (`GER-*`).
2. **Empleados en tabla propia con `code` estable**, sin reutilizar usuarios IAM: el organigrama es dato operativo sintético, no cuentas de acceso.
3. **Sin dataset adicional:** el organigrama es estructura de referencia; mantener 7 datasets y 33 observaciones conserva las aserciones de gobernanza y la semilla actual.
4. **Migración aditiva + sincronización idempotente:** permite actualizar bases existentes y también crear bases limpias desde cero.
5. **Permiso dedicado `organization:read`:** separa el acceso al organigrama del inventario de áreas y permite reutilizarlo en el Centro de Datos y páginas por gerencia.

## Limitaciones

- Los 164 colaboradores, correos, cargos y fechas son ficticios; no hay integración con planillas/RRHH real.
- El organigrama modela jefatura directa, pero no centros de costo, turnos, contratistas ni posición jerárquica normalizada más allá de 3 niveles.
- No se añadió edición CRUD del organigrama (es estructura de referencia de solo lectura en esta fase).
- La búsqueda global devuelve hasta 5 colaboradores y 5 etapas; no hay búsqueda paginada dentro del buscador global.

## Próximos pasos (plan MINING 360)

1. **Fase 2:** datos operativos de 12 meses y entidades de negocio (órdenes de trabajo, proveedores, órdenes de compra, embarques/ventas, monitoreo ambiental, hitos).
2. **Fase 3:** Centro de Control con series históricas y filtros por gerencia/periodo.
3. **Fase 4:** gemelo digital 3D jerárquico de 4 niveles, filtro por gerencia, colores por estado y soporte GLB.
4. **Fases 5–8:** páginas por gerencia, vista integrada 360, Centro de Datos/integraciones y matriz de roles/documentación final.
