import { expect, test, type Page } from '@playwright/test';

const ADMIN = { email: 'admin@mining360.demo', password: 'Mining360!Admin' };

async function loginViaUi(page: Page, credentials = ADMIN) {
  await page.goto('/login');
  await page.getByLabel(/Correo corporativo/i).fill(credentials.email);
  await page.getByLabel(/^Contraseña$/i).fill(credentials.password);
  await page.getByRole('button', { name: /Ingresar a MINING 360/i }).click();
  await expect(page.getByRole('heading', { name: 'Unidad Minera Cerro Andino (sintética)' })).toBeVisible();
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
    await expect(page.getByRole('heading', { name: 'Unidad Minera Cerro Andino (sintética)' })).toBeVisible();
    await expect(page.getByText(/\/ 17 instalaciones visibles/)).toContainText('17 / 17');
    await expect(page.locator('canvas').first()).toBeVisible();

    await page.getByRole('button', { name: 'Equipos', exact: true }).click();
    await expect(page.getByText(/\/ 17 instalaciones visibles/)).not.toContainText('17 / 17');
    await page.getByRole('button', { name: /Activar todas/ }).click();
    await expect(page.getByText(/\/ 17 instalaciones visibles/)).toContainText('17 / 17');

    await page.goto('/digital-twin?installation=INST-CAMP-01');
    await expect(page.getByRole('heading', { name: 'Campamento' })).toBeVisible();
    await expect(page.getByText(/no se inventan valores/)).toBeVisible();

    await page.goto('/digital-twin?installation=INST-TALLER-01');
    await expect(page.getByRole('heading', { name: 'Taller de mantenimiento' })).toBeVisible();
    await expect(page.getByText('Desviación crítica').first()).toBeVisible();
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

  test('ruta desconocida muestra 404 dentro del layout', async ({ page }) => {
    await loginViaUi(page);
    await page.goto('/ruta-inexistente');
    await expect(page.getByRole('heading', { name: 'Sección no encontrada' })).toBeVisible();
    await page.getByRole('link', { name: /Ir al Centro de Control/i }).click();
    await expect(page.getByRole('heading', { name: 'Unidad Minera Cerro Andino (sintética)' })).toBeVisible();
  });
});
