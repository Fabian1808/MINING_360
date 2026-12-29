# 15 · Gemelo digital jerárquico de 4 niveles

## Objetivo

Cuarta fase del plan maestro: activar la jerarquía del gemelo digital para
navegar desde la unidad minera hasta componentes individuales de la planta
concentradora, filtrar por gerencia y representar el estado operativo con
señalización semántica en la escena 3D. Todos los datos siguen siendo
`synthetic_demo` y se rige la regla **«Sin datos»**.

## Jerarquía

| Nivel | Entidad | Ejemplos |
| --- | --- | --- |
| 1 | Unidad minera | `UMA-ANDES-360` · Unidad Minera Andes 360 (sintética) |
| 2 | Instalación principal | `INST-TAJO-01`, `INST-PLANTA-01`, `INST-CAMP-01` (17) |
| 3 | Subinstalación | `INST-CHAN-SEC-01`, `INST-MOL-SAG-01`, `INST-FLOT-01` (6) |
| 4 | Componente / equipo | `INST-FAJA-01`, `INST-MOL-SAG-36-01`, `INST-FILT-PREN-01` (6) |

La columna `Installation.parent_id` y su clave foránea ya existían en el
esquema inicial (`9ab4c0894b16`); la Fase 4 no requiere migración de esquema.
La jerarquía se declara en `backend/app/seed/content_twin.py`
(`INSTALLATION_PARENTS`) y se persiste de forma idempotente con
`ensure_digital_twin_hierarchy`, invocado desde `seed_all` y
`regenerate_demo` en bases existentes.

### Desglose de la planta concentradora

- **Chancado secundario y terciario** (`INST-CHAN-SEC-01`, área `PLA-CH`)
  → **Faja transportadora CV-101** (`INST-FAJA-01`).
- **Molienda SAG** (`INST-MOL-SAG-01`, área `PLA-MO`)
  → **Molino SAG 36'** (`INST-MOL-SAG-36-01`).
- **Molienda de bolas** (`INST-MOL-BOL-01`, área `PLA-MO`)
  → **Molino de bolas 24'** (`INST-MOL-BOL-24-01`).
- **Circuito de flotación** (`INST-FLOT-01`, área `PLA-FL`)
  → **Banco de celdas rougher** (`INST-FLOT-ROU-01`).
- **Espesamiento** (`INST-ESP-01`, área `PLA-ES`)
  → **Espesador de concentrado** (`INST-ESP-CONC-01`).
- **Filtrado** (`INST-FILT-01`, área `PLA-FI`)
  → **Filtro prensa de concentrado** (`INST-FILT-PREN-01`).

Los seis componentes de nivel 4 tienen activos asociados (`FAJA-01`,
`SAG-01`, `BOL-01`, `FLOT-01`, `ESP-02`, `FILT-01`) con dataset
`DS-DEMO-MNT-2026-12` y etiqueta `synthetic_demo`. El estado del activo
`SAG-01` (`en_mantenimiento`) se refleja como desviación moderada cuando la
instalación no tiene KPI propios.

## Backend

### Contratos ampliados

`InstallationSummary` añade:

- `parent_code`: código de la instalación padre (nulo en nivel 2).
- `level`: 2, 3 o 4.
- `gerencia_code` y `gerencia_name`: derivados del área (`Area.gerencia_code`).
- `model_asset_url`: URL opcional de `.glb`/`.gltf`; nula usa el modelo
  procedural Three.js.

`SceneResponse` añade `gerencias` (11 gerencias con `short_name` y
`installation_count`) y `InstallationDetail` añade `breadcrumb` (lista de
`BreadcrumbItem` de nivel 1 a 4) y `children` (hijas directas).

### Endpoints

- `GET /api/v1/digital-twin/scene`: devuelve las 29 instalaciones con nivel,
  padre, gerencia, capas, estado, KPIs y `model_asset_url`.
- `GET /api/v1/digital-twin/installations/{code}`: devuelve la instalación,
  su ruta jerárquica (`breadcrumb`), hijas directas (`children`), KPIs,
  activos, materiales, contratos, proyectos, incidentes y datasets. Una
  instalación con hijas se considera con datos disponibles aunque no tenga
  activos propios.

El estado se calcula con los KPIs del indicador; si no hay KPI con valor, se
usa el peor estado de los activos de la instalación (`fuera_de_servicio` →
crítico, `en_mantenimiento` → alerta, operativo → en plan, sin activos →
sin datos). Nunca se inventan valores.

## Frontend

### Escena 3D

- **Modelos procedurales nuevos** en `frontend/src/three/models.tsx`:
  chancado secundario, faja transportadora, edificio y molino SAG, edificio y
  molino de bolas, circuito y banco de flotación, espesador y tanque, filtro
  prensa y unidad de filtrado. Todos tienen altura y radio de anillo
  registrados en `MODEL_HEIGHT` y `MODEL_RING_RADIUS`.
- **Coloreado semántico:** cada instalación muestra un anillo de estado siempre
  visible (naranja al seleccionar, blanco al pasar el cursor, color del estado
  en reposo) y etiquetas de estado al seleccionar.
- **Arquitectura GLTF:** si `model_asset_url` no es nula, `MineScene` carga el
  modelo con `useGLTF` dentro de `Suspense` y mantiene el modelo procedural como
  fallback. No se incluyen binarios `.glb` en el repositorio.
- **Filtro por capas:** conserva la lógica existente de capas físicas e
  insight; el contador refleja las instalaciones visibles tras los filtros.

### Página `/digital-twin`

- Selector **Filtro por gerencia** con conteo de instalaciones y botón
  **Limpiar filtro**.
- **Migas de pan** `Unidad › Instalación › Subinstalación › Componente` con
  estado, nivel y navegación directa.
- **Lista lateral jerárquica** ordenada por padre → hijos, con sangría por
  nivel y código/nivel en cada fila.
- **Ficha de instalación:** badges de nivel (`Nivel 2..4 de 4`), gerencia,
  padre, bloque **Subinstalaciones** con navegación directa y estado vacío
  «Sin datos» cuando corresponde.

## Pruebas

- Backend (`backend/tests/test_digital_twin.py`): 29 instalaciones,
  distribución 17/6/6 por nivel, jerarquía de la planta, gerencia, estados
  por activo, migas de pan de 1 a 4 niveles, hijas y activos de nivel 4.
  `test_areas.py` actualizado con las nuevas instalaciones del área `PLA-CH`.
- Frontend (`DigitalTwinPage.test.tsx`): filtro por gerencia, conteo,
  navegación con migas de pan, subinstalaciones y ficha de nivel 3/4.
- E2E: flujo de filtro por gerencia y navegación jerárquica de 4 niveles.

## Limitaciones

- Los activos y estados de los nuevos equipos son sintéticos y determinísticos.
- No se han incorporado modelos `.glb`/`.gltf` reales; el campo
  `model_asset_url` queda preparado para sustituirlos sin cambiar la API.
- El filtro de gerencia aplica a la visualización del gemelo; no modifica los
  KPIs ni el alcance de los endpoints de áreas y organigrama.
- Los contratos, proyectos e incidentes de una subinstalación se consultan por
  su área propia; no se agregan automáticamente los del área padre para evitar
  duplicados.
