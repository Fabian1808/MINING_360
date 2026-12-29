# 03 · Modelo de datos

## Principios

1. **Código de negocio estable** (`code`) como identificador legible en API y UI; claves primarias UUID internas.
2. **Esquemas PostgreSQL** separan dominios: `organization`, `analytics`, `digital_twin`, `processes`, `governance`, `finance`, `projects`, `supply_chain`, `contracts`, `maintenance`, `hse`, `iam`, `audit`.
3. **Trazabilidad obligatoria:** observaciones de KPI, activos, materiales, contratos, proyectos, incidentes y presupuesto referencian el `dataset` del que provienen.
4. **Nada se inventa:** una observación puede no existir o tener `value = NULL`; el servicio evalúa entonces `sin_datos`.
5. **PostGIS disponible:** `organization.mining_units.boundary` y `digital_twin.installations.geom` usan geometría (SRID 4326); la semilla actual usa coordenadas locales para la escena.

## Inventario de tablas (datos de la semilla)

| Esquema | Tabla | Filas | Propósito |
| --- | --- | ---: | --- |
| `organization` | `companies` | 1 | Empresa tenedora sintética |
| `organization` | `mining_units` | 1 | Unidad minera Andes 360 (sintética) |
| `organization` | `domains` | 13 | Dominios de negocio |
| `organization` | `gerencias` | 11 | Gerencias de primer nivel (organigrama y filtro por ámbito) |
| `organization` | `employees` | 164 | Colaboradores sintéticos con jefatura directa |
| `organization` | `areas` | 185 | Árbol jerárquico de áreas |
| `analytics` | `kpi_definitions` | 35 | 16 KPI ejecutivos + 19 operativos |
| `analytics` | `kpi_observations` | 33 | Observaciones con valor para el corte |
| `governance` | `data_sources` | 7 | 6 portales oficiales + 1 generador sintético |
| `governance` | `datasets` | 7 | Datasets sintéticos de diciembre 2026 |
| `digital_twin` | `layers` | 12 | 7 capas físicas + 5 de insight |
| `digital_twin` | `installations` | 17 | Instalaciones de la escena |
| `digital_twin` | `installation_layers` | — | Relación N:M instalación–capa |
| `processes` | `stages` | 14 | Etapas de la cadena de valor |
| `processes` | `flows` | 47 | 39 entre etapas + 8 transversales |
| `finance` | `budget_lines` | 8 | Líneas OPEX/CAPEX |
| `projects` | `projects` | 4 | Cartera de proyectos |
| `supply_chain` | `materials` | 10 | Materiales e insumos |
| `contracts` | `contracts` | 6 | Contratos con proveedores |
| `maintenance` | `assets` | 8 | Activos y equipos |
| `hse` | `hse_incidents` | 3 | Incidentes HSE |
| `iam` | `users` | 4 | Usuarios demo |
| `audit` | `events` | — | Eventos de auditoría (accesos y acciones) |

> `installation_layers` y `audit.events` no tienen conteo fijo documentado aquí; se consultan en la base.

## Diagrama lógico simplificado

