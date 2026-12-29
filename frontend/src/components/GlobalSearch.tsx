import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, X } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { can, canAccessPath, PERMISSIONS } from '../auth/permissions';
import { apiRequest } from '../lib/api';
import type { SearchResponse, SearchResult } from '../types';

const TYPE_LABEL: Record<SearchResult['type'], string> = {
  area: 'Área',
  installation: 'Instalación',
  kpi: 'Indicador',
  asset: 'Activo',
  project: 'Proyecto',
  contract: 'Contrato',
  employee: 'Colaborador',
  process: 'Proceso',
};

export function GlobalSearch() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const canSearch = can(user, PERMISSIONS.searchRead);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const term = query.trim();
    if (!canSearch || term.length < 2) {
      setResults([]);
      setLoading(false);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    const timer = window.setTimeout(() => {
      apiRequest<SearchResponse>(`/search?q=${encodeURIComponent(term)}`, { signal: controller.signal })
        .then((response) => {
          setResults(response.results);
          setLoading(false);
        })
        .catch(() => {
          if (!controller.signal.aborted) {
            setResults([]);
            setLoading(false);
          }
        });
    }, 220);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [canSearch, query]);

  useEffect(() => {
    if (!canSearch) return;
    function onPointerDown(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === '/' && document.activeElement?.tagName !== 'INPUT' && document.activeElement?.tagName !== 'TEXTAREA') {
        event.preventDefault();
        inputRef.current?.focus();
      }
    }
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [canSearch]);

  if (!canSearch) return null;

  const term = query.trim();
  const filtered = term.length >= 2 ? results.filter((result) => canAccessPath(user, result.href)) : [];

  function select(result: SearchResult) {
    navigate(result.href);
    setQuery('');
    setResults([]);
    setOpen(false);
    inputRef.current?.blur();
  }

  return (
    <div ref={containerRef} className="relative w-full max-w-md">
      <div className="flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 focus-within:border-brand">
        <Search className="h-4 w-4 shrink-0 text-ink-400" aria-hidden />
        <input
          ref={inputRef}
          type="search"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              setOpen(false);
              inputRef.current?.blur();
            }
            if (event.key === 'Enter' && filtered.length > 0) {
              select(filtered[0]);
            }
          }}
          placeholder="Buscar áreas, instalaciones, personas, KPI…"
          aria-label="Búsqueda global"
          className="w-full bg-transparent text-sm text-ink-100 outline-none placeholder:text-ink-400"
        />
        {loading && <span className="h-3.5 w-3.5 shrink-0 animate-spin rounded-full border-2 border-ink-500 border-t-brand" aria-hidden />}
        {query && !loading && (
          <button type="button" aria-label="Limpiar búsqueda" onClick={() => setQuery('')} className="text-ink-400 hover:text-ink-100">
            <X className="h-4 w-4" aria-hidden />
          </button>
        )}
        <kbd className="hidden shrink-0 rounded border border-ink-600 px-1.5 font-mono text-[0.65rem] text-ink-400 md:inline">/</kbd>
      </div>

      {open && term.length >= 2 && (
        <div className="absolute right-0 z-50 mt-1 w-full min-w-[19rem] overflow-hidden rounded-sm border border-ink-600 bg-ink-850 shadow-2xl">
          {filtered.length === 0 ? (
            <p className="px-3 py-4 text-sm text-ink-300">
              {loading ? 'Buscando…' : `Sin resultados para «${term}».`}
            </p>
          ) : (
            <ul className="max-h-96 overflow-y-auto py-1">
              {filtered.slice(0, 12).map((result) => (
                <li key={`${result.type}-${result.code}`}>
                  <button
                    type="button"
                    onClick={() => select(result)}
                    className="flex w-full items-center gap-3 px-3 py-2 text-left transition hover:bg-ink-700"
                  >
                    <span className="w-20 shrink-0 truncate rounded-sm border border-ink-600 px-1.5 py-0.5 text-center font-mono text-[0.62rem] uppercase text-ink-300">
                      {TYPE_LABEL[result.type]}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm text-ink-100">{result.title}</span>
                      <span className="block truncate text-xs text-ink-400">{result.code} · {result.subtitle}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
