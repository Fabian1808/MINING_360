import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ControlCenterSection } from './ControlCenterSection';
import type { ControlCenterResponse } from '../types';
import { formatNumber } from '../lib/format';

const paths: string[] = [];

const baseData: ControlCenterResponse = {
  classification: 'synthetic_demo',
  classification_label: 'Dato sintético de demostración',
  as_of: '2026-12-27',
  banner: 'Serie sintética de 12 meses.',
  filters: {
    available_periods: [
      { value: '2026-01', label: 'Ene 2026' },
      { value: '2026-02', label: 'Feb 2026' },
      { value: '2026-03', label: 'Mar 2026' },
      { value: '2026-04', label: 'Abr 2026' },
      { value: '2026-05', label: 'May 2026' },
      { value: '2026-06', label: 'Jun 2026' },
      { value: '2026-07', label: 'Jul 2026' },
      { value: '2026-08', label: 'Ago 2026' },
      { value: '2026-09', label: 'Sep 2026' },
      { value: '2026-10', label: 'Oct 2026' },
      { value: '2026-11', label: 'Nov 2026' },
      { value: '2026-12', label: 'Dic 2026 · corte 27/12' },
    ],
    default_start: '2026-12',
    default_end: '2026-12',
    selected_start: '2026-12',
    selected_end: '2026-12',
    compare_start: '2026-11',
    compare_end: '2026-11',
  },
  period: {
    start: '2026-12',
    end: '2026-12',
    label: 'Dic 2026 · corte 27/12',
    start_date: '2026-12-01',
    end_date: '2026-12-27',
    months: ['2026-12'],
  },
  comparison: {
    start: '2026-11',
    end: '2026-11',
    label: 'Nov 2026',
    available: true,
    reason: null,
  },
  cards: [
    {
      code: 'processed_tpd',
      label: 'Producción diaria',
      unit: 't/d',
      value: 48250,
      previous_value: 47500,
      delta_abs: 750,
      delta_pct: 1.58,
      better: 'higher',
      status: 'mejora',
      detail: '27 días con registro',
    },
    {
      code: 'mined_tonnes',
      label: 'Toneladas extraídas',
      unit: 't',
      value: 5350000,
      previous_value: 5200000,
      delta_abs: 150000,
      delta_pct: 2.88,
      better: 'higher',
      status: 'mejora',
      detail: null,
    },
    {
      code: 'recovery_pct',
      label: 'Recuperación de cobre',
      unit: '%',
      value: 88.1,
      previous_value: 87.5,
      delta_abs: 0.6,
      delta_pct: 0.69,
      better: 'higher',
      status: 'mejora',
      detail: null,
    },
    {
      code: 'energy_kwh_per_t',
      label: 'Energía específica',
      unit: 'kWh/t',
      value: 22.3,
      previous_value: 22.0,
      delta_abs: 0.3,
      delta_pct: 1.36,
      better: 'lower',
      status: 'deterioro',
      detail: null,
    },
    {
      code: 'water_m3_per_t',
      label: 'Agua específica',
      unit: 'm³/t',
      value: 0.58,
      previous_value: 0.58,
      delta_abs: 0,
      delta_pct: 0,
      better: 'lower',
      status: 'sin_cambio',
      detail: null,
    },
    {
      code: 'active_headcount',
      label: 'Personal activo',
      unit: 'personas',
      value: 162,
      previous_value: 161,
      delta_abs: 1,
      delta_pct: 0.62,
      better: 'higher',
      status: 'mejora',
      detail: null,
    },
    {
      code: 'lost_time_accidents',
      label: 'Accidentes con tiempo perdido',
      unit: 'eventos',
      value: 0,
      previous_value: 0,
      delta_abs: 0,
      delta_pct: null,
      better: 'lower',
      status: 'sin_cambio',
      detail: '3 incidentes totales · tasa 0.0 por millón de horas trabajadas',
    },
  ],
  trends: [
    {
      code: 'processed_tpd',
      label: 'Producción diaria',
      unit: 't/d',
      better: 'higher',
      points: [
        { month: '2026-11', label: 'Nov 2026', value: 47500 },
        { month: '2026-12', label: 'Dic 2026 · corte 27/12', value: 48250 },
      ],
    },
    {
      code: 'lost_time_accidents',
      label: 'Accidentes con tiempo perdido',
      unit: 'eventos',
      better: 'lower',
      points: [
        { month: '2026-11', label: 'Nov 2026', value: 0 },
        { month: '2026-12', label: 'Dic 2026 · corte 27/12', value: 0 },
      ],
    },
  ],
  daily_production: [
    {
      date: '2026-12-01',
      mined_tonnes: 198000,
      processed_tonnes: 48000,
      processed_tpd: 48000,
      head_grade_pct: 0.58,
      recovery_pct: 88.1,
      copper_fine_tonnes: 245.2,
      concentrate_tonnes: 875.7,
      energy_kwh: 1070400,
      water_m3: 27840,
      unit_cost_usd_lb: 1.86,
    },
    {
      date: '2026-12-02',
      mined_tonnes: 197500,
      processed_tonnes: 48200,
      processed_tpd: 48200,
      head_grade_pct: 0.58,
      recovery_pct: 88.2,
      copper_fine_tonnes: 246.5,
      concentrate_tonnes: 880.4,
      energy_kwh: 1075824,
      water_m3: 27956,
      unit_cost_usd_lb: 1.85,
    },
  ],
  monthly_production: [
    {
      month: '2026-12',
      label: 'Dic 2026 · corte 27/12',
      days: 27,
      mined_tonnes: 5350000,
      processed_tonnes: 1302750,
      processed_tpd: 48250,
      copper_fine_tonnes: 6650,
      concentrate_tonnes: 23750,
      head_grade_pct: 0.58,
      recovery_pct: 88.1,
      energy_kwh: 29050000,
      water_m3: 755000,
      energy_kwh_per_t: 22.3,
      water_m3_per_t: 0.58,
      active_headcount: 162,
      lost_time_accidents: 0,
      total_incidents: 3,
    },
  ],
  management_summary: [
    {
      gerencia_code: 'GER-OPS',
      gerencia_name: 'Gerencia de Operaciones',
      headcount: 24,
      active_headcount: 24,
      absenteeism_pct: 2.4,
      overtime_hours: 120,
      new_hires: 1,
      terminations: 0,
      incidents: 2,
      lost_time_accidents: 0,
      safety_actions_open: 3,
    },
    {
      gerencia_code: 'GER-MNT',
      gerencia_name: 'Gerencia de Mantenimiento',
      headcount: 28,
      active_headcount: 27,
      absenteeism_pct: 3.1,
      overtime_hours: 180,
      new_hires: 0,
      terminations: 1,
      incidents: 2,
      lost_time_accidents: 1,
      safety_actions_open: 2,
    },
  ],
};

