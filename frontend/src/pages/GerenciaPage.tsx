import type { EChartsOption } from 'echarts';
import { useMemo } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Building2, ClipboardList, Database, MapPin, Users } from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { GerenciaChartBlock, GerenciaModuleResponse, GerenciaTableBlock } from '../types';
import { formatDate } from '../lib/format';
import { EChart } from '../components/EChart';
import { KpiCard } from '../components/KpiCard';
import {
  ClassificationBadge,
  DataBannerStrip,
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  StatTile,
  StatusBadge,
} from '../components/ui';

const PALETTE = ['#FF5500', '#38BDF8', '#22C55E', '#F59E0B', '#A78BFA', '#F472B6', '#2DD4BF'];

const TABLE_GRID: Record<string, string> = {
  monthly_production: 'min-w-[980px]',
  operations_installations: 'min-w-[720px]',
  operations_areas: 'min-w-[640px]',
  assets: 'min-w-[900px]',
  work_orders: 'min-w-[900px]',
  materials: 'min-w-[900px]',
  purchase_orders: 'min-w-[860px]',
  purchase_requests: 'min-w-[900px]',
  suppliers: 'min-w-[760px]',
  budget_lines: 'min-w-[860px]',
  monthly_cost: 'min-w-[620px]',
  headcount_by_gerencia: 'min-w-[760px]',
  trainings: 'min-w-[900px]',
  attendance: 'min-w-[760px]',
  incidents: 'min-w-[860px]',
  safety_actions: 'min-w-[900px]',
  monitoring: 'min-w-[860px]',
  resources: 'min-w-[820px]',
  datasets: 'min-w-[860px]',
  import_jobs: 'min-w-[920px]',
  projects: 'min-w-[1000px]',
  milestones: 'min-w-[860px]',
  contracts: 'min-w-[860px]',
  shipments: 'min-w-[960px]',
  sales: 'min-w-[860px]',
  customers: 'min-w-[860px]',
};

function buildChartOption(chart: GerenciaChartBlock): EChartsOption {
  const base: EChartsOption = {
    backgroundColor: 'transparent',
    color: PALETTE,
    tooltip: { trigger: chart.chart_type === 'donut' ? 'item' : 'axis' },
  };

  if (chart.chart_type === 'donut') {
    const series = chart.series[0];
    const data = chart.categories.map((name, index) => ({
      name,
      value: series?.values[index] ?? 0,
    }));
    return {
      ...base,
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: {
        bottom: 0,
        textStyle: { color: '#9CA7AF', fontSize: 10 },
        type: 'scroll',
      },
      series: [
        {
          name: series?.name ?? chart.title,
          type: 'pie',
          radius: ['42%', '68%'],
          center: ['50%', '44%'],
          avoidLabelOverlap: true,
          itemStyle: { borderColor: '#11161A', borderWidth: 2 },
          label: { color: '#C7D0D6', fontSize: 10 },
          data,
        },
      ],
    };
  }

  const multi = chart.series.length > 1;
  return {
    ...base,
    grid: { left: 58, right: 20, top: multi ? 42 : 24, bottom: chart.categories.length > 8 ? 62 : 36 },
    legend: multi
      ? { top: 0, textStyle: { color: '#9CA7AF', fontSize: 10 } }
      : undefined,
    xAxis: {
      type: 'category',
      data: chart.categories,
      axisLabel: {
        color: '#9CA7AF',
        fontSize: 10,
        interval: 0,
        rotate: chart.categories.length > 8 ? 32 : 0,
      },
      axisLine: { lineStyle: { color: '#2A3640' } },
    },
    yAxis: {
      type: 'value',
      scale: true,
      axisLabel: { color: '#9CA7AF', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } },
    },
    series: chart.series.map((series, index) => {
      const color = PALETTE[index % PALETTE.length];
      if (chart.chart_type === 'line') {
        return {
          name: series.name,
          type: 'line' as const,
          smooth: true,
          symbolSize: 5,
          connectNulls: false,
          data: series.values,
          lineStyle: { color, width: 2.2 },
          itemStyle: { color },
        };
      }
      return {
        name: series.name,
        type: 'bar' as const,
        barMaxWidth: 34,
        data: series.values,
        itemStyle: { color, borderRadius: [2, 2, 0, 0] },
      };
    }),
  };
}

