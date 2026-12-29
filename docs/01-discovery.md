# 01 · Discovery y alcance de la Fase 1

## Contexto y problema

Una operación minera de cobre porfídico a tajo abierto con planta concentradora genera información dispersa entre áreas: producción, mantenimiento, logística, finanzas, contratos, proyectos, SSOMA y comercialización. Sin una capa común de indicadores y trazabilidad, la dirección no puede distinguir un dato faltante de un dato en cero, ni conectar una desviación operativa con su impacto financiero y de información.

MINING 360 propone una plataforma web de **inteligencia minera y gemelo digital** que integra:

- **Flujo físico:** exploración → mina → chancado → molienda → flotación → concentrado → despacho.
- **Flujo financiero:** presupuesto CAPEX/OPEX, costos, proyectos y contratos.
- **Flujo de información:** etapas, sistemas, responsables, indicadores y datasets.

## Alcance de la Fase 1

La Fase 1 entrega una primera iteración funcional de extremo a extremo con datos **sintéticos de demostración**:

1. Autenticación con JWT y cuatro roles demo.
2. Centro de Control Ejecutivo con 16 KPI, alertas, presupuesto, proyectos, materiales críticos y contratos por vencer.
3. Inventario jerárquico de 13 dominios y 185 áreas, con detalle trazable por área; organigrama de 11 gerencias y 164 colaboradores sintéticos.
4. Gemelo digital 3D interactivo de la unidad minera con 17 instalaciones y 12 capas.
5. Cadena de valor de 14 etapas, 39 flujos entre etapas y 8 flujos transversales.
6. Gobierno de datos: catálogo de fuentes, datasets, clasificación y notas de calidad.
7. API REST documentada, base PostgreSQL/PostGIS con migraciones Alembic, semilla idempotente y stack Docker Compose.
8. Pruebas automatizadas en backend, frontend y E2E.

## Unidad minera de referencia

| Atributo | Valor |
| --- | --- |
| Nombre | Unidad Minera Andes 360 (sintética) |
| Código | `UMA-ANDES-360` |
| Producto | Cobre (`cobre`) |
| Método | Tajo abierto (`open_pit`) + planta concentradora |
| País / región | Perú / Región de demostración |
| Estado | `operacion_demo` |
| Fecha de corte | `DEMO_AS_OF=2026-12-27` (período Dic 2026 · corte 27/12) |
| Clasificación de datos | `synthetic_demo` |

La unidad es ficticia. El generador de datos sintéticos produce valores deterministas y cada observación queda vinculada a un dataset catalogado.

## Modos de producto y usuarios

| Modo | Pregunta que responde | Vistas Fase 1 | Rol demo principal |
| --- | --- | --- | --- |
| **Ejecutivo** | ¿Dónde estamos fuera de plan y qué exige decisión? | Centro de Control | Dirección Ejecutiva |
| **Gemelo Digital** | ¿Dónde ocurre físicamente y qué está pasando allí? | Escena 3D + ficha de instalación | Operaciones |
| **Gestión** | ¿Quién es responsable, con qué indicadores, recursos y procesos? | Inventario de áreas, detalle de área, cadena de valor, gobernanza | Administrador / Analista |

Roles disponibles: `ADMIN` (Administrador), `EJECUTIVO` (Dirección Ejecutiva), `OPERACIONES` (Operaciones), `ANALISTA` (Analista). En Fase 1 todos acceden a las mismas vistas autenticadas.

## Requisitos funcionales cubiertos

