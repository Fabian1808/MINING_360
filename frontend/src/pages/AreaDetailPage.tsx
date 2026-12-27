import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowUpRight,
  Boxes,
  Building,
  ChevronRight,
  CircleDollarSign,
  ClipboardList,
  Database,
  FolderTree,
  HardHat,
  Package,
  ShieldAlert,
  Wrench,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { AreaDetailResponse } from '../types';
import {
  formatCurrencyUsd,
  formatDate,
  formatDecimal,
  formatPercent,
  STATUS_META,
} from '../lib/format';
import { KpiCard } from '../components/KpiCard';
import {
  ClassificationBadge,
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  ProgressBar,
  StatusBadge,
} from '../components/ui';

function EmptyRow({ message }: { message: string }) {
  return <p className="px-4 py-5 text-sm text-ink-400">{message}</p>;
}

function Th({ children, right = false }: { children: React.ReactNode; right?: boolean }) {
  return (
    <th className={`px-3 py-2.5 font-medium first:pl-4 last:pr-4 ${right ? 'text-right' : 'text-left'}`}>{children}</th>
  );
}

export function AreaDetailPage() {
  const { code } = useParams<{ code: string }>();
  const { data, loading, error, reload } = useApi<AreaDetailResponse>(code ? `/areas/${encodeURIComponent(code)}` : null);

  if (loading && !data) return <LoadingState label="Cargando detalle del área…" />;
  if (error && !data) {
    return (
      <div className="panel mx-auto max-w-xl">
        <ErrorState message={error} onRetry={reload} title="Área no disponible" />
        <div className="border-t border-ink-700 p-4 text-center">
          <Link to="/areas" className="inline-flex items-center gap-1.5 text-sm text-brand-bright hover:underline">
            <ArrowLeft className="h-4 w-4" aria-hidden /> Volver al inventario de áreas
          </Link>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const { area } = data;
  const meta = STATUS_META[data.status] ?? STATUS_META.sin_datos;

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <nav aria-label="Ruta de navegación" className="flex flex-wrap items-center gap-1 text-xs text-ink-400">
        <Link to="/areas" className="inline-flex items-center gap-1 hover:text-brand-bright">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Áreas
        </Link>
        {data.path.map((item) => (
          <span key={item.code} className="inline-flex items-center gap-1">
            <ChevronRight className="h-3 w-3 text-ink-600" aria-hidden />
            {item.code === area.code ? (
              <span className="text-ink-200">{item.name}</span>
            ) : (
              <Link to={`/areas/${item.code}`} className="hover:text-brand-bright">
                {item.name}
              </Link>
            )}
          </span>
        ))}
      </nav>

      <header className="panel relative overflow-hidden p-5">
        <span className="absolute inset-y-0 left-0 w-1.5" style={{ backgroundColor: meta.color }} aria-hidden />
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="min-w-0">
            <p className="eyebrow text-brand-bright">
              {area.domain_name} <span className="text-ink-600">/</span> <span className="font-mono">{area.code}</span>
            </p>
            <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">{area.name}</h1>
            {area.description && <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ink-300">{area.description}</p>}
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-ink-300">
              <span className="inline-flex items-center gap-1.5">
                <HardHat className="h-3.5 w-3.5 text-ink-400" aria-hidden />
                Responsable: <span className="text-ink-100">{area.owner_role ?? 'No asignado'}</span>
              </span>
              {area.parent_code && (
                <span className="inline-flex items-center gap-1.5">
                  <FolderTree className="h-3.5 w-3.5 text-ink-400" aria-hidden />
                  Área padre:{' '}
                  <Link to={`/areas/${area.parent_code}`} className="text-brand-bright hover:underline">
                    {area.parent_code}
                  </Link>
                </span>
              )}
              <span className="inline-flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-ink-400" aria-hidden />
                {data.datasets.length} dataset{data.datasets.length === 1 ? '' : 's'} trazable{data.datasets.length === 1 ? '' : 's'}
              </span>
            </div>
          </div>
          <div className="flex shrink-0 flex-col items-start gap-2 lg:items-end">
            <StatusBadge status={data.status} label={data.status_label} size="md" />
            <span className="text-[0.68rem] text-ink-400">Estado calculado con los KPI del área y subáreas</span>
          </div>
        </div>
      </header>

      {/* Indicadores */}
      <section aria-label="Indicadores del área">
        <div className="mb-3 flex items-end justify-between gap-2">
          <div>
            <p className="eyebrow">Desempeño</p>
            <h2 className="headline text-2xl text-white">Indicadores del área</h2>
          </div>
          <span className="text-xs text-ink-400">{data.kpis.length} indicador{data.kpis.length === 1 ? '' : 'es'}</span>
        </div>
        {data.kpis.length === 0 ? (
          <Panel>
            <EmptyState
              message="Sin indicadores cargados para esta área."
              hint="El área existe en el inventario, pero no tiene observaciones asociadas en el periodo de corte. No se estiman valores."
            />
          </Panel>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
            {data.kpis.map((kpi) => (
              <KpiCard key={kpi.code} kpi={kpi} />
            ))}
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {/* Subáreas */}
        <Panel
          title="Subáreas directas"
          subtitle={data.children.length > 0 ? `${data.children.length} áreas dependientes` : 'Sin subáreas registradas'}
          actions={<FolderTree className="h-4 w-4 text-ink-400" aria-hidden />}
        >
          {data.children.length === 0 ? (
            <EmptyRow message="Esta área no tiene subáreas en el inventario." />
          ) : (
            <ul className="max-h-80 divide-y divide-ink-700/60 overflow-y-auto">
              {data.children.map((child) => (
                <li key={child.code}>
                  <Link
                    to={`/areas/${child.code}`}
                    className="flex items-center gap-3 px-4 py-2.5 transition hover:bg-ink-800/50"
                  >
                    <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: STATUS_META[child.status].color }} aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-ink-100">{child.name}</span>
                      <span className="block font-mono text-[0.65rem] text-ink-400">
                        {child.code}
                        {child.kpi_count > 0 ? ` · ${child.kpi_count} KPI` : ''}
                      </span>
                    </span>
                    <StatusBadge status={child.status} label={child.status_label} />
                    <ChevronRight className="h-4 w-4 shrink-0 text-ink-500" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        {/* Instalaciones */}
        <Panel
          title="Instalaciones y activos físicos"
          subtitle={data.installations.length > 0 ? `${data.installations.length} instalaciones vinculadas al gemelo digital` : 'Sin instalaciones vinculadas'}
          actions={<Building className="h-4 w-4 text-ink-400" aria-hidden />}
        >
          {data.installations.length === 0 ? (
            <EmptyRow message="El área no tiene instalaciones georreferenciadas en el gemelo digital." />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {data.installations.map((install) => (
                <li key={install.code}>
                  <Link
                    to={`/digital-twin?installation=${install.code}`}
                    className="flex items-center gap-3 px-4 py-3 transition hover:bg-ink-800/50"
                  >
                    <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: STATUS_META[install.status_kind].color }} aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-ink-100">{install.name}</span>
                      <span className="block font-mono text-[0.65rem] text-ink-400">{install.code} · {install.installation_type}</span>
                    </span>
                    <StatusBadge status={install.status_kind} label={install.status_label} />
                    <ArrowUpRight className="h-4 w-4 shrink-0 text-brand-bright" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        {/* Presupuesto */}
        <Panel
          title="Presupuesto del área"
          subtitle="Líneas OPEX / CAPEX asignadas"
          actions={<CircleDollarSign className="h-4 w-4 text-ink-400" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          {data.budget_lines.length === 0 ? (
            <EmptyRow message="Sin líneas presupuestales asignadas al área." />
          ) : (
            <table className="w-full min-w-[34rem] text-left text-sm">
              <thead>
                <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                  <Th>Línea</Th>
                  <Th right>Aprobado</Th>
                  <Th right>Ejecutado</Th>
                  <Th right>Ejecución</Th>
                </tr>
              </thead>
              <tbody>
                {data.budget_lines.map((line) => (
                  <tr key={line.code} className="border-b border-ink-700/60 last:border-b-0">
                    <td className="px-3 py-2.5 pl-4">
                      <p className="text-ink-100">{line.name}</p>
                      <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{line.code} · {line.category}</p>
                    </td>
                    <td className="num px-3 py-2.5 text-right text-ink-200">{formatCurrencyUsd(line.approved, true)}</td>
                    <td className="num px-3 py-2.5 text-right text-ink-100">{formatCurrencyUsd(line.executed, true)}</td>
                    <td className="px-3 py-2.5 pr-4">
                      <div className="flex items-center justify-end gap-2">
                        <span className="num text-xs text-ink-100">{formatPercent(line.execution_pct)}</span>
                        <div className="w-14">
                          <ProgressBar value={line.execution_pct} label={`Ejecución ${line.code}`} />
                        </div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>

        {/* Etapas de proceso */}
        <Panel
          title="Etapas de la cadena de valor"
          subtitle="Procesos donde participa el área"
          actions={<ClipboardList className="h-4 w-4 text-ink-400" aria-hidden />}
        >
          {data.process_stages.length === 0 ? (
            <EmptyRow message="El área no está asignada como responsable directa de una etapa de la cadena de valor." />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {data.process_stages.map((stage) => (
                <li key={stage.code}>
                  <Link to={`/processes?stage=${stage.code}`} className="flex items-center gap-3 px-4 py-2.5 transition hover:bg-ink-800/50">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-sm bg-brand/15 font-mono text-xs text-brand-bright">
                      {stage.sequence}
                    </span>
                    <span className="flex-1 text-sm text-ink-100">{stage.name}</span>
                    <span className="font-mono text-[0.65rem] text-ink-400">{stage.code}</span>
                    <ArrowUpRight className="h-4 w-4 text-brand-bright" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      {/* Activos */}
      <Panel
        title="Activos y equipos"
        subtitle={data.assets.length > 0 ? `${data.assets.length} activos vinculados al área o sus instalaciones` : 'Sin activos vinculados'}
        actions={<Wrench className="h-4 w-4 text-ink-400" aria-hidden />}
        bodyClassName="overflow-x-auto"
      >
        {data.assets.length === 0 ? (
          <EmptyRow message="No hay activos registrados para el área ni para sus instalaciones." />
        ) : (
          <table className="w-full min-w-[48rem] text-left text-sm">
            <thead>
              <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                <Th>Activo</Th>
                <Th>Tipo</Th>
                <Th>Criticidad</Th>
                <Th right>Disponibilidad</Th>
                <Th right>Horas YTD</Th>
                <Th right>Costo mtto. YTD</Th>
                <Th right>MTBF / MTTR</Th>
              </tr>
            </thead>
            <tbody>
              {data.assets.map((asset) => (
                <tr key={asset.code} className="border-b border-ink-700/60 last:border-b-0 hover:bg-ink-800/40">
                  <td className="px-3 py-2.5 pl-4">
                    <p className="text-ink-100">{asset.name}</p>
                    <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{asset.code} · {asset.status_label}</p>
                  </td>
                  <td className="px-3 py-2.5 text-ink-300">{asset.asset_type}</td>
                  <td className="px-3 py-2.5 capitalize text-ink-300">{asset.criticality}</td>
                  <td className="num px-3 py-2.5 text-right text-ink-100">
                    {asset.availability_pct !== null ? formatPercent(asset.availability_pct, 1) : 'Sin datos'}
                  </td>
                  <td className="num px-3 py-2.5 text-right text-ink-300">
                    {asset.operating_hours_ytd !== null ? formatDecimal(asset.operating_hours_ytd, 0) : 'Sin datos'}
                  </td>
                  <td className="num px-3 py-2.5 text-right text-ink-300">
                    {asset.maintenance_cost_ytd !== null ? formatCurrencyUsd(asset.maintenance_cost_ytd, true) : 'Sin datos'}
                  </td>
                  <td className="num px-3 py-2.5 pr-4 text-right text-ink-300">
                    {asset.mtbf_hours !== null ? `${formatDecimal(asset.mtbf_hours, 0)} h` : 'Sin datos'}
                    <span className="text-ink-600"> / </span>
                    {asset.mttr_hours !== null ? `${formatDecimal(asset.mttr_hours, 1)} h` : 'Sin datos'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {/* Materiales */}
        <Panel
          title="Materiales e insumos"
          subtitle={data.materials.length > 0 ? `${data.materials.length} ítems asociados al área` : 'Sin materiales asociados'}
          actions={<Package className="h-4 w-4 text-ink-400" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          {data.materials.length === 0 ? (
            <EmptyRow message="No hay materiales con stock asociado directamente al área." />
          ) : (
            <table className="w-full min-w-[30rem] text-left text-sm">
              <thead>
                <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                  <Th>Material</Th>
                  <Th right>Stock</Th>
                  <Th right>Punto reorden</Th>
                  <Th right>Estado</Th>
                </tr>
              </thead>
              <tbody>
                {data.materials.map((mat) => (
                  <tr key={mat.code} className="border-b border-ink-700/60 last:border-b-0">
                    <td className="px-3 py-2.5 pl-4">
                      <p className="text-ink-100">{mat.name}</p>
                      <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{mat.code} · {mat.category}</p>
                    </td>
                    <td className="num px-3 py-2.5 text-right text-ink-100">{formatDecimal(mat.stock_quantity, 0)} {mat.unit}</td>
                    <td className="num px-3 py-2.5 text-right text-ink-300">{formatDecimal(mat.reorder_point, 0)} {mat.unit}</td>
                    <td className="px-3 py-2.5 pr-4 text-right">
                      <span
                        className={`rounded-sm border px-2 py-0.5 text-[0.65rem] font-medium uppercase tracking-wide ${
                          mat.stock_status === 'bajo_minimo'
                            ? 'border-red-500/40 bg-red-500/10 text-red-300'
                            : mat.stock_status === 'en_riesgo'
                              ? 'border-amber-500/40 bg-amber-500/10 text-amber-300'
                              : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                        }`}
                      >
                        {mat.stock_status_label}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>

        {/* Contratos */}
        <Panel
          title="Contratos"
          subtitle={data.contracts.length > 0 ? `${data.contracts.length} contratos vinculados al área` : 'Sin contratos vinculados'}
          actions={<Building className="h-4 w-4 text-ink-400" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          {data.contracts.length === 0 ? (
            <EmptyRow message="No hay contratos asociados al área." />
          ) : (
            <table className="w-full min-w-[30rem] text-left text-sm">
              <thead>
                <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                  <Th>Contrato / Proveedor</Th>
                  <Th right>Monto</Th>
                  <Th right>Vencimiento</Th>
                </tr>
              </thead>
              <tbody>
                {data.contracts.map((contract) => (
                  <tr key={contract.code} className="border-b border-ink-700/60 last:border-b-0">
                    <td className="px-3 py-2.5 pl-4">
                      <p className="text-ink-100">{contract.name}</p>
                      <p className="mt-0.5 text-[0.68rem] text-ink-400">{contract.code} · {contract.supplier_name}</p>
                    </td>
                    <td className="num px-3 py-2.5 text-right text-ink-200">{formatCurrencyUsd(contract.amount, true)}</td>
                    <td className="px-3 py-2.5 pr-4 text-right">
                      <p className="text-xs text-ink-300">{formatDate(contract.end_date)}</p>
                      <p
                        className={`text-[0.65rem] ${
                          contract.expiry_status === 'vigente' ? 'text-emerald-400' : contract.expiry_status === 'vencido' ? 'text-red-400' : 'text-amber-400'
                        }`}
                      >
                        {contract.expiry_label}
                      </p>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>

        {/* Proyectos */}
        <Panel
          title="Proyectos"
          subtitle={data.projects.length > 0 ? `${data.projects.length} proyectos asociados` : 'Sin proyectos asociados'}
          actions={<Boxes className="h-4 w-4 text-ink-400" aria-hidden />}
          bodyClassName="overflow-x-auto"
        >
          {data.projects.length === 0 ? (
            <EmptyRow message="No hay proyectos vinculados al área." />
          ) : (
            <table className="w-full min-w-[34rem] text-left text-sm">
              <thead>
                <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
                  <Th>Proyecto</Th>
                  <Th right>Avance</Th>
                  <Th right>SPI</Th>
                  <Th right>CPI</Th>
                  <Th right>Presupuesto</Th>
                </tr>
              </thead>
              <tbody>
                {data.projects.map((project) => (
                  <tr key={project.code} className="border-b border-ink-700/60 last:border-b-0">
                    <td className="px-3 py-2.5 pl-4">
                      <p className="text-ink-100">{project.name}</p>
                      <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">{project.code}</p>
                    </td>
                    <td className="num px-3 py-2.5 text-right text-ink-200">
                      {formatPercent(project.actual_progress_pct, 1)}
                      <span className="block text-[0.65rem] text-ink-400">Plan {formatPercent(project.planned_progress_pct, 1)}</span>
                    </td>
                    <td className={`num px-3 py-2.5 text-right ${(project.spi ?? 1) < 0.95 ? 'text-red-400' : 'text-amber-400'}`}>
                      {formatDecimal(project.spi, 3)}
                    </td>
                    <td className={`num px-3 py-2.5 text-right ${(project.cpi ?? 1) < 0.95 ? 'text-red-400' : 'text-amber-400'}`}>
                      {formatDecimal(project.cpi, 3)}
                    </td>
                    <td className="num px-3 py-2.5 pr-4 text-right text-ink-200">{formatCurrencyUsd(project.budget, true)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>

        {/* Incidentes */}
        <Panel
          title="Incidentes HSE"
          subtitle={data.incidents.length > 0 ? `${data.incidents.length} incidentes registrados` : 'Sin incidentes registrados'}
          actions={<ShieldAlert className="h-4 w-4 text-ink-400" aria-hidden />}
        >
          {data.incidents.length === 0 ? (
            <EmptyRow message="No se registran incidentes HSE asociados al área en el periodo." />
          ) : (
            <ul className="max-h-80 divide-y divide-ink-700/60 overflow-y-auto">
              {data.incidents.map((incident) => (
                <li key={incident.code} className="px-4 py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-medium text-ink-100">{incident.incident_type_label}</span>
                    <span className="font-mono text-[0.65rem] text-ink-400">{incident.code}</span>
                    <span className="rounded-sm border border-amber-500/40 bg-amber-500/10 px-1.5 py-0.5 text-[0.62rem] uppercase tracking-wide text-amber-300">
                      {incident.severity}
                    </span>
                    <span className="ml-auto text-[0.68rem] text-ink-400">{formatDate(incident.incident_date)}</span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-ink-300">{incident.description}</p>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      {/* Datasets */}
      <Panel
        title="Trazabilidad de datos"
        subtitle={`${data.datasets.length} dataset${data.datasets.length === 1 ? '' : 's'} referenciados por los registros del área`}
        actions={<Database className="h-4 w-4 text-ink-400" aria-hidden />}
      >
        {data.datasets.length === 0 ? (
          <EmptyRow message="El área no tiene datasets referenciados en el periodo." />
        ) : (
          <ul className="divide-y divide-ink-700/60">
            {data.datasets.map((dataset) => (
              <li key={dataset.code} className="flex flex-col gap-2 px-4 py-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="min-w-0">
                  <p className="text-sm text-ink-100">{dataset.name}</p>
                  <p className="mt-0.5 text-xs text-ink-400">
                    {dataset.institution} · Periodo: {dataset.period_covered ?? 'No especificado'}
                  </p>
                  {dataset.quality_note && <p className="mt-1 text-[0.68rem] leading-relaxed text-ink-400">{dataset.quality_note}</p>}
                </div>
                <div className="flex shrink-0 flex-col items-start gap-1 sm:items-end">
                  <ClassificationBadge dataset={dataset} />
                  <span className="font-mono text-[0.65rem] text-ink-400">{dataset.code}</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}
