# Fase 8 · Reportes, notificaciones y documentación

## Entregas

- El Centro de Control exporta la producción mensual del período seleccionado a CSV. Incluye unidades y clasificación del dato. Los valores ausentes quedan vacíos.
- Cada módulo de gerencia permite exportar sus indicadores con período, unidad, valor, meta y estado.
- Las notificaciones del corte ejecutivo se derivan de las desviaciones disponibles. Se pueden marcar individualmente o en conjunto. La lectura se conserva durante la sesión del navegador.
- La documentación de arquitectura, base de datos, módulos, diccionario, API y hoja de ruta se encuentra en los archivos raíz enlazados desde el README.
- Se añadieron pruebas de exportación, notificaciones y selección de archivos incompatibles.

## Límites

Las notificaciones se calculan a partir del corte disponible. No se envían mensajes externos ni se sincroniza la lectura entre dispositivos. La exportación utiliza las filas mensuales recibidas por la vista.

Los roles adicionales del plan maestro eran opcionales y quedan pendientes de definición de alcance. Los adaptadores empresariales continúan sin conexión real.

## Verificación

Vitest completó 80 pruebas en 22 archivos. La compilación TypeScript y Vite finalizó correctamente. Vite advierte que los paquetes de gráficos y gemelo digital superan 500 kB.

La suite del backend recrea la base configurada mediante `TEST_DB_NAME`. Su ejecución queda pendiente de disponer de una instancia PostgreSQL/PostGIS dedicada y descartable.

Ejecutar `npm test` y `npm run build` desde `frontend` con sus dependencias instaladas. La validación integral requiere también la API y la base de datos para las pruebas de extremo a extremo.
