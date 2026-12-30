import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { DigitalTwinPage } from './DigitalTwinPage';
import {
  campDetail,
  campInstallation,
  plantaDetail,
  plantaInstallation,
  sceneFixture,
} from '../test/fixtures';
import type { InstallationDetail, SceneResponse } from '../types';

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

function setup(
  initialPath = '/digital-twin',
  payloadScene: SceneResponse = sceneFixture,
  details: Record<string, InstallationDetail> = {},
) {
  state.calls = [];
  state.useApi = (path: string | null) => {
    if (path === '/digital-twin/scene') {
      return { data: payloadScene, loading: false, error: null, reload: () => {} };
    }
    if (path === '/digital-twin/installations/INST-PLANTA-01') {
      return { data: plantaDetail, loading: false, error: null, reload: () => {} };
    }
    if (path === '/digital-twin/installations/INST-CAMP-01') {
      return { data: campDetail, loading: false, error: null, reload: () => {} };
    }
    const code = path?.split('/').pop() ?? '';
    if (details[code]) {
      return { data: details[code], loading: false, error: null, reload: () => {} };
    }
    return { data: null, loading: false, error: null, reload: () => {} };
  };
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <DigitalTwinPage />
    </MemoryRouter>,
  );
}

const molSagInstallation = {
  ...plantaInstallation,
  code: 'INST-MOL-SAG-01',
  name: 'Molienda SAG',
  description: 'Circuito de molienda SAG.',
  installation_type: 'planta',
  model_key: 'milling_sag',
  area_code: 'PLA-MO',
  area_name: 'Molienda',
  parent_code: 'INST-PLANTA-01',
  level: 3,
  layers: ['produccion'],
  status: 'alerta',
  status_label: 'Desviación moderada',
  status_kind: 'alerta' as const,
};

const sagMillInstallation = {
  ...molSagInstallation,
  code: 'INST-MOL-SAG-36-01',
  name: "Molino SAG 36'",
  description: 'Molino SAG con accionamiento principal.',
  installation_type: 'equipo',
  model_key: 'sag_mill',
  parent_code: 'INST-MOL-SAG-01',
  level: 4,
  layers: ['produccion'],
  status: 'en_plan',
  status_label: 'En plan',
  status_kind: 'en_plan' as const,
};

const hierarchyScene: SceneResponse = {
  ...sceneFixture,
  gerencias: [
    { code: 'GER-OPS', name: 'Gerencia de Operaciones', short_name: 'Operaciones', installation_count: 3 },
    { code: 'GER-RRHH', name: 'Gerencia de Recursos Humanos', short_name: 'RRHH', installation_count: 1 },
  ],
  installations: [plantaInstallation, campInstallation, molSagInstallation, sagMillInstallation],
};

const molSagDetail: InstallationDetail = {
  ...plantaDetail,
  installation: molSagInstallation,
  area_code: 'PLA-MO',
  area_name: 'Molienda',
  breadcrumb: [
    { level: 1, kind: 'unit', code: 'UMA-ANDES-360', name: 'Unidad Minera Andes 360 (sintética)', installation_code: null, status_kind: null },
    { level: 2, kind: 'installation', code: 'INST-PLANTA-01', name: 'Planta concentradora', installation_code: 'INST-PLANTA-01', status_kind: 'alerta' },
    { level: 3, kind: 'installation', code: 'INST-MOL-SAG-01', name: 'Molienda SAG', installation_code: 'INST-MOL-SAG-01', status_kind: 'alerta' },
  ],
  children: [sagMillInstallation],
  assets: [{ ...plantaDetail.assets[0], code: 'SAG-01', name: "Molino SAG 36'" }],
};

const sagMillDetail: InstallationDetail = {
  ...molSagDetail,
  installation: sagMillInstallation,
  area_code: 'PLA-MO',
  area_name: 'Molienda',
  breadcrumb: [
    ...molSagDetail.breadcrumb,
    { level: 4, kind: 'installation', code: 'INST-MOL-SAG-36-01', name: "Molino SAG 36'", installation_code: 'INST-MOL-SAG-36-01', status_kind: 'en_plan' },
  ],
  children: [],
};

