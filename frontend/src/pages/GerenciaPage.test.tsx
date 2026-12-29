import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { GerenciaPage } from './GerenciaPage';
import { makeKpi, syntheticDataset } from '../test/fixtures';
import type { GerenciaModuleResponse } from '../types';

vi.mock('../components/EChart', () => ({
  EChart: ({ ariaLabel }: { ariaLabel?: string }) => <div role="img" aria-label={ariaLabel} />,
}));

const moduleFixture: GerenciaModuleResponse = {
  classification: 'synthetic_demo',
  classification_label: 'Dato sintético de demostración',
  banner: 'Módulo de gerencia con datos sintéticos de demostración de MINERA ANDES 360.',
  as_of: '2026-12-27',
  unit_code: 'UMA-ANDES-360',
  unit_name: 'Unidad Minera Andes 360 (sintética)',
  gerencia: {
    code: 'GER-OPS',
    name: 'Gerencia de Operaciones',
    short_name: 'Operaciones',
    description: 'Planeamiento minero, tajo abierto y planta concentradora.',
    mission: 'Ejecutar el plan de producción de cobre de forma segura.',
    manager: {
      code: 'EMP-0002',
      full_name: 'Carlos Demo',
      position: 'Gerente de Operaciones',
      email: 'carlos.demo@mineraandes360.demo',
      gerencia_code: 'GER-OPS',
      gerencia_name: 'Gerencia de Operaciones',
      area_code: 'MIN-OP',
      area_name: 'Operaciones Mina',
      manager_code: 'EMP-0001',
      manager_name: 'Ana Demo',
      status: 'activo',
      status_label: 'Activo',
      work_center: 'Mina / Tajo Abierto',
      hire_date: '2016-02-01',
      direct_reports_count: 4,
    },
    headcount: 24,
    active_headcount: 23,
    area_count: 60,
  },
  status: 'alerta',
  status_label: 'Desviación moderada',
  summary: [
    { label: 'Producción procesada (último mes)', value: '48,250 t/d', hint: 'Corte 27/12/2026', accent: '#FF5500' },
    { label: 'Recuperación de cobre', value: '88.1%', hint: 'Meta 89.5%', accent: '#F59E0B' },
    { label: 'Costo operativo unitario', value: '1.86 USD/lb', hint: 'Meta 1.80 USD/lb', accent: '#F59E0B' },
    { label: 'Personal activo', value: '162', hint: 'Dotación sintética', accent: '#22C55E' },
  ],
  kpis: [
    makeKpi({ code: 'EXEC-PROD', name: 'Producción procesada', status: 'alerta', status_label: 'Desviación moderada' }),
    makeKpi({
      code: 'KPI-MIN-STOCK',
      name: 'Stock crítico de mina',
      value: null,
      target_value: null,
      status: 'sin_datos',
      status_label: 'Sin datos',
      attainment_pct: null,
      dataset: null,
    }),
  ],
  charts: [
    {
      key: 'production_trend',
      title: 'Producción procesada mensual',
      subtitle: 'Promedio diario procesado por mes.',
      chart_type: 'line',
      categories: ['Nov 2026', 'Dic 2026'],
      series: [{ name: 't/d', values: [47500, 48250], unit: 't/d' }],
    },
    {
      key: 'area_distribution',
      title: 'Distribución de áreas',
      subtitle: null,
      chart_type: 'donut',
      categories: ['Mina', 'Planta'],
      series: [{ name: 'Áreas', values: [4, 6], unit: null }],
    },
  ],
  tables: [
    {
      key: 'monthly_production',
      title: 'Cadena operativa mensual',
      subtitle: 'Tajo → planta → recuperación → concentrado → costo unitario.',
      columns: [
        { key: 'month', label: 'Mes', align: 'left' },
        { key: 'processed_tpd', label: 'Procesado (t/d)', align: 'right' },
      ],
      rows: [{ month: 'Dic 2026 · corte 27/12', processed_tpd: '48,250' }],
    },
    {
      key: 'operations_areas',
      title: 'Áreas de Operaciones',
      subtitle: null,
      columns: [
        { key: 'code', label: 'Código', align: 'left' },
        { key: 'name', label: 'Área', align: 'left' },
      ],
      rows: [{ code: 'MIN-OP', name: 'Operaciones Mina' }],
    },
  ],
  areas: [
    {
      code: 'MIN-OP',
      name: 'Operaciones Mina',
      domain_code: 'mining_ops',
      domain_name: 'Operaciones Mina',
      parent_code: null,
      owner_role: 'Gerente de Operaciones',
      description: null,
    },
  ],
  datasets: [syntheticDataset],
  meta: null,
};

