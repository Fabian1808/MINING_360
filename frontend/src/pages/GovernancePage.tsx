import {
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  Database,
  ExternalLink,
  FileCheck2,
  FlaskConical,
  Globe2,
  LockKeyhole,
  PlugZap,
  ScrollText,
  ShieldCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useApi } from '../hooks/useApi';
import type { DataClassification, GovernanceOverview } from '../types';
import { formatDate, formatNumber } from '../lib/format';
import { ClassificationBadge, ErrorState, LoadingState, Panel, StatTile } from '../components/ui';

const CLASSIFICATION_META: Record<DataClassification, { label: string; description: string; className: string }> = {
  public_real: {
    label: 'Dato público real',
    description: 'Fuente oficial o pública verificable, con institución, licencia y fecha de descarga.',
    className: 'border-sky-500/40 bg-sky-500/10 text-sky-300',
  },
  authorized_business: {
    label: 'Dato de negocio autorizado',
    description: 'Dato interno de la empresa con autorización de uso y trazabilidad de origen.',
    className: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  },
  synthetic_demo: {
    label: 'Dato sintético de demostración',
    description: 'Generado para demostrar la plataforma. No representa a ninguna empresa ni operación real.',
    className: 'border-brand/40 bg-brand/10 text-brand-bright',
  },
  simulated_scenario: {
    label: 'Escenario simulado',
    description: 'Resultado de un modelo o escenario hipotético; nunca se mezcla con observaciones históricas.',
    className: 'border-violet-500/40 bg-violet-500/10 text-violet-300',
  },
};

const CONNECTOR_LABELS: Record<string, string> = {
  registered: 'Registrado · sin conector ETL',
  internal_seed: 'Semilla interna',
  active: 'Conector activo',
};