- Login con correo y contraseña; token guardado en el navegador; cierre de sesión; redirección a login ante 401.
- Semáforo de KPI homogéneo: `en_plan`, `alerta`, `critico`, `sin_datos`, con motivo legible (`status_reason`) y porcentaje de cumplimiento cuando aplica.
- Todo KPI con valor referencia su dataset (`código`, clasificación, institución, calidad, licencia). Los KPI sin observación no muestran dataset ni valor.
- Agregación de estado por dominio y por área usando la peor condición de sus indicadores; áreas sin KPI quedan en `sin_datos`.
- Ficha de área con subáreas, indicadores, presupuesto, instalaciones, activos, materiales, contratos, proyectos, incidentes, etapas y datasets.
- Gemelo digital: 7 capas físicas y 5 de insight, 17 instalaciones con modelo procedural, camiones animados, foco de cámara, selección por clic/lista, etiquetas y ficha con datos o aviso explícito de ausencia de datos.
- Cadena de valor: etapas ordenadas, entradas, salidas, recursos, procesos, sistemas, dependencias, riesgos, costo impulsor, flujos entrantes/salientes y transversales; enlaces a área e instalación.
- Búsqueda global por código, nombre o descripción en áreas, instalaciones, KPI, activos, proyectos y contratos.
- Gobierno de datos: fuentes oficiales registradas sin datos cargados, datasets sintéticos con trazabilidad completa y notas de política.

## Requisitos no funcionales

- Interfaz industrial en modo oscuro: naranja `#FF5500`, gris `#3B3B3B`, negro grafito y blancos/grises; navegación lateral y diseño responsive.
- Honestidad de datos: prohibido presentar datos sintéticos como reales o inventar valores para indicadores sin observación.
- Reproducibilidad: semilla determinista, migraciones versionadas, Docker Compose y pruebas automatizadas.
- Seguridad básica: contraseñas con scrypt y sal aleatoria, JWT HS256, CORS configurable, cabeceras de seguridad en nginx.

## Criterios de aceptación de Fase 1

1. `docker compose up -d --build` deja `db`, `backend` y `frontend` saludables.
2. Login y navegación funcionan contra el frontend en `:5173` usando el proxy `/api`.
3. Centro de Control muestra 16 KPI: 3 en plan, 8 en alerta, 3 críticos y 2 sin datos; 11 alertas.
4. Inventario lista 13 dominios y 185 áreas; tres dominios sin indicadores aparecen como «Sin indicadores cargados».
5. Gemelo Digital muestra 17/17 instalaciones y 12 capas; `INST-CAMP-01` informa que no hay datos y no inventa valores.
6. Gobernanza declara 0 datasets públicos reales y 7 sintéticos; 6 fuentes oficiales sin conector ETL.
7. Pasan las pruebas de backend, frontend y E2E.

## Decisiones de alcance

- **Datos sintéticos primero:** permite construir y probar toda la cadena (modelo, API, UI, 3D) sin depender de licencias o convenios de datos; los conectores reales quedan para la Fase 7.
- **Catálogo de áreas amplio (185):** demuestra jerarquía y cobertura organizacional, aunque solo una parte tenga KPI o registros; las áreas vacías también son información.
- **Gemelo estilizado, no CAD:** prioriza claridad, rendimiento web y vínculo con datos sobre precisión geométrica.
- **Gobernanza visible en producto:** cada señal debe poder rastrearse hasta su dataset y su clasificación.

## Supuestos y limitaciones

- No hay validación con usuarios reales ni datos de una empresa; el discovery se basa en el encargo inicial.
- No hay integración con ERP, SCADA, fleet management ni GIS corporativo.
- La autenticación usa `localStorage` (sin refresh token ni cookies httpOnly) por simplicidad de demo.
- El control de acceso por rol está modelado pero no aplicado a nivel de endpoint en esta fase.
- El stack no incluye CI/CD, monitoreo ni alta disponibilidad.

## Próximos pasos sugeridos

1. Restringir endpoints y vistas por rol con `require_roles`.
2. Añadir carga diferida de Three.js/ECharts para reducir el bundle inicial.
3. Diseñar el conector ETL de una fuente pública peruana (por ejemplo, MINEM) como primer dataset `public_real`.
4. Incorporar escenarios simulados (`simulated_scenario`) para planificación.
5. Definir pipeline CI con pruebas y build de imágenes.