function renderPage(initialEntry = '/gerencias/GER-OPS') {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route path="/gerencias/:code" element={<GerenciaPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

function jsonResponse(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('GerenciaPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('muestra ficha, resumen, KPIs, gráficos, tablas, áreas y trazabilidad', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(moduleFixture));
    vi.stubGlobal('fetch', fetchMock);
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Gerencia de Operaciones', level: 1 })).toBeInTheDocument();
    expect(screen.getAllByText('Dato sintético de demostración').length).toBeGreaterThan(0);
    expect(screen.getByText('Misión de la gerencia')).toBeInTheDocument();
    expect(screen.getByText('Carlos Demo')).toBeInTheDocument();
    expect(screen.getAllByText('Gerente de Operaciones').length).toBeGreaterThan(0);
    expect(screen.getByText('48,250 t/d')).toBeInTheDocument();
    expect(screen.getByText('88.1%')).toBeInTheDocument();

    expect(screen.getByTestId('kpi-card-EXEC-PROD')).toHaveTextContent('Producción procesada');
    expect(screen.getByTestId('kpi-card-KPI-MIN-STOCK')).toHaveTextContent('Sin datos');

    expect(screen.getByRole('img', { name: 'Producción procesada mensual' })).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'Distribución de áreas' })).toBeInTheDocument();
    expect(screen.getByText('Cadena operativa mensual')).toBeInTheDocument();
    expect(screen.getByRole('cell', { name: '48,250' })).toBeInTheDocument();
    expect(screen.getByText('Áreas de Operaciones')).toBeInTheDocument();

    expect(screen.getByRole('link', { name: /MIN-OP/ })).toHaveAttribute('href', '/areas/MIN-OP');
    expect(screen.getByRole('link', { name: 'Ver organigrama de la gerencia' })).toHaveAttribute(
      'href',
      '/organization?gerencia=GER-OPS',
    );
    expect(screen.getByRole('link', { name: 'Ver instalaciones en 3D' })).toHaveAttribute(
      'href',
      '/digital-twin?gerencia=GER-OPS',
    );
    expect(screen.getByText(syntheticDataset.code)).toBeInTheDocument();

    const requested = String(fetchMock.mock.calls[0][0]);
    expect(requested).toContain('/gerencias/GER-OPS');
  });

  it('muestra estados vacíos cuando el módulo no tiene series ni registros', async () => {
    const emptyModule: GerenciaModuleResponse = {
      ...moduleFixture,
      status: 'sin_datos',
      status_label: 'Sin datos',
      gerencia: { ...moduleFixture.gerencia, manager: null, mission: null },
      summary: [],
      kpis: [],
      charts: [{ ...moduleFixture.charts[0], series: [{ name: 't/d', values: [null], unit: 't/d' }] }],
      tables: [{ ...moduleFixture.tables[0], rows: [] }],
      areas: [],
      datasets: [],
    };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(emptyModule)));
    renderPage();

    expect(await screen.findByText('Sin misión registrada para esta gerencia.')).toBeInTheDocument();
    expect(screen.getByText('La gerencia no tiene indicadores configurados.')).toBeInTheDocument();
    expect(screen.getByText('No hay valores observados para construir este gráfico.')).toBeInTheDocument();
    expect(screen.getByText('No existen registros para esta tabla en el periodo de corte.')).toBeInTheDocument();
    expect(screen.getAllByText('Sin datos').length).toBeGreaterThanOrEqual(3);
  });

  it('muestra error con enlace de regreso y reintenta la consulta', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ detail: 'Módulo de gerencia no encontrado.' }, 404));
    vi.stubGlobal('fetch', fetchMock);
    renderPage('/gerencias/GER-XXX');

    expect(await screen.findByText('Módulo de gerencia no disponible')).toBeInTheDocument();
    expect(screen.getByText('Módulo de gerencia no encontrado.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Volver a Gerencias' })).toHaveAttribute('href', '/gerencias');

    await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
  });
});