function ModuleChart({ chart }: { chart: GerenciaChartBlock }) {
  const option = useMemo(() => buildChartOption(chart), [chart]);
  const hasData = chart.series.some((series) => series.values.some((value) => value !== null));
  return (
    <Panel title={chart.title} subtitle={chart.subtitle ?? undefined} data-testid={`chart-${chart.key}`}>
      {!hasData ? (
        <EmptyState message="Sin datos" hint="No hay valores observados para construir este gráfico." />
      ) : (
        <div className="px-2 pb-3 pt-2">
          <EChart option={option} height={300} ariaLabel={chart.title} />
        </div>
      )}
    </Panel>
  );
}

function ModuleTable({ table }: { table: GerenciaTableBlock }) {
  return (
    <Panel
      title={table.title}
      subtitle={table.subtitle ?? undefined}
      actions={
        <span className="rounded-sm border border-ink-700 bg-ink-900 px-2 py-0.5 text-[0.68rem] text-ink-300">
          {table.rows.length} registros
        </span>
      }
      data-testid={`table-${table.key}`}
    >
      {table.rows.length === 0 ? (
        <EmptyState message="Sin datos" hint="No existen registros para esta tabla en el periodo de corte." />
      ) : (
        <div className="max-h-[26rem] overflow-auto">
          <table className={`w-full text-left text-xs ${TABLE_GRID[table.key] ?? 'min-w-[720px]'}`}>
            <thead className="sticky top-0 z-10 bg-ink-900">
              <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                {table.columns.map((column) => (
                  <th
                    key={column.key}
                    className={`whitespace-nowrap px-3 py-2 font-medium ${
                      column.align === 'right' ? 'text-right' : 'text-left'
                    }`}
                  >
                    {column.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-ink-800 text-ink-200">
              {table.rows.map((row, index) => (
                <tr key={index} className="hover:bg-ink-800/40">
                  {table.columns.map((column) => (
                    <td
                      key={column.key}
                      className={`whitespace-nowrap px-3 py-2 ${
                        column.align === 'right' ? 'num text-right' : 'text-left'
                      } ${column.key === 'description' ? 'max-w-[22rem] whitespace-normal' : ''}`}
                    >
                      {row[column.key] ?? 'Sin datos'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

export function GerenciaPage() {
  const { code } = useParams<{ code: string }>();
  const { data, loading, error, reload } = useApi<GerenciaModuleResponse>(
    code ? `/gerencias/${code}` : null,
  );

  if (loading && !data) {
    return <LoadingState label="Cargando módulo de gerencia…" />;
  }
  if (error && !data) {
    return (
      <div className="space-y-4">
        <Link
          to="/gerencias"
          className="inline-flex items-center gap-1.5 text-xs text-ink-300 transition hover:text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Volver a Gerencias
        </Link>
        <ErrorState message={error} onRetry={reload} title="Módulo de gerencia no disponible" />
      </div>
    );
  }
  if (!data) {
    return <EmptyState message="Sin datos" hint="No se encontró información para esta gerencia." />;
  }

  const { gerencia } = data;

  return (
    <div className="space-y-5">
      <header className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <Link
            to="/gerencias"
            className="inline-flex items-center gap-1.5 text-xs text-ink-300 transition hover:text-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Gerencias
          </Link>
          <span className="text-ink-600">/</span>
          <span className="font-mono text-xs text-ink-400">{gerencia.code}</span>
        </div>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <p className="eyebrow flex items-center gap-1.5">
              <Building2 className="h-3.5 w-3.5 text-brand" aria-hidden />
              {data.unit_name}
            </p>
            <h1 className="headline mt-1 text-3xl text-white">{gerencia.name}</h1>
            {gerencia.description && (
              <p className="mt-1 max-w-3xl text-sm text-ink-300">{gerencia.description}</p>
            )}
          </div>
          <div className="flex flex-col items-start gap-2 sm:items-end">
              <button
                type="button"
                disabled={loading || !!error || data.kpis.length === 0}
                onClick={() => downloadCsv(kpiReport(data.kpis), `mining360-${gerencia.code}-kpi.csv`)}
                className="rounded-sm border border-brand/40 px-3 py-1.5 text-xs text-brand-bright disabled:opacity-40"
              >
                Exportar indicadores CSV
              </button>
            <StatusBadge status={data.status} label={data.status_label} size="md" />
            <p className="text-[0.68rem] uppercase tracking-wider text-ink-400">
              Corte de datos: {formatDate(data.as_of)}
            </p>
          </div>
        </div>
      </header>

      <DataBannerStrip label={data.classification_label} message={data.banner} />

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel
          title="Misión de la gerencia"
          subtitle={gerencia.short_name}
          className="lg:col-span-2"
        >
          <div className="space-y-4 px-4 py-4">
            <p className="text-sm leading-relaxed text-ink-200">
              {gerencia.mission ?? 'Sin misión registrada para esta gerencia.'}
            </p>
            {gerencia.manager && (
              <div className="flex flex-col gap-3 rounded-sm border border-ink-700 bg-ink-900/70 p-3 sm:flex-row sm:items-center">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-sm bg-brand/15 font-display text-base font-semibold text-brand-bright">
                  {gerencia.manager.full_name.slice(0, 1).toUpperCase()}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-[0.65rem] uppercase tracking-wider text-ink-400">Titular de la gerencia</p>
                  <p className="text-sm font-medium text-ink-100">{gerencia.manager.full_name}</p>
                  <p className="text-xs text-ink-300">{gerencia.manager.position}</p>
                </div>
                <div className="text-xs text-ink-400 sm:text-right">
                  <p>{gerencia.manager.email}</p>
                  <p>
                    {gerencia.manager.direct_reports_count} reportes directos · {gerencia.manager.status_label}
                  </p>
                </div>
              </div>
            )}
          </div>
        </Panel>

        <Panel title="Dotación y alcance" subtitle="Estructura sintética vigente al corte">
          <dl className="grid grid-cols-3 gap-3 px-4 py-4 text-center">
            <div>
              <dt className="text-[0.62rem] uppercase tracking-wider text-ink-400">Personas</dt>
              <dd className="headline num mt-1 text-2xl text-white">{gerencia.headcount}</dd>
            </div>
            <div>
              <dt className="text-[0.62rem] uppercase tracking-wider text-ink-400">Activos</dt>
              <dd className="headline num mt-1 text-2xl text-white">{gerencia.active_headcount}</dd>
            </div>
            <div>
              <dt className="text-[0.62rem] uppercase tracking-wider text-ink-400">Áreas</dt>
              <dd className="headline num mt-1 text-2xl text-white">{gerencia.area_count}</dd>
            </div>
          </dl>
          <div className="border-t border-ink-800 px-4 py-3 text-xs leading-relaxed text-ink-300">
            <p className="flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5 text-brand" aria-hidden />
              {gerencia.headcount} colaboradores sintéticos registrados en el organigrama.
            </p>
            <div className="mt-2 flex flex-wrap gap-3">
              <Link
                to={`/organization?gerencia=${gerencia.code}`}
                className="inline-flex text-xs font-medium text-brand-bright hover:underline"
              >
                Ver organigrama de la gerencia
              </Link>
              <Link
                to={`/digital-twin?gerencia=${gerencia.code}`}
                className="inline-flex text-xs font-medium text-brand-bright hover:underline"
              >
                Ver instalaciones en 3D
              </Link>
            </div>
          </div>
        </Panel>
      </div>

      <section aria-label="Resumen ejecutivo de la gerencia" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {data.summary.map((tile) => (
          <StatTile
            key={tile.label}
            label={tile.label}
            value={tile.value}
            hint={tile.hint ?? undefined}
            accent={tile.accent ?? '#FF5500'}
            icon={<ClipboardList className="h-4 w-4" aria-hidden />}
          />
        ))}
      </section>

      <section aria-label="Indicadores de la gerencia" className="space-y-3">
        <div>
          <h2 className="headline text-xl text-white">Indicadores</h2>
          <p className="text-xs text-ink-300">
            {data.kpis.length} indicadores asignados a la gerencia; sin observación se muestra «Sin datos».
          </p>
        </div>
        {data.kpis.length === 0 ? (
          <EmptyState message="Sin datos" hint="La gerencia no tiene indicadores configurados." />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data.kpis.map((kpi) => (
              <KpiCard key={kpi.code} kpi={kpi} />
            ))}
          </div>
        )}
      </section>

      <section aria-label="Gráficos de la gerencia" className="space-y-3">
        <h2 className="headline text-xl text-white">Análisis visual</h2>
        {data.charts.length === 0 ? (
          <EmptyState message="Sin datos" hint="No hay series disponibles para graficar." />
        ) : (
          <div className="grid gap-4 xl:grid-cols-2">
            {data.charts.map((chart) => (
              <ModuleChart key={chart.key} chart={chart} />
            ))}
          </div>
        )}
      </section>

      <section aria-label="Tablas de la gerencia" className="space-y-3">
        <h2 className="headline text-xl text-white">Registros y detalle</h2>
        {data.tables.length === 0 ? (
          <EmptyState message="Sin datos" hint="No hay registros para esta gerencia." />
        ) : (
          <div className="space-y-4">
            {data.tables.map((table) => (
              <ModuleTable key={table.key} table={table} />
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel
          title="Áreas de la gerencia"
          subtitle={`${data.areas.length} áreas en el inventario`}
          actions={
            <span className="inline-flex items-center gap-1 text-xs text-ink-400">
              <MapPin className="h-3.5 w-3.5" aria-hidden /> Inventario
            </span>
          }
        >
          {data.areas.length === 0 ? (
            <EmptyState message="Sin datos" />
          ) : (
            <ul className="divide-y divide-ink-800">
              {data.areas.map((area) => (
                <li key={area.code}>
                  <Link
                    to={`/areas/${area.code}`}
                    className="flex items-center gap-3 px-4 py-2.5 text-xs transition hover:bg-ink-800/50"
                  >
                    <span className="font-mono text-[0.68rem] text-brand-bright">{area.code}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-ink-100">{area.name}</span>
                      <span className="block truncate text-[0.68rem] text-ink-400">{area.domain_name}</span>
                    </span>
                    {area.owner_role && (
                      <span className="hidden shrink-0 text-[0.68rem] text-ink-400 md:inline">{area.owner_role}</span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        <Panel
          title="Trazabilidad de datos"
          subtitle="Datasets sintéticos que alimentan el módulo"
          actions={
            <span className="inline-flex items-center gap-1 text-xs text-ink-400">
              <Database className="h-3.5 w-3.5" aria-hidden /> Gobierno
            </span>
          }
        >
          {data.datasets.length === 0 ? (
            <EmptyState message="Sin datos" hint="No hay datasets referenciados." />
          ) : (
            <ul className="divide-y divide-ink-800">
              {data.datasets.map((dataset) => (
                <li key={dataset.code} className="flex flex-col gap-1 px-4 py-2.5 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[0.68rem] text-brand-bright">{dataset.code}</span>
                    <ClassificationBadge dataset={dataset} />
                  </div>
                  <p className="text-ink-100">{dataset.name}</p>
                  <p className="text-[0.68rem] text-ink-400">
                    {dataset.institution}
                    {dataset.period_covered ? ` · ${dataset.period_covered}` : ''}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
    </div>
  );
}
import { downloadCsv, kpiReport } from '../lib/controlReport';
