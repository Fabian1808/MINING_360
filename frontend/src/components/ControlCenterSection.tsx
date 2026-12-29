import { useMemo, useState } from 'react';
import type { EChartsOption } from 'echarts';
import { CalendarRange, Download, Gauge, GitCompareArrows, TrendingUp, Users } from 'lucide-react';
import { downloadMonthlyControlReport } from '../lib/controlReport';
import { useApi } from '../hooks/useApi';
import type {
  ControlCenterCard,
  ControlCenterResponse,
  ControlManagementRow,
  ControlMonthlyPoint,
} from '../types';
import {
  formatDate,
  formatDecimal,
  formatNumber,
  formatPercent,
} from '../lib/format';
import { EChart } from './EChart';
import { ErrorState, LoadingState, Panel, StatTile } from './ui';

function formatCardValue(card: ControlCenterCard): string {
  if (card.value === null) return 'Sin datos';
  const value = card.value;
  const unit = card.unit ?? '';
  if (unit === '%') return formatPercent(value);
  if (unit === 't') {
    if (Math.abs(value) >= 1_000_000) return `${formatNumber(value / 1_000_000, 2)} Mt`;
    return `${formatNumber(value, 0)} t`;
  }
  if (unit === 't/d') return `${formatNumber(value, 0)} t/d`;
  if (unit === 'personas' || unit === 'eventos') return formatNumber(value, 0);
  return `${formatNumber(value, 2)} ${unit}`.trim();
}

function formatPreviousValue(card: ControlCenterCard): string {
  if (card.previous_value === null) return 'Sin datos';
  const unit = card.unit ?? '';
  if (unit === '%') return formatPercent(card.previous_value);
  if (unit === 't' && Math.abs(card.previous_value) >= 1_000_000) {
    return `${formatNumber(card.previous_value / 1_000_000, 2)} Mt`;
  }
  if (unit === 'personas' || unit === 'eventos') return formatNumber(card.previous_value, 0);
  if (unit === 't/d') return `${formatNumber(card.previous_value, 0)} t/d`;
  return `${formatNumber(card.previous_value, 2)} ${unit}`.trim();
}

const CARD_STATUS_META: Record<
  ControlCenterCard['status'],
  { label: string; color: string; background: string }
> = {
  mejora: { label: 'Mejora', color: '#34D399', background: 'rgba(52,211,153,0.12)' },
  deterioro: { label: 'Deterioro', color: '#F87171', background: 'rgba(248,113,113,0.12)' },
  sin_cambio: { label: 'Sin cambio', color: '#9CA7AF', background: 'rgba(156,167,175,0.12)' },
  sin_datos: { label: 'Sin datos', color: '#9CA7AF', background: 'rgba(156,167,175,0.12)' },
};

function ComparisonCard({
  card,
  comparisonLabel,
}: {
  card: ControlCenterCard;
  comparisonLabel: string;
}) {
  const meta = CARD_STATUS_META[card.status];
  const direction = card.delta_abs === null ? null : card.delta_abs > 0 ? '▲' : card.delta_abs < 0 ? '▼' : '■';
  const deltaText =
    card.delta_pct !== null
      ? `${card.delta_pct > 0 ? '+' : ''}${formatNumber(card.delta_pct, 1)}%`
      : card.delta_abs !== null
        ? `${card.delta_abs > 0 ? '+' : ''}${formatNumber(card.delta_abs, 2)} ${card.unit ?? ''}`.trim()
        : 'Sin datos';
  return (
    <div className="panel p-4">
      <div className="flex items-start justify-between gap-2">
        <p className="eyebrow">{card.label}</p>
        <span
          className="rounded-sm border px-1.5 py-0.5 text-[0.62rem] font-medium uppercase tracking-wide"
          style={{ color: meta.color, borderColor: `${meta.color}55`, background: meta.background }}
        >
          {meta.label}
        </span>
      </div>
      <p className="headline num mt-1.5 text-2xl text-white">{formatCardValue(card)}</p>
      <div className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[0.68rem]">
        <span
          className={`num inline-flex items-center gap-1 font-medium ${
            card.status === 'mejora'
              ? 'text-emerald-400'
              : card.status === 'deterioro'
                ? 'text-red-400'
                : 'text-ink-400'
          }`}
        >
          {direction && <span aria-hidden>{direction}</span>}
          {deltaText}
        </span>
        <span className="text-ink-500">vs {comparisonLabel}</span>
      </div>
      <p className="mt-1 text-[0.65rem] text-ink-400">
        Periodo anterior: <span className="num text-ink-300">{formatPreviousValue(card)}</span>
      </p>
      {card.detail && <p className="mt-1.5 text-[0.65rem] leading-relaxed text-ink-400">{card.detail}</p>}
    </div>
  );
}

