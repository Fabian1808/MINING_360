import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OperationsPage } from './OperationsPage';

vi.mock('../components/EChart', () => ({
  EChart: ({ ariaLabel }: { ariaLabel?: string }) => <div role="img" aria-label={ariaLabel} />,
}));
import type { OperationsOverview, OperationsSeriesResponse } from '../types';

const overviewFixture = {
  classification: 'synthetic_demo',
  classification_label: 'Dato sintético de demostración',
  as_of: '2026-12-27',
  unit_code: 'UMA-ANDES-360',
  unit_name: 'Unidad Minera Andes 360 (sintética)',
  banner: 'Serie sintética de 12 meses generada para MINERA ANDES 360.',
  summary: {
    production_days: 361,
    latest_processed_tpd: 48250,
    latest_recovery_pct: 88.1,
    latest_unit_cost_usd_lb: 1.86,
    total_mined_tonnes: 72100000,
    total_processed_tonnes: 17400000,
    total_concentrate_tonnes: 318000,
    total_copper_fine_tonnes: 89000,
    work_orders_total: 28,
    work_orders_open: 20,
    work_orders_overdue: 2,
    suppliers_total: 8,
    purchase_requests_total: 16,
    purchase_orders_total: 12,
    purchase_orders_committed_usd: 12500000,
    customers_total: 5,
    shipments_total: 12,
    shipments_delivered: 7,
    sales_revenue_usd: 185000000,
    environmental_records: 36,
    environmental_non_compliant: 2,
    safety_actions_total: 16,
    safety_actions_open: 8,
    latest_headcount: 164,
    latest_active_headcount: 162,
    trainings_total: 12,
    milestones_total: 12,
    milestones_completed: 5,
    milestones_overdue: 1,
    import_jobs_total: 4,
    import_rows_loaded: 261,
    import_rows_rejected: 2,
    import_rows_duplicated: 3,
  },
  monthly_production: [
    {
      month: '2026-01', label: 'Ene 2026', days: 31, mined_tonnes: 5900000, processed_tonnes: 1430000,
      processed_tpd: 46129, concentrate_tonnes: 26000, copper_fine_tonnes: 7280, recovery_pct: 86.4,
      head_grade_pct: 0.58, energy_kwh: 31500000, water_m3: 830000, energy_kwh_per_t: 22.03,
      water_m3_per_t: 0.58, unit_cost_usd_lb: 1.91,
    },
    {
      month: '2026-12', label: 'Dic 2026 · corte 27/12', days: 27, mined_tonnes: 5350000, processed_tonnes: 1302750,
      processed_tpd: 48250, concentrate_tonnes: 24500, copper_fine_tonnes: 6860, recovery_pct: 88.1,
      head_grade_pct: 0.58, energy_kwh: 29050000, water_m3: 755000, energy_kwh_per_t: 22.3,
      water_m3_per_t: 0.58, unit_cost_usd_lb: 1.86,
    },
  ],
  work_orders: {
    total: 28,
    by_status: { abierta: 10, vencida: 2 },
    by_type: { preventivo: 12, correctivo: 10 },
    items: [
      {
        code: 'WO-2026-0001', asset_code: 'EX-01', asset_name: 'Excavadora eléctrica 1',
        area_code: 'MIN-CA', title: 'Inspección programada de sistema hidráulico',
        work_type: 'preventivo', priority: 'alta', status: 'cerrada',
        scheduled_date: '2026-07-30', completed_date: '2026-07-31', cost_usd: 12000,
      },
    ],
  },
  supply: {
    suppliers: [
      { code: 'SUP-001', name: 'Servicios Industriales Andinos S.A.C.', category: 'Mantenimiento', country: 'Perú', rating: 4.6, is_critical: true, status: 'activo' },
    ],
    purchase_requests: [],
    purchase_orders: [
      {
        code: 'PO-2026-0001', supplier_code: 'SUP-002', supplier_name: 'Logística Costa Norte S.A.',
        area_code: 'MAN-RP', description: 'Orden de compra — Neumáticos', quantity: 4,
        total_amount: 232000, currency: 'USD', issue_date: '2026-09-10',
        expected_date: '2026-10-20', status: 'recibida',
      },
    ],
  },
  commercial: {
    customers: [{ code: 'CLI-001', name: 'Fundición Andina del Norte S.A.', segment: 'Fundición', country: 'Perú', status: 'activo' }],
    shipments: [
      {
        code: 'SH-2026-001', customer_code: 'CLI-001', customer_name: 'Fundición Andina del Norte S.A.',
        product: 'concentrado_cobre', quantity_dry_tonnes: 38000, copper_grade_pct: 28.4,
        destination_port: 'Callao, Perú', departure_date: '2026-02-01', arrival_date: '2026-03-01', status: 'entregado',
      },
    ],
    sales: [
      {
        code: 'INV-2026-001', customer_code: 'CLI-001', shipment_code: 'SH-2026-001',
        sale_date: '2026-02-01', product: 'concentrado_cobre', quantity_tonnes: 38000,
        price_usd_per_tonne: 3650, revenue_usd: 138700000, currency: 'USD', status: 'pagada',
      },
    ],
  },
  hse: {
    monitoring: [
      {
        code: 'MON-2026-0001', station_name: 'Estación de calidad de aire — planta', station_type: 'aire',
        area_code: 'PLA-PRO', monitoring_date: '2026-09-30', parameter: 'PM10', value: 79.4,
        unit: 'µg/m³', regulatory_limit: 75, compliance: 'no_cumple',
      },
    ],
    compliance_counts: { cumple: 34, no_cumple: 2 },
    resource_consumption: [
      { code: 'REC-2026-0001', area_code: 'PLA-PRO', period_label: 'Dic 2026 · corte 27/12', resource_type: 'energia', quantity: 29050000, unit: 'kWh', cost_usd: 2380000, intensity_per_tonne: 22.3 },
    ],
    safety_actions: [
      { code: 'SAC-2026-0001', area_code: 'MIN-TA', title: 'Capacitación en trabajo seguro en alturas', action_type: 'capacitacion', priority: 'alta', owner_name: 'Rosa Paredes', due_date: '2026-04-05', status: 'cerrada', completion_pct: 100 },
    ],
  },
  hr: {
    latest_period_label: 'Dic 2026 · corte 27/12',
    latest_headcount: [
      { gerencia_code: 'GER-OPS', gerencia_name: 'Gerencia de Operaciones', period_label: 'Dic 2026 · corte 27/12', headcount: 24, active_headcount: 24, absenteeism_pct: 2.4, overtime_hours: 120 },
    ],
    trainings: [
      { code: 'TRN-2026-001', title: 'Inducción en seguridad minera', training_type: 'induccion', gerencia_code: 'GER-SSO', gerencia_name: 'Gerencia de Seguridad y Salud', start_date: '2026-03-01', end_date: '2026-03-03', hours: 8, participants: 20, completion_pct: 95, status: 'completado' },
    ],
    attendance_metrics: [],
  },
  projects: {
    milestones: [
      { code: 'MS-001-01', project_code: 'PRY-001', project_name: 'Ampliación Depósito de Relaves Fase 3', name: 'Cierre de diseño de dique Fase 3', due_date: '2026-05-01', actual_date: '2026-04-28', planned_weight_pct: 20, completion_pct: 100, status: 'completado', owner_role: 'Gerencia de Proyectos' },
    ],
  },
  governance: {
    import_jobs: [
      { code: 'IMP-2026-001', source_system: 'CSV', dataset_code: 'DS-DEMO-OPS-2026-12', file_name: 'operacion_planta_dic2026.csv', status: 'completado', rows_total: 42, rows_loaded: 42, rows_duplicated: 0, rows_rejected: 0, started_at: '2026-11-19T09:00:00+00:00', created_by: 'analista@mining360.demo', error_summary: null },
    ],
  },
} as OperationsOverview;

