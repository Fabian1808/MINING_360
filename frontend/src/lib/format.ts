import type { KpiStatus } from '../types';

const numberFormatter = new Intl.NumberFormat('es-PE', {
  maximumFractionDigits: 2,
});

const compactFormatter = new Intl.NumberFormat('es-PE', {
  notation: 'compact',
  maximumFractionDigits: 1,
});

export function formatNumber(value: number | null | undefined, decimals?: number): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'No disponible';
  if (decimals !== undefined) {
    return value.toLocaleString('es-PE', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }
  return numberFormatter.format(value);
}

export function formatCurrencyUsd(value: number | null | undefined, compact = false): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'No disponible';
  if (compact) return `US$ ${compactFormatter.format(value)}`;
  return `US$ ${numberFormatter.format(value)}`;
}

export function formatPercent(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'No disponible';
  return `${value.toLocaleString('es-PE', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}%`;
}

export function formatDecimal(value: number | null | undefined, decimals = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'Sin datos';
  return value.toLocaleString('es-PE', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return 'Sin fecha';
  const date = new Date(value.length <= 10 ? `${value}T00:00:00` : value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString('es-PE', { day: '2-digit', month: 'short', year: 'numeric' });
}

export interface DisplayValue {
  text: string;
  unit: string | null;
}

/** Formatea el valor de un KPI según su unidad, sin inventar cifras cuando no hay dato. */
export function formatKpiValue(value: number | null, unit: string | null): DisplayValue {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return { text: 'Sin datos', unit: null };
  }
  const normalizedUnit = unit?.trim() ?? '';
  if (normalizedUnit === 'USD') {
    return { text: formatCurrencyUsd(value), unit: null };
  }
  if (normalizedUnit === '%') {
    return { text: formatNumber(value), unit: '%' };
  }
  const decimals = Math.abs(value) >= 1000 || Number.isInteger(value) ? 0 : 2;
  return {
    text: value.toLocaleString('es-PE', {
      minimumFractionDigits: 0,
      maximumFractionDigits: decimals,
    }),
    unit: unit || null,
  };
}

export const STATUS_META: Record<KpiStatus, { label: string; color: string; bg: string; border: string; text: string }> = {
  en_plan: {
    label: 'En plan',
    color: '#22C55E',
    bg: 'bg-emerald-500/10',
    border: 'border-emerald-500/30',
    text: 'text-emerald-400',
  },
  alerta: {
    label: 'Desviación moderada',
    color: '#F59E0B',
    bg: 'bg-amber-500/10',
    border: 'border-amber-500/30',
    text: 'text-amber-400',
  },
  critico: {
    label: 'Desviación crítica',
    color: '#EF4444',
    bg: 'bg-red-500/10',
    border: 'border-red-500/30',
    text: 'text-red-400',
  },
  sin_datos: {
    label: 'Sin datos',
    color: '#64748B',
    bg: 'bg-slate-500/10',
    border: 'border-slate-500/30',
    text: 'text-slate-400',
  },
};

export function statusLabel(status: KpiStatus, fallback?: string): string {
  return fallback ?? STATUS_META[status].label;
}

export const EMPLOYEE_STATUS_META: Record<string, { label: string; bg: string; border: string; text: string }> = {
  activo: { label: 'Activo', bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400' },
  licencia: { label: 'En licencia', bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400' },
  cesado: { label: 'Cesado', bg: 'bg-ink-700/50', border: 'border-ink-600', text: 'text-ink-300' },
};

export function severityRank(status: KpiStatus): number {
  return { critico: 0, alerta: 1, sin_datos: 2, en_plan: 3 }[status];
}

export function humanizeToken(value: string): string {
  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function normalizeText(value: string): string {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}
