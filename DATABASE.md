# Base de datos

PostgreSQL/PostGIS almacena las entidades operativas y organizacionales. Las migraciones Alembic evolucionan el esquema de forma incremental.

| Área | Entidades principales |
| --- | --- |
| Organización | Empleados, áreas y gerencias |
| Analítica | Definiciones y observaciones KPI, producción diaria |
| Gemelo | Instalaciones jerárquicas y activos |
| Operaciones | Órdenes de trabajo, compras, ventas y monitoreos |
| Gobernanza | Fuentes, datasets, registros e importaciones |

Las claves de negocio enlazan las vistas. Los datos de demostración se identifican como `synthetic_demo`. Consulta [modelo de datos](docs/03-modelo-datos.md) y [datos operativos](docs/13-datos-operativos-12-meses.md).