const seriesFixture: OperationsSeriesResponse = {
  classification: 'synthetic_demo',
  classification_label: 'Dato sintético de demostración',
  as_of: '2026-12-27',
  months: 12,
  periods: [
    { period_start: '2026-01-01', period_end: '2026-01-31', period_label: 'Ene 2026' },
    { period_start: '2026-12-01', period_end: '2026-12-27', period_label: 'Dic 2026 · corte 27/12' },
  ],
  series: [
    {
      code: 'EXEC-PROD', name: 'Producción procesada', unit: 't/d', domain_code: 'processing',
      assessment_mode: 'higher_is_better', target_value: 50000,
      points: [
        { period_label: 'Ene 2026', period_start: '2026-01-01', period_end: '2026-01-31', value: 46129 },
        { period_label: 'Dic 2026 · corte 27/12', period_start: '2026-12-01', period_end: '2026-12-27', value: 48250 },
      ],
    },
  ],
};

function mockApi() {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    const payload = url.includes('/operations/series') ? seriesFixture : overviewFixture;
    return Promise.resolve(
      new Response(JSON.stringify(payload), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

function renderPage() {
  return render(
    <MemoryRouter>
      <OperationsPage />
    </MemoryRouter>,
  );
}

describe('OperationsPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('muestra banner sintético, métricas resumen y cadena operativa mensual', async () => {
    mockApi();
    renderPage();
    expect(await screen.findByRole('heading', { name: 'Datos Operativos' })).toBeInTheDocument();
    expect(screen.getByText('Datos sintéticos de demostración')).toBeInTheDocument();
    expect(screen.getByText(`${(48250).toLocaleString('es-PE', { minimumFractionDigits: 0, maximumFractionDigits: 0 })} t/d`)).toBeInTheDocument();
    expect(screen.getAllByText(/20 abiertas/).length).toBeGreaterThan(0);
    expect(screen.getByText('2 no conformes')).toBeInTheDocument();
    expect(await screen.findByRole('img', { name: /Tendencia de Producción procesada/i })).toBeInTheDocument();
    expect(screen.getByText('Cadena operativa mensual')).toBeInTheDocument();
    expect(screen.getByText('Dic 2026 · corte 27/12')).toBeInTheDocument();
  });

  it('navega por pestañas operativas y muestra entidades vinculadas', async () => {
    mockApi();
    renderPage();
    await screen.findByRole('heading', { name: 'Datos Operativos' });

    await userEvent.click(screen.getByRole('tab', { name: 'Mantenimiento' }));
    expect(screen.getByText('WO-2026-0001')).toBeInTheDocument();
    expect(screen.getAllByText(/Excavadora eléctrica 1/).length).toBeGreaterThan(0);

    await userEvent.click(screen.getByRole('tab', { name: 'Logística' }));
    expect(screen.getByText('PO-2026-0001')).toBeInTheDocument();
    expect(screen.getByText(/Compromiso total/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'Comercial' }));
    expect(screen.getAllByText('SH-2026-001').length).toBeGreaterThan(0);
    expect(screen.getByText('INV-2026-001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'HSE y Ambiente' }));
    expect(screen.getByText('No cumple')).toBeInTheDocument();
    expect(screen.getByText('SAC-2026-0001')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'RRHH' }));
    expect(screen.getByText('Gerencia de Operaciones')).toBeInTheDocument();
    expect(screen.getByText('Inducción en seguridad minera')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'Proyectos' }));
    expect(screen.getByText('Cierre de diseño de dique Fase 3')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('tab', { name: 'Importaciones' }));
    expect(screen.getByText('operacion_planta_dic2026.csv')).toBeInTheDocument();
  });

  it('consulta la serie mensual del KPI seleccionado', async () => {
    const fetchMock = mockApi();
    renderPage();
    await screen.findByRole('heading', { name: 'Datos Operativos' });
    const select = screen.getByLabelText('Indicador de tendencia');
    await userEvent.selectOptions(select, 'KPI-PLA-REC');
    await waitFor(() => {
      const calls = fetchMock.mock.calls.map(([input]) => String(input));
      expect(calls.some((url) => url.includes('kpi_codes=KPI-PLA-REC'))).toBe(true);
    });
  });
});
