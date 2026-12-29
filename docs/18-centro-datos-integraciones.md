# 18 — Fase 7 · Centro de Datos e integraciones

## Objetivo

Séptima fase del plan maestro: convertir el ETL básico (solo consola/API con
CSV y JSON) en un **Centro de Datos** operativo dentro de la plataforma, con
carga y validación de archivos **Excel/CSV/JSON**, historial de importaciones,
métricas de calidad, detección de duplicados y un catálogo de **adaptadores
stub desacoplados** para Microsoft Graph/Entra ID, SAP, GIS y CAD/BIM.

No se crean tablas ni migraciones nuevas: se reutilizan `governance.import_jobs`,
`governance.datasets`, `governance.dataset_records`, `governance.data_sources`
y `iam.audit_events`. Los cuatro `ImportJob` sintéticos de la semilla se
mantienen y los conjuntos de datos nuevos conservan su clasificación explícita
(`public_real`, `authorized_business` o `synthetic_demo`).

## Alcance

- **Formatos soportados:** CSV, JSON y libro XLSX (primera hoja). El XLSX se
  envía en base64 desde la UI y el backend lo convierte a CSV con la biblioteca
  estándar (`zipfile` + `xml.etree`), sin añadir dependencias ni motores de
  hojas de cálculo. Se soportan celdas de texto compartido, texto en línea,
  booleanos y valores en caché; las fórmulas, estilos, fechas serializadas y
  hojas adicionales se ignoran explícitamente.
- **Calidad antes de publicar:** `POST /etl/validate` devuelve filas totales,
  filas válidas, errores, advertencias, **filas rechazadas**, **filas
  duplicadas**, checksum SHA-256, periodos, commodities, transformaciones e
  incidencias por fila/campo.
- **Duplicados:** los conectores detectan claves compuestas repetidas
  (`periodo + region + producto` en MINEM; `periodo + estacion + parametro` en
  OEFA). Las filas duplicadas se cuentan en `duplicate_rows`, se omiten de la
  ingesta y se informan como incidencia `clave_compuesta`. Las filas con otros
  errores se cuentan en `rejected_rows`. No se imputan valores ausentes.
- **Historial trazable:** cada ingesta exitosa crea un `ImportJob` con código
  secuencial `IMP-YYYY-NNN`, archivo, formato/origen, dataset, filas
  totales/cargadas/duplicadas/rechazadas, responsable, resumen de errores y
  nota de calidad, además del evento de auditoría `etl.ingest`.
- **Resumen del Centro de Datos:** `GET /etl/overview` agrega importaciones
  totales, filas totales/cargadas/duplicadas/rechazadas, tasa de carga,
  importaciones completadas, importaciones con observaciones y última
  importación.
- **Adaptadores stub:** `INTEGRATION_ADAPTERS` describe contrato, categoría,
  protocolo, capacidades, configuración requerida y notas de Microsoft
  Graph/Entra ID, SAP ERP, GIS (GeoJSON/SHP/GPKG) y CAD/BIM (IFC/DXF/GLB).
  Ninguno realiza llamadas salientes ni solicita credenciales.

## Backend

### Endpoints (`backend/app/api/v1/etl.py`)

| Método | Ruta | Permiso | Descripción |
| --- | --- | --- | --- |
| GET | `/api/v1/etl/connectors` | `governance:read` | Conectores ETL registrados y estado de su fuente |
| GET | `/api/v1/etl/adapters` | `governance:read` | Adaptadores stub documentados y nota de alcance |
| GET | `/api/v1/etl/overview` | `governance:read` | Resumen de calidad e historial de importaciones |
| GET | `/api/v1/etl/import-jobs` | `governance:read` | Listado paginado del historial (`limit` 1–200) |
| POST | `/api/v1/etl/validate` | `etl:manage` | Valida CSV/JSON/XLSX y devuelve el reporte de calidad |
| POST | `/api/v1/etl/ingest` | `etl:manage` | Valida, persiste dataset, filas y `ImportJob` |

