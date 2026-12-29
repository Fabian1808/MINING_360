# API

La documentación interactiva está disponible en `/docs` y el esquema en `/openapi.json` cuando la API está en ejecución.

| Ruta bajo `/api/v1` | Uso |
| --- | --- |
| GET `/executive/overview` | Resumen ejecutivo |
| GET `/executive/control-center` | Períodos, tendencias y producción |
| GET `/digital-twin/scene` | Jerarquía de instalaciones |
| GET `/gerencias` | Catálogo de gerencias |
| GET `/etl/overview` | Resumen de importaciones |
| POST `/etl/validate` | Validación de archivos |
| POST `/etl/ingest` | Registro de un dataset |

La exportación mensual se genera en el navegador a partir de la respuesta del Centro de Control. Los detalles de formatos ETL están en [Centro de Datos](docs/18-centro-datos-integraciones.md).
