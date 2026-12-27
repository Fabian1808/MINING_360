import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { DigitalTwinPage } from './DigitalTwinPage';
import { campDetail, plantaDetail, sceneFixture } from '../test/fixtures';

const state = vi.hoisted(() => ({
  calls: [] as string[],
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({
  useApi: (path: string | null) => {
    if (path) state.calls.push(path);
    return state.useApi(path);
  },
}));

vi.mock('../three/MineScene', () => ({
  MineScene: ({ onSelect }: { onSelect: (code: string | null) => void }) => (
    <div data-testid="mine-scene">
      <button type="button" onClick={() => onSelect('INST-PLANTA-01')}>
        seleccionar-planta-en-3d
      </button>
    </div>
  ),
  cameraGoalFor: (inst: { local_x: number; local_y: number; local_z: number }, nonce: number) => ({
    position: [inst.local_x + 20, 20, inst.local_z + 20],
    target: [inst.local_x, inst.local_y, inst.local_z],
    nonce,
  }),
  primaryLayerFor: (inst: { layers: string[] }) => inst.layers[0],
}));

vi.mock('../components/SceneErrorBoundary', () => ({
  SceneErrorBoundary: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  SceneFallback: ({ reason }: { reason: string }) => <div>{reason}</div>,
  webglAvailable: () => true,
}));

function setup(initialPath = '/digital-twin') {
  state.calls = [];
  state.useApi = (path: string | null) => {
    if (path === '/digital-twin/scene') {
      return { data: sceneFixture, loading: false, error: null, reload: () => {} };
    }
    if (path === '/digital-twin/installations/INST-PLANTA-01') {
      return { data: plantaDetail, loading: false, error: null, reload: () => {} };
    }
    if (path === '/digital-twin/installations/INST-CAMP-01') {
      return { data: campDetail, loading: false, error: null, reload: () => {} };
    }
    return { data: null, loading: false, error: null, reload: () => {} };
  };
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <DigitalTwinPage />
    </MemoryRouter>,
  );
}

describe('DigitalTwinPage', () => {
  afterEach(() => vi.clearAllMocks());

  it('muestra escena, capas físicas e insight, instalaciones y contador', () => {
    setup();
    expect(screen.getByRole('heading', { name: 'Unidad Minera Cerro Andino (sintética)' })).toBeInTheDocument();
    expect(screen.getByTestId('mine-scene')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Infraestructura/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Riesgos/ })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByTestId('visible-count').textContent).toContain('2 / 2 instalaciones visibles');
    expect(screen.getByRole('button', { name: /Planta concentradora/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Campamento/ })).toBeInTheDocument();
  });

  it('oculta instalaciones al desactivar una capa física', async () => {
    setup();
    await userEvent.click(screen.getByRole('button', { name: /Infraestructura/ }));
    expect(screen.getByTestId('visible-count').textContent).toContain('0 / 2 instalaciones visibles');
    await userEvent.click(screen.getByRole('button', { name: /Activar todas/ }));
    expect(screen.getByTestId('visible-count').textContent).toContain('2 / 2 instalaciones visibles');
  });

  it('selecciona una instalación desde el modelo 3D y muestra su detalle trazable', async () => {
    setup();
    await userEvent.click(screen.getByRole('button', { name: 'seleccionar-planta-en-3d' }));
    await waitFor(() => expect(state.calls).toContain('/digital-twin/installations/INST-PLANTA-01'));
    expect(screen.getByRole('heading', { name: 'Planta concentradora' })).toBeInTheDocument();
    expect(screen.getAllByText('KPI-PLA-DISP').length).toBeGreaterThan(0);
    expect(screen.getByRole('tab', { name: /Activos/ })).toBeInTheDocument();
  });

  it('abre una instalación desde ?installation= y muestra el aviso de «Sin datos»', async () => {
    setup('/digital-twin?installation=INST-CAMP-01');
    await waitFor(() => expect(state.calls).toContain('/digital-twin/installations/INST-CAMP-01'));
    expect(screen.getByRole('heading', { name: 'Campamento' })).toBeInTheDocument();
    expect(screen.getByText(/no se inventan valores/)).toBeInTheDocument();
    expect(screen.getAllByText('Sin datos').length).toBeGreaterThan(0);
  });

  it('muestra el fallback accesible cuando el navegador no soporta WebGL', async () => {
    vi.resetModules();
    vi.doMock('../components/SceneErrorBoundary', () => ({
      SceneErrorBoundary: ({ children }: { children: React.ReactNode }) => <>{children}</>,
      SceneFallback: ({ reason }: { reason: string }) => <div>{reason}</div>,
      webglAvailable: () => false,
    }));
    const { DigitalTwinPage: PageWithoutWebGL } = await import('./DigitalTwinPage');
    state.useApi = (path: string | null) =>
      path === '/digital-twin/scene'
        ? { data: sceneFixture, loading: false, error: null, reload: () => {} }
        : { data: null, loading: false, error: null, reload: () => {} };
    render(
      <MemoryRouter initialEntries={['/digital-twin']}>
        <PageWithoutWebGL />
      </MemoryRouter>,
    );
    expect(screen.getByText(/no expone WebGL/)).toBeInTheDocument();
    expect(screen.queryByTestId('mine-scene')).not.toBeInTheDocument();
    // La lista lateral sigue disponible para consultar las instalaciones.
    expect(screen.getByRole('button', { name: /Campamento/ })).toBeInTheDocument();
  });
});
