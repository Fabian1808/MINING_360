import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { GerenciasPage } from './GerenciasPage';
import type { GerenciaListResponse } from '../types';

const listFixture: GerenciaListResponse = {
  classification: 'synthetic_demo',
  classification_label: 'Dato sintético de demostración',
  banner: 'Módulo de gerencia con datos sintéticos de demostración de MINERA ANDES 360.',
  as_of: '2026-12-27',
  unit_code: 'UMA-ANDES-360',
  unit_name: 'Unidad Minera Andes 360 (sintética)',
  modules: [
    {
      code: 'GER-OPS',
      name: 'Gerencia de Operaciones',
      short_name: 'Operaciones',
      description: 'Mina y planta',
      mission: 'Ejecutar el plan de producción de cobre.',
      sort_order: 1,
      headcount: 24,
      active_headcount: 24,
      area_count: 60,
      kpi_count: 8,
      status: 'alerta',
      status_label: 'Desviación moderada',
    },
    {
      code: 'GER-MNT',
      name: 'Gerencia de Mantenimiento',
      short_name: 'Mantenimiento',
      description: 'Activos y confiabilidad',
      mission: null,
      sort_order: 2,
      headcount: 18,
      active_headcount: 17,
      area_count: 12,
      kpi_count: 4,
      status: 'critico',
      status_label: 'Desviación crítica',
    },
  ],
};

function renderPage() {
  return render(
    <MemoryRouter>
      <GerenciasPage />
    </MemoryRouter>,
  );
}

function jsonResponse(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('GerenciasPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('muestra banner, conteo por estado y tarjetas enlazadas a cada módulo', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(listFixture)));
    renderPage();

    expect(await screen.findByRole('heading', { name: 'Gerencias' })).toBeInTheDocument();
    expect(screen.getByText('Datos sintéticos de demostración')).toBeInTheDocument();
    expect(screen.getByText('2 gerencias')).toBeInTheDocument();
    expect(screen.getByText('1 desviación moderada')).toBeInTheDocument();
    expect(screen.getByText('1 desviación crítica')).toBeInTheDocument();

    const opsCard = screen.getByTestId('gerencia-card-GER-OPS');
    expect(opsCard).toHaveAttribute('href', '/gerencias/GER-OPS');
    expect(opsCard).toHaveTextContent('Gerencia de Operaciones');
    expect(opsCard).toHaveTextContent('Operación mina y planta');
    expect(opsCard).toHaveTextContent('8');

    const mntCard = screen.getByTestId('gerencia-card-GER-MNT');
    expect(mntCard).toHaveAttribute('href', '/gerencias/GER-MNT');
    expect(mntCard).toHaveTextContent('Sin misión registrada.');
    expect(screen.getByText('Criterio de lectura')).toBeInTheDocument();
  });

  it('muestra error y reintenta la carga del listado', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ detail: 'Servidor no disponible.' }, 503))
      .mockResolvedValueOnce(jsonResponse(listFixture));
    vi.stubGlobal('fetch', fetchMock);
    renderPage();

    expect(await screen.findByText('Servidor no disponible.')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(await screen.findByRole('heading', { name: 'Gerencias' })).toBeInTheDocument();
    expect(screen.getByText('2 gerencias')).toBeInTheDocument();
  });
});
