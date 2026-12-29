import { describe, expect, it } from 'vitest';
import type { ControlMonthlyPoint } from '../types';
import { kpiReport, monthlyControlReport } from './controlReport';
import type { KpiRead } from '../types';

const row: ControlMonthlyPoint = {
  month: '2026-12', label: 'Dic 2026', days: 31,
  mined_tonnes: 100, processed_tonnes: 90, processed_tpd: 3,
  copper_fine_tonnes: 1, concentrate_tonnes: 2, head_grade_pct: 0.5,
  recovery_pct: 85, energy_kwh: 1000, water_m3: 200,
  energy_kwh_per_t: null, water_m3_per_t: 0, active_headcount: null,
  lost_time_accidents: 0, total_incidents: 1,
};

describe('monthlyControlReport', () => {
  it('conserva ceros y deja vacías las observaciones ausentes', () => {
    const [header, record] = monthlyControlReport([row], 'synthetic_demo').split('\r\n');
    expect(header).toContain('Energía (kWh/t),Agua (m³/t),Personal activo');
    expect(record).toBe('synthetic_demo,2026-12,31,100,90,3,1,2,0.5,85,1000,200,,0,,0,1');
  });

  it('escapa comas y comillas en la clasificación', () => {
    expect(monthlyControlReport([row], 'Demo, "Andes"')).toContain('"Demo, ""Andes"""');
  });
});

describe('kpiReport', () => {
  it('exporta indicadores sin observación conservando campos vacíos', () => {
    const row: KpiRead = {
      code: 'K1', name: 'Producción', description: null, domain_code: 'OPS',
      domain_name: 'Operaciones', unit: 't/d', period_label: null,
      value: null, target_value: 100, assessment_mode: 'higher',
      status: 'sin_datos', status_label: 'Sin datos', status_reason: '',
      attainment_pct: null, area_code: null, area_name: null, installation_code: null,
      dataset: null, is_executive: true, sort_order: 1,
    };
    expect(kpiReport([row]).split('\r\n')[1]).toBe('K1,Producción,,t/d,,100,Sin datos,');
  });
});
