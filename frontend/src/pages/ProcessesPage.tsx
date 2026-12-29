import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ArrowDownToLine,
  ArrowRight,
  ArrowUpFromLine,
  Boxes,
  Cpu,
  GitBranch,
  ShieldAlert,
  Users,
  Wallet,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import { getStoredUser } from '../lib/api';
import { can, PERMISSIONS } from '../auth/permissions';
import type { FlowRead, StageRead, User, ValueChainResponse } from '../types';
import { formatDate } from '../lib/format';
import { ValueChainGraph } from '../components/ValueChainGraph';
import { EmptyState, ErrorState, LoadingState, Panel } from '../components/ui';

const FLOW_META: Record<string, { label: string; color: string; bg: string; border: string; description: string }> = {
  material: {
    label: 'Flujo físico',
    color: '#FF5500',
    bg: 'bg-brand/10',
    border: 'border-brand/40',
    description: 'Materiales, mineral, concentrado y entregables físicos entre etapas.',
  },
  finanzas: {
    label: 'Flujo financiero',
    color: '#FACC15',
    bg: 'bg-yellow-500/10',
    border: 'border-yellow-500/40',
    description: 'Presupuesto, costos, valorización y retornos entre etapas.',
  },
  informacion: {
    label: 'Flujo de información',
    color: '#38BDF8',
    bg: 'bg-sky-500/10',
    border: 'border-sky-500/40',
    description: 'Datos técnicos, reportes, sistemas y decisiones entre etapas.',
  },
};

const TRANSVERSAL_META: Record<string, { label: string; description: string }> = {
  agua: { label: 'Agua', description: 'Abastecimiento, recirculación y gestión del recurso hídrico.' },
  energia: { label: 'Energía', description: 'Suministro eléctrico, combustibles y eficiencia energética.' },
  mantenimiento: { label: 'Mantenimiento', description: 'Confiabilidad y disponibilidad de activos en toda la cadena.' },
  logistica: { label: 'Logística', description: 'Abastecimiento de insumos, repuestos y materiales críticos.' },
  contratos: { label: 'Contratos', description: 'Servicios tercerizados y gestión contractual.' },
  finanzas: { label: 'Finanzas', description: 'Presupuesto, contabilidad, tesorería y control de gestión.' },
  informacion: { label: 'Información', description: 'Sistemas integrados, datos y reportería para la decisión.' },
  personal: { label: 'Personas', description: 'Talento, seguridad, salud ocupacional y relaciones comunitarias.' },
};

function flowColor(type: string): string {
  return FLOW_META[type]?.color ?? '#8b98a2';
}

function flowLabel(type: string): string {
  return FLOW_META[type]?.label ?? type;
}

