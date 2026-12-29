import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import type { EChartsOption } from 'echarts';
import {
  AlertOctagon,
  ArrowUpRight,
  Building2,
  CircleDollarSign,
  ClipboardList,
  Database,
  Factory,
  Layers,
  PackageX,
  Timer,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { ExecutiveOverview, KpiRead } from '../types';
import {
  formatCurrencyUsd,
  formatDate,
  formatDecimal,
  formatKpiValue,
  formatPercent,
  STATUS_META,
} from '../lib/format';
import { ControlCenterSection } from '../components/ControlCenterSection';
import { ExecutiveNotifications } from '../components/ExecutiveNotifications';
import { EChart } from '../components/EChart';
import { KpiCard } from '../components/KpiCard';
import {
  DataBannerStrip,
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  ProgressBar,
  StatTile,
  StatusBadge,
  StatusDot,
} from '../components/ui';

const MINING_METHOD_LABELS: Record<string, string> = {
  open_pit: 'Tajo abierto',
  underground: 'Minería subterránea',
};

function AlertRow({ kpi }: { kpi: KpiRead }) {
  const meta = STATUS_META[kpi.status] ?? STATUS_META.sin_datos;
  const value = formatKpiValue(kpi.value, kpi.unit);
  return (
    <li className="flex flex-col gap-2 border-b border-ink-700/70 px-4 py-3 last:border-b-0 sm:flex-row sm:items-center sm:gap-3">
      <span className="mt-0.5 h-8 w-1 shrink-0 rounded-full" style={{ backgroundColor: meta.color }} aria-hidden />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm font-medium text-ink-100">{kpi.name}</p>
          <span className="font-mono text-[0.65rem] text-ink-400">{kpi.code}</span>
          <StatusBadge status={kpi.status} label={kpi.status_label} />
        </div>
        <p className="mt-0.5 text-xs leading-relaxed text-ink-300">{kpi.status_reason}</p>
      </div>
      <div className="flex shrink-0 items-center gap-3 sm:flex-col sm:items-end sm:gap-0.5">
        <p className="num text-sm font-semibold text-white">
          {value.text}
          {value.unit ? ` ${value.unit}` : ''}
        </p>
        {kpi.area_code && (
          <Link
            to={`/areas/${kpi.area_code}`}
            className="inline-flex items-center gap-1 text-xs text-brand-bright hover:underline"
          >
            {kpi.area_code}
            <ArrowUpRight className="h-3 w-3" aria-hidden />
          </Link>
        )}
      </div>
    </li>
  );
}

export function ExecutivePage() {
  const { data, loading, error, reload } = useApi<ExecutiveOverview>('/executive/overview');

  const budgetOption = useMemo<EChartsOption | null>(() => {
    if (!data) return null;
    const categories = data.budget_totals.map((item) => item.category);
    return {
      backgroundColor: 'transparent',
      grid: { left: 12, right: 16, top: 36, bottom: 8, containLabel: true },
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
        valueFormatter: (value) => formatCurrencyUsd(Number(value), true),
      },
      xAxis: {
        type: 'category',
        data: categories,
        axisLine: { lineStyle: { color: '#27333c' } },
        axisTick: { show: false },
        axisLabel: { color: '#b8c2ca', fontSize: 12 },
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: 'rgba(60,74,86,0.35)' } },
        axisLabel: {
          color: '#8b98a2',
          fontSize: 10,
          formatter: (value: number) => `US$ ${Math.round(value / 1_000_000)}M`,
        },
      },
      series: [
        {
          name: 'Aprobado',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { color: '#3b4a55', borderRadius: [2, 2, 0, 0] },
          data: data.budget_totals.map((item) => item.approved),
        },
        {
          name: 'Comprometido',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { color: '#FF8A4C', borderRadius: [2, 2, 0, 0] },
          data: data.budget_totals.map((item) => item.committed),
        },
        {
          name: 'Ejecutado',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { color: '#FF5500', borderRadius: [2, 2, 0, 0] },
          data: data.budget_totals.map((item) => item.executed),
        },
      ],
    };
  }, [data]);

  const projectOption = useMemo<EChartsOption | null>(() => {
    if (!data) return null;
    const names = data.projects.map((p) => p.code);
    return {
      backgroundColor: 'transparent',
      grid: { left: 8, right: 20, top: 36, bottom: 8, containLabel: true },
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
        valueFormatter: (value) => (value === null || value === undefined ? 'Sin datos' : Number(value).toFixed(2)),
      },
      xAxis: {
        type: 'category',
        data: names,
        axisLine: { lineStyle: { color: '#27333c' } },
        axisTick: { show: false },
        axisLabel: { color: '#b8c2ca', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 1.2,
        splitLine: { lineStyle: { color: 'rgba(60,74,86,0.35)' } },
        axisLabel: { color: '#8b98a2', fontSize: 10 },
      },
      series: [
        {
          name: 'SPI (plazo)',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { color: '#FF5500', borderRadius: [2, 2, 0, 0] },
          markLine: {
            symbol: 'none',
            silent: true,
            lineStyle: { color: '#8b98a2', type: 'dashed', width: 1 },
            label: { color: '#8b98a2', fontSize: 10, formatter: 'Meta 1.00' },
            data: [{ yAxis: 1 }],
          },
          data: data.projects.map((p) => p.spi),
        },
        {
          name: 'CPI (costo)',
          type: 'bar',
          barMaxWidth: 26,
          itemStyle: { color: '#FACC15', borderRadius: [2, 2, 0, 0] },
          data: data.projects.map((p) => p.cpi),
        },
      ],
    };
  }, [data]);

  if (loading && !data) return <LoadingState label="Cargando Centro de Control Ejecutivo…" />;
  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;

  const { summary, banner, unit } = data;
  const budgetByCategory = Object.fromEntries(data.budget_totals.map((item) => [item.category, item]));

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div className="min-w-0">
          <p className="eyebrow text-brand-bright">Executive Mining Control Center</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">{unit.name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs text-ink-300">
            <span className="inline-flex items-center gap-1.5">
              <Factory className="h-3.5 w-3.5 text-ink-400" aria-hidden />
              {MINING_METHOD_LABELS[unit.mining_method] ?? unit.mining_method}
            </span>
            <span className="text-ink-600">·</span>
            <span className="capitalize">{unit.commodity}</span>
            <span className="text-ink-600">·</span>
            <span>
              {unit.region ? `${unit.region}, ` : ''}
              {unit.country}
            </span>
            <span className="text-ink-600">·</span>
            <span className="font-mono text-ink-400">{unit.code}</span>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1 text-xs text-ink-300">
            Corte: <span className="font-medium text-ink-100">{formatDate(data.as_of)}</span>
          </span>
          <span className="rounded-sm border border-brand/30 bg-brand/10 px-2.5 py-1 text-xs text-brand-bright">
            {banner.period_label}
          </span>
        </div>
      </header>

      <DataBannerStrip label={banner.classification_label} message={banner.message} />

      <ControlCenterSection />

      {/* Resumen ejecutivo */}
      <section className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" aria-label="Resumen de indicadores">
        <StatTile
          label="KPI ejecutivos"
          value={summary.kpi_total}
          hint={`${summary.by_status.en_plan} en plan · ${summary.by_status.alerta} en alerta`}
          accent="#FF5500"
          icon={<ClipboardList className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Desviaciones críticas"
          value={summary.by_status.critico}
          hint="Requieren atención inmediata"
          accent={STATUS_META.critico.color}
          icon={<AlertOctagon className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Desviaciones moderadas"
          value={summary.by_status.alerta}
          hint="Fuera de meta, con holgura operativa"
          accent={STATUS_META.alerta.color}
          icon={<Timer className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Indicadores sin datos"
          value={summary.by_status.sin_datos}
          hint="Se informan como «Sin datos», no se estiman"
          accent={STATUS_META.sin_datos.color}
          icon={<Database className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Cobertura de dominios"
          value={
            <span>
              {summary.domains_with_data}
              <span className="text-xl text-ink-400">/{summary.domains_total}</span>
            </span>
          }
          hint={`${summary.areas_total} áreas en el inventario organizacional`}
          accent="#38BDF8"
          icon={<Layers className="h-4 w-4" aria-hidden />}
        />
      </section>

      <ExecutiveNotifications key={`${unit.code}:${data.as_of}`} alerts={data.alerts} unitCode={unit.code} asOf={data.as_of} />

      {/* Alertas y desviaciones */}
      <Panel
        title="Alertas y desviaciones"
        subtitle={`${data.alerts.length} indicadores fuera de meta ordenados por severidad`}
        actions={<StatusBadge status="critico" label={`${summary.by_status.critico} críticos`} />}
        bodyClassName="max-h-[26rem] overflow-y-auto"
      >
        {data.alerts.length === 0 ? (
          <EmptyState message="No hay desviaciones registradas en el periodo de corte." />
        ) : (
          <ul>{data.alerts.map((kpi) => <AlertRow key={kpi.code} kpi={kpi} />)}</ul>
        )}
      </Panel>

      {/* KPI ejecutivos */}
      <section aria-label="Indicadores ejecutivos">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="eyebrow">Panel de dirección</p>
            <h2 className="headline text-2xl text-white">Indicadores ejecutivos</h2>
          </div>
          <p className="text-xs text-ink-400">
            Cada tarjeta enlaza su observación con un dataset trazable. Pasa el cursor para ver el detalle del cálculo.
          </p>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
          {data.kpis.map((kpi) => (
            <KpiCard key={kpi.code} kpi={kpi} />
          ))}
        </div>
      </section>

      {/* Presupuesto */}
      <section className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel
          className="xl:col-span-1"
          title="Presupuesto OPEX / CAPEX"
          subtitle="Aprobado, comprometido y ejecutado del periodo"
        >
          <div className="grid grid-cols-2 gap-3 p-4 pb-0">
            {(['OPEX', 'CAPEX'] as const).map((category) => {
              const item = budgetByCategory[category];
              if (!item) return null;
              return (
                <div key={category} className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
                  <p className="eyebrow">{category}</p>
                  <p className="headline num mt-1 text-2xl text-white">{formatPercent(item.execution_pct)}</p>
                  <p className="mt-0.5 text-[0.68rem] text-ink-400">Ejecutado / aprobado</p>
                  <div className="mt-2.5 space-y-1.5 text-xs">
                    <div className="flex justify-between gap-2">
                      <span className="text-ink-400">Aprobado</span>
                      <span className="num text-ink-100">{formatCurrencyUsd(item.approved, true)}</span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-ink-400">Comprometido</span>
                      <span className="num text-ink-100">{formatCurrencyUsd(item.committed, true)}</span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-ink-400">Ejecutado</span>
                      <span className="num text-brand-bright">{formatCurrencyUsd(item.executed, true)}</span>
                    </div>
                  </div>
                  <div className="mt-2.5">
                    <ProgressBar value={item.execution_pct} color="#FF5500" label={`Ejecución ${category}`} />
                  </div>
                </div>
              );
            })}
          </div>
          {budgetOption && (
            <div className="px-2 py-2">
              <EChart option={budgetOption} height={230} ariaLabel="Presupuesto aprobado, comprometido y ejecutado por categoría" />
            </div>
          )}
        </Panel>

        <Panel
          className="xl:col-span-2"
          title="Detalle presupuestal por área"
          subtitle="Líneas de presupuesto registradas en el periodo"
          bodyClassName="overflow-x-auto"
        >
          <table className="w-full min-w-[44rem] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-700 text-[0.68rem] uppercase tracking-wider text-ink-400">
                <th className="px-4 py-2.5 font-medium">Línea / Área</th>
                <th className="px-3 py-2.5 font-medium">Categoría</th>
                <th className="px-3 py-2.5 text-right font-medium">Aprobado</th>
                <th className="px-3 py-2.5 text-right font-medium">Comprometido</th>
                <th className="px-3 py-2.5 text-right font-medium">Ejecutado</th>
                <th className="px-4 py-2.5 text-right font-medium">Ejecución</th>
              </tr>
            </thead>
            <tbody>
              {data.budget_lines.map((line) => (
                <tr key={line.code} className="border-b border-ink-700/60 last:border-b-0 hover:bg-ink-800/40">
                  <td className="px-4 py-2.5">
                    <p className="text-ink-100">{line.name}</p>
                    <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">
                      {line.code} ·{' '}
                      <Link to={`/areas/${line.area_code}`} className="text-brand-bright hover:underline">
                        {line.area_code}
                      </Link>
                    </p>
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`rounded-sm border px-1.5 py-0.5 text-[0.65rem] font-medium ${
                        line.category === 'CAPEX'
                          ? 'border-sky-500/40 bg-sky-500/10 text-sky-300'
                          : 'border-ink-500 bg-ink-800 text-ink-200'
                      }`}
                    >
                      {line.category}
                    </span>
                  </td>
                  <td className="num px-3 py-2.5 text-right text-ink-200">{formatCurrencyUsd(line.approved, true)}</td>
                  <td className="num px-3 py-2.5 text-right text-ink-200">{formatCurrencyUsd(line.committed, true)}</td>
                  <td className="num px-3 py-2.5 text-right text-ink-100">{formatCurrencyUsd(line.executed, true)}</td>
                  <td className="px-4 py-2.5">
                    <div className="flex items-center justify-end gap-2">
                      <span className="num text-xs text-ink-100">{formatPercent(line.execution_pct)}</span>
                      <div className="w-16">
                        <ProgressBar value={line.execution_pct} color="#FF5500" label={`Ejecución ${line.code}`} />
                      </div>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      </section>

      {/* Portafolio */}
      <section className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel
          className="xl:col-span-2"
          title="Portafolio de proyectos CAPEX"
          subtitle={`${data.project_summary.total} proyectos · ${formatCurrencyUsd(data.project_summary.budget, true)} de presupuesto`}
          actions={<CircleDollarSign className="h-4 w-4 text-brand" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          <div className="grid grid-cols-2 gap-3 p-4 sm:grid-cols-4">
            <div className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
              <p className="eyebrow">SPI ponderado</p>
              <p className="headline num mt-1 text-2xl text-amber-400">{formatDecimal(data.project_summary.weighted_spi, 3)}</p>
              <p className="text-[0.65rem] text-ink-400">Meta ≥ 1.000</p>
            </div>
            <div className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
              <p className="eyebrow">CPI ponderado</p>
              <p className="headline num mt-1 text-2xl text-amber-400">{formatDecimal(data.project_summary.weighted_cpi, 3)}</p>
              <p className="text-[0.65rem] text-ink-400">Meta ≥ 1.000</p>
            </div>
            <div className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
              <p className="eyebrow">Costo real</p>
              <p className="headline num mt-1 text-2xl text-white">{formatCurrencyUsd(data.project_summary.actual_cost, true)}</p>
              <p className="text-[0.65rem] text-ink-400">Ejecutado a la fecha</p>
            </div>
            <div className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
              <p className="eyebrow">Desvío &gt; 5 pp</p>
              <p className="headline num mt-1 text-2xl text-red-400">{data.project_summary.deviations_over_5pp}</p>
              <p className="text-[0.65rem] text-ink-400">Proyectos atrasados</p>
            </div>
          </div>
          <table className="w-full min-w-[46rem] text-left text-sm">
            <thead>
              <tr className="border-b border-t border-ink-700 text-[0.68rem] uppercase tracking-wider text-ink-400">
                <th className="px-4 py-2.5 font-medium">Proyecto</th>
                <th className="px-3 py-2.5 text-right font-medium">Avance plan</th>
                <th className="px-3 py-2.5 text-right font-medium">Avance real</th>
                <th className="px-3 py-2.5 text-right font-medium">SPI</th>
                <th className="px-3 py-2.5 text-right font-medium">CPI</th>
                <th className="px-4 py-2.5 text-right font-medium">Costo real / ppto.</th>
              </tr>
            </thead>
            <tbody>
              {data.projects.map((project) => (
                <tr key={project.code} className="border-b border-ink-700/60 last:border-b-0 hover:bg-ink-800/40">
                  <td className="px-4 py-2.5">
                    <p className="text-ink-100">{project.name}</p>
                    <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{project.code}</p>
                  </td>
                  <td className="num px-3 py-2.5 text-right text-ink-300">{formatPercent(project.planned_progress_pct, 1)}</td>
                  <td className="num px-3 py-2.5 text-right text-ink-100">{formatPercent(project.actual_progress_pct, 1)}</td>
                  <td className={`num px-3 py-2.5 text-right font-medium ${(project.spi ?? 1) < 0.95 ? 'text-red-400' : 'text-amber-400'}`}>
                    {formatDecimal(project.spi, 3)}
                  </td>
                  <td className={`num px-3 py-2.5 text-right font-medium ${(project.cpi ?? 1) < 0.95 ? 'text-red-400' : 'text-amber-400'}`}>
                    {formatDecimal(project.cpi, 3)}
                  </td>
                  <td className="num px-4 py-2.5 text-right text-ink-200">
                    {formatCurrencyUsd(project.actual_cost, true)}
                    <span className="text-ink-500"> / </span>
                    {formatCurrencyUsd(project.budget, true)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Desempeño de proyectos" subtitle="Índices SPI y CPI por proyecto (meta 1.00)">
          {projectOption && <div className="p-2"><EChart option={projectOption} height={300} ariaLabel="SPI y CPI por proyecto" /></div>}
        </Panel>
      </section>

      {/* Salud por dominio + materiales + contratos */}
      <section className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel
          className="xl:col-span-1"
          title="Salud por dominio"
          subtitle={`${summary.domains_with_data} de ${summary.domains_total} dominios con indicadores cargados`}
        >
          <ul className="divide-y divide-ink-700/60">
            {data.domain_health.map((domain) => (
              <li key={domain.code} className="flex items-start gap-3 px-4 py-2.5">
                <StatusDot status={domain.status} />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm text-ink-100">{domain.name}</p>
                  <p className="mt-0.5 text-[0.68rem] text-ink-400">
                    {domain.kpi_count > 0
                      ? `${domain.kpi_count} KPI · ${domain.counts.en_plan} en plan · ${domain.counts.alerta} alerta · ${domain.counts.critico} crítico`
                      : 'Sin indicadores cargados en el periodo'}
                  </p>
                </div>
                {domain.kpi_count > 0 ? (
                  <StatusBadge status={domain.status} />
                ) : (
                  <span className="shrink-0 rounded-sm border border-ink-600 px-2 py-0.5 text-[0.65rem] uppercase tracking-wide text-ink-400">
                    Sin datos
                  </span>
                )}
              </li>
            ))}
          </ul>
        </Panel>

        <Panel
          title="Materiales críticos bajo mínimo"
          subtitle={`${data.critical_materials.length} materiales críticos con stock bajo el punto de reposición`}
          actions={<PackageX className="h-4 w-4 text-red-400" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          {data.critical_materials.length === 0 ? (
            <EmptyState message="No hay materiales críticos bajo mínimo." />
          ) : (
            <table className="w-full min-w-[30rem] text-left text-sm">
              <thead>
                <tr className="border-b border-ink-700 text-[0.68rem] uppercase tracking-wider text-ink-400">
                  <th className="px-4 py-2.5 font-medium">Material</th>
                  <th className="px-3 py-2.5 text-right font-medium">Stock</th>
                  <th className="px-3 py-2.5 text-right font-medium">Reorden</th>
                  <th className="px-3 py-2.5 text-right font-medium">Lead time</th>
                  <th className="px-4 py-2.5 text-right font-medium">Estado</th>
                </tr>
              </thead>
              <tbody>
                {data.critical_materials.map((mat) => (
                  <tr key={mat.code} className="border-b border-ink-700/60 last:border-b-0">
                    <td className="px-4 py-2.5">
                      <p className="text-ink-100">{mat.name}</p>
                      <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{mat.code} · {mat.category}</p>
                    </td>
                    <td className="num px-3 py-2.5 text-right font-medium text-red-300">
                      {formatDecimal(mat.stock_quantity, 0)} {mat.unit}
                    </td>
                    <td className="num px-3 py-2.5 text-right text-ink-300">{formatDecimal(mat.reorder_point, 0)} {mat.unit}</td>
                    <td className="num px-3 py-2.5 text-right text-ink-300">{mat.lead_time_days} d</td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="rounded-sm border border-red-500/40 bg-red-500/10 px-2 py-0.5 text-[0.65rem] font-medium uppercase tracking-wide text-red-300">
                        {mat.stock_status_label}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>

        <Panel
          title="Contratos por vencer"
          subtitle={`${data.expiring_contracts.length} contratos vencen dentro de los próximos 30 días o ya vencieron`}
          actions={<Building2 className="h-4 w-4 text-amber-400" aria-hidden />}
        >
          {data.expiring_contracts.length === 0 ? (
            <EmptyState message="No hay contratos próximos a vencer." />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {data.expiring_contracts.map((contract) => (
                <li key={contract.code} className="px-4 py-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm text-ink-100">{contract.name}</p>
                      <p className="mt-0.5 text-xs text-ink-400">{contract.supplier_name}</p>
                    </div>
                    <span
                      className={`shrink-0 rounded-sm border px-2 py-0.5 text-[0.65rem] font-medium uppercase tracking-wide ${
                        contract.expiry_status === 'vencido'
                          ? 'border-red-500/40 bg-red-500/10 text-red-300'
                          : 'border-amber-500/40 bg-amber-500/10 text-amber-300'
                      }`}
                    >
                      {contract.expiry_label}
                    </span>
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.68rem] text-ink-400">
                    <span className="font-mono">{contract.code}</span>
                    <span>Vence: {formatDate(contract.end_date)}</span>
                    <span className="num text-ink-200">{formatCurrencyUsd(contract.amount, true)}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </section>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[0.68rem] text-ink-400">
        <span>Fuente de datos del panel: conjuntos sintéticos de demostración registrados en Gobierno de Datos.</span>
        <Link to="/governance" className="inline-flex items-center gap-1 text-brand-bright hover:underline">
          Ver trazabilidad de datasets
          <ArrowUpRight className="h-3 w-3" aria-hidden />
        </Link>
      </div>
    </div>
  );
}