export function GovernancePage() {
  const { data, loading, error, reload } = useApi<GovernanceOverview>('/governance/overview');

  if (loading && !data) return <LoadingState label="Cargando gobierno de datos…" />;
  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;

  const { summary } = data;
  const realDatasets = summary.public_real_datasets + summary.authorized_business_datasets;

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow text-brand-bright">Gobierno y trazabilidad de datos</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Gobierno de Datos</h1>
          <p className="mt-1.5 max-w-3xl text-sm text-ink-300">
            Catálogo de fuentes oficiales registradas, datasets y reglas de clasificación. Cada indicador, activo,
            contrato o proyecto de la plataforma referencia un dataset con su origen y calidad.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Link
            to="/data-center"
            className="inline-flex items-center gap-1.5 rounded-sm border border-ink-600 bg-ink-800 px-2.5 py-1.5 text-xs font-medium text-ink-100 hover:border-brand hover:text-white"
          >
            Abrir Centro de Datos
            <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </Link>
          <span className="inline-flex items-center gap-1.5 rounded-sm border border-sky-500/40 bg-sky-500/10 px-2.5 py-1.5 text-sky-300">
            <Globe2 className="h-3.5 w-3.5" aria-hidden />
            {summary.public_real_datasets} datasets públicos reales cargados
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-sm border border-brand/40 bg-brand/10 px-2.5 py-1.5 text-brand-bright">
            <FlaskConical className="h-3.5 w-3.5" aria-hidden />
            {summary.synthetic_demo_datasets} datasets sintéticos de demostración
          </span>
        </div>
      </header>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" aria-label="Resumen de gobierno de datos">
        <StatTile
          label="Fuentes registradas"
          value={summary.source_count}
          hint={`${data.sources.filter((source) => source.is_official).length} fuentes oficiales referenciadas`}
          accent="#38BDF8"
          icon={<BookOpenCheck className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Datasets en catálogo"
          value={summary.dataset_count}
          hint="Con periodo, institución y nota de calidad"
          accent="#FF5500"
          icon={<Database className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Datos públicos reales"
          value={summary.public_real_datasets}
          hint="Conectores ETL activos en /management"
          accent="#38BDF8"
          icon={<Globe2 className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Negocio autorizado"
          value={summary.authorized_business_datasets}
          hint="Requiere integración con sistemas de la empresa"
          accent="#34D399"
          icon={<LockKeyhole className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Sintéticos demo"
          value={summary.synthetic_demo_datasets}
          hint="Etiquetados como «Dato sintético de demostración»"
          accent="#FF5500"
          icon={<FlaskConical className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Escenarios simulados"
          value={summary.simulated_scenario_datasets}
          hint="Aprobados en /scenarios · aislados del histórico"
          accent="#A78BFA"
          icon={<PlugZap className="h-4 w-4" aria-hidden />}
        />
      </section>

      {realDatasets === 0 && (
        <div className="rounded-sm border border-sky-500/30 bg-sky-500/[0.07] px-4 py-3 text-xs leading-relaxed text-sky-100">
          <strong className="font-semibold">Transparencia de datos:</strong> los indicadores operativos actuales
          provienen de datos sintéticos de demostración para la Unidad Minera Andes 360 (sintética). Las fuentes
          oficiales están registradas y cuentan con validadores ETL (MINEM y OEFA) listos en Gestión Operativa, pero
          aún no se ha ejecutado ninguna ingesta pública real. Ningún indicador se presenta como dato real de una empresa.
        </div>
      )}

      <section className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel
          title="Fuentes de datos"
          subtitle={`${data.sources.length} fuentes registradas · ${data.sources.filter((source) => source.is_official).length} oficiales`}
          actions={<BookOpenCheck className="h-4 w-4 text-brand" aria-hidden />}
        >
          <ul className="divide-y divide-ink-700/60">
            {data.sources.map((source) => (
              <li key={source.code} className="px-4 py-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink-100">{source.name}</p>
                    <p className="mt-0.5 font-mono text-[0.65rem] text-ink-400">
                      {source.code} · {source.institution}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap items-center gap-1.5">
                    {source.is_official ? (
                      <span className="inline-flex items-center gap-1 rounded-sm border border-sky-500/40 bg-sky-500/10 px-1.5 py-0.5 text-[0.62rem] text-sky-300">
                        <ShieldCheck className="h-3 w-3" aria-hidden />
                        Fuente oficial
                      </span>
                    ) : (
                      <span className="rounded-sm border border-brand/40 bg-brand/10 px-1.5 py-0.5 text-[0.62rem] text-brand-bright">
                        Generador interno
                      </span>
                    )}
                    <span
                      className={`rounded-sm border px-1.5 py-0.5 text-[0.62rem] ${
                        source.connector_status === 'active'
                          ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                          : 'border-ink-600 bg-ink-800 text-ink-300'
                      }`}
                    >
                      {CONNECTOR_LABELS[source.connector_status] ?? source.connector_status}
                    </span>
                  </div>
                </div>
                {source.access_notes && <p className="mt-1.5 text-xs leading-relaxed text-ink-300">{source.access_notes}</p>}
                <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.68rem] text-ink-400">
                  <span>
                    Datasets: <strong className="num text-ink-200">{source.dataset_count}</strong>
                  </span>
                  {source.license && <span>Licencia: {source.license}</span>}
                  {source.last_verified_at && <span>Verificado: {formatDate(source.last_verified_at)}</span>}
                  {source.url && (
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="inline-flex items-center gap-1 text-brand-bright hover:underline"
                    >
                      {source.url.replace(/^https?:\/\//, '')}
                      <ExternalLink className="h-3 w-3" aria-hidden />
                    </a>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel
          title="Políticas y reglas de gobierno"
          subtitle="Criterios aplicados a todos los datos de la plataforma"
          actions={<ScrollText className="h-4 w-4 text-brand" aria-hidden />}
        >
          <ul className="divide-y divide-ink-700/60">
            {data.policy_notes.map((note, index) => (
              <li key={index} className="flex gap-2.5 px-4 py-3 text-sm leading-relaxed text-ink-200">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden />
                {note}
              </li>
            ))}
          </ul>
          <div className="space-y-2 border-t border-ink-700 p-4">
            <p className="eyebrow mb-2">Clasificaciones de datos</p>
            {(Object.keys(CLASSIFICATION_META) as DataClassification[]).map((key) => (
              <div key={key} className="flex flex-col gap-1 rounded-sm border border-ink-700 bg-ink-900/40 px-3 py-2 sm:flex-row sm:items-center sm:gap-3">
                <span
                  className={`inline-flex w-fit shrink-0 items-center gap-1 rounded-sm border px-2 py-0.5 text-[0.65rem] font-medium ${CLASSIFICATION_META[key].className}`}
                >
                  {CLASSIFICATION_META[key].label}
                </span>
                <span className="text-xs text-ink-300">{CLASSIFICATION_META[key].description}</span>
              </div>
            ))}
          </div>
        </Panel>
      </section>

      <Panel
        title="Catálogo de datasets"
        subtitle={`${data.datasets.length} datasets registrados y referenciados por la API`}
        actions={<FileCheck2 className="h-4 w-4 text-brand" aria-hidden />}
      >
        <ul className="divide-y divide-ink-700/60">
          {data.datasets.map((dataset) => (
            <li key={dataset.code} className="px-4 py-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-ink-100">{dataset.name}</p>
                  <p className="mt-0.5 font-mono text-[0.65rem] text-brand-bright">{dataset.code}</p>
                </div>
                <ClassificationBadge dataset={dataset} />
              </div>
              <dl className="mt-3 grid grid-cols-1 gap-x-6 gap-y-2 text-xs sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Institución</dt>
                  <dd className="mt-0.5 text-ink-200">{dataset.institution}</dd>
                </div>
                <div>
                  <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Periodo cubierto</dt>
                  <dd className="mt-0.5 text-ink-200">{dataset.period_covered ?? 'No especificado'}</dd>
                </div>
                <div>
                  <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Observaciones</dt>
                  <dd className="num mt-0.5 text-ink-200">{formatNumber(dataset.observation_count)} registro{dataset.observation_count === 1 ? '' : 's'} de datos</dd>
                </div>
                <div>
                  <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Publicación / descarga</dt>
                  <dd className="mt-0.5 text-ink-200">
                    {dataset.publication_date ? formatDate(dataset.publication_date) : 'Sin fecha'}
                    {dataset.download_date ? ` · descarga ${formatDate(dataset.download_date)}` : ''}
                  </dd>
                </div>
                {dataset.description && (
                  <div className="sm:col-span-2 lg:col-span-4">
                    <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Descripción</dt>
                    <dd className="mt-0.5 text-ink-300">{dataset.description}</dd>
                  </div>
                )}
                {dataset.transformations && (
                  <div className="sm:col-span-2">
                    <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Transformaciones</dt>
                    <dd className="mt-0.5 text-ink-300">{dataset.transformations}</dd>
                  </div>
                )}
                {dataset.quality_note && (
                  <div className="sm:col-span-2">
                    <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Nota de calidad</dt>
                    <dd className="mt-0.5 text-ink-300">{dataset.quality_note}</dd>
                  </div>
                )}
                <div className="sm:col-span-2 lg:col-span-4">
                  <dt className="text-[0.62rem] uppercase tracking-wider text-ink-500">Licencia</dt>
                  <dd className="mt-0.5 text-ink-300">{dataset.license ?? 'No especificada'}</dd>
                </div>
              </dl>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
