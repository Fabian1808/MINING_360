import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { GovernancePage } from './GovernancePage';
import { governanceFixture } from '../test/fixtures';

const state = vi.hoisted(() => ({
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({ useApi: (path: string | null) => state.useApi(path) }));

describe('GovernancePage', () => {
  it('declara con transparencia que no existen datasets reales cargados', () => {
    state.useApi = () => ({ data: governanceFixture, loading: false, error: null, reload: () => {} });
    render(
      <MemoryRouter>
        <GovernancePage />
      </MemoryRouter>,
    );

    expect(screen.getByRole('heading', { name: 'Gobierno de Datos' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Abrir Centro de Datos/ })).toHaveAttribute('href', '/data-center');
    expect(screen.getByText('0 datasets públicos reales cargados')).toBeInTheDocument();
    expect(screen.getByText('1 datasets sintéticos de demostración')).toBeInTheDocument();
    expect(screen.getByText(/Transparencia de datos:/)).toBeInTheDocument();
    expect(screen.getByText(/Ningún indicador se presenta como dato real de una empresa/)).toBeInTheDocument();

    // Fuentes oficiales registradas sin conector ni datasets.
    expect(screen.getByText('Ministerio de Energía y Minas (MINEM)')).toBeInTheDocument();
    expect(screen.getByText('Instituto Geológico, Minero y Metalúrgico (INGEMMET)')).toBeInTheDocument();
    expect(screen.getAllByText('Registrado · sin conector ETL').length).toBe(2);
    expect(screen.getAllByText('Fuente oficial').length).toBeGreaterThan(0);

    // Dataset sintético con trazabilidad completa.
    expect(screen.getByText('DS-DEMO-OPS-2026-12')).toBeInTheDocument();
    expect(screen.getByText(/13 registros de datos/)).toBeInTheDocument();
    expect(screen.getByText(/Generado por semilla determinista/)).toBeInTheDocument();
    expect(screen.getAllByText('Dato sintético de demostración').length).toBeGreaterThan(0);
  });

  it('muestra error con botón de reintento', () => {
    const reload = vi.fn();
    state.useApi = () => ({ data: null, loading: false, error: 'No autorizado', reload });
    render(
      <MemoryRouter>
        <GovernancePage />
      </MemoryRouter>,
    );
    expect(screen.getByText('No autorizado')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Reintentar/i })).toBeInTheDocument();
  });
});