const state = vi.hoisted(() => ({
  useApi: (_path: string | null): { data: unknown; loading: boolean; error: string | null; reload: () => void } => ({
    data: null,
    loading: true,
    error: null,
    reload: () => {},
  }),
}));

vi.mock('../hooks/useApi', () => ({
  useApi: (path: string | null) => {
    paths.push(path ?? '');
    return state.useApi(path);
  },
}));

vi.mock('./EChart', () => ({
  EChart: ({ ariaLabel }: { ariaLabel?: string }) => <div role="img" aria-label={ariaLabel} />,
}));

describe('ControlCenterSection', () => {
  afterEach(() => {
    paths.length = 0;
    vi.clearAllMocks();
  });

  it('muestra filtros, tarjetas comparadas, tendencias, producción y resumen por gerencia', () => {
    state.useApi = () => ({ data: baseData, loading: false, error: null, reload: () => {} });
    render(<ControlCenterSection />);

    expect(screen.getByText('Filtros de período y comparación')).toBeInTheDocument();
    expect(screen.getByLabelText('Periodo desde')).toHaveValue('2026-12');
    expect(screen.getByLabelText('Periodo hasta')).toHaveValue('2026-12');
    expect(screen.getByLabelText('Comparación desde')).toHaveValue('2026-11');
    expect(screen.getByLabelText('Comparación hasta')).toHaveValue('2026-11');

    expect(screen.getAllByText('Producción diaria').length).toBeGreaterThan(0);
    expect(screen.getByText(`${formatNumber(48250, 0)} t/d`)).toBeInTheDocument();
    expect(screen.getAllByText(/vs Nov 2026/).length).toBeGreaterThan(0);
    expect(screen.getAllByText('Deterioro').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Mejora').length).toBeGreaterThan(0);
    expect(screen.getByText('3 incidentes totales · tasa 0.0 por millón de horas trabajadas')).toBeInTheDocument();

    expect(screen.getByText('Tendencia de 12 meses')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /Tendencia 12 meses de Producción diaria/ })).toBeInTheDocument();
    expect(screen.getByText('Producción diaria del periodo')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /Producción diaria extraída y procesada/ })).toBeInTheDocument();

    expect(screen.getByText('Producción mensual')).toBeInTheDocument();
    expect(screen.getAllByText('Dic 2026 · corte 27/12').length).toBeGreaterThan(0);
    expect(screen.getByText('Resumen por gerencia')).toBeInTheDocument();
    expect(screen.getAllByText('Gerencia de Operaciones').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Gerencia de Mantenimiento').length).toBeGreaterThan(0);
    expect(screen.getByText('GER-MNT')).toBeInTheDocument();
  });

  it('al cambiar filtros consulta el endpoint con periodo y comparación', async () => {
    state.useApi = () => ({ data: baseData, loading: false, error: null, reload: () => {} });
    render(<ControlCenterSection />);

    await userEvent.selectOptions(screen.getByLabelText('Periodo desde'), '2026-10');
    expect(paths.some((path) => path.includes('start=2026-10') && path.includes('end=2026-12'))).toBe(true);

    await userEvent.selectOptions(screen.getByLabelText('Comparación desde'), '2026-07');
    expect(
      paths.some(
        (path) => path.includes('compare_start=2026-07') && path.includes('compare_end=2026-11'),
      ),
    ).toBe(true);

    await userEvent.selectOptions(screen.getByLabelText('Indicador de tendencia'), 'lost_time_accidents');
    expect(
      screen.getByRole('img', { name: /Tendencia 12 meses de Accidentes con tiempo perdido/ }),
    ).toBeInTheDocument();
  });

  it('informa cuando no hay periodo comparable', () => {
    const noComparison: ControlCenterResponse = {
      ...baseData,
      filters: { ...baseData.filters, compare_start: null, compare_end: null },
      comparison: {
        start: '2025-12',
        end: '2025-12',
        label: 'Dic 2025',
        available: false,
        reason: 'Sin datos comparables: el periodo anterior está fuera del histórico disponible.',
      },
      cards: baseData.cards.map((card) => ({
        ...card,
        previous_value: null,
        delta_abs: null,
        delta_pct: null,
        status: 'sin_datos' as const,
      })),
    };
    state.useApi = () => ({ data: noComparison, loading: false, error: null, reload: () => {} });
    render(<ControlCenterSection />);
    expect(
      screen.getByText('Sin datos comparables: el periodo anterior está fuera del histórico disponible.'),
    ).toBeInTheDocument();
    expect(screen.getAllByText('Sin datos').length).toBeGreaterThan(0);
  });
});
