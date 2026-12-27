import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../auth/AuthContext';
import { ManagementPage } from './ManagementPage';

describe('ManagementPage', () => {
  it('muestra solicitudes y permite cambiar a pestaña ETL', async () => {
    const user = {
      id: 'u-1',
      email: 'admin@mining360.demo',
      full_name: 'Admin',
      role: 'admin',
      role_label: 'Administrador',
      permissions: ['management:read', 'management:propose', 'management:approve', 'etl:manage', 'audit:read'],
    };
    localStorage.setItem('mining360.token', 'tok');
    localStorage.setItem('mining360.user', JSON.stringify(user));

    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string) => {
        if (input.endsWith('/auth/me')) {
          return Promise.resolve(new Response(JSON.stringify(user), { status: 200, headers: { 'Content-Type': 'application/json' } }));
        }
        if (input.includes('/management/change-requests')) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                items: [
                  {
                    code: 'CR-1234',
                    entity_type: 'project_status',
                    entity_code: 'PRY-001',
                    title: 'Actualizar estado PRY-001',
                    justification: 'Seguimiento semanal',
                    current_snapshot: { status: 'en_ejecucion' },
                    proposed_changes: { status: 'en_riesgo' },
                    status: 'pendiente',
                    requested_by_email: 'operaciones@mining360.demo',
                    reviewed_by_email: null,
                    review_note: null,
                    created_at: '2026-12-27T10:00:00Z',
                  },
                ],
              }),
              { status: 200, headers: { 'Content-Type': 'application/json' } },
            ),
          );
        }
        return Promise.resolve(new Response(JSON.stringify({ items: [] }), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }),
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <ManagementPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText('Actualizar estado PRY-001')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Conector ETL/i }));
    expect(await screen.findByText(/Conectores ETL públicos/i)).toBeInTheDocument();
    expect(screen.getByLabelText('Conector ETL')).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});