function ManagementTable({ rows }: { rows: ControlManagementRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[820px] text-left text-xs">
        <thead>
          <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
            <th className="px-3 py-2 font-medium">Gerencia</th>
            <th className="px-3 py-2 text-right font-medium">Headcount</th>
            <th className="px-3 py-2 text-right font-medium">Activos</th>
            <th className="px-3 py-2 text-right font-medium">Ausentismo</th>
            <th className="px-3 py-2 text-right font-medium">Horas extra</th>
            <th className="px-3 py-2 text-right font-medium">Altas</th>
            <th className="px-3 py-2 text-right font-medium">Bajas</th>
            <th className="px-3 py-2 text-right font-medium">Incidentes</th>
            <th className="px-3 py-2 text-right font-medium">Acc. tiempo perdido</th>
            <th className="px-3 py-2 text-right font-medium">SSOMA abiertas</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-800 text-ink-200">
          {rows.map((row) => (
            <tr key={row.gerencia_code} className="hover:bg-ink-800/40">
              <td className="px-3 py-2">
                <p className="font-medium text-ink-100">{row.gerencia_name}</p>
                <p className="font-mono text-[0.62rem] text-ink-400">{row.gerencia_code}</p>
              </td>
              <td className="num px-3 py-2 text-right">{row.headcount}</td>
              <td className="num px-3 py-2 text-right text-emerald-300">{row.active_headcount}</td>
              <td className="num px-3 py-2 text-right">
                {row.absenteeism_pct !== null ? formatPercent(row.absenteeism_pct) : 'Sin datos'}
              </td>
              <td className="num px-3 py-2 text-right">
                {row.overtime_hours !== null ? formatNumber(row.overtime_hours, 1) : 'Sin datos'}
              </td>
              <td className="num px-3 py-2 text-right">{row.new_hires}</td>
              <td className="num px-3 py-2 text-right">{row.terminations}</td>
              <td className="num px-3 py-2 text-right">{row.incidents}</td>
              <td
                className={`num px-3 py-2 text-right ${
                  row.lost_time_accidents > 0 ? 'font-semibold text-red-400' : ''
                }`}
              >
                {row.lost_time_accidents}
              </td>
              <td className="num px-3 py-2 text-right">{row.safety_actions_open}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MonthlyTable({ rows }: { rows: ControlMonthlyPoint[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[980px] text-left text-xs">
        <thead>
          <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
            <th className="px-3 py-2 font-medium">Mes</th>
            <th className="px-3 py-2 text-right font-medium">Días</th>
            <th className="px-3 py-2 text-right font-medium">Extraídas (t)</th>
            <th className="px-3 py-2 text-right font-medium">Procesadas (t)</th>
            <th className="px-3 py-2 text-right font-medium">Prod. (t/d)</th>
            <th className="px-3 py-2 text-right font-medium">Recuperación</th>
            <th className="px-3 py-2 text-right font-medium">Energía (kWh/t)</th>
            <th className="px-3 py-2 text-right font-medium">Agua (m³/t)</th>
            <th className="px-3 py-2 text-right font-medium">Activos</th>
            <th className="px-3 py-2 text-right font-medium">Acc. tiempo perdido</th>
            <th className="px-3 py-2 text-right font-medium">Incidentes</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-800 text-ink-200">
          {rows.map((row) => (
            <tr key={row.month} className="hover:bg-ink-800/40">
              <td className="whitespace-nowrap px-3 py-2 font-medium text-ink-100">{row.label}</td>
              <td className="num px-3 py-2 text-right">{row.days}</td>
              <td className="num px-3 py-2 text-right">{formatNumber(row.mined_tonnes, 0)}</td>
              <td className="num px-3 py-2 text-right">{formatNumber(row.processed_tonnes, 0)}</td>
              <td className="num px-3 py-2 text-right">{formatNumber(row.processed_tpd, 0)}</td>
              <td className="num px-3 py-2 text-right">{formatPercent(row.recovery_pct)}</td>
              <td className="num px-3 py-2 text-right">{formatDecimal(row.energy_kwh_per_t, 2)}</td>
              <td className="num px-3 py-2 text-right">{formatDecimal(row.water_m3_per_t, 2)}</td>
              <td className="num px-3 py-2 text-right">
                {row.active_headcount !== null ? formatNumber(row.active_headcount, 0) : 'Sin datos'}
              </td>
              <td
                className={`num px-3 py-2 text-right ${
                  row.lost_time_accidents > 0 ? 'font-semibold text-red-400' : ''
                }`}
              >
                {row.lost_time_accidents}
              </td>
              <td className="num px-3 py-2 text-right">{row.total_incidents}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ControlCenterSection() {
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [compareStart, setCompareStart] = useState('');
  const [compareEnd, setCompareEnd] = useState('');
  const [trendCode, setTrendCode] = useState('processed_tpd');

  const query = useMemo(() => {
    const params = new URLSearchParams();
    if (start) params.set('start', start);
    if (end) params.set('end', end);
    if (compareStart && compareEnd) {
      params.set('compare_start', compareStart);
      params.set('compare_end', compareEnd);
    }
    const text = params.toString();
    return text ? `?${text}` : '';
  }, [start, end, compareStart, compareEnd]);

  const { data, loading, error, reload } = useApi<ControlCenterResponse>(
    `/executive/control-center${query}`,
  );

  const selectedTrend = useMemo(() => {
    if (!data) return null;
    return data.trends.find((trend) => trend.code === trendCode) ?? data.trends[0] ?? null;
  }, [data, trendCode]);

  const trendOption = useMemo<EChartsOption | null>(() => {
    if (!selectedTrend) return null;
    return {
      backgroundColor: 'transparent',
      grid: { left: 12, right: 22, top: 34, bottom: 8, containLabel: true },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#11161a',
        borderColor: '#27333c',
        textStyle: { color: '#e1e7ec', fontSize: 12 },
        valueFormatter: (value) =>
          value === null || value === undefined
            ? 'Sin datos'
            : `${formatNumber(Number(value), 2)} ${selectedTrend.unit ?? ''}`.trim(),
      },
      xAxis: {
        type: 'category',
        data: selectedTrend.points.map((point) => point.label.split(' · ')[0]),
        axisLine: { lineStyle: { color: '#27333c' } },
        axisTick: { show: false },
        axisLabel: { color: '#b8c2ca', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        scale: true,
        splitLine: { lineStyle: { color: 'rgba(60,74,86,0.35)' } },
        axisLabel: { color: '#8b98a2', fontSize: 10 },
      },
      series: [
        {
          name: selectedTrend.label,
          type: 'line',
          smooth: true,
          symbolSize: 6,
          connectNulls: false,
          data: selectedTrend.points.map((point) => point.value),
          lineStyle: { color: '#FF5500', width: 2.5 },
          itemStyle: { color: '#FF5500' },
          areaStyle: { color: 'rgba(255,85,0,0.12)' },
        },
      ],
    };
  }, [selectedTrend]);

  const dailyOption = useMemo<EChartsOption | null>(() => {
    if (!data || data.daily_production.length === 0) return null;
    const points = data.daily_production;
    return {
      backgroundColor: 'transparent',
      grid: { left: 12, right: 18, top: 36, bottom: 8, containLabel: true },
      legend: {
        top: 0,
        right: 0,
        textStyle: { color: '#8b98a2', fontSize: 11 },
        itemWidth: 10,
        itemHeight: 10,
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#11161a',
        borderColor: '#27333c',
        textStyle: { color: '#e1e7ec', fontSize: 12 },
        valueFormatter: (value) => `${formatNumber(Number(value), 0)} t`,
      },
      xAxis: {
        type: 'category',
        data: points.map((point) => point.date.slice(5)),
        axisLine: { lineStyle: { color: '#27333c' } },
        axisTick: { show: false },
        axisLabel: { color: '#b8c2ca', fontSize: 10, interval: Math.max(0, Math.floor(points.length / 10) - 1) },
      },
      yAxis: {
        type: 'value',
        scale: true,
        splitLine: { lineStyle: { color: 'rgba(60,74,86,0.35)' } },
        axisLabel: { color: '#8b98a2', fontSize: 10 },
      },
      series: [
        {
          name: 'Procesado (t/d)',
          type: 'line',
          smooth: true,
          showSymbol: false,
          data: points.map((point) => point.processed_tonnes),
          lineStyle: { color: '#FF5500', width: 2 },
          itemStyle: { color: '#FF5500' },
        },
        {
          name: 'Extraído (t/d)',
          type: 'line',
          smooth: true,
          showSymbol: false,
          data: points.map((point) => point.mined_tonnes),
          lineStyle: { color: '#38BDF8', width: 1.8 },
          itemStyle: { color: '#38BDF8' },
        },
      ],
    };
  }, [data]);

  if (loading && !data) {
    return <LoadingState label="Cargando Centro de Control 360…" />;
  }
  if (error && !data) {
    return <ErrorState message={error} onRetry={reload} />;
  }
  if (!data) return null;

  const startValue = start || data.filters.selected_start;
  const endValue = end || data.filters.selected_end;
  const compareStartValue = compareStart || data.filters.compare_start || '';
  const compareEndValue = compareEnd || data.filters.compare_end || '';

  const handleStartChange = (value: string) => {
    const currentEnd = end || data.filters.selected_end;
    setStart(value);
    setEnd(value > currentEnd ? value : currentEnd);
    setCompareStart('');
    setCompareEnd('');
  };
  const handleEndChange = (value: string) => {
    const currentStart = start || data.filters.selected_start;
    setEnd(value);
    setStart(value < currentStart ? value : currentStart);
    setCompareStart('');
    setCompareEnd('');
  };
  const handleCompareStartChange = (value: string) => {
    const currentEnd = compareEnd || data.filters.compare_end || value;
    setCompareStart(value);
    setCompareEnd(value > currentEnd ? value : currentEnd);
  };
  const handleCompareEndChange = (value: string) => {
    const currentStart = compareStart || data.filters.compare_start || value;
    setCompareStart(value < currentStart ? value : currentStart);
    setCompareEnd(value);
  };

  const selectClass =
    'rounded-sm border border-ink-600 bg-ink-900 px-2 py-1.5 text-xs text-ink-100 focus:border-brand focus:outline-none';

  return (
    <section className="space-y-4" aria-label="Centro de Control 360">
      <div className="panel p-4">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex items-start gap-2.5">
            <CalendarRange className="mt-1 h-5 w-5 shrink-0 text-brand" aria-hidden />
            <div>
              <p className="eyebrow">Fase 3 · Evolución del Centro de Control 360</p>
              <h2 className="headline mt-0.5 text-2xl text-white">Filtros de período y comparación</h2>
              <p className="mt-0.5 text-xs text-ink-300">
                {data.period.label} · {data.period.months.length} mes(es) seleccionados ·{' '}
                {loading ? 'Actualizando…' : 'Serie sintética de 12 meses'}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <button
              type="button"
              disabled={loading || !!error || data.monthly_production.length === 0}
              onClick={() => downloadMonthlyControlReport(data.monthly_production, data.classification_label)}
              className="inline-flex items-center gap-1.5 rounded-sm border border-brand/40 bg-brand/10 px-3 py-2 text-xs text-brand-bright disabled:opacity-40"
            >
              <Download className="h-4 w-4" aria-hidden />
              Exportar producción mensual CSV
            </button>
            <label className="flex flex-col gap-1 text-[0.65rem] uppercase tracking-wide text-ink-400">
              Periodo desde
              <select
                aria-label="Periodo desde"
                className={selectClass}
                value={startValue}
                onChange={(event) => handleStartChange(event.target.value)}
              >
                {data.filters.available_periods.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[0.65rem] uppercase tracking-wide text-ink-400">
              Periodo hasta
              <select
                aria-label="Periodo hasta"
                className={selectClass}
                value={endValue}
                onChange={(event) => handleEndChange(event.target.value)}
              >
                {data.filters.available_periods.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <span className="hidden self-end px-1 pb-1.5 text-ink-500 xl:inline" aria-hidden>
              <GitCompareArrows className="h-4 w-4" />
            </span>
            <label className="flex flex-col gap-1 text-[0.65rem] uppercase tracking-wide text-ink-400">
              Comparación desde
              <select
                aria-label="Comparación desde"
                className={selectClass}
                value={compareStartValue}
                onChange={(event) => handleCompareStartChange(event.target.value)}
              >
                {data.filters.available_periods.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-[0.65rem] uppercase tracking-wide text-ink-400">
              Comparación hasta
              <select
                aria-label="Comparación hasta"
                className={selectClass}
                value={compareEndValue}
                onChange={(event) => handleCompareEndChange(event.target.value)}
              >
                {data.filters.available_periods.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        {!data.comparison.available && (
          <p className="mt-3 rounded-sm border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
            {data.comparison.reason ?? 'Sin datos comparables para el periodo seleccionado.'}
          </p>
        )}
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {data.cards.map((card) => (
          <ComparisonCard key={card.code} card={card} comparisonLabel={data.comparison.label} />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel
          title="Tendencia de 12 meses"
          subtitle={`${selectedTrend?.label ?? 'Indicador'} · curva mensual sintética Ene–Dic 2026`}
          actions={
            <select
              aria-label="Indicador de tendencia"
              value={selectedTrend?.code ?? ''}
              onChange={(event) => setTrendCode(event.target.value)}
              className={selectClass}
            >
              {data.trends.map((trend) => (
                <option key={trend.code} value={trend.code}>
                  {trend.label}
                </option>
              ))}
            </select>
          }
        >
          {trendOption ? (
            <div className="p-2">
              <EChart
                option={trendOption}
                height={290}
                ariaLabel={`Tendencia 12 meses de ${selectedTrend?.label ?? 'indicador'}`}
              />
            </div>
          ) : (
            <p className="p-4 text-sm text-ink-400">Sin datos</p>
          )}
        </Panel>

        <Panel
          title="Producción diaria del periodo"
          subtitle={`${data.daily_production.length} días con registro entre ${formatDate(data.period.start_date)} y ${formatDate(data.period.end_date)}`}
        >
          {dailyOption ? (
            <div className="p-2">
              <EChart
                option={dailyOption}
                height={290}
                ariaLabel="Producción diaria extraída y procesada del periodo"
              />
            </div>
          ) : (
            <p className="p-4 text-sm text-ink-400">Sin datos</p>
          )}
        </Panel>
      </div>

      <Panel
        title="Producción mensual"
        subtitle="Cadena operativa mensual de los últimos 12 meses: extracción, procesado, recuperación, energía, agua, personal y accidentabilidad."
        bodyClassName="overflow-x-auto"
      >
        <MonthlyTable rows={data.monthly_production} />
      </Panel>

      <Panel
        title="Resumen por gerencia"
        subtitle={`Headcount, ausentismo, horas extra, incidentes y acciones SSOMA del periodo ${data.period.label}.`}
        actions={<Users className="h-4 w-4 text-brand" aria-hidden />}
        bodyClassName="overflow-x-auto"
      >
        <ManagementTable rows={data.management_summary} />
      </Panel>

      <div className="grid gap-3 sm:grid-cols-3">
        <StatTile
          label="Días del periodo"
          value={data.daily_production.length}
          hint={`${formatDate(data.period.start_date)} – ${formatDate(data.period.end_date)}`}
          icon={<Gauge className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Gerencia con más personal"
          value={
            [...data.management_summary].sort((a, b) => b.active_headcount - a.active_headcount)[0]
              ?.gerencia_name ?? 'Sin datos'
          }
          hint="Personal activo del último corte del periodo"
          icon={<Users className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Curvas disponibles"
          value={data.trends.length}
          hint="Indicadores con serie mensual de 12 meses"
          accent="#38BDF8"
          icon={<TrendingUp className="h-4 w-4" aria-hidden />}
        />
      </div>
    </section>
  );
}