```mermaid
erDiagram
    COMPANIES ||--o{ MINING_UNITS : posee
    DOMAINS ||--o{ AREAS : agrupa
    GERENCIAS ||--o{ AREAS : agrupa
    GERENCIAS ||--o{ EMPLOYEES : adscribe
    EMPLOYEES ||--o{ EMPLOYEES : jefatura
    AREAS ||--o{ AREAS : subareas
    DOMAINS ||--o{ KPI_DEFINITIONS : define
    KPI_DEFINITIONS ||--o{ KPI_OBSERVATIONS : observa
    AREAS ||--o{ KPI_OBSERVATIONS : responsable
    INSTALLATIONS ||--o{ KPI_OBSERVATIONS : mide
    DATA_SOURCES ||--o{ DATASETS : publica
    DATASETS ||--o{ KPI_OBSERVATIONS : respalda
    DATASETS ||--o{ ASSETS : respalda
    DATASETS ||--o{ MATERIALS : respalda
    DATASETS ||--o{ CONTRACTS : respalda
    DATASETS ||--o{ PROJECTS : respalda
    DATASETS ||--o{ HSE_INCIDENTS : respalda
    DATASETS ||--o{ BUDGET_LINES : respalda
    AREAS ||--o{ INSTALLATIONS : ubica
    AREAS ||--o{ ASSETS : posee
    AREAS ||--o{ MATERIALS : gestiona
    AREAS ||--o{ CONTRACTS : administra
    AREAS ||--o{ PROJECTS : ejecuta
    AREAS ||--o{ HSE_INCIDENTS : reporta
    AREAS ||--o{ STAGES : ejecuta
    INSTALLATIONS ||--o{ INSTALLATION_LAYERS : aparece
    LAYERS ||--o{ INSTALLATION_LAYERS : agrupa
    INSTALLATIONS ||--o{ ASSETS : aloja
    STAGES ||--o{ FLOWS : origen
    STAGES ||--o{ FLOWS : destino
    MINING_UNITS ||--o{ BUDGET_LINES : presupuesta
```

*(Las relaciones de `KPI_OBSERVATIONS` y demás entidades de negocio con `areas`/`installations` se detallan abajo; el diagrama es orientativo y no representa todas las claves.)*

## Detalle por módulo

### Organización (`app/models/organization.py`)

- **`Domain`**: `code` como PK textual (`corporate`, `geology`, `mining_ops`, `processing`, `maintenance`, `supply_chain`, `contracts_projects`, `finance`, `hse`, `hr_services`, `technology`, `commercial`, `legal`), nombre, descripción, orden.
- **`Company`**: empresa; relación 1:N con unidades.
- **`MiningUnit`**: código único, método (`open_pit`/`underground`), commodity principal y secundarios (array), país, región, estado, `boundary` POLYGON SRID 4326.
- **`Gerencia`**: 11 gerencias (`GER-GG`, `GER-OPS`, `GER-MNT`, `GER-LOG`, `GER-FIN`, `GER-RRHH`, `GER-SSO`, `GER-MA`, `GER-TI`, `GER-PRY`, `GER-COM`), con nombre, nombre corto, descripción, misión y orden.
- **`Area`**: código único, nombre, `domain_code` FK, `gerencia_code` FK explícita, `parent_id` autorreferente (jerarquía), descripción, `owner_role`, orden. El dominio `hse` se divide en `HSE-*` → Seguridad y Salud y `AMB-*` → Medio Ambiente. El árbol se arma en `org_service`.
- **`Employee`**: `code` estable `EMP-####` único, nombre, cargo, correo sintético único (`@mineraandes360.demo`), gerencia, área, `manager_id` autorreferente, estado (`activo`/`licencia`/`cesado`), centro de trabajo y fecha de ingreso. La semilla genera 164 colaboradores determinísticos en 3 niveles.

### Analítica (`app/models/analytics.py`)

- **`KpiDefinition`**: `code` único, nombre, descripción, dominio, unidad, `assessment_mode` (`higher_is_better`, `lower_is_better`, `absolute_upper`), meta, umbrales de aviso/crítico (ratios o máximos absolutos), `is_executive`, orden.
- **`KpiObservation`**: KPI, área opcional, instalación opcional, `period_label`, `period_start`, `period_end`, `value` (nullable), `target_value`, notas, `dataset_id` obligatorio, `recorded_at`.

#### Reglas de evaluación (`kpi_service.py`)

| Situación | Estado | Motivo |
| --- | --- | --- |
| `value` es `NULL` o no hay observación | `sin_datos` | «No existe una observación con valor para el periodo de corte.» |
| `absolute_upper` (ej. stock bajo mínimo) | `en_plan` si `value ≤ warning_max`; `alerta` si `≤ critical_max`; `critico` si supera | Muestra límites esperado y crítico |
| `higher_is_better` / `lower_is_better` sin meta | `sin_datos` | «El indicador no tiene meta configurada; no se puede evaluar.» |
| Meta cero | `sin_datos` | No se puede calcular relación |
| Ratio ≥ umbral aviso (0.97 por defecto) | `en_plan` | Cumplimiento |
| Ratio ≥ umbral crítico (0.90 por defecto) | `alerta` | Desviación moderada |
| Ratio menor | `critico` | Desviación crítica |

