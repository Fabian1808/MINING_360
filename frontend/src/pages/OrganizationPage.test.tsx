import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OrganizationPage } from './OrganizationPage';
import type { OrgChartResponse } from '../types';

const orgChartFixture: OrgChartResponse = {
  classification: 'synthetic_demo',
  classification_label: 'Datos sintéticos de demostración',
  as_of: '2026-12-27',
  unit_code: 'UMA-ANDES-360',
  unit_name: 'Unidad Minera Andes 360 (sintética)',
  total_employees: 4,
  active_employees: 3,
  total_gerencias: 2,
  selected_gerencia_code: null,
  banner: 'Estructura organizacional sintética de MINERA ANDES 360 para demostración.',
  gerencias: [
    {
      code: 'GER-GG',
      name: 'Gerencia General',
      short_name: 'General',
      description: 'Dirección ejecutiva',
      mission: 'Liderar la estrategia',
      headcount: 3,
      active_headcount: 2,
      area_count: 11,
      manager: {
        code: 'EMP-0001',
        full_name: 'Ana Demo',
        position: 'Gerente General',
        email: 'ana.demo@mineraandes360.demo',
        gerencia_code: 'GER-GG',
        gerencia_name: 'Gerencia General',
        area_code: 'COR-GG',
        area_name: 'Gerencia General',
        manager_code: null,
        manager_name: null,
        status: 'activo',
        status_label: 'Activo',
        work_center: 'Oficina Administrativa',
        hire_date: '2015-03-01',
        direct_reports_count: 1,
      },
    },
    {
      code: 'GER-OPS',
      name: 'Gerencia de Operaciones',
      short_name: 'Operaciones',
      description: 'Mina y planta',
      mission: 'Ejecutar el plan',
      headcount: 1,
      active_headcount: 1,
      area_count: 60,
      manager: null,
    },
  ],
  roots: [
    {
      code: 'EMP-0001',
      full_name: 'Ana Demo',
      position: 'Gerente General',
      email: 'ana.demo@mineraandes360.demo',
      gerencia_code: 'GER-GG',
      gerencia_name: 'Gerencia General',
      area_code: 'COR-GG',
      area_name: 'Gerencia General',
      manager_code: null,
      manager_name: null,
      status: 'activo',
      status_label: 'Activo',
      work_center: 'Oficina Administrativa',
      hire_date: '2015-03-01',
      direct_reports_count: 1,
      children: [
        {
          code: 'EMP-0002',
          full_name: 'Luis Demo',
          position: 'Jefe de Planeamiento',
          email: 'luis.demo@mineraandes360.demo',
          gerencia_code: 'GER-GG',
          gerencia_name: 'Gerencia General',
          area_code: 'COR-PE',
          area_name: 'Planeamiento Estratégico',
          manager_code: 'EMP-0001',
          manager_name: 'Ana Demo',
          status: 'activo',
          status_label: 'Activo',
          work_center: 'Oficina Administrativa',
          hire_date: '2018-05-10',
          direct_reports_count: 1,
          children: [
            {
              code: 'EMP-0003',
              full_name: 'Rosa Demo',
              position: 'Analista de Planeamiento',
              email: 'rosa.demo@mineraandes360.demo',
              gerencia_code: 'GER-GG',
              gerencia_name: 'Gerencia General',
              area_code: 'COR-PE',
              area_name: 'Planeamiento Estratégico',
              manager_code: 'EMP-0002',
              manager_name: 'Luis Demo',
              status: 'licencia',
              status_label: 'En licencia',
              work_center: 'Oficina Administrativa',
              hire_date: '2021-08-15',
              direct_reports_count: 0,
              children: [],
            },
          ],
        },
      ],
    },
    {
      code: 'EMP-0004',
      full_name: 'Carlos Demo',
      position: 'Gerente de Operaciones',
      email: 'carlos.demo@mineraandes360.demo',
      gerencia_code: 'GER-OPS',
      gerencia_name: 'Gerencia de Operaciones',
      area_code: 'MIN-OP',
      area_name: 'Operaciones Mina',
      manager_code: null,
      manager_name: null,
      status: 'activo',
      status_label: 'Activo',
      work_center: 'Mina / Tajo Abierto',
      hire_date: '2016-02-01',
      direct_reports_count: 0,
      children: [],
    },
  ],
};

