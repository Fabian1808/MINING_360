# 07 · Informe de Fase 1

**Proyecto:** MINING 360 — Enterprise Mining Intelligence & Digital Twin Platform
**Unidad de demostración:** Unidad Minera Cerro Andino (sintética), cobre porfídico, tajo abierto + planta concentradora
**Fecha de corte de datos:** 2026-12-27 (`DEMO_AS_OF`)
**Estado:** primera iteración funcional completa y verificada

> **Documento histórico de Fase 1.** Limitaciones como «sin RBAC», «sin refresh token» o «sin conectores ETL» fueron superadas en la Fase 2; el estado vigente está en `docs/09-auditoria-final.md` y `docs/10-auditoria-despliegue-web.md`.

## 1. Funcionalidades entregadas

### Backend / API
- Autenticación JWT HS256 con contraseñas scrypt y 4 usuarios demo; endpoints `/auth/login` y `/auth/me`.
- Centro de Control Ejecutivo (`/executive/overview`): 16 KPI ejecutivos, resumen por estado (3 en plan, 8 en alerta, 3 críticos, 2 sin datos), 11 alertas, salud por dominio, presupuesto CAPEX/OPEX (41.2% y 67.5% ejecutado), 4 proyectos con SPI/CPI ponderados (0.937 / 0.94), 2 desviaciones > 5 pp, materiales críticos y contratos por vencer.
- Inventario de 13 dominios y 185 áreas con árbol jerárquico, estado agregado y detalle completo por área (KPI, presupuesto, instalaciones, activos, materiales, contratos, proyectos, incidentes, etapas y datasets).
- Gemelo digital: escena con 12 capas (7 físicas, 5 insight), 17 instalaciones, ficha de instalación con disponibilidad de datos explícita y nota para instalaciones sin datos.
- Cadena de valor: 14 etapas, 39 flujos entre etapas (13 material, 13 finanzas, 13 información) y 8 flujos transversales.
- Gobierno de datos: 7 fuentes (6 oficiales registradas sin datos, 1 generador sintético), 7 datasets `synthetic_demo`, 33 observaciones trazables, notas de política.
- Búsqueda global en áreas, instalaciones, KPI, activos, proyectos y contratos.
- Healthcheck con verificación de base de datos y documentación OpenAPI.

### Frontend
- Login con cuentas demo clicables, mostrar/ocultar contraseña, manejo de errores y sesión persistida.
- Layout industrial oscuro responsive: navegación lateral en escritorio, menú móvil, búsqueda global, usuario/rol y cierre de sesión.
- Centro de Control: banner sintético, tarjetas KPI con estados, gráficos ECharts, alertas, salud de dominios, presupuesto, proyectos, materiales y contratos.
- Inventario de Áreas con árbol jerárquico y filtros; detalle de área con todas las secciones trazables y enlaces cruzados.
- Gemelo Digital 3D con React Three Fiber: tajo a cielo abierto con bancos y rampa, planta concentradora y 16 instalaciones adicionales con modelos procedurales, camiones animados, 12 capas conmutables, insight como badges, etiquetas, selección por clic/lista, foco de cámara y ficha lateral. Fallback accesible sin WebGL.
- Cadena de Valor interactiva por etapas con flujos entrantes/salientes, transversales y enlaces a áreas, instalaciones y gemelo.
- Gobierno de Datos con transparencia de fuentes/datasets y notas de política.
- Página 404 dentro del layout y manejo global de 401.

### Infraestructura y calidad
- Docker Compose con PostgreSQL/PostGIS, backend FastAPI y frontend nginx con proxy `/api/`.
- Migración Alembic inicial, semilla idempotente, entrypoint con espera de base, migraciones, semilla y modo `RUN_TESTS=1`.
- Makefile con atajos de operación, build y pruebas.
- 50 pruebas pytest, 40 pruebas Vitest y 6 pruebas Playwright E2E.

## 2. Archivos principales

| Área | Archivos |
| --- | --- |
| Raíz | `docker-compose.yml`, `Makefile`, `.env.example`, `.gitignore`, `README.md` |
| Backend API | `app/main.py`, `app/api/v1/{auth,executive,areas,digital_twin,processes,governance,search,router}.py`, `app/api/deps.py` |
| Backend dominio | `app/core/{config,security}.py`, `app/models/*.py`, `app/schemas/*.py`, `app/services/{kpi_service,org_service,serializers}.py` |
| Backend datos | `app/seed/{run,content_areas,content_business,content_processes,content_twin}.py`, `migrations/versions/9ab4c0894b16_initial_modular_schema.py` |
| Backend pruebas | `tests/conftest.py`, `tests/test_{auth,executive,areas,digital_twin,processes,governance,search}.py` |
| Backend infra | `backend/Dockerfile`, `backend/entrypoint.sh`, `backend/requirements.txt` |
| Frontend núcleo | `src/main.tsx`, `src/App.tsx`, `src/types.ts`, `src/index.css`, `src/auth/AuthContext.tsx` |
| Frontend páginas | `src/pages/{LoginPage,ExecutivePage,AreasPage,AreaDetailPage,DigitalTwinPage,ProcessesPage,GovernancePage,NotFoundPage}.tsx` |
| Frontend 3D | `src/three/MineScene.tsx`, `src/three/models.tsx`, `src/components/SceneErrorBoundary.tsx` |
| Frontend UI | `src/components/{Layout,GlobalSearch,KpiCard,EChart,ui}.tsx`, `src/hooks/useApi.ts`, `src/lib/{api,format}.ts` |
| Frontend pruebas | `src/**/*.test.{ts,tsx}`, `src/test/{setup.ts,fixtures.ts}`, `e2e/mining360.e2e.ts`, `playwright.config.ts` |
| Frontend infra | `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/vite.config.ts`, `frontend/package.json` |
| Documentación | `docs/01-discovery.md` a `docs/07-informe-fase-1.md` |