Para `lower_is_better` el ratio es `meta / valor` (holgura). `attainment_pct` solo se calcula cuando hay meta válida.

El estado de un área o dominio es el peor de sus KPI: `critico` > `alerta` > `en_plan` > `sin_datos`. Si no hay KPI, es `sin_datos`.

### Gobierno de datos (`app/models/governance.py`)

- **`DataSource`**: código único, nombre, institución, URL, licencia, notas de acceso, `is_official`, `connector_status` (`registered`, `internal_seed`), `last_verified_at`.
- **`Dataset`**: código único, fuente, nombre, descripción, `classification` (`public_real`, `authorized_business`, `synthetic_demo`, `simulated_scenario`), institución, URL, fechas de publicación/descarga, período cubierto, unidad, transformaciones, nota de calidad, licencia.
- **`DatasetRecord`** (`governance.dataset_records`, migración `0003_etl_dataset_records`): filas normalizadas y validadas que persiste cada ingesta ETL (`POST /api/v1/etl/ingest`): `dataset_id` (FK con `ON DELETE CASCADE`), `row_index`, `period` y `payload` JSONB. El resumen de gobernanza suma estas filas al `observation_count` del dataset. No alimentan KPIs históricos.

En Fase 1 las 6 fuentes oficiales tienen `connector_status=registered` y 0 datasets; `SRC-DEMO` (`internal_seed`) agrupa los 7 datasets `synthetic_demo`. Tras una ingesta ETL válida (conectores `minem_boletin_v1` o `oefa_monitoreo_v1`), la fuente pasa a `active` y el dataset ingerido aparece con su conteo de registros.

### Gemelo digital (`app/models/digital_twin.py`)

- **`Layer`**: código único, nombre, `kind` (`physical`/`insight`), color, descripción, orden.
- **`Installation`**: código único, nombre, descripción, tipo, área, padre opcional, coordenadas locales `local_x/y/z`, `rotation_y`, `scale`, `model_key`, `geom` opcional, `extra` JSONB, dataset opcional.
- **`installation_layers`**: N:M instalación–capa.
- La capa `infraestructura` u otra física define visibilidad; las capas insight alimentan badges.

### Procesos (`app/models/processes.py`)

- **`ProcessStage`**: código único, nombre, `sequence`, área, instalación opcional, `short_description`, listas JSONB (`inputs`, `outputs`, `resources`, `processes`, `systems`, `dependencies`, `risks`) y `cost_driver`.
- **`ProcessFlow`**: etapa origen/destino opcionales (nulos en flujos transversales), `flow_type` (`material`, `finanzas`, `informacion`, o tipos transversales `logistica`, `mantenimiento`, `energia`, `agua`, `personal`, `contratos`, `informacion`, `finanzas`), `actor_name`, `label`, `description`, orden.

### Finanzas, proyectos, suministro, contratos, mantenimiento, HSE

| Entidad | Campos clave | Regla derivada |
| --- | --- | --- |
| `BudgetLine` | unidad, área, año, período, categoría `OPEX`/`CAPEX`, aprobado, comprometido, ejecutado, moneda, dataset | Disponible = aprobado − ejecutado; porcentajes de ejecución/compromiso |
| `Project` | área, estado, presupuesto, costo real, avance planificado/real, fechas, dataset | `SPI = avance real / planificado`; `CPI = costo presupuestado del trabajo realizado / costo real` (según semilla/serializador); varianza en puntos porcentuales |
| `Material` | categoría, unidad, stock, punto de reorden, costo unitario, lead time, criticidad, `is_critical`, área, almacén, dataset | `bajo_minimo` si stock ≤ punto de reorden; cobertura = stock / punto de reorden |
| `Contract` | proveedor, categoría, área, monto, moneda, fechas, estado, dataset | `por_vencer` según días hasta `end_date` respecto a `DEMO_AS_OF`; etiqueta «Vence en N días» / «Vigente por N días» |
| `Asset` | tipo, instalación, área, estado, criticidad, disponibilidad, horas YTD, costo mantenimiento YTD, MTBF, MTTR, dataset | — |
| `HseIncident` | fecha, área, tipo, severidad, descripción, estado, dataset | — |

