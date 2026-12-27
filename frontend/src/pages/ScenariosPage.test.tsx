import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../auth/AuthContext';
import { ScenariosPage } from './ScenariosPage';

vi.mock('../components/EChart', () => ({
  EChart: ({ ariaLabel }: { ariaLabel?: string }) => <div data-testid="echart-mock">{ariaLabel}</div>,
}));

describe('ScenariosPage', () => {
  it('muestra escenarios simulados y comparativa base vs simulado', async () => {
    const user = {
      id: 'u-1',
      email: 'analista@mining360.demo',
      full_name: 'Analista',
      role: 'analista',
      role_label: 'Analista',
      permissions: ['scenarios:read', 'scenarios:write'],
    };
    localStorage.setItem('mining360.token', 'tok');
    localStorage.setItem('mining360.user', JSON.stringify(user));

    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string) => {
        if (input.endsWith('/auth/me')) {
          return Promise.resolve(new Response(JSON.stringify(user), { status: 200, headers: { 'Content-Type': 'application/json' } }));
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  code: 'ESC-01',
                  name: 'Recuperación +3%',
                  description: null,
                  base_period: '2026-12-27',
                  classification: 'simulated_scenario',
                  classification_label: 'Escenario simulado',
                  status: 'borrador',
                  created_by_email: 'analista@mining360.demo',
                  approved_by_email: null,
                  decision_note: null,
                  kpi_count: 1,
                  kpis: [
                    {
                      kpi_code: 'EXEC-PROD',
                      kpi_name: 'Producción procesada',
                      unit: 't/d',
                      target_value: 50000,
                      baseline_value: 48250,
                      baseline_status: 'alerta',
                      baseline_status_label: 'Desviación moderada',
                      simulated_value: 51000,
                      simulated_status: 'en_plan',
                      simulated_status_label: 'En plan',
                      delta_abs: 2750,
                      delta_pct: 5.7,
                      notes: null,
                    },
                  ],
                },
              ],
              available_kpis: [{ code: 'EXEC-PROD', name: 'Producción procesada', unit: 't/d', target_value: 50000, is_executive: true }],
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }),
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <ScenariosPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'Escenarios Simulados' })).toBeInTheDocument();
    expect(screen.getByText('Recuperación +3%')).toBeInTheDocument();
    expect(screen.getByText(/Comparativa: Recuperación \+3%/)).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});