## 3. Decisiones técnicas

1. **Datos sintéticos trazables** con fecha de corte fija `DEMO_AS_OF=2026-12-27`: permite construir todo el producto sin datos reales y mantiene pruebas deterministas. Cada registro referencia un dataset clasificado.
2. **«Sin datos» honesto**: ausencia de observación → `sin_datos`, sin rellenar valores; se refleja en KPI, áreas, dominios, instalaciones y UI.
3. **PostgreSQL/PostGIS con esquemas por dominio** y Alembic: separa responsabilidades y prepara el terreno para datos geoespaciales reales.
4. **FastAPI + SQLAlchemy síncrono**: suficiente para el volumen actual, con contratos Pydantic y OpenAPI.
5. **Auth propia** (scrypt + JWT HS256): sin dependencias como passlib; tokens en `localStorage` por simplicidad de demo.
6. **Frontend React 19 + Vite + Tailwind 4**: SPA con rutas protegidas, proxy relativo `/api/v1`, componentes reutilizables y tema industrial oscuro.
7. **R3F con modelos procedurales**: cero assets externos, 17 tipos de instalación, capas físicas/insight, selección y foco de cámara; fallback sin WebGL para accesibilidad.
8. **nginx en el frontend**: sirve estáticos y proxya `/api/` al backend en Compose, evitando CORS y simplificando el despliegue.
9. **Pruebas en tres niveles**: pytest contra base real de prueba, Vitest con mocks y Playwright E2E contra el stack real (incluido el contenedor nginx).
10. **Makefile y `.env.example`**: operación reproducible sin depender de comandos largos.

## 4. Pruebas ejecutadas

| Suite | Comando | Resultado |
| --- | --- | --- |
| Backend | `docker compose exec backend python -m pytest -q` (o `docker run ... python -m pytest -q`) | **50 passed** |
| Frontend | `cd frontend && npm test` | **9 archivos, 40 passed** |
| E2E (Vite local) | `cd frontend && npx playwright test` | **6 passed** |
| E2E (contenedor nginx) | `E2E_BASE_URL=http://127.0.0.1:5173 npx playwright test` | **6 passed** |
| Build frontend | `cd frontend && npm run build` (`tsc -b && vite build`) | **OK** |
| Docker Compose | `docker compose up -d --build` | **db, backend y frontend healthy** |
| Proxy producción | `GET :5173/api/v1/health`, login vía `:5173/api/v1/auth/login`, ruta SPA `/areas/PLA-PRO` | **200 / bearer / 200** |

Cobertura de pruebas backend: autenticación y autorización básica, contrato y valores del ejecutivo, jerarquía y detalle de áreas, escena y detalle del gemelo, cadena de valor, gobernanza, búsqueda y validación de observaciones sin valor.

Cobertura frontend: formato, cliente API (token, 401, errores de red), KpiCard (con y sin datos), login (éxito, error, validación), ejecutivo, gemelo digital (capas, selección, sin datos y fallback WebGL), procesos, gobernanza y rutas protegidas/404.

Cobertura E2E: login real y banner sintético, credenciales inválidas, inventario y detalle de área, gemelo 3D con capas y ficha sin datos/crítica, cadena de valor y gobernanza, 404.

Verificación visual complementaria con Playwright + SwiftShader (capturas en `/tmp/opencode/shots/`) en escritorio 1440×900 y móvil 390×844: login, centro de control, áreas, detalle, procesos, gobernanza, gemelo con 17/17 instalaciones, capas, etiquetas, ficha sin datos y ficha crítica, banner responsive y 404.

## 5. Limitaciones

- **Datos:** 100% sintéticos; no hay conectores reales ni datos públicos; la Fase 7 está planificada.
- **Autorización:** no hay restricción por rol en endpoints/vistas; `require_roles` está disponible pero no aplicado.
- **Gemelo:** escena estilizada con coordenadas locales; no es CAD/BIM ni topografía real; el terreno y modelos son procedurales.
- **Rendimiento:** bundle JS > 500 kB (Three.js + ECharts) sin code splitting; escena 3D cargada en la ruta del gemelo.
- **Seguridad de producción:** sin HTTPS, rate limiting, refresh token, cookies httpOnly ni gestión de secretos; `JWT_SECRET` de desarrollo.
- **Observabilidad:** sin métricas, trazas ni agregación de logs; solo healthchecks de Compose.
- **Procesos:** sin CI/CD ni imagen pública; scripts `docs/` y `scripts/` sin automatizaciones adicionales.
- **Alcance funcional:** sin edición/CRUD de datos desde la UI; la Fase 1 es de solo lectura.
- **Pruebas:** la cobertura no se mide con umbral; E2E requiere Chromium y SwiftShader instalados.

## 6. Próximos pasos

1. Aplicar autorización por rol y ocultar/limitar vistas según rol.
2. Optimizar bundle con carga diferida (`React.lazy`, import dinámico de Three/ECharts).
3. Implementar el primer conector ETL público y el flujo de carga con validaciones de calidad.
4. Añadir escenarios simulados y comparación plan/real.
5. Incorporar CRUD y flujos de aprobación para gestión.
6. Configurar CI (lint, tipos, pruebas, build de imágenes) y observabilidad.
7. Revisar accesibilidad y pruebas de rendimiento en dispositivos de gama baja.
8. Endurecer seguridad: cookies httpOnly/refresh token, HTTPS, secretos gestionados y rate limiting.