function renderPage(initialEntry = '/organization') {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route path="/organization" element={<OrganizationPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('OrganizationPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function mockApi() {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(orgChartFixture), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);
    return fetchMock;
  }

  it('muestra banner sintético, métricas, gerencias y estructura expandible', async () => {
    mockApi();
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Organigrama' })).toBeInTheDocument();
    expect(screen.getByText('Datos sintéticos de demostración')).toBeInTheDocument();
    expect(screen.getByText('2 gerencias · 4 colaboradores')).toBeInTheDocument();
    expect(screen.getByText('Personal activo')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Gerencia General/ })[0]).toHaveTextContent('3');
    expect(await screen.findByText('Luis Demo')).toBeInTheDocument();
    expect(screen.queryByText('Rosa Demo')).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Expandir Luis Demo' }));
    expect(screen.getByText('Rosa Demo')).toBeInTheDocument();
    expect(screen.getByText('En licencia')).toBeInTheDocument();
  });

  it('selecciona un colaborador, muestra jefe directo y navega por subordinados', async () => {
    mockApi();
    renderPage();

    await screen.findByRole('heading', { name: 'Organigrama' });
    const anaNode = screen.getByText('Ana Demo').closest('button');
    expect(anaNode).not.toBeNull();
    await userEvent.click(anaNode!);
    expect(await screen.findByRole('heading', { name: 'Ana Demo' })).toBeInTheDocument();
    expect(screen.getByText('Sin jefe directo · máxima autoridad de su gerencia.')).toBeInTheDocument();
    expect(screen.getByText('Subordinados directos (1)')).toBeInTheDocument();

    const detail = screen.getByText('Ficha del colaborador').closest('section');
    expect(detail).not.toBeNull();
    const luisInDetail = Array.from(detail!.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Luis Demo'),
    );
    expect(luisInDetail).toBeTruthy();
    await userEvent.click(luisInDetail!);

    expect(screen.getByRole('heading', { name: 'Luis Demo' })).toBeInTheDocument();
    expect(screen.getByText('Jefe directo')).toBeInTheDocument();
    const anaInDetail = Array.from(detail!.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Ana Demo'),
    );
    expect(anaInDetail).toBeTruthy();
    expect(screen.getByText('Subordinados directos (1)')).toBeInTheDocument();
  });

  it('filtra por texto y por gerencia, y muestra estado vacío', async () => {
    mockApi();
    renderPage();

    await screen.findByRole('heading', { name: 'Organigrama' });
    const search = screen.getByLabelText('Buscar colaborador');
    await userEvent.type(search, 'Rosa');
    expect(screen.getByText('Rosa Demo')).toBeInTheDocument();
    expect(screen.queryByText('Carlos Demo')).not.toBeInTheDocument();

    await userEvent.clear(search);
    await userEvent.click(screen.getByRole('button', { name: /Gerencia de Operaciones/ }));
    expect(screen.getAllByText('Carlos Demo').length).toBeGreaterThan(0);
    expect(screen.queryByText('Ana Demo')).not.toBeInTheDocument();
    expect(screen.getByText('Mostrando 1 de 4 colaboradores')).toBeInTheDocument();

    await userEvent.type(search, 'zzzz');
    expect(screen.getByText('Sin colaboradores que coincidan con la búsqueda.')).toBeInTheDocument();
  });

  it('abre colaborador desde el parámetro ?employee y expande a sus jefes', async () => {
    mockApi();
    renderPage('/organization?employee=EMP-0003');

    expect(await screen.findByRole('heading', { name: 'Rosa Demo' })).toBeInTheDocument();
    expect(screen.getAllByText('Analista de Planeamiento').length).toBeGreaterThan(0);
    expect(screen.getByText('rosa.demo@mineraandes360.demo')).toBeInTheDocument();
  });

  it('filtra y selecciona gerencia desde ?gerencia= y enlaza al gemelo digital', async () => {
    mockApi();
    renderPage('/organization?gerencia=GER-GG');

    expect(await screen.findByRole('heading', { name: 'Ana Demo' })).toBeInTheDocument();
    expect(screen.queryByText('Carlos Demo')).not.toBeInTheDocument();
    expect(screen.getByText('Mostrando 3 de 4 colaboradores')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Ver área/ })).toHaveAttribute('href', '/areas/COR-GG');
    expect(screen.getByRole('link', { name: /Instalaciones en 3D/ })).toHaveAttribute(
      'href',
      '/digital-twin?gerencia=GER-GG',
    );
  });
});
