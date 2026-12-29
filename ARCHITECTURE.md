# Arquitectura

MINING 360 combina una SPA React y TypeScript con una API FastAPI, SQLAlchemy y PostgreSQL/PostGIS. Three.js y React Three Fiber renderizan el gemelo digital. ECharts presenta las series.

En desarrollo, Vite sirve la interfaz y redirige las solicitudes a la API. En Docker, nginx sirve los archivos estáticos y actúa como proxy de la API. Alembic administra las migraciones y la semilla genera datos sintéticos determinísticos.

El flujo ETL valida archivos CSV, JSON o la primera hoja de XLSX y guarda las filas aceptadas en el catálogo de gobernanza. Los adaptadores empresariales son contratos sin conexión. La ingesta todavía no alimenta las series KPI.

El detalle histórico está en [arquitectura](docs/02-arquitectura.md) y [Centro de Datos](docs/18-centro-datos-integraciones.md).
