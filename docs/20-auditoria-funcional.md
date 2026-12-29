# Auditoría funcional previa a la demo

## Hallazgos

| Área | Estado |
| --- | --- |
| Compilación frontend | TypeScript y Vite completados |
| Mapa | Se añadió un mapa isométrico seleccionable cuando WebGL no está disponible |
| Pruebas del mapa | La prueba anterior esperaba el aviso de WebGL. Se adaptó al mapa alternativo |
| Rendimiento | Vite advierte que los paquetes de gráficos y gemelo superan 500 kB |
| Datos | La demo usa datos sintéticos identificados |
| Integraciones | Graph, SAP, GIS y CAD/BIM permanecen como contratos sin conexión |
| ETL | Los datos importados todavía no alimentan las series KPI |
| Notificaciones | Lectura local durante la sesión del navegador |
| Despliegue | Existe configuración Render y Neon. No hay URL pública confirmada |
| Backend y E2E | Pendientes de verificación en un entorno dedicado |

## Criterios para publicar

- Confirmar las pruebas frontend tras los cambios del mapa.
- Verificar API y persistencia con PostgreSQL/PostGIS dedicado.
- Comprobar el visor en un navegador real con WebGL y en su alternativa isométrica.
- Desplegar en planes gratuitos y comprobar la URL pública.

La compilación por sí sola no confirma que el visor WebGL se dibuje correctamente en el dispositivo del usuario.
