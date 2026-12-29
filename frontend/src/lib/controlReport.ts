import type { ControlMonthlyPoint, KpiRead } from '../types';

const columns = [
  ['month', 'Mes'],
  ['days', 'Días'],
  ['mined_tonnes', 'Extraídas (t)'],
  ['processed_tonnes', 'Procesadas (t)'],
  ['processed_tpd', 'Producción (t/d)'],
  ['copper_fine_tonnes', 'Cobre fino (t)'],
  ['concentrate_tonnes', 'Concentrado (t)'],
  ['head_grade_pct', 'Ley de cabeza (%)'],
  ['recovery_pct', 'Recuperación (%)'],
  ['energy_kwh', 'Energía (kWh)'],
  ['water_m3', 'Agua (m³)'],
  ['energy_kwh_per_t', 'Energía (kWh/t)'],
  ['water_m3_per_t', 'Agua (m³/t)'],
  ['active_headcount', 'Personal activo'],
  ['lost_time_accidents', 'Accidentes con tiempo perdido'],
  ['total_incidents', 'Incidentes'],
] as const satisfies ReadonlyArray<readonly [keyof ControlMonthlyPoint, string]>;

function csvCell(value: string | number | null): string {
  if (value === null) return '';
  const text = String(value);
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function monthlyControlReport(rows: ControlMonthlyPoint[], classification: string): string {
  return [
    ['Clasificación', ...columns.map(([, label]) => label)].map(csvCell).join(','),
    ...rows.map((row) => [classification, ...columns.map(([key]) => row[key])].map(csvCell).join(',')),
  ].join('\r\n');
}

export function downloadMonthlyControlReport(rows: ControlMonthlyPoint[], classification: string): void {
  if (!rows.length) return;
  downloadCsv(monthlyControlReport(rows, classification), `mining360-produccion-${rows[0].month}-${rows[rows.length - 1].month}.csv`);
}

export function kpiReport(rows: KpiRead[]): string {
  return [
    ['Código', 'Indicador', 'Período', 'Unidad', 'Valor', 'Meta', 'Estado', 'Clasificación'],
    ...rows.map((row) => [row.code, row.name, row.period_label, row.unit, row.value, row.target_value, row.status_label, row.dataset?.classification ?? null]),
  ].map((row) => row.map(csvCell).join(',')).join('\r\n');
}

export function downloadCsv(content: string, filename: string): void {
  const blob = new Blob(['\uFEFF', content], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