### Identidad y auditoría (`app/models/iam.py`, `app/models/audit.py`)

- **`User`** (`iam.users`): `email` único (normalizado en minúsculas), `full_name`, `role` (`admin`, `ejecutivo`, `operaciones`, `analista`), `password_hash` (`scrypt$…`), `is_active`, `last_login_at`, `created_at` y `password_changed_at` (migración `0004_user_password_changed_at`). Las cuentas se desactivan en lugar de borrarse para conservar la trazabilidad; `password_changed_at` viaja como claim `pwc` en los tokens y permite rechazar los emitidos antes de un cambio de contraseña.
- **`AuditEvent`** (`audit.events`): `actor_id`/`actor_email`, `action`, `entity_type`, `entity_id`, `details` JSONB y `created_at`. Acciones de usuarios: `user.create`, `user.update`, `user.password_changed` y `user.password_reset`; el bootstrap del administrador registra `bootstrap.admin_created`. `details` nunca contiene contraseñas ni hashes.

## Semilla y datos sintéticos

- `app/seed/content_*.py` contiene el contenido determinista: áreas, negocio, procesos y gemelo digital.
- `seed_all(db)` es idempotente: si los datos base ya existen, no duplica.
- Los datasets `DS-DEMO-*-2026-12` agrupan las 33 observaciones por dominio de negocio:
  OPS 13, LOG 5, MNT 4, HSE 4, FIN 3, CORP 2, PRY 2.
- 35 KPI definidos (16 ejecutivos, 19 operativos); 33 tienen observación con valor. `EXEC-INV` y `EXEC-PRODPROD` no tienen observación y aparecen como `sin_datos`.
- Las observaciones sin valor se representan explícitamente como `NULL` si existieran; en el estado actual no hay filas con `value NULL`: la ausencia de fila es el mecanismo para «sin datos». Los tests verifican `33` observaciones y `33` con valor.

## Restricciones e integridad

- `UniqueConstraint` en códigos de negocio (KPI, áreas, instalaciones, datasets, fuentes, etc.).
- Claves foráneas en todos los vínculos de dominio; `installation_layers` con `ON DELETE CASCADE`.
- Enums almacenados como `VARCHAR` con `CHECK`/validación de aplicación (`native_enum=False`) para facilitar migraciones.
- Fechas y timestamps con zona horaria (`DateTime(timezone=True)`); fechas de negocio como `Date`.

## Migraciones

- Revisión inicial `9ab4c0894b16` crea todos los esquemas, tablas, índices y restricciones.
- `0002_scenarios_approvals` añade `scenarios`, `scenario_kpis` y `change_requests`.
- `0003_etl_dataset_records` añade `governance.dataset_records` con FK a `governance.datasets`.
- `0004_user_password_changed_at` añade `iam.users.password_changed_at` (nullable) para invalidar sesiones tras un cambio o restablecimiento de contraseña.
- `0005_org_gerencias_employees` añade `organization.gerencias`, `organization.areas.gerencia_code` y `organization.employees`, y renombra la identidad demo a MINERA ANDES 360 / Unidad Minera Andes 360.
- `migrations/env.py` toma `get_settings().database_url`; por eso `DATABASE_URL` debe configurarse antes de importar la app en pruebas y contenedores.
- Comandos: `alembic upgrade head`, `alembic downgrade -1`, `alembic current`.
