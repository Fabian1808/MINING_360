import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ProcessesPage } from './ProcessesPage';
import { valueChainFixture } from '../test/fixtures';

const state = vi.hoisted(() => ({
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({ useApi: (path: string | null) => state.useApi(path) }));

function setup(initialPath = '/processes') {
  state.useApi = (path: string | null) =>
    path === '/processes/value-chain'
      ? { data: valueChainFixture, loading: false, error: null, reload: () => {} }
      : { data: null, loading: false, error: null, reload: () => {} };
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <ProcessesPage />
    </MemoryRouter>,
  );
}

describe('ProcessesPage', () => {
  it('muestra las etapas, contadores, flujos y flujos transversales', () => {
    setup();
    expect(screen.getByRole('heading', { name: 'Cadena de Valor Minera' })).toBeInTheDocument();
    expect(screen.getByText('2 etapas')).toBeInTheDocument();
    expect(screen.getByText('2 flujos entre etapas')).toBeInTheDocument();
    expect(screen.getByText('2 flujos transversales')).toBeInTheDocument();

    // Primera etapa seleccionada por defecto: detalle visible.
    expect(screen.getByRole('heading', { name: '01 · Exploración' })).toBeInTheDocument();
    expect(screen.getByText('Terrenos y concesiones')).toBeInTheDocument();
    expect(screen.getByText('Blancos priorizados')).toBeInTheDocument();
    expect(screen.getByText('Costo por metro perforado')).toBeInTheDocument();
    expect(screen.getByText('Flujos salientes (2)')).toBeInTheDocument();
    expect(screen.getByText('Balance hídrico integral')).toBeInTheDocument();
    expect(screen.getByText('Confiabilidad de activos')).toBeInTheDocument();
  });

  it('cambia de etapa al hacer clic y muestra sus entradas, riesgos y enlaces', async () => {
    setup();
    await userEvent.click(screen.getByRole('button', { name: /^02.*Recursos y reservas/ }));
    expect(screen.getByRole('heading', { name: '02 · Recursos y reservas' })).toBeInTheDocument();
    expect(screen.getByText('Modelo de bloques')).toBeInTheDocument();
    expect(screen.getByText('Sesgo en la estimación')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ver INST-TAJO-01 en 3D' })).toHaveAttribute(
      'href',
      '/digital-twin?installation=INST-TAJO-01',
    );
    expect(screen.getByText('Flujos entrantes (2)')).toBeInTheDocument();
    expect(screen.getByText('Flujos salientes (0)')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Instalaciones en 3D' })).toHaveAttribute(
      'href',
      '/digital-twin?gerencia=GER-OPS',
    );
    expect(screen.getByRole('link', { name: 'Organigrama de la gerencia' })).toHaveAttribute(
      'href',
      '/organization?gerencia=GER-OPS',
    );
  });

  it('abre directamente la etapa indicada en ?stage=', () => {
    setup('/processes?stage=RES');
    expect(screen.getByRole('heading', { name: '02 · Recursos y reservas' })).toBeInTheDocument();
  });

  it('muestra estado de carga antes de recibir datos', () => {
    state.useApi = () => ({ data: null, loading: true, error: null, reload: () => {} });
    render(
      <MemoryRouter>
        <ProcessesPage />
      </MemoryRouter>,
    );
    expect(screen.getByText(/Cargando cadena de valor/i)).toBeInTheDocument();
  });
});
