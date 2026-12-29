import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ExecutivePage } from './ExecutivePage';
import { overviewFixture } from '../test/fixtures';
import type { ExecutiveOverview } from '../types';

const state = vi.hoisted(() => ({
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({ useApi: (path: string | null) => state.useApi(path) }));
vi.mock('../components/EChart', () => ({ EChart: ({ ariaLabel }: { ariaLabel?: string }) => <div role="img" aria-label={ariaLabel} /> }));
vi.mock('../components/ControlCenterSection', () => ({ ControlCenterSection: () => <div data-testid="control-center-section" /> }));

function renderPage() {
  return render(
    <MemoryRouter>
      <ExecutivePage />
    </MemoryRouter>,
  );
}

describe('ExecutivePage', () => {
  afterEach(() => vi.clearAllMocks());

  it('muestra estado de carga mientras no hay datos', () => {
    state.useApi = () => ({ data: null, loading: true, error: null, reload: () => {} });
    renderPage();
    expect(screen.getByText(/Cargando/i)).toBeInTheDocument();
  });

  it('muestra error con opción de reintentar', () => {
    const reload = vi.fn();
    state.useApi = () => ({ data: null, loading: false, error: 'API no disponible', reload });
    renderPage();
    expect(screen.getByText('API no disponible')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Reintentar/i })).toBeInTheDocument();
  });

  it('renderiza banner sintético, KPIs, alertas y estados sin datos', () => {
    state.useApi = () => ({ data: overviewFixture, loading: false, error: null, reload: () => {} });
    renderPage();
    expect(screen.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeInTheDocument();
    expect(screen.getAllByText('Datos sintéticos de demostración').length).toBeGreaterThan(0);
    expect(screen.getByTestId('kpi-card-EXEC-PROD')).toBeInTheDocument();
    expect(screen.getByTestId('kpi-card-EXEC-INV')).toBeInTheDocument();
    expect(screen.getByTestId('kpi-card-EXEC-STOCK')).toBeInTheDocument();
    expect(screen.getAllByText('Materiales críticos bajo stock mínimo').length).toBeGreaterThan(0);
    expect(screen.getByText('PRY-001')).toBeInTheDocument();
    expect(screen.getByText(/Vence en 19 días/)).toBeInTheDocument();
  });

  it('refleja un resumen con KPIs sin datos sin convertirlos en alertas', () => {
    const custom: ExecutiveOverview = {
      ...overviewFixture,
      kpis: [overviewFixture.kpis[2]],
      alerts: [],
      summary: {
        ...overviewFixture.summary,
        kpi_total: 1,
        by_status: { en_plan: 0, alerta: 0, critico: 0, sin_datos: 1 },
      },
    };
    state.useApi = () => ({ data: custom, loading: false, error: null, reload: () => {} });
    renderPage();
    expect(screen.getByTestId('kpi-card-EXEC-INV').textContent).toContain('Sin datos');
    expect(screen.queryByTestId('kpi-card-EXEC-PROD')).not.toBeInTheDocument();
  });
});
