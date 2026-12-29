import { Link } from 'react-router-dom';
import { ArrowRight, Building2 } from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { GerenciaListResponse, KpiStatus } from '../types';
import { STATUS_META } from '../lib/format';
import {
  DataBannerStrip,
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  StatusBadge,
} from '../components/ui';

const MODULE_ICON: Record<string, string> = {
  'GER-OPS': 'Operación mina y planta',
  'GER-MNT': 'Activos y confiabilidad',
  'GER-LOG': 'Abastecimiento y almacén',
  'GER-FIN': 'Presupuesto y costos',
  'GER-RRHH': 'Personas y capacitación',
  'GER-SSO': 'Seguridad y salud ocupacional',
  'GER-MA': 'Monitoreo y recursos',
  'GER-TI': 'Datos y tecnología',
  'GER-PRY': 'Portafolio e inversiones',
  'GER-COM': 'Ventas y despachos',
};

function statusCounts(statuses: KpiStatus[]) {
  return statuses.reduce<Record<KpiStatus, number>>(
    (acc, status) => {
      acc[status] += 1;
      return acc;
    },
    { en_plan: 0, alerta: 0, critico: 0, sin_datos: 0 },
  );
}

export function GerenciasPage() {
  const { data, loading, error, reload } = useApi<GerenciaListResponse>('/gerencias');

  if (loading && !data) {
    return <LoadingState label="Cargando módulos por gerencia…" />;
  }
  if (error && !data) {
    return <ErrorState message={error} onRetry={reload} />;
  }
  if (!data) {
    return <EmptyState message="Sin datos" hint="No se encontraron módulos de gerencia disponibles." />;
  }

  const counts = statusCounts(data.modules.map((module) => module.status));

  return (
    <div className="space-y-5">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow flex items-center gap-1.5">
            <Building2 className="h-3.5 w-3.5 text-brand" aria-hidden />
            Módulos dedicados · Fase 5
          </p>
          <h1 className="headline mt-1 text-3xl text-white">Gerencias</h1>
          <p className="mt-1 max-w-3xl text-sm text-ink-300">
            Diez módulos de gestión conectados a las tablas operativas de {data.unit_name}. Cada gerencia expone
            sus propios indicadores, gráficos y registros trazables.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="rounded-sm border border-ink-700 bg-ink-900 px-2.5 py-1 text-ink-200">
            {data.modules.length} gerencias
          </span>
          {(['en_plan', 'alerta', 'critico', 'sin_datos'] as KpiStatus[]).map((status) =>
            counts[status] > 0 ? (
              <span
                key={status}
                className={`rounded-sm border px-2.5 py-1 ${STATUS_META[status].bg} ${STATUS_META[status].border} ${STATUS_META[status].text}`}
              >
                {counts[status]} {STATUS_META[status].label.toLowerCase()}
              </span>
            ) : null,
          )}
        </div>
      </header>

      <DataBannerStrip label={data.classification_label} message={data.banner} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {data.modules.map((module) => (
          <Link
            key={module.code}
            to={`/gerencias/${module.code}`}
            data-testid={`gerencia-card-${module.code}`}
            className="panel group flex flex-col gap-3 p-4 transition hover:border-brand/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-mono text-[0.68rem] text-ink-400">{module.code}</p>
                <h2 className="headline mt-0.5 text-lg text-white group-hover:text-brand-bright">
                  {module.name}
                </h2>
                <p className="mt-0.5 text-xs text-ink-400">{MODULE_ICON[module.code] ?? module.short_name}</p>
              </div>
              <StatusBadge status={module.status} label={module.status_label} />
            </div>

            <p className="line-clamp-3 text-xs leading-relaxed text-ink-300">
              {module.mission ?? module.description ?? 'Sin misión registrada.'}
            </p>

            <div className="mt-auto grid grid-cols-3 gap-2 border-t border-ink-800 pt-3 text-center">
              <div>
                <p className="headline num text-xl text-white">{module.kpi_count}</p>
                <p className="text-[0.62rem] uppercase tracking-wider text-ink-400">Indicadores</p>
              </div>
              <div>
                <p className="headline num text-xl text-white">{module.headcount}</p>
                <p className="text-[0.62rem] uppercase tracking-wider text-ink-400">Personas</p>
              </div>
              <div>
                <p className="headline num text-xl text-white">{module.area_count}</p>
                <p className="text-[0.62rem] uppercase tracking-wider text-ink-400">Áreas</p>
              </div>
            </div>

            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-bright">
              Abrir módulo
              <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden />
            </span>
          </Link>
        ))}
      </div>

      <Panel title="Criterio de lectura" subtitle="Reglas comunes a todos los módulos de gerencia.">
        <ul className="space-y-1.5 px-4 py-3 text-xs leading-relaxed text-ink-300">
          <li>• Los registros proceden de tablas operativas sintéticas trazables de la unidad minera.</li>
          <li>• Cuando un indicador no tiene observación o un registro está vacío, la interfaz muestra «Sin datos».</li>
          <li>• El estado del módulo resume el peor estado entre sus indicadores (crítico &gt; alerta &gt; sin datos &gt; en plan).</li>
        </ul>
      </Panel>
    </div>
  );
}
