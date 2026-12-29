import { expect, test, type Page } from '@playwright/test';

const ADMIN = { email: 'admin@mining360.demo', password: 'Mining360!Admin' };

async function loginViaUi(page: Page, credentials = ADMIN) {
  await page.goto('/login');
  await page.getByLabel(/Correo corporativo/i).fill(credentials.email);
  await page.getByLabel(/^Contraseña$/i).fill(credentials.password);
  await page.getByRole('button', { name: /Ingresar a MINING 360/i }).click();
  await expect(page.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeVisible();
}

test.describe('MINING 360 · flujos principales', () => {
  test('login real y centro de control ejecutivo con banner sintético', async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on('console', (message) => {
      if (message.type() === 'error') consoleErrors.push(message.text());
    });
    page.on('pageerror', (error) => consoleErrors.push(String(error)));

    await loginViaUi(page);
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText('Datos sintéticos de demostración').first()).toBeVisible();
    await expect(page.getByTestId('kpi-card-EXEC-PROD')).toBeVisible();
    await expect(page.getByTestId('kpi-card-EXEC-INV')).toContainText('Sin datos');
    await expect(page.getByTestId('kpi-card-EXEC-STOCK')).toContainText('Desviación crítica');
    await expect(page.getByText('Vence en 19 días').first()).toBeVisible();
    await expect(page.getByText('Materiales críticos bajo stock mínimo').first()).toBeVisible();
    expect(consoleErrors).toEqual([]);
  });

  test('credenciales inválidas muestran error y no dejan sesión', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/Correo corporativo/i).fill(ADMIN.email);
    await page.getByLabel(/^Contraseña$/i).fill('clave-incorrecta');
    await page.getByRole('button', { name: /Ingresar a MINING 360/i }).click();
    await expect(page.getByRole('alert')).toContainText(/Credenciales inválidas/i);
    await expect(page).toHaveURL(/\/login$/);
    expect(await page.evaluate(() => localStorage.getItem('mining360.token'))).toBeNull();
  });

  test('navegación a inventario de áreas y detalle trazable de Planta Concentradora', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Inventario de Áreas' }).click();
    await expect(page.getByRole('heading', { name: 'Inventario de Áreas' })).toBeVisible();
    await expect(page.getByText('13 dominios').first()).toBeVisible();
    await expect(page.getByText('185 áreas').first()).toBeVisible();

    await page.goto('/areas/PLA-PRO');
    await expect(page.getByRole('heading', { name: 'Planta Concentradora', level: 1 })).toBeVisible();
    await expect(page.getByText('DS-DEMO-OPS-2026-12').first()).toBeVisible();
    await expect(page.getByText('Dato sintético de demostración').first()).toBeVisible();
    await page.getByRole('link', { name: /Chancado/ }).first().click();
    await expect(page.getByRole('heading', { name: 'Chancado', level: 1 })).toBeVisible();
    await expect(page.getByText('Instalaciones y activos físicos')).toBeVisible();
    await expect(page.getByText('INST-CHAN-01').first()).toBeVisible();
    await expect(page.getByText('KPI-PLA-CHAN').first()).toBeVisible();
  });

  test('gemelo digital 3D: escena, capas, instalación sin datos y selección crítica', async ({ page }) => {
    test.setTimeout(120_000);
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Gemelo Digital 3D' }).click();
    await expect(page.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeVisible();
    await expect(page.getByText(/\/ 29 instalaciones visibles/)).toContainText('29 / 29');
    await expect(page.locator('canvas').first()).toBeVisible();

    await page.getByRole('button', { name: 'Equipos', exact: true }).click();
    await expect(page.getByText(/\/ 29 instalaciones visibles/)).not.toContainText('29 / 29');
    await page.getByRole('button', { name: /Activar todas/ }).click();
    await expect(page.getByText(/\/ 29 instalaciones visibles/)).toContainText('29 / 29');

    await page.goto('/digital-twin?installation=INST-CAMP-01');
    await expect(page.getByRole('heading', { name: 'Campamento' })).toBeVisible();
    await expect(page.getByText(/no se inventan valores/)).toBeVisible();

    await page.goto('/digital-twin?installation=INST-TALLER-01');
    await expect(page.getByRole('heading', { name: 'Taller de mantenimiento' })).toBeVisible();
    await expect(page.getByText('Desviación crítica').first()).toBeVisible();
  });


  test('gemelo digital jerárquico: filtro por gerencia y navegación de 4 niveles', async ({ page }) => {
    test.setTimeout(120_000);
    await loginViaUi(page);
    await page.goto('/digital-twin');
    await expect(page.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeVisible();
    await expect(page.getByText(/\/ 29 instalaciones visibles/)).toContainText('29 / 29');
    await expect(page.getByText(/Jerarquía de 4 niveles/)).toBeVisible();

    await page.getByLabel('Filtro por gerencia').selectOption('GER-OPS');
    await expect(page.getByText(/de 29 instalaciones en el filtro/)).toBeVisible();
    await expect(page.getByRole('button', { name: /Chancado secundario y terciario/ })).toBeVisible();
    await expect(page.getByRole('button', { name: /Campamento/ })).toHaveCount(0);
    await page.getByRole('button', { name: /Limpiar filtro/ }).click();
    await expect(page.getByText(/29 de 29 instalaciones en el filtro/)).toBeVisible();

    await page.goto('/digital-twin?installation=INST-MOL-SAG-01');
    await expect(page.getByRole('heading', { name: 'Molienda SAG' })).toBeVisible();
    await expect(page.getByText('Nivel 3 de 4')).toBeVisible();
    const crumbs = page.getByRole('navigation', { name: /Migas de pan del gemelo digital/ });
    await expect(crumbs).toContainText('Unidad Minera Andes 360 (sintética)');
    await expect(crumbs).toContainText('Planta concentradora');
    await expect(crumbs).toContainText('Molienda SAG');

    await page.getByRole('button', { name: /Molino SAG 36'.*INST-MOL-SAG-36-01.*nivel 4/i }).click();
    await expect(page).toHaveURL(/installation=INST-MOL-SAG-36-01/);
    await expect(page.getByRole('heading', { name: "Molino SAG 36'" })).toBeVisible();
    await expect(page.getByText('Nivel 4 de 4')).toBeVisible();
    await expect(page.getByText('SAG-01').first()).toBeVisible();
    await expect(crumbs).toContainText("Molino SAG 36'");
    await expect(crumbs).toContainText('N4');

    await crumbs.getByRole('button', { name: /Planta concentradora/ }).click();
    await expect(page).toHaveURL(/installation=INST-PLANTA-01/);
    await expect(page.getByRole('heading', { name: 'Planta concentradora' })).toBeVisible();
    await expect(page.getByText('Nivel 2 de 4')).toBeVisible();
    await expect(page.getByText('Subinstalaciones (6)')).toBeVisible();
  });

  test('integración 360: panel 3D con responsable, mantenimiento, compras y enlaces cruzados', async ({ page }) => {
    test.setTimeout(120_000);
    await loginViaUi(page);
    await page.goto('/digital-twin?installation=INST-PLANTA-01');
    await expect(page.getByRole('heading', { name: 'Planta concentradora' })).toBeVisible();
    await expect(page.getByText('Responsable y vínculos')).toBeVisible();
    await expect(page.getByText('Superintendente de Planta Concentradora').first()).toBeVisible();
    await expect(page.getByText('Stock y compras')).toBeVisible();
    await expect(page.getByText('PO-2026-0004').first()).toBeVisible();
    await expect(page.getByRole('link', { name: 'Ver responsable en organigrama' })).toHaveAttribute(
      'href',
      '/organization?employee=EMP-0032',
    );
    await expect(page.getByRole('link', { name: 'Ver organigrama de la gerencia' })).toHaveAttribute(
      'href',
      '/organization?gerencia=GER-OPS',
    );
    await expect(page.getByRole('link', { name: /08 · Molienda/ })).toHaveAttribute(
      'href',
      '/processes?stage=MOL',
    );

    await page.getByRole('link', { name: 'Ver responsable en organigrama' }).click();
    await expect(page).toHaveURL(/\/organization\?employee=EMP-0032$/);
    await expect(page.getByText('Ficha del colaborador')).toBeVisible();
    await page.getByRole('link', { name: 'Instalaciones en 3D' }).click();
    await expect(page).toHaveURL(/\/digital-twin\?gerencia=GER-OPS$/);
    await expect(page.getByLabel('Filtro por gerencia')).toHaveValue('GER-OPS');

    await page.goto('/processes?stage=MOL');
    await expect(page.getByRole('heading', { name: /Molienda/ })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Gerencia: GER-OPS' })).toHaveAttribute(
      'href',
      '/gerencias/GER-OPS',
    );
    await expect(page.getByRole('link', { name: 'Instalaciones en 3D' })).toHaveAttribute(
      'href',
      '/digital-twin?gerencia=GER-OPS',
    );
  });

  test('cadena de valor y gobernanza de datos', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Cadena de Valor' }).click();
    await expect(page.getByRole('heading', { name: 'Cadena de Valor Minera' })).toBeVisible();
    await expect(page.getByText('14 etapas')).toBeVisible();
    await expect(page.getByText('39 flujos entre etapas')).toBeVisible();
    await expect(page.getByText('8 flujos transversales')).toBeVisible();
    await page.goto('/processes?stage=MOL');
    await expect(page.getByRole('heading', { name: /Molienda/ })).toBeVisible();

    await page.getByRole('link', { name: 'Gobierno de Datos' }).click();
    await expect(page.getByRole('heading', { name: 'Gobierno de Datos' })).toBeVisible();
    await expect(page.getByText('0 datasets públicos reales cargados')).toBeVisible();
    await expect(page.getByText('7 datasets sintéticos de demostración')).toBeVisible();
    await expect(page.getByText('Registrado · sin conector ETL').first()).toBeVisible();
  });

  test('centro de datos: historial, adaptadores stub y validación de archivo', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Centro de Datos' }).click();
    await expect(page.getByRole('heading', { name: 'Centro de Datos', level: 1 })).toBeVisible();
    await expect(page.getByText('IMP-2026-004')).toBeVisible();
    await expect(page.getByText('compras_sap_export.csv')).toBeVisible();
    await expect(page.getByText('Microsoft Graph / Entra ID')).toBeVisible();
    await expect(page.getByText('SAP ERP', { exact: true })).toBeVisible();
    await expect(page.getByText('Adaptador stub · sin conexión').first()).toBeVisible();

    await page.getByLabel('Archivo de datos').setInputFiles({
      name: 'minem_e2e.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from(
        'periodo,region,producto,volumen_tmf,unidad,fuente_url\n2026-12,Arequipa,cobre,42150.5,TMF,https://www.gob.pe/minem',
      ),
    });
    await expect(page.getByText('Archivo: minem_e2e.csv')).toBeVisible();
    await page.getByRole('button', { name: 'Validar archivo' }).click();
    await expect(page.getByText('Estado del archivo: Archivo válido')).toBeVisible();
    await expect(page.getByText(/Duplicadas: 0/)).toBeVisible();
  });

  test('rol Operaciones aterriza en áreas, sin módulos ejecutivos y con 403 en gobernanza', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/Correo corporativo/i).fill('operaciones@mining360.demo');
    await page.getByLabel(/^Contraseña$/i).fill('Mining360!Ops');
    await page.getByRole('button', { name: /Ingresar a MINING 360/i }).click();

    await expect(page).toHaveURL(/\/areas$/);
    await expect(page.getByRole('heading', { name: 'Inventario de Áreas' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Centro de Control' })).toHaveCount(0);
    await expect(page.getByRole('link', { name: 'Gobierno de Datos' })).toHaveCount(0);
    await expect(page.getByRole('link', { name: 'Centro de Datos' })).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Gerencias' })).toHaveCount(0);
    await expect(page.getByRole('link', { name: 'Gemelo Digital 3D' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Inventario de Áreas' })).toBeVisible();

    await page.goto('/data-center');
    await expect(page.getByTestId('access-denied')).toBeVisible();

    await page.goto('/governance');
    await expect(page.getByTestId('access-denied')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Esta sección no está disponible para tu rol' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Ir a mi sección principal' })).toHaveAttribute('href', '/areas');

    await page.goto('/gerencias');
    await expect(page.getByTestId('access-denied')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Esta sección no está disponible para tu rol' })).toBeVisible();

    await page.goto('/');
    await expect(page.getByTestId('access-denied')).toBeVisible();

    const token = await page.evaluate(() => localStorage.getItem('mining360.token'));
    const forbidden = await page.request.get('/api/v1/governance/overview', {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(forbidden.status()).toBe(403);
    expect((await forbidden.json()).detail).toBe('No tienes permisos para acceder a esta sección.');

    await page.goto('/digital-twin');
    await expect(page.getByText(/\/ 29 instalaciones visibles/)).toContainText('29 / 29');
  });

  test('escenarios simulados, gestión ETL y grafo SVG de procesos funcionan extremo a extremo', async ({ page }) => {
    await loginViaUi(page);

    // Grafo SVG interactivo en Cadena de Valor
    await page.goto('/processes');
    await expect(page.getByRole('img', { name: /Grafo interactivo de la cadena de valor minera/i })).toBeVisible();
    await page.getByRole('button', { name: /Etapa 8: Molienda/i }).click();
    await expect(page).toHaveURL(/stage=MOL/);

    // Escenarios simulados: crear multi-KPI -> enviar -> rechazar -> eliminar
    const scCode = 'ESC-E2E-01';
    await page.goto('/scenarios');
    await expect(page.getByRole('heading', { name: 'Escenarios Simulados' })).toBeVisible();
    await page.getByLabel('Código').fill(scCode);
    await page.getByLabel('Nombre').fill('Escenario E2E');
    await page.getByLabel('Valor simulado').fill('51500');
    await page.getByRole('button', { name: '+ Agregar' }).click();
    await page.getByRole('button', { name: 'Crear escenario' }).click();
    await expect(page.getByText('Escenario E2E').first()).toBeVisible();
    await page.getByRole('button', { name: /Enviar/i }).click();
    await expect(page.getByText('en revision')).toBeVisible();
    await page.getByRole('button', { name: /Rechazar/i }).click();
    await expect(page.getByText('rechazado', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: `Eliminar ${scCode}` }).click();
    await expect(page.getByRole('button', { name: `Eliminar ${scCode}` })).toHaveCount(0);

    // Gestión Operativa: tab ETL (MINEM y OEFA) + Auditoría
    await page.goto('/management');
    await expect(page.getByRole('heading', { name: 'Gestión Operativa' })).toBeVisible();
    await page.getByRole('button', { name: /Conector ETL/i }).click();
    await expect(page.getByText(/Conectores ETL públicos/i)).toBeVisible();
    await page.getByRole('button', { name: 'Validar CSV' }).click();
    await expect(page.getByText(/Estado: Válido/i)).toBeVisible();
    await page.getByLabel('Conector ETL').selectOption('oefa_monitoreo_v1');
    await page.getByRole('button', { name: 'Validar CSV' }).click();
    await expect(page.getByText(/Excedencia ECA/i)).toBeVisible();
    await page.getByRole('button', { name: /Auditoría/i }).click();
    await expect(page.getByText(/auth\.login/i).first()).toBeVisible();
  });

  test('centro de control 360: filtros, comparación, tendencias y resumen por gerencia', async ({ page }) => {
    await loginViaUi(page);
    await expect(page.getByText('Filtros de período y comparación')).toBeVisible();
    await expect(page.getByText('Datos sintéticos de demostración').first()).toBeVisible();
    await expect(page.getByLabel('Periodo desde')).toHaveValue('2026-12');
    await expect(page.getByLabel('Periodo hasta')).toHaveValue('2026-12');
    await expect(page.getByLabel('Comparación desde')).toHaveValue('2026-11');
    await expect(page.getByLabel('Comparación hasta')).toHaveValue('2026-11');
    await expect(page.getByText(/3 incidentes totales/)).toBeVisible();
    await expect(page.getByRole('img', { name: /Tendencia 12 meses de Producción diaria/ })).toBeVisible();
    await expect(page.getByRole('img', { name: /Producción diaria extraída y procesada/ })).toBeVisible();
    await expect(page.getByText('Producción mensual')).toBeVisible();
    await expect(page.getByText('Resumen por gerencia')).toBeVisible();
    await expect(page.getByText('Gerencia de Operaciones').first()).toBeVisible();

    await page.getByLabel('Periodo desde').selectOption('2026-08');
    await page.getByLabel('Periodo hasta').selectOption('2026-10');
    await expect(page.getByText(/Ago 2026 – Oct 2026/).first()).toBeVisible();
    await expect(page.getByLabel('Comparación desde')).toHaveValue('2026-05');
    await expect(page.getByLabel('Comparación hasta')).toHaveValue('2026-07');
    await expect(page.getByText(/4 incidentes totales/)).toBeVisible();

    await page.getByLabel('Indicador de tendencia').selectOption('lost_time_accidents');
    await expect(page.getByRole('img', { name: /Tendencia 12 meses de Accidentes con tiempo perdido/ })).toBeVisible();
  });

  test('organigrama sintético: 11 gerencias, búsqueda, ficha y enlace desde búsqueda global', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Organigrama' }).click();
    await expect(page.getByRole('heading', { name: 'Organigrama' })).toBeVisible();
    await expect(page.getByText('Datos sintéticos de demostración').first()).toBeVisible();
    await expect(page.getByText('11 gerencias · 164 colaboradores')).toBeVisible();
    await expect(page.getByRole('button', { name: /Gerencia de Operaciones/ })).toBeVisible();

    await page.getByLabel('Buscar colaborador').fill('Gerente General');
    await expect(page.getByText('Mostrando 1 de 164 colaboradores')).toBeVisible();
    await page.getByRole('button', { name: /Carlos Rojas Rodríguez/ }).first().click();
    await expect(page.getByText('Sin jefe directo · máxima autoridad de su gerencia.')).toBeVisible();
    await expect(page.getByText('Subordinados directos (6)')).toBeVisible();
    await page.getByLabel('Buscar colaborador').fill('');
    await page.getByRole('button', { name: /Gerencia General/ }).first().click();
    await expect(page.getByText(/Gerencia General \(GER-GG\)/)).toBeVisible();

    await page.goto('/organization?employee=EMP-0001');
    await expect(page.getByRole('heading', { name: 'Carlos Rojas Rodríguez' })).toBeVisible();

    await page.goto('/');
    const search = page.getByLabel('Búsqueda global');
    await search.fill('EMP-0001');
    await expect(page.getByRole('button', { name: /Colaborador/ }).first()).toBeVisible();
    await page.getByRole('button', { name: /Colaborador/ }).first().click();
    await expect(page).toHaveURL(/\/organization\?employee=EMP-0001$/);
  });


  test('datos operativos 12 meses: resumen, tendencia, entidades y trazabilidad sintética', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('link', { name: 'Datos Operativos' }).click();
    await expect(page.getByRole('heading', { name: 'Datos Operativos' })).toBeVisible();
    await expect(page.getByText('Datos sintéticos de demostración').first()).toBeVisible();
    await expect(page.getByText('361 días de operación')).toBeVisible();
    await expect(page.getByText(/Cadena operativa mensual/)).toBeVisible();
    await expect(page.getByText('Dic 2026 · corte 27/12')).toBeVisible();
    await expect(page.getByRole('img', { name: /Tendencia de/ })).toBeVisible();

    await page.getByLabel('Indicador de tendencia').selectOption('KPI-PLA-REC');
    await expect(page.getByRole('img', { name: /Tendencia de Recuperación/ })).toBeVisible();

    await page.getByRole('tab', { name: 'Mantenimiento' }).click();
    await expect(page.getByText('WO-2026-0001')).toBeVisible();
    await page.getByRole('tab', { name: 'Logística' }).click();
    await expect(page.getByText('PO-2026-0001')).toBeVisible();
    await expect(page.getByText('SUP-008')).toBeVisible();
    await page.getByRole('tab', { name: 'Comercial' }).click();
    await expect(page.getByText('SH-2026-001').first()).toBeVisible();
    await page.getByRole('tab', { name: 'HSE y Ambiente' }).click();
    await expect(page.getByText('No cumple').first()).toBeVisible();
    await page.getByRole('tab', { name: 'RRHH' }).click();
    await expect(page.getByText(/Gerencia General/).first()).toBeVisible();
    await page.getByRole('tab', { name: 'Proyectos' }).click();
    await expect(page.getByText('MS-001-01')).toBeVisible();
    await page.getByRole('tab', { name: 'Importaciones' }).click();
    await expect(page.getByText('IMP-2026-001')).toBeVisible();
  });

  test('módulos por gerencia: listado de 10 gerencias, detalle de Operaciones y navegación lateral', async ({ page }) => {
    await loginViaUi(page);
    await page.getByRole('button', { name: 'Gerencias' }).click();
    await page.getByRole('link', { name: 'Vista general' }).click();

    await expect(page).toHaveURL(/\/gerencias$/);
    await expect(page.getByRole('heading', { name: 'Gerencias', level: 1 })).toBeVisible();
    await expect(page.getByText('10 gerencias')).toBeVisible();
    await expect(page.getByTestId(/^gerencia-card-/)).toHaveCount(10);
    await expect(page.getByTestId('gerencia-card-GER-OPS')).toContainText('Gerencia de Operaciones');
    await expect(page.getByTestId('gerencia-card-GER-COM')).toContainText('Gerencia Comercial');

    await page.getByTestId('gerencia-card-GER-OPS').click();
    await expect(page).toHaveURL(/\/gerencias\/GER-OPS$/);
    await expect(page.getByRole('heading', { name: 'Gerencia de Operaciones', level: 1 })).toBeVisible();
    await expect(page.getByText('Dato sintético de demostración').first()).toBeVisible();
    await expect(page.getByText('Misión de la gerencia')).toBeVisible();
    await expect(page.getByRole('img', { name: 'Producción procesada mensual' })).toBeVisible();
    await expect(page.getByText('Cadena operativa mensual')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Ver organigrama de la gerencia' })).toHaveAttribute(
      'href',
      '/organization?gerencia=GER-OPS',
    );
    await expect(page.getByRole('link', { name: 'Ver instalaciones en 3D' })).toHaveAttribute(
      'href',
      '/digital-twin?gerencia=GER-OPS',
    );

    await page.getByRole('link', { name: 'Operaciones', exact: true }).click();
    await expect(page).toHaveURL(/\/gerencias\/GER-OPS$/);
    await page.getByRole('link', { name: 'Vista general' }).click();
    await expect(page).toHaveURL(/\/gerencias$/);
  });

  test('ruta desconocida muestra 404 dentro del layout', async ({ page }) => {
    await loginViaUi(page);
    await page.goto('/ruta-inexistente');
    await expect(page.getByRole('heading', { name: 'Sección no encontrada' })).toBeVisible();
    await page.getByRole('link', { name: /Ir al Centro de Control/i }).click();
    await expect(page.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeVisible();
  });
});
