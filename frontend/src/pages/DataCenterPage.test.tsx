import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DataCenterPage } from './DataCenterPage';
import type {
  DataCenterOverview,
  EtlConnectorRead,
  EtlIngestResponse,
  EtlReport,
  IntegrationAdaptersResponse,
} from '../types';

const state = vi.hoisted(() => ({
  canManage: true,
  reloadCalls: [] as string[],
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../auth/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 'u-1',
      email: 'admin@mining360.demo',
      full_name: 'Admin',
      role: state.canManage ? 'admin' : 'ejecutivo',
      role_label: state.canManage ? 'Administrador' : 'Dirección Ejecutiva',
      permissions: state.canManage ? ['governance:read', 'etl:manage'] : ['governance:read'],
    },
    initializing: false,
    logout: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({
  useApi: (path: string | null) => state.useApi(path),
}));

const overviewFixture: DataCenterOverview = {
  summary: {
    imports_total: 4,
    rows_total: 266,
    rows_loaded: 261,
    rows_duplicated: 3,
    rows_rejected: 2,
    load_rate_pct: 98.1,
    completed_imports: 3,
    imports_with_issues: 1,
    last_import_at: '2026-12-13T09:00:00+00:00',
  },
  import_jobs: [
    {
      code: 'IMP-2026-004',
      source_system: 'SAP (stub)',
      dataset_code: 'DS-DEMO-LOG-2026-12',
      file_name: 'compras_sap_export.csv',
      status: 'completado',
      rows_total: 120,
      rows_loaded: 118,
      rows_duplicated: 1,
      rows_rejected: 1,
      started_at: '2026-12-13T09:00:00+00:00',
      finished_at: '2026-12-13T09:08:00+00:00',
      created_by: 'analista@mining360.demo',
      error_summary: null,
      quality_note: 'Importación sintética de demostración.',
    },
  ],
};

const connectorsFixture: { connectors: EtlConnectorRead[] } = {
  connectors: [
    {
      code: 'minem_boletin_v1',
      source_code: 'SRC-MINEM',
      name: 'MINEM · Boletín Estadístico Minero',
      description: 'Valida producción metálica regional en CSV/JSON.',
      expected_columns: ['periodo', 'region', 'producto', 'volumen_tmf', 'unidad', 'fuente_url'],
      default_classification: 'public_real',
      connector_status: 'registered',
      last_verified_at: null,
    },
    {
      code: 'oefa_monitoreo_v1',
      source_code: 'SRC-OEFA',
      name: 'OEFA · Monitoreo Ambiental ECA',
      description: 'Valida monitoreo ambiental contra límite ECA.',
      expected_columns: ['periodo', 'estacion', 'parametro', 'valor', 'limite_eca', 'unidad', 'fuente_url'],
      default_classification: 'public_real',
      connector_status: 'active',
      last_verified_at: '2026-12-20T10:00:00+00:00',
    },
  ],
};

const adaptersFixture: IntegrationAdaptersResponse = {
  note: 'Adaptadores stub documentados: no ejecutan conexiones reales.',
  adapters: [
    {
      code: 'msgraph_entra_v1',
      name: 'Microsoft Graph / Entra ID',
      category: 'Identidad y organización',
      source_system: 'Microsoft 365 / Entra ID',
      protocol: 'REST · OAuth 2.0 client credentials',
      status: 'stub',
      status_label: 'Adaptador stub · sin conexión',
      description: 'Sincronizaría organigrama y usuarios.',
      capabilities: ['organigrama', 'directorio de usuarios'],
      required_config: ['tenant_id', 'client_id'],
      notes: 'Requiere consentimiento del administrador.',
    },
    {
      code: 'sap_erp_v1',
      name: 'SAP ERP',
      category: 'Operación y finanzas',
      source_system: 'SAP S/4HANA',
      protocol: 'OData / exportación CSV',
      status: 'stub',
      status_label: 'Adaptador stub · sin conexión',
      description: 'Importaría órdenes de compra y presupuesto.',
      capabilities: ['órdenes de compra'],
      required_config: ['base_url', 'client'],
      notes: 'Requiere clasificación authorized_business.',
    },
  ],
};

const validReport: EtlReport = {
  connector_code: 'minem_boletin_v1',
  source_code: 'SRC-MINEM',
  format: 'csv',
  checksum_sha256: 'abc123',
  row_count: 1,
  valid_row_count: 1,
  error_count: 0,
  warning_count: 0,
  rejected_rows: 0,
  duplicate_rows: 0,
  valid: true,
  periods: ['2026-12'],
  commodities: ['cobre'],
  issues: [],
  transformations: 'Normalización y deduplicación.',
};

const ingestResponse: EtlIngestResponse = {
  dataset_code: 'DS-MINEM-CU-2026-12',
  classification: 'public_real',
  period_covered: '2026-12',
  source_code: 'SRC-MINEM',
  connector_status: 'active',
  records_persisted: 1,
  import_job_code: 'IMP-2026-005',
  file_name: 'minem.csv',
  format: 'csv',
  report: validReport,
};

function jsonResponse(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function setupApi() {
  state.useApi = (path: string | null) => {
    const data =
      path === '/etl/overview'
        ? overviewFixture
        : path === '/etl/connectors'
          ? connectorsFixture
          : path === '/etl/adapters'
            ? adaptersFixture
            : null;
    return {
      data,
      loading: false,
      error: null,
      reload: () => {
        state.reloadCalls.push(path ?? '');
      },
    };
  };
}

describe('DataCenterPage', () => {
  beforeEach(() => {
    state.canManage = true;
    state.reloadCalls = [];
    setupApi();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('muestra resumen, historial, conectores, adaptadores y valida/ingesta un CSV', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse(validReport))
      .mockResolvedValueOnce(jsonResponse(ingestResponse, 201));
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <DataCenterPage />
      </MemoryRouter>,
    );

    expect(screen.getByRole('heading', { name: 'Centro de Datos' })).toBeInTheDocument();
    expect(screen.getByText('IMP-2026-004')).toBeInTheDocument();
    expect(screen.getByText('compras_sap_export.csv')).toBeInTheDocument();
    expect(screen.getByText('98.1%')).toBeInTheDocument();
    expect(screen.getByText('Microsoft Graph / Entra ID')).toBeInTheDocument();
    expect(screen.getByText('SAP ERP')).toBeInTheDocument();
    expect(screen.getAllByText('Adaptador stub · sin conexión')).toHaveLength(2);
    expect(screen.getByText(/Adaptadores stub documentados/)).toBeInTheDocument();

    const csvContent =
      'periodo,region,producto,volumen_tmf,unidad,fuente_url\n2026-12,Arequipa,cobre,42150.5,TMF,https://www.gob.pe/minem';
    const file = new File([csvContent], 'minem.csv', { type: 'text/csv' });
    Object.defineProperty(file, 'text', { value: () => Promise.resolve(csvContent) });
    await userEvent.upload(screen.getByLabelText('Archivo de datos'), file);
    await waitFor(() =>
      expect((screen.getByLabelText('Formato detectado') as HTMLInputElement).value).toBe('CSV'),
    );
    expect(screen.getByText('Archivo: minem.csv')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Validar archivo' }));
    expect(await screen.findByText('Estado del archivo: Archivo válido')).toBeInTheDocument();
    expect(screen.getByText(/Duplicadas: 0/)).toBeInTheDocument();

    const validateCall = fetchMock.mock.calls[0];
    expect(String(validateCall[0])).toContain('/etl/validate');
    expect(JSON.parse(String(validateCall[1]?.body))).toMatchObject({
      connector_code: 'minem_boletin_v1',
      format: 'csv',
    });

    await userEvent.click(screen.getByRole('button', { name: 'Validar e ingestar' }));
    expect(
      await screen.findByText(/Importación IMP-2026-005 completada: dataset DS-MINEM-CU-2026-12/),
    ).toBeInTheDocument();
    expect(state.reloadCalls).toContain('/etl/overview');
    expect(state.reloadCalls).toContain('/etl/connectors');
  });

  it('descarta el archivo anterior al seleccionar un formato no compatible', async () => {
    render(<MemoryRouter><DataCenterPage /></MemoryRouter>);
    const input = screen.getByLabelText('Archivo de datos');
    const csv = new File(['periodo,region'], 'datos.csv', { type: 'text/csv' });
    Object.defineProperty(csv, 'text', { value: () => Promise.resolve('periodo,region') });
    await userEvent.upload(input, csv);
    expect(await screen.findByText('Archivo: datos.csv')).toBeInTheDocument();
    fireEvent.change(input, { target: { files: [new File(['x'], 'datos.pdf', { type: 'application/pdf' })] } });
    expect(screen.getByRole('alert')).toHaveTextContent('Formato no soportado');
    expect(screen.getByRole('button', { name: 'Validar archivo' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Validar e ingestar' })).toBeDisabled();
  });

  it('muestra modo solo lectura sin permiso etl:manage', () => {
    state.canManage = false;
    render(
      <MemoryRouter>
        <DataCenterPage />
      </MemoryRouter>,
    );

    expect(screen.getByRole('heading', { name: 'Centro de Datos' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Archivo de datos')).not.toBeInTheDocument();
    expect(screen.getByText(/La carga de archivos requiere el permiso/)).toBeInTheDocument();
    expect(screen.getByText('IMP-2026-004')).toBeInTheDocument();
  });

  it('muestra error del resumen con reintento', async () => {
    state.useApi = (path: string | null) =>
      path === '/etl/overview'
        ? { data: null, loading: false, error: 'No autorizado', reload: () => state.reloadCalls.push(path ?? '') }
        : { data: null, loading: false, error: null, reload: () => {} };

    render(
      <MemoryRouter>
        <DataCenterPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('No autorizado')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Reintentar/i }));
    expect(state.reloadCalls).toContain('/etl/overview');
  });
});