### Cambios aditivos

- `POST /etl/validate` y `POST /etl/ingest` aceptan `format: "xlsx"` además de
  `csv` y `json`. El reporte incluye `rejected_rows` y `duplicate_rows`.
- `POST /etl/ingest` acepta `file_name` opcional y devuelve `import_job_code`,
  `file_name` y `format`.
- `EtlRunReport.issue_row_counts()` calcula filas rechazadas y duplicadas a
  partir de las incidencias de validación.
- `app/etl/xlsx.py` convierte la primera hoja XLSX a CSV con límites de
  10 000 filas y 80 columnas; rechaza base64 inválido, libros corruptos,
  hojas vacías y cadenas compartidas inexistentes con `422`.
- `app/etl/adapters.py` concentra los adaptadores stub y su nota.

## Frontend

- **Ruta `/data-center` (Centro de Datos):** permiso `governance:read`. Entrada
  propia en la navegación lateral y enlaces desde **Gobierno de Datos** y la
  pestaña ETL de **Gestión Operativa**.
- **Resumen:** seis tarjetas con importaciones, filas cargadas, tasa de carga,
  duplicadas, rechazadas y última importación; los indicadores sin datos
  muestran «Sin datos».
- **Importar archivo:** selector de archivo `.csv`, `.json` o `.xlsx` (detección
  de formato y conector por columnas conocidas), conector MINEM/OEFA,
  clasificación, código/nombre/URL del dataset, botones **Validar archivo** y
  **Validar e ingestar**, y panel de reporte con estados, checksum, periodos e
  incidencias.
- **Historial de importaciones:** tabla con código, archivo, dataset, origen,
  estado, filas cargadas/total, duplicadas, rechazadas, inicio y responsable.
- **Conectores y adaptadores:** lista de conectores ETL con columnas esperadas
  y estado, y catálogo de adaptadores stub con protocolo, configuración
  requerida y notas.
- **RBAC:** los usuarios sin `etl:manage` ven el resumen, historial y catálogo
  en modo solo lectura; el formulario de carga se oculta.

## Datos semilla

- Los 4 `ImportJob` sintéticos (`IMP-2026-001` a `IMP-2026-004`) suman 266 filas
  totales, 261 cargadas, 3 duplicadas y 2 rechazadas (tasa de carga 98.1 %).
- Las fuentes oficiales MINEM/OEFA siguen en estado `registered` hasta recibir
  una ingesta explícita; al ingestarse pasan a `active` con `last_verified_at`.

## Pruebas

- Backend: `test_etl.py` amplía validación de duplicados/rechazados, prueba
  XLSX válido y base64 inválido, resumen/historial/RBAC de `/etl/overview`,
  `/etl/import-jobs` y `/etl/adapters`, y verifica que la ingesta crea
  `ImportJob` y persiste `DatasetRecord` con limpieza final.
- Frontend: `DataCenterPage.test.tsx` cubre resumen, historial, conectores,
  adaptadores, validación/ingesta CSV, modo solo lectura y reintento de error.
- E2E: flujo de Centro de Datos con historial, adaptadores stub y validación de
  archivo CSV; bloqueo por rol `operaciones` en `/data-center`.

Conteo vigente: **105 pruebas backend**, **75 Vitest** y **15 E2E**.

## Limitaciones

- Los adaptadores son **stub** de contrato: no sincronizan Graph/Entra ID, SAP,
  GIS ni CAD/BIM; su conexión real requiere credenciales, consentimiento y
  acuerdos de acceso documentados.
- La conversión XLSX lee solo la primera hoja y no interpreta fórmulas, estilos
  ni fechas serializadas; para archivos complejos se recomienda exportar a CSV.
- La detección de duplicados es por clave compuesta dentro del archivo cargado;
  no reemplaza una conciliación contra series históricas ya persistidas.
- La ingesta no alimenta todavía las series de KPI de los dashboards; los datos
  quedan en el catálogo de gobernanza y en `dataset_records`.
