import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight, FolderTree, Search, UserRound } from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { AreaInventoryResponse, AreaNode, DomainInventario } from '../types';
import { formatNumber, normalizeText, STATUS_META } from '../lib/format';
import { EmptyState, ErrorState, LoadingState, Panel, StatusBadge } from '../components/ui';

function matches(node: AreaNode, term: string): boolean {
  const haystack = normalizeText(`${node.code} ${node.name} ${node.owner_role ?? ''} ${node.description ?? ''}`);
  return haystack.includes(term);
}

function filterNode(node: AreaNode, term: string): AreaNode | null {
  const children = node.children
    .map((child) => filterNode(child, term))
    .filter((child): child is AreaNode => child !== null);
  if (matches(node, term) || children.length > 0) {
    return { ...node, children };
  }
  return null;
}

function TreeNode({
  node,
  depth,
  expanded,
  toggle,
  forceOpen,
}: {
  node: AreaNode;
  depth: number;
  expanded: Set<string>;
  toggle: (code: string) => void;
  forceOpen: boolean;
}) {
  const hasChildren = node.children.length > 0;
  const isOpen = forceOpen || expanded.has(node.code);
  return (
    <li>
      <div
        className="group flex items-start gap-1.5 border-b border-ink-700/50 py-2 pr-3 transition hover:bg-ink-800/50"
        style={{ paddingLeft: `${depth * 1.1 + 0.75}rem` }}
      >
        {hasChildren ? (
          <button
            type="button"
            onClick={() => toggle(node.code)}
            aria-label={isOpen ? `Contraer ${node.name}` : `Expandir ${node.name}`}
            aria-expanded={isOpen}
            className="mt-0.5 rounded-sm p-0.5 text-ink-400 transition hover:bg-ink-700 hover:text-ink-100"
          >
            {isOpen ? <ChevronDown className="h-4 w-4" aria-hidden /> : <ChevronRight className="h-4 w-4" aria-hidden />}
          </button>
        ) : (
          <span className="mt-0.5 inline-block h-5 w-5 shrink-0" aria-hidden />
        )}

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <Link
              to={`/areas/${node.code}`}
              className="text-sm font-medium text-ink-100 transition hover:text-brand-bright hover:underline"
            >
              {node.name}
            </Link>
            <span className="font-mono text-[0.65rem] text-ink-400">{node.code}</span>
            {hasChildren && (
              <span className="rounded-sm border border-ink-600 px-1.5 text-[0.62rem] text-ink-400">
                {node.children.length} subáreas
              </span>
            )}
            {node.kpi_count > 0 && (
              <span className="rounded-sm border border-brand/30 bg-brand/10 px-1.5 text-[0.62rem] text-brand-bright">
                {node.kpi_count} KPI
              </span>
            )}
          </div>
          {node.owner_role && (
            <p className="mt-0.5 flex items-center gap-1 text-[0.7rem] text-ink-400">
              <UserRound className="h-3 w-3 shrink-0" aria-hidden />
              {node.owner_role}
            </p>
          )}
        </div>

        <div className="mt-0.5 shrink-0">
          {node.has_data ? (
            <StatusBadge status={node.status} label={node.status_label} />
          ) : (
            <span
              className="inline-flex items-center gap-1.5 rounded-sm border border-ink-600 bg-ink-800/60 px-2 py-0.5 text-[0.68rem] uppercase tracking-wide text-ink-400"
              style={{ fontFamily: 'var(--font-display)' }}
            >
              <span className="h-1.5 w-1.5 rounded-full bg-ink-400" aria-hidden />
              Sin datos
            </span>
          )}
        </div>
      </div>
      {hasChildren && isOpen && (
        <ul>
          {node.children.map((child) => (
            <TreeNode
              key={child.code}
              node={child}
              depth={depth + 1}
              expanded={expanded}
              toggle={toggle}
              forceOpen={forceOpen}
            />
          ))}
        </ul>
      )}
    </li>
  );
}

