import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ArrowUpRight,
  Briefcase,
  CalendarDays,
  ChevronDown,
  ChevronRight,
  ChevronsDownUp,
  ChevronsUpDown,
  Mail,
  MapPin,
  Network,
  Search,
  UserRound,
  Users,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import { getStoredUser } from '../lib/api';
import { can, PERMISSIONS } from '../auth/permissions';
import type { EmployeeNode, OrgChartResponse, User } from '../types';
import { EMPLOYEE_STATUS_META, formatDate, formatNumber, normalizeText } from '../lib/format';
import { DataBannerStrip, EmptyState, ErrorState, LoadingState, Panel, StatTile } from '../components/ui';

interface FlatEntry {
  node: EmployeeNode;
  parentCode: string | null;
}

function collectEntries(nodes: EmployeeNode[], parentCode: string | null = null, result: FlatEntry[] = []): FlatEntry[] {
  for (const node of nodes) {
    result.push({ node, parentCode });
    collectEntries(node.children, node.code, result);
  }
  return result;
}

function filterTree(nodes: EmployeeNode[], term: string): EmployeeNode[] {
  if (!term) return nodes;
  const result: EmployeeNode[] = [];
  for (const node of nodes) {
    const children = filterTree(node.children, term);
    const haystack = normalizeText(
      `${node.code} ${node.full_name} ${node.position} ${node.email} ${node.area_code ?? ''} ${node.area_name ?? ''} ${node.gerencia_code} ${node.gerencia_name} ${node.work_center} ${node.status_label}`,
    );
    if (haystack.includes(term) || children.length > 0) {
      result.push({ ...node, children });
    }
  }
  return result;
}