function ListBlock({
  icon,
  title,
  items,
  empty = 'Sin registros',
  tone = 'default',
}: {
  icon: React.ReactNode;
  title: string;
  items: string[];
  empty?: string;
  tone?: 'default' | 'risk' | 'input' | 'output';
}) {
  const toneClass =
    tone === 'risk'
      ? 'text-red-300'
      : tone === 'input'
        ? 'text-sky-300'
        : tone === 'output'
          ? 'text-brand-bright'
          : 'text-ink-200';
  return (
    <div className="rounded-sm border border-ink-700 bg-ink-900/40 p-3">
      <p className={`mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider ${toneClass}`}>
        <span className="[&>svg]:h-3.5 [&>svg]:w-3.5">{icon}</span>
        {title}
      </p>
      {items.length === 0 ? (
        <p className="text-xs text-ink-400">{empty}</p>
      ) : (
        <ul className="space-y-1.5">
          {items.map((item, index) => (
            <li key={`${item}-${index}`} className="flex gap-2 text-xs leading-relaxed text-ink-300">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-ink-500" aria-hidden />
              {item}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function StageDetail({
  stage,
  stages,
  flows,
  onSelectStage,
}: {
  stage: StageRead;
  stages: StageRead[];
  flows: FlowRead[];
  onSelectStage: (code: string) => void;
}) {
  const stageName = (code: string) => stages.find((s) => s.code === code)?.name ?? code;
  const incoming = flows.filter((flow) => flow.to_stage_code === stage.code);
  const outgoing = flows.filter((flow) => flow.from_stage_code === stage.code);
  const canReadGerencias = can(getStoredUser<User>(), PERMISSIONS.gerenciasRead);

  return (
    <Panel
      title={`${String(stage.sequence).padStart(2, '0')} · ${stage.name}`}
      subtitle={stage.short_description}
      actions={
        <div className="flex flex-wrap items-center gap-1.5">
          {stage.installation_code && (
            <Link
              to={`/digital-twin?installation=${stage.installation_code}`}
              className="rounded-sm border border-brand/40 bg-brand/10 px-2 py-1 text-[0.68rem] text-brand-bright hover:bg-brand/20"
            >
              Ver {stage.installation_code} en 3D
            </Link>
          )}
          <Link
            to={`/areas/${stage.area_code}`}
            className="rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 hover:border-ink-400 hover:text-white"
          >
            Área responsable: {stage.area_name}
          </Link>
          {stage.gerencia_code && canReadGerencias && (
            <Link
              to={`/gerencias/${stage.gerencia_code}`}
              className="rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 hover:border-ink-400 hover:text-white"
            >
              Gerencia: {stage.gerencia_code}
            </Link>
          )}
          {stage.gerencia_code && (
            <Link
              to={`/digital-twin?gerencia=${stage.gerencia_code}`}
              className="rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 hover:border-ink-400 hover:text-white"
            >
              Instalaciones en 3D
            </Link>
          )}
          {stage.gerencia_code && (
            <Link
              to={`/organization?gerencia=${stage.gerencia_code}`}
              className="rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 hover:border-ink-400 hover:text-white"
            >
              Organigrama de la gerencia
            </Link>
          )}
        </div>
      }
    >
      <div className="space-y-3 p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          <ListBlock icon={<ArrowDownToLine aria-hidden />} title="Entradas" items={stage.inputs} tone="input" />
          <ListBlock icon={<ArrowUpFromLine aria-hidden />} title="Salidas" items={stage.outputs} tone="output" />
          <ListBlock icon={<Boxes aria-hidden />} title="Recursos" items={stage.resources} />
          <ListBlock icon={<Cpu aria-hidden />} title="Procesos" items={stage.processes} />
          <ListBlock icon={<GitBranch aria-hidden />} title="Sistemas de información" items={stage.systems} />
          <ListBlock icon={<Users aria-hidden />} title="Dependencias" items={stage.dependencies} />
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <ListBlock icon={<ShieldAlert aria-hidden />} title="Riesgos" items={stage.risks} tone="risk" empty="Sin riesgos identificados" />
          <ListBlock
            icon={<Wallet aria-hidden />}
            title="Driver de costo"
            items={stage.cost_driver ? [stage.cost_driver] : []}
            empty="Sin driver de costo definido"
          />
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="rounded-sm border border-ink-700 bg-ink-900/40 p-3">
            <p className="eyebrow mb-2">Flujos entrantes ({incoming.length})</p>
            {incoming.length === 0 ? (
              <p className="text-xs text-ink-400">Sin flujos entrantes registrados.</p>
            ) : (
              <ul className="space-y-1.5">
                {incoming.map((flow, index) => (
                  <li key={index} className="text-xs leading-relaxed text-ink-300">
                    <button
                      type="button"
                      onClick={() => onSelectStage(flow.from_stage_code)}
                      className="font-medium text-brand-bright hover:underline"
                    >
                      {stageName(flow.from_stage_code)}
                    </button>{' '}
                    <span className="text-[0.6rem] uppercase tracking-wider" style={{ color: flowColor(flow.flow_type) }}>
                      [{flowLabel(flow.flow_type)}]
                    </span>{' '}
                    → {flow.label}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="rounded-sm border border-ink-700 bg-ink-900/40 p-3">
            <p className="eyebrow mb-2">Flujos salientes ({outgoing.length})</p>
            {outgoing.length === 0 ? (
              <p className="text-xs text-ink-400">Sin flujos salientes registrados.</p>
            ) : (
              <ul className="space-y-1.5">
                {outgoing.map((flow, index) => (
                  <li key={index} className="text-xs leading-relaxed text-ink-300">
                    <span className="text-[0.6rem] uppercase tracking-wider" style={{ color: flowColor(flow.flow_type) }}>
                      [{flowLabel(flow.flow_type)}]
                    </span>{' '}
                    {flow.label} →{' '}
                    <button
                      type="button"
                      onClick={() => onSelectStage(flow.to_stage_code)}
                      className="font-medium text-brand-bright hover:underline"
                    >
                      {stageName(flow.to_stage_code)}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </Panel>
  );
}

export function ProcessesPage() {
  const { data, loading, error, reload } = useApi<ValueChainResponse>('/processes/value-chain');
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedCode, setSelectedCode] = useState<string | null>(searchParams.get('stage'));

  useEffect(() => {
    const fromUrl = searchParams.get('stage');
    if (fromUrl && fromUrl !== selectedCode) setSelectedCode(fromUrl);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  useEffect(() => {
    if (!data) return;
    if (!selectedCode || !data.stages.some((stage) => stage.code === selectedCode)) {
      setSelectedCode(data.stages[0]?.code ?? null);
    }
  }, [data, selectedCode]);

  const selectStage = (code: string) => {
    setSelectedCode(code);
    setSearchParams({ stage: code }, { replace: true });
  };

  const groupedFlows = useMemo(() => {
    const groups: Record<string, FlowRead[]> = {};
    data?.flows.forEach((flow) => {
      groups[flow.flow_type] = groups[flow.flow_type] ?? [];
      groups[flow.flow_type].push(flow);
    });
    return groups;
  }, [data]);

  if (loading && !data) return <LoadingState label="Cargando cadena de valor…" />;
  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;

  const selectedStage = data.stages.find((stage) => stage.code === selectedCode) ?? data.stages[0] ?? null;
  const flowTypes = ['material', 'finanzas', 'informacion'].filter((type) => groupedFlows[type]?.length);

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0">
          <p className="eyebrow text-brand-bright">Mapa de procesos · Flujos físico, financiero y de información</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Cadena de Valor Minera</h1>
          <p className="mt-1.5 max-w-3xl text-sm text-ink-300">{data.banner}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 text-ink-300">
            {data.stages.length} etapas
          </span>
          <span className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 text-ink-300">
            {data.flows.length} flujos entre etapas
          </span>
          <span className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 text-ink-300">
            {data.transversal_flows.length} flujos transversales
          </span>
          <span className="rounded-sm border border-brand/30 bg-brand/10 px-2.5 py-1.5 text-brand-bright">
            Corte: {formatDate(data.as_of)}
          </span>
        </div>
      </header>

      {/* Cadena de etapas */}
      <Panel
        title="Cadena de valor extremo a extremo"
        subtitle="Selecciona una etapa para revisar entradas, salidas, procesos, sistemas, riesgos y flujos"
        bodyClassName="p-4"
      >
        <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[0.68rem] text-ink-300">
          {flowTypes.map((type) => (
            <span key={type} className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: flowColor(type) }} aria-hidden />
              {FLOW_META[type]?.label}: {FLOW_META[type]?.description}
            </span>
          ))}
        </div>
        <div className="mb-4">
          <ValueChainGraph
            stages={data.stages}
            flows={data.flows}
            selectedCode={selectedStage?.code ?? null}
            onSelectStage={selectStage}
          />
        </div>
        <div className="scroll-area -mx-1 overflow-x-auto pb-2">
          <ol className="flex min-w-max items-stretch gap-1 px-1">
            {data.stages.map((stage, index) => {
              const selected = selectedStage?.code === stage.code;
              const hasRisk = stage.risks.length > 0;
              return (
                <li key={stage.code} className="flex items-stretch">
                  <button
                    type="button"
                    onClick={() => selectStage(stage.code)}
                    aria-pressed={selected}
                    className={`relative flex w-52 shrink-0 flex-col rounded-sm border p-3 text-left transition ${
                      selected
                        ? 'border-brand bg-brand/10 shadow-[0_0_24px_-8px_rgba(255,85,0,0.7)]'
                        : 'border-ink-700 bg-ink-900/60 hover:border-ink-500 hover:bg-ink-800/70'
                    }`}
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span
                        className={`font-display text-xl font-semibold leading-none ${
                          selected ? 'text-brand-bright' : 'text-ink-500'
                        }`}
                      >
                        {String(stage.sequence).padStart(2, '0')}
                      </span>
                      {stage.installation_code && (
                        <span className="rounded-sm border border-ink-600 px-1.5 py-0.5 font-mono text-[0.58rem] text-ink-300">
                          {stage.installation_code}
                        </span>
                      )}
                    </span>
                    <span className="mt-2 text-sm font-semibold leading-snug text-ink-100">{stage.name}</span>
                    <span className="mt-1 text-[0.68rem] text-ink-400">{stage.area_name}</span>
                    <span className="mt-2 line-clamp-2 text-[0.68rem] leading-relaxed text-ink-400">{stage.short_description}</span>
                    <span className="mt-2.5 flex items-center gap-2 text-[0.62rem] text-ink-400">
                      <span className={hasRisk ? 'text-red-300' : ''}>{stage.risks.length} riesgos</span>
                      <span>·</span>
                      <span>{data.flows.filter((flow) => flow.from_stage_code === stage.code).length} salidas</span>
                    </span>
                  </button>
                  {index < data.stages.length - 1 && (
                    <span className="flex w-6 shrink-0 items-center justify-center text-ink-500" aria-hidden>
                      <ArrowRight className="h-4 w-4" />
                    </span>
                  )}
                </li>
              );
            })}
          </ol>
        </div>
      </Panel>

      {selectedStage && (
        <StageDetail stage={selectedStage} stages={data.stages} flows={data.flows} onSelectStage={selectStage} />
      )}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel
          title="Mapa de flujos entre etapas"
          subtitle="Flujos físico, financiero y de información"
          actions={<GitBranch className="h-4 w-4 text-brand" aria-hidden />}
        >
          <div className="space-y-4 p-4">
            {flowTypes.map((type) => (
              <div key={type}>
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider" style={{ color: flowColor(type) }}>
                    <span className="h-2 w-2 rounded-full" style={{ backgroundColor: flowColor(type) }} aria-hidden />
                    {FLOW_META[type]?.label}
                  </span>
                  <span className="text-[0.68rem] text-ink-400">{FLOW_META[type]?.description}</span>
                </div>
                <ul className="space-y-1.5">
                  {groupedFlows[type]?.map((flow, index) => (
                    <li
                      key={index}
                      className="flex flex-col gap-1 rounded-sm border border-ink-700/70 bg-ink-900/40 px-3 py-2 sm:flex-row sm:items-center sm:gap-2"
                    >
                      <span className="flex shrink-0 items-center gap-1.5 font-mono text-[0.65rem] text-ink-300">
                        <button
                          type="button"
                          onClick={() => selectStage(flow.from_stage_code)}
                          className={`rounded-sm px-1 py-0.5 hover:bg-ink-700 ${
                            flow.from_stage_code === selectedCode || flow.to_stage_code === selectedCode ? 'text-brand-bright' : ''
                          }`}
                        >
                          {flow.from_stage_code}
                        </button>
                        <ArrowRight className="h-3 w-3 text-ink-500" aria-hidden />
                        <button
                          type="button"
                          onClick={() => selectStage(flow.to_stage_code)}
                          className={`rounded-sm px-1 py-0.5 hover:bg-ink-700 ${
                            flow.from_stage_code === selectedCode || flow.to_stage_code === selectedCode ? 'text-brand-bright' : ''
                          }`}
                        >
                          {flow.to_stage_code}
                        </button>
                      </span>
                      <span className="text-xs text-ink-200">{flow.label}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Panel>

        <Panel
          title="Flujos transversales"
          subtitle="Funciones de soporte que atraviesan toda la cadena de valor"
          actions={<Boxes className="h-4 w-4 text-brand" aria-hidden />}
        >
          {data.transversal_flows.length === 0 ? (
            <EmptyState message="Sin flujos transversales registrados." />
          ) : (
            <ul className="grid grid-cols-1 gap-2 p-4 sm:grid-cols-2">
              {data.transversal_flows.map((flow, index) => (
                <li key={`${flow.flow_type}-${flow.actor_name ?? index}`} className="rounded-sm border border-ink-700 bg-ink-900/40 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-medium text-ink-100">{flow.actor_name ?? flow.label}</span>
                    <span className="rounded-sm border border-ink-600 px-1.5 py-0.5 text-[0.6rem] uppercase tracking-wider text-ink-300">
                      {TRANSVERSAL_META[flow.flow_type]?.label ?? flow.flow_type}
                    </span>
                  </div>
                  <p className="mt-1 text-xs font-medium text-ink-200">{flow.label}</p>
                  {flow.description && <p className="mt-1 text-[0.68rem] leading-relaxed text-ink-400">{flow.description}</p>}
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <p className="text-[0.68rem] text-ink-400">
        Cadena de valor adaptada a cobre porfídico con tajo abierto y planta concentradora · Unidad Minera Andes 360
        (sintética).
      </p>
    </div>
  );
}
