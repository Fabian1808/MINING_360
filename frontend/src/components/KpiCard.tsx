import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';
import type { KpiRead } from '../types';
import { STATUS_META, formatKpiValue, formatNumber, formatPercent } from '../lib/format';
import { ClassificationBadge, StatusBadge } from './ui';

function attainmentColor(attainment: number | null): string {
  if (attainment === null) return '#64748B';
  if (attainment >= 100) return '#22C55E';
  if (attainment >= 95) return '#F59E0B';
  return '#EF4444';
}

function Variation({ kpi, hasValue }: { kpi: KpiRead; hasValue: boolean }) {
  if (!hasValue || kpi.attainment_pct === null) {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-ink-400">
        <Minus className="h-3.5 w-3.5" aria-hidden /> Sin variación calculable
      </span>
    );
  }
  const above = kpi.attainment_pct >= 100;
  const below = kpi.attainment_pct < 95;
  const tone = above ? 'text-emerald-400' : below ? 'text-red-400' : 'text-amber-400';
  const Icon = above ? ArrowUpRight : below ? ArrowDownRight : Minus;
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-medium ${tone}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden />
      {formatPercent(kpi.attainment_pct)} de cumplimiento
    </span>
  );
}

export function KpiCard({ kpi, compact = false }: { kpi: KpiRead; compact?: boolean }) {
  const hasValue = kpi.value !== null && kpi.value !== undefined;
  const value = formatKpiValue(kpi.value, kpi.unit);
  const meta = STATUS_META[kpi.status] ?? STATUS_META.sin_datos;
  const target = kpi.target_value !== null ? formatKpiValue(kpi.target_value, kpi.unit) : null;
  const barPct =
    kpi.attainment_pct !== null ? Math.max(4, Math.min(100, kpi.attainment_pct)) : 0;

  return (
    <article
      className="panel group flex flex-col overflow-hidden p-4"
      title={kpi.status_reason}
      data-testid={`kpi-card-${kpi.code}`}
    >
      <span className="absolute inset-x-0 top-0 h-0.5" style={{ backgroundColor: meta.color }} aria-hidden />
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="eyebrow truncate">{kpi.domain_name}</p>
          <h3 className="mt-1 line-clamp-2 text-sm font-semibold leading-snug text-ink-100">{kpi.name}</h3>
          <p className="mt-0.5 font-mono text-[0.68rem] text-ink-400">{kpi.code}</p>
        </div>
        <StatusBadge status={kpi.status} />
      </div>

      <div className="mt-4 flex items-end justify-between gap-3">
        <div className="min-w-0">
          {hasValue ? (
            <p className="flex flex-wrap items-baseline gap-x-1.5">
              <span className="headline num text-3xl leading-none text-white">{value.text}</span>
              {value.unit && <span className="text-sm font-medium text-ink-300">{value.unit}</span>}
            </p>
          ) : (
            <p className="headline text-2xl leading-none text-ink-400">Sin datos</p>
          )}
          <p className="mt-1 text-[0.7rem] text-ink-400">
            {target ? (
              <>
                Meta: <span className="num text-ink-200">{target.text}{target.unit ? ` ${target.unit}` : ''}</span>
              </>
            ) : (
              'Sin meta definida para el periodo'
            )}
          </p>
        </div>
        {kpi.attainment_pct !== null && (
          <div className="shrink-0 text-right">
            <p className="headline num text-xl" style={{ color: attainmentColor(kpi.attainment_pct) }}>
              {formatNumber(kpi.attainment_pct, 1)}%
            </p>
            <p className="text-[0.65rem] uppercase tracking-wider text-ink-400">Cumplimiento</p>
          </div>
        )}
      </div>

      {!compact && (
        <>
          <div className="mt-3 h-1 w-full overflow-hidden rounded-full bg-ink-700" aria-hidden>
            <div
              className="h-full rounded-full transition-all"
              style={{
                width: `${hasValue ? barPct : 0}%`,
                backgroundColor: statusColor(kpi.status),
              }}
            />
          </div>
          <div className="mt-2.5 min-h-[1.25rem]">
            <Variation kpi={kpi} hasValue={hasValue} />
          </div>
          <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-ink-300">{kpi.status_reason}</p>
        </>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-ink-700/70 pt-3">
        {kpi.period_label && <span className="text-[0.68rem] text-ink-400">{kpi.period_label}</span>}
        <span className="ml-auto">
          <ClassificationBadge dataset={kpi.dataset} />
        </span>
      </div>
    </article>
  );
}

function statusColor(status: KpiRead['status']): string {
  return (STATUS_META[status] ?? STATUS_META.sin_datos).color;
}