function EmployeeStatusPill({ status, label }: { status: string; label: string }) {
  const meta = EMPLOYEE_STATUS_META[status] ?? EMPLOYEE_STATUS_META.cesado;
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-sm border px-1.5 py-0.5 text-[0.62rem] font-medium uppercase tracking-wide ${meta.bg} ${meta.border} ${meta.text}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${status === 'activo' ? 'bg-emerald-400' : status === 'licencia' ? 'bg-amber-400' : 'bg-ink-400'}`}
        aria-hidden
      />
      {label || meta.label}
    </span>
  );
}

function OrgNode({
  node,
  depth,
  selectedCode,
  expanded,
  toggle,
  select,
  forceOpen,
}: {
  node: EmployeeNode;
  depth: number;
  selectedCode: string | null;
  expanded: Set<string>;
  toggle: (code: string) => void;
  select: (code: string) => void;
  forceOpen: boolean;
}) {
  const hasChildren = node.children.length > 0;
  const isOpen = forceOpen || expanded.has(node.code);
  const selected = selectedCode === node.code;
  return (
    <li>
      <div className="flex items-start gap-1.5" style={{ paddingLeft: `${Math.min(depth, 4) * 1.15}rem` }}>
        {hasChildren ? (
          <button
            type="button"
            onClick={() => toggle(node.code)}
            aria-label={isOpen ? `Contraer ${node.full_name}` : `Expandir ${node.full_name}`}
            aria-expanded={isOpen}
            className="mt-3 rounded-sm p-1 text-ink-400 transition hover:bg-ink-700 hover:text-ink-100"
          >
            {isOpen ? <ChevronDown className="h-4 w-4" aria-hidden /> : <ChevronRight className="h-4 w-4" aria-hidden />}
          </button>
        ) : (
          <span className="mt-3 inline-block h-5 w-5 shrink-0" aria-hidden />
        )}

        <button
          type="button"
          onClick={() => select(node.code)}
          aria-pressed={selected}
          className={`min-w-0 flex-1 rounded-sm border px-3 py-2 text-left transition ${
            selected
              ? 'border-brand bg-brand/10 shadow-[0_0_0_1px_rgba(255,85,0,0.25)]'
              : 'border-ink-700 bg-ink-850/70 hover:border-ink-500 hover:bg-ink-800/70'
          }`}
        >
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <span className="text-sm font-medium text-ink-100">{node.full_name}</span>
            <span className="font-mono text-[0.65rem] text-ink-400">{node.code}</span>
            <EmployeeStatusPill status={node.status} label={node.status_label} />
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-ink-300">
            <span className="inline-flex items-center gap-1.5">
              <Briefcase className="h-3 w-3 shrink-0 text-brand/80" aria-hidden />
              {node.position}
            </span>
            {node.area_name && (
              <span className="inline-flex items-center gap-1.5 text-ink-400">
                <MapPin className="h-3 w-3 shrink-0" aria-hidden />
                {node.area_name}
              </span>
            )}
            {hasChildren && (
              <span className="inline-flex items-center gap-1 text-[0.68rem] text-ink-400">
                <Users className="h-3 w-3" aria-hidden />
                {node.direct_reports_count} {node.direct_reports_count === 1 ? 'reporte' : 'reportes'}
              </span>
            )}
          </div>
        </button>
      </div>

      {hasChildren && isOpen && (
        <ul className="mt-1.5 space-y-1.5 border-l border-ink-700/70">
          {node.children.map((child) => (
            <OrgNode
              key={child.code}
              node={child}
              depth={depth + 1}
              selectedCode={selectedCode}
              expanded={expanded}
              toggle={toggle}
              select={select}
              forceOpen={forceOpen}
            />
          ))}
        </ul>
      )}
    </li>
  );
}

function DetailRow({ icon, label, value }: { icon: ReactNode; label: string; value: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5">
      <span className="mt-0.5 text-ink-400">{icon}</span>
      <div className="min-w-0 flex-1">
        <p className="text-[0.65rem] uppercase tracking-wider text-ink-400">{label}</p>
        <p className="break-words text-sm text-ink-100">{value}</p>
      </div>
    </div>
  );
}

export function OrganizationPage() {
  const { data, loading, error, reload } = useApi<OrgChartResponse>('/organization/org-chart');
  const [searchParams, setSearchParams] = useSearchParams();
  const [term, setTerm] = useState('');
  const [selectedGerencia, setSelectedGerencia] = useState<string | null>(searchParams.get('gerencia'));
  const [selectedCode, setSelectedCode] = useState<string | null>(searchParams.get('employee'));
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const initialized = useRef(false);

  useEffect(() => {
    if (data && !initialized.current) {
      initialized.current = true;
      setExpanded(new Set(data.roots.map((root) => root.code)));
    }
  }, [data]);

  const entries = useMemo(() => (data ? collectEntries(data.roots) : []), [data]);
  const nodeMap = useMemo(() => new Map(entries.map((entry) => [entry.node.code, entry.node])), [entries]);
  const parentMap = useMemo(
    () => new Map(entries.map((entry) => [entry.node.code, entry.parentCode])),
    [entries],
  );

  const employeeParam = searchParams.get('employee');
  useEffect(() => {
    if (!employeeParam || !nodeMap.has(employeeParam)) return;
    setSelectedCode(employeeParam);
    const ancestors: string[] = [];
    let parent = parentMap.get(employeeParam) ?? null;
    while (parent) {
      ancestors.push(parent);
      parent = parentMap.get(parent) ?? null;
    }
    if (ancestors.length > 0) {
      setExpanded((current) => new Set([...current, ...ancestors]));
    }
  }, [employeeParam, nodeMap, parentMap]);

  const gerenciaParam = searchParams.get('gerencia');
  useEffect(() => {
    if (!data || !gerenciaParam) return;
    const summary = data.gerencias.find((item) => item.code === gerenciaParam);
    if (!summary) return;
    setSelectedGerencia(gerenciaParam);
    if (summary.manager && !searchParams.get('employee')) {
      setSelectedCode(summary.manager.code);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gerenciaParam, data]);

  const normalizedTerm = normalizeText(term.trim());
  const scopedRoots = useMemo(() => {
    if (!data) return [];
    return selectedGerencia
      ? data.roots.filter((root) => root.gerencia_code === selectedGerencia)
      : data.roots;
  }, [data, selectedGerencia]);

  const visibleRoots = useMemo(() => filterTree(scopedRoots, normalizedTerm), [scopedRoots, normalizedTerm]);
  const visibleEntries = useMemo(() => collectEntries(visibleRoots), [visibleRoots]);
  const selected = selectedCode ? nodeMap.get(selectedCode) ?? null : null;
  const selectedManager = selected?.manager_code ? nodeMap.get(selected.manager_code) ?? null : null;
  const selectedChildren = selected ? nodeMap.get(selected.code)?.children ?? [] : [];

  function toggle(code: string) {
    setExpanded((current) => {
      const next = new Set(current);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  }

  function selectEmployee(code: string) {
    setSelectedCode(code);
    setSearchParams(
      (current) => {
        const next = new URLSearchParams(current);
        next.set('employee', code);
        return next;
      },
      { replace: true },
    );
  }

  function selectGerencia(code: string | null) {
    setSelectedGerencia(code);
    const summary = code && data ? data.gerencias.find((item) => item.code === code) : null;
    if (summary?.manager) {
      setSelectedCode(summary.manager.code);
    }
    setSearchParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (code) next.set('gerencia', code);
        else next.delete('gerencia');
        if (summary?.manager) next.set('employee', summary.manager.code);
        return next;
      },
      { replace: true },
    );
  }

  function expandAll() {
    if (!data) return;
    const codes = collectEntries(visibleRoots)
      .filter((entry) => entry.node.children.length > 0)
      .map((entry) => entry.node.code);
    setExpanded((current) => new Set([...current, ...codes]));
  }

  function collapseAll() {
    setExpanded(new Set());
  }

  if (loading && !data) {
    return (
      <div className="mx-auto max-w-6xl">
        <LoadingState label="Cargando organigrama…" />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="mx-auto max-w-6xl">
        <ErrorState message={error} onRetry={reload} />
      </div>
    );
  }

  if (!data) return null;

  const totalAreas = data.gerencias.reduce((total, gerencia) => total + gerencia.area_count, 0);

  return (
    <div className="mx-auto max-w-[100rem] space-y-5">
      <header className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">Modo Gestión · Estructura organizacional</p>
          <h1 className="headline mt-1 text-3xl text-white md:text-4xl">Organigrama</h1>
          <p className="mt-1 text-sm text-ink-300">
            MINERA ANDES 360 · {data.unit_name} · Corte de datos: {formatDate(data.as_of)}
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-ink-300">
          <Network className="h-4 w-4 text-brand" aria-hidden />
          {data.total_gerencias} gerencias · {formatNumber(data.total_employees)} colaboradores
        </div>
      </header>

      <DataBannerStrip label={data.classification_label} message={data.banner} />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label="Colaboradores"
          value={formatNumber(data.total_employees)}
          hint="Dotación total registrada en la estructura sintética"
          icon={<Users className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Personal activo"
          value={formatNumber(data.active_employees)}
          hint={`${formatNumber(data.total_employees - data.active_employees)} en licencia o cesados`}
          accent="#22C55E"
          icon={<UserRound className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Gerencias"
          value={formatNumber(data.total_gerencias)}
          hint="Primer nivel de la estructura organizacional"
          accent="#FF7A33"
          icon={<Network className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Áreas organizadas"
          value={formatNumber(totalAreas)}
          hint="Áreas del inventario vinculadas a una gerencia"
          accent="#38BDF8"
          icon={<MapPin className="h-4 w-4" aria-hidden />}
        />
      </div>

      <div className="grid gap-5 xl:grid-cols-[17rem_minmax(0,1fr)]">
        <Panel
          title={`Gerencias (${data.total_gerencias})`}
          subtitle="Headcount por gerencia · clic para filtrar"
          bodyClassName="p-2"
          className="h-fit"
        >
          <ul className="space-y-1">
            <li>
              <button
                type="button"
                onClick={() => selectGerencia(null)}
                aria-pressed={selectedGerencia === null}
                className={`flex w-full items-center justify-between gap-2 rounded-sm px-3 py-2.5 text-left text-sm transition ${
                  selectedGerencia === null
                    ? 'bg-brand/10 text-white'
                    : 'text-ink-300 hover:bg-ink-800 hover:text-ink-100'
                }`}
              >
                <span className="font-medium">Todas las gerencias</span>
                <span className="num shrink-0 rounded-sm border border-ink-600 px-1.5 text-[0.65rem] text-ink-300">
                  {formatNumber(data.total_employees)}
                </span>
              </button>
            </li>
            {data.gerencias.map((gerencia) => {
              const active = selectedGerencia === gerencia.code;
              return (
                <li key={gerencia.code}>
                  <button
                    type="button"
                    onClick={() => selectGerencia(gerencia.code)}
                    aria-pressed={active}
                    className={`flex w-full items-start justify-between gap-2 rounded-sm px-3 py-2.5 text-left transition ${
                      active ? 'bg-brand/10 text-white' : 'text-ink-300 hover:bg-ink-800 hover:text-ink-100'
                    }`}
                  >
                    <span className="min-w-0">
                      <span className="block text-sm font-medium leading-snug">{gerencia.name}</span>
                      <span className="mt-0.5 block text-[0.65rem] uppercase tracking-wider text-ink-400">
                        {gerencia.code} · {formatNumber(gerencia.active_headcount)} activos
                      </span>
                    </span>
                    <span className="num mt-0.5 shrink-0 rounded-sm border border-ink-600 px-1.5 text-[0.65rem] text-ink-300">
                      {formatNumber(gerencia.headcount)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          <div className="mt-2 border-t border-ink-700 px-2 pb-1 pt-2">
            <p className="text-[0.68rem] leading-relaxed text-ink-400">
              Estructura de demostración con 3 niveles: gerente, jefaturas/superintendencias y equipos de apoyo.
            </p>
          </div>
        </Panel>

        <div className="grid min-w-0 gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]">
          <Panel
            title="Estructura jerárquica"
            subtitle={`Mostrando ${formatNumber(visibleEntries.length)} de ${formatNumber(data.total_employees)} colaboradores`}
            actions={
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={expandAll}
                  className="inline-flex items-center gap-1.5 rounded-sm border border-ink-600 px-2 py-1 text-xs text-ink-200 transition hover:border-brand hover:text-white"
                >
                  <ChevronsUpDown className="h-3.5 w-3.5" aria-hidden />
                  Expandir todo
                </button>
                <button
                  type="button"
                  onClick={collapseAll}
                  className="inline-flex items-center gap-1.5 rounded-sm border border-ink-600 px-2 py-1 text-xs text-ink-200 transition hover:border-brand hover:text-white"
                >
                  <ChevronsDownUp className="h-3.5 w-3.5" aria-hidden />
                  Contraer todo
                </button>
              </div>
            }
            bodyClassName="p-4"
          >
            <div className="mb-4 flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 focus-within:border-brand">
              <Search className="h-4 w-4 shrink-0 text-ink-400" aria-hidden />
              <input
                type="search"
                value={term}
                onChange={(event) => setTerm(event.target.value)}
                placeholder="Buscar por nombre, cargo, código, área o correo…"
                aria-label="Buscar colaborador"
                className="w-full bg-transparent text-sm text-ink-100 outline-none placeholder:text-ink-400"
              />
            </div>

            {visibleRoots.length === 0 ? (
              <EmptyState
                message="Sin colaboradores que coincidan con la búsqueda."
                hint="Prueba con otro nombre, cargo, código o selecciona otra gerencia."
              />
            ) : (
              <ul className="space-y-2">
                {visibleRoots.map((root) => (
                  <OrgNode
                    key={root.code}
                    node={root}
                    depth={0}
                    selectedCode={selectedCode}
                    expanded={expanded}
                    toggle={toggle}
                    select={selectEmployee}
                    forceOpen={Boolean(normalizedTerm)}
                  />
                ))}
              </ul>
            )}
          </Panel>

          <Panel title="Ficha del colaborador" className="h-fit lg:sticky lg:top-24">
            {!selected ? (
              <EmptyState
                message="Selecciona un colaborador en el organigrama"
                hint="Podrás revisar su jefe directo, subordinados directos, área y centro de trabajo."
              />
            ) : (
              <div className="space-y-4 p-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="headline text-xl text-white">{selected.full_name}</h2>
                    <EmployeeStatusPill status={selected.status} label={selected.status_label} />
                  </div>
                  <p className="mt-1 text-sm text-brand-bright">{selected.position}</p>
                  <p className="mt-0.5 font-mono text-[0.68rem] text-ink-400">{selected.code}</p>
                </div>

                <div className="space-y-3 rounded-sm border border-ink-700 bg-ink-900/60 p-3">
                  <DetailRow
                    icon={<Mail className="h-3.5 w-3.5" aria-hidden />}
                    label="Correo corporativo sintético"
                    value={selected.email}
                  />
                  <DetailRow
                    icon={<Network className="h-3.5 w-3.5" aria-hidden />}
                    label="Gerencia"
                    value={`${selected.gerencia_name} (${selected.gerencia_code})`}
                  />
                  <DetailRow
                    icon={<MapPin className="h-3.5 w-3.5" aria-hidden />}
                    label="Área"
                    value={selected.area_name ? `${selected.area_name} (${selected.area_code})` : 'Sin área asignada'}
                  />
                  <DetailRow
                    icon={<Briefcase className="h-3.5 w-3.5" aria-hidden />}
                    label="Centro de trabajo"
                    value={selected.work_center}
                  />
                  <DetailRow
                    icon={<CalendarDays className="h-3.5 w-3.5" aria-hidden />}
                    label="Fecha de ingreso"
                    value={formatDate(selected.hire_date)}
                  />
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {selected.area_code && (
                    <Link
                      to={`/areas/${selected.area_code}`}
                      className="inline-flex items-center gap-1 rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 transition hover:border-brand hover:text-brand-bright"
                    >
                      Ver área
                      <ArrowUpRight className="h-3 w-3" aria-hidden />
                    </Link>
                  )}
                  <Link
                    to={`/digital-twin?gerencia=${selected.gerencia_code}`}
                    className="inline-flex items-center gap-1 rounded-sm border border-ink-600 px-2 py-1 text-[0.68rem] text-ink-200 transition hover:border-brand hover:text-brand-bright"
                  >
                    Instalaciones en 3D
                  </Link>
                  {can(getStoredUser<User>(), PERMISSIONS.gerenciasRead) && (
                    <Link
                      to={`/gerencias/${selected.gerencia_code}`}
                      className="inline-flex items-center gap-1 rounded-sm border border-brand/40 bg-brand/10 px-2 py-1 text-[0.68rem] text-brand-bright transition hover:border-brand"
                    >
                      Módulo de gerencia
                      <ArrowUpRight className="h-3 w-3" aria-hidden />
                    </Link>
                  )}
                </div>

                <div>
                  <p className="eyebrow mb-2">Jefe directo</p>
                  {selectedManager ? (
                    <button
                      type="button"
                      onClick={() => selectEmployee(selectedManager.code)}
                      className="flex w-full items-center gap-2 rounded-sm border border-ink-700 bg-ink-850 px-3 py-2 text-left transition hover:border-brand"
                    >
                      <UserRound className="h-4 w-4 shrink-0 text-brand" aria-hidden />
                      <span className="min-w-0">
                        <span className="block truncate text-sm text-ink-100">{selectedManager.full_name}</span>
                        <span className="block truncate text-xs text-ink-400">{selectedManager.position}</span>
                      </span>
                    </button>
                  ) : (
                    <p className="rounded-sm border border-dashed border-ink-700 px-3 py-2 text-xs text-ink-400">
                      Sin jefe directo · máxima autoridad de su gerencia.
                    </p>
                  )}
                </div>

                <div>
                  <p className="eyebrow mb-2">
                    Subordinados directos ({selectedChildren.length})
                  </p>
                  {selectedChildren.length === 0 ? (
                    <p className="rounded-sm border border-dashed border-ink-700 px-3 py-2 text-xs text-ink-400">
                      Sin subordinados directos registrados.
                    </p>
                  ) : (
                    <ul className="max-h-64 space-y-1.5 overflow-y-auto pr-1">
                      {selectedChildren.map((child) => (
                        <li key={child.code}>
                          <button
                            type="button"
                            onClick={() => selectEmployee(child.code)}
                            className="flex w-full items-start justify-between gap-2 rounded-sm border border-ink-700 bg-ink-850 px-2.5 py-2 text-left transition hover:border-brand"
                          >
                            <span className="min-w-0">
                              <span className="block truncate text-sm text-ink-100">{child.full_name}</span>
                              <span className="block truncate text-xs text-ink-400">{child.position}</span>
                            </span>
                            <span className="mt-0.5 shrink-0 font-mono text-[0.62rem] text-ink-400">{child.code}</span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