function DomainList({
  domains,
  selected,
  onSelect,
}: {
  domains: DomainInventario[];
  selected: string | null;
  onSelect: (code: string | null) => void;
}) {
  return (
    <ul className="space-y-1 p-2">
      <li>
        <button
          type="button"
          onClick={() => onSelect(null)}
          className={`flex w-full items-center justify-between gap-2 rounded-sm px-3 py-2 text-left text-sm transition ${
            selected === null ? 'bg-brand/10 text-white' : 'text-ink-300 hover:bg-ink-800 hover:text-ink-100'
          }`}
        >
          <span className="font-medium">Todos los dominios</span>
          <span className="num rounded-sm border border-ink-600 px-1.5 text-[0.65rem] text-ink-400">
            {formatNumber(domains.reduce((total, domain) => total + domain.area_count, 0))}
          </span>
        </button>
      </li>
      {domains.map((domain) => {
        const active = selected === domain.code;
        return (
          <li key={domain.code}>
            <button
              type="button"
              onClick={() => onSelect(domain.code)}
              className={`flex w-full items-start justify-between gap-2 rounded-sm px-3 py-2 text-left text-sm transition ${
                active ? 'bg-brand/10 text-white' : 'text-ink-300 hover:bg-ink-800 hover:text-ink-100'
              }`}
            >
              <span className="flex min-w-0 items-start gap-2">
                <span
                  className="mt-1.5 h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: STATUS_META[domain.status].color }}
                  aria-hidden
                />
                <span className="min-w-0">
                  <span className="block text-sm font-medium leading-snug">{domain.name}</span>
                  <span className="mt-0.5 block text-[0.65rem] uppercase tracking-wider text-ink-400">{domain.code}</span>
                </span>
              </span>
              <span className="num mt-0.5 shrink-0 rounded-sm border border-ink-600 px-1.5 text-[0.65rem] text-ink-400">
                {domain.area_count}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

export function AreasPage() {
  const { data, loading, error, reload } = useApi<AreaInventoryResponse>('/areas');
  const [selectedDomain, setSelectedDomain] = useState<string | null>(null);
  const [term, setTerm] = useState('');
  const [expanded, setExpanded] = useState<Set<string>>(new Set());

  const domains = useMemo(() => {
    if (!data) return [];
    const raw = term.trim().length >= 2 ? normalizeText(term.trim()) : '';
    if (!raw) return data.domains;
    return data.domains
      .map((domain) => ({
        ...domain,
        areas: domain.areas
          .map((node) => filterNode(node, raw))
          .filter((node): node is AreaNode => node !== null),
      }))
      .filter((domain) => domain.areas.length > 0 || normalizeText(domain.name).includes(raw));
  }, [data, term]);

  const visibleDomains = useMemo(
    () => (selectedDomain ? domains.filter((domain) => domain.code === selectedDomain) : domains),
    [domains, selectedDomain],
  );

  const searching = term.trim().length >= 2;

  function toggle(code: string) {
    setExpanded((previous) => {
      const next = new Set(previous);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  }

  if (loading && !data) return <LoadingState label="Cargando inventario de áreas…" />;
  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;

  const countNode = (node: AreaNode): number =>
    1 + node.children.reduce<number>((sum, child) => sum + countNode(child), 0);
  const visibleAreaCount = visibleDomains.reduce<number>(
    (domainTotal, domain) =>
      domainTotal + domain.areas.reduce<number>((sum, node) => sum + countNode(node), 0),
    0,
  );

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow text-brand-bright">Estructura organizacional y operativa</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Inventario de Áreas</h1>
          <p className="mt-1.5 max-w-3xl text-sm text-ink-300">
            {formatNumber(data.total_areas)} áreas organizadas en {data.total_domains} dominios de gestión. Explora la
            jerarquía, el responsable de cada área y su estado según los indicadores cargados.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 lg:w-80">
          <Search className="h-4 w-4 shrink-0 text-ink-400" aria-hidden />
          <input
            type="search"
            value={term}
            onChange={(event) => setTerm(event.target.value)}
            placeholder="Filtrar por área, código o responsable…"
            aria-label="Filtrar áreas"
            className="w-full bg-transparent text-sm text-ink-100 outline-none placeholder:text-ink-400"
          />
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[19rem_minmax(0,1fr)]">
        <aside className="panel h-fit overflow-hidden lg:sticky lg:top-[5.25rem] lg:max-h-[calc(100vh-7rem)] lg:overflow-y-auto">
          <div className="panel-header">
            <h2 className="headline text-lg text-white">Dominios</h2>
            <span className="text-[0.68rem] text-ink-400">{data.total_domains} dominios</span>
          </div>
          <DomainList domains={data.domains} selected={selectedDomain} onSelect={setSelectedDomain} />
        </aside>

        <div className="min-w-0 space-y-4">
          {visibleDomains.length === 0 && (
            <Panel>
              <EmptyState
                message={`No se encontraron áreas que coincidan con «${term.trim()}».`}
                hint="Prueba con el nombre del área, su código o el rol responsable."
              />
            </Panel>
          )}

          {visibleDomains.map((domain) => (
            <Panel
              key={domain.code}
              title={domain.name}
              subtitle={domain.description ?? undefined}
              actions={
                <div className="flex items-center gap-2">
                  <span className="text-[0.68rem] text-ink-400">{domain.area_count} áreas</span>
                  <StatusBadge status={domain.status} label={domain.status_label} />
                </div>
              }
              bodyClassName="overflow-x-auto"
            >
              <div className="flex items-center gap-2 border-b border-ink-700/60 bg-ink-900/40 px-3 py-1.5 text-[0.65rem] uppercase tracking-wider text-ink-400">
                <FolderTree className="h-3.5 w-3.5" aria-hidden />
                Jerarquía de áreas · clic en el nombre para abrir el detalle
                {searching && <span className="ml-auto normal-case tracking-normal text-brand-bright">Resultados expandidos</span>}
              </div>
              {domain.areas.length === 0 ? (
                <p className="px-4 py-4 text-sm text-ink-400">Este dominio no tiene áreas que coincidan con el filtro.</p>
              ) : (
                <ul>
                  {domain.areas.map((node) => (
                    <TreeNode
                      key={node.code}
                      node={node}
                      depth={0}
                      expanded={expanded}
                      toggle={toggle}
                      forceOpen={searching}
                    />
                  ))}
                </ul>
              )}
            </Panel>
          ))}
        </div>
      </div>

      <p className="text-[0.68rem] text-ink-400">
        Mostrando {formatNumber(visibleAreaCount)} de {formatNumber(data.total_areas)} áreas registradas.
      </p>
    </div>
  );
}