describe('DigitalTwinPage', () => {
  afterEach(() => vi.clearAllMocks());

  it('muestra escena, capas físicas e insight, instalaciones y contador', () => {
    setup();
    expect(screen.getByRole('heading', { name: 'Unidad Minera Andes 360 (sintética)' })).toBeInTheDocument();
    expect(screen.getByTestId('mine-scene')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Infraestructura/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Riesgos/ })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByTestId('visible-count').textContent).toContain('2 / 2 instalaciones visibles');
    expect(screen.getByRole('button', { name: /Planta concentradora/ })).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Campamento/ }).length).toBeGreaterThan(0);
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
    expect(screen.getByLabelText('Mapa isométrico de instalaciones')).toBeInTheDocument();
    expect(screen.queryByTestId('mine-scene')).not.toBeInTheDocument();
    expect(screen.getByTestId('webgl-unavailable-notice').textContent).toContain('no expone WebGL');
    expect(screen.getByRole('button', { name: 'Reintentar visor 3D' })).toBeInTheDocument();
    // La lista lateral sigue disponible para consultar las instalaciones.
    expect(screen.getAllByRole('button', { name: /Campamento/ }).length).toBeGreaterThan(0);
  });

  it('filtra instalaciones por gerencia y conserva el conteo de la escena', async () => {
    setup('/digital-twin', hierarchyScene);
    expect(screen.getByTestId('visible-count').textContent).toContain('4 / 4 instalaciones visibles');
    expect(screen.getByText(/Jerarquía de 4 niveles/)).toBeInTheDocument();
    expect(screen.getByText(/4 de 4 instalaciones en el filtro/)).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText('Filtro por gerencia'), 'GER-RRHH');
    expect(screen.getByTestId('visible-count').textContent).toContain('1 / 1 instalaciones visibles');
    expect(screen.getByRole('button', { name: /Campamento/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Molienda SAG/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Limpiar filtro/ }));
    expect(screen.getByTestId('visible-count').textContent).toContain('4 / 4 instalaciones visibles');
  });

  it('muestra responsable, mantenimiento, stock, compras y enlaces 360 del panel', async () => {
    setup('/digital-twin?installation=INST-PLANTA-01');
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Planta concentradora' })).toBeInTheDocument(),
    );
    expect(screen.getByText('Lucía Demo')).toBeInTheDocument();
    expect(screen.getByText('Superintendente de Planta Concentradora')).toBeInTheDocument();
    expect(screen.getByText('Último mantenimiento')).toBeInTheDocument();
    expect(screen.getByText('Inspección programada de espesador')).toBeInTheDocument();
    expect(screen.getByText('Próximo mantenimiento')).toBeInTheDocument();
    expect(screen.getByText('Inspección de molino de bolas')).toBeInTheDocument();
    expect(screen.getByText('Stock y compras')).toBeInTheDocument();
    expect(screen.getByText(/PO-2026-0004/)).toBeInTheDocument();
    expect(screen.getByText(/Vencida hace 65 días/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Ver responsable en organigrama/ })).toHaveAttribute(
      'href',
      '/organization?employee=EMP-0032',
    );
    expect(screen.getByRole('link', { name: /Ver organigrama de la gerencia/ })).toHaveAttribute(
      'href',
      '/organization?gerencia=GER-OPS',
    );
    expect(screen.getByRole('link', { name: /Ver área/ })).toHaveAttribute('href', '/areas/PLA-PRO');
    expect(screen.getByRole('link', { name: /08 · Molienda/ })).toHaveAttribute(
      'href',
      '/processes?stage=MOL',
    );
  });

  it('aplica el filtro ?gerencia= de la URL', () => {
    setup('/digital-twin?gerencia=GER-RRHH', hierarchyScene);
    expect(screen.getByTestId('visible-count').textContent).toContain('1 / 1 instalaciones visibles');
    expect(screen.getByText(/1 de 4 instalaciones en el filtro/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Campamento/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Molienda SAG/ })).not.toBeInTheDocument();
  });

  it('navega la jerarquía de 4 niveles con migas de pan y subinstalaciones', async () => {
    setup('/digital-twin?installation=INST-MOL-SAG-01', hierarchyScene, {
      'INST-MOL-SAG-01': molSagDetail,
      'INST-MOL-SAG-36-01': sagMillDetail,
    });
    await waitFor(() => expect(state.calls).toContain('/digital-twin/installations/INST-MOL-SAG-01'));

    const breadcrumb = screen.getByRole('navigation', { name: /Migas de pan del gemelo digital/ });
    expect(breadcrumb.textContent).toContain('Unidad Minera Andes 360 (sintética)');
    expect(breadcrumb.textContent).toContain('Planta concentradora');
    expect(breadcrumb.textContent).toContain('Molienda SAG');
    expect(screen.getByText('Nivel 3 de 4')).toBeInTheDocument();
    expect(screen.getByText('Subinstalaciones (1)')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Molino SAG 36'/ }));
    await waitFor(() => expect(state.calls).toContain('/digital-twin/installations/INST-MOL-SAG-36-01'));
    expect(screen.getByRole('heading', { name: "Molino SAG 36'" })).toBeInTheDocument();
    expect(screen.getByText('Nivel 4 de 4')).toBeInTheDocument();
    const crumbs = screen.getByRole('navigation', { name: /Migas de pan del gemelo digital/ });
    expect(crumbs.textContent).toContain("Molino SAG 36'");
    expect(crumbs.textContent).toContain('N4');

    await userEvent.click(screen.getByRole('button', { name: /Planta concentradora/ }));
    await waitFor(() => expect(state.calls).toContain('/digital-twin/installations/INST-PLANTA-01'));
    expect(screen.getByText('Nivel 2 de 4')).toBeInTheDocument();
  });
});
