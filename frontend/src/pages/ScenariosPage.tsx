import { useState, type FormEvent } from 'react';
import { Check, FlaskConical, Plus, Send, Trash2, X } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { can, PERMISSIONS } from '../auth/permissions';
import { EChart } from '../components/EChart';
import { ErrorState, LoadingState, Panel } from '../components/ui';
import { useApi } from '../hooks/useApi';
import { apiRequest, ApiError } from '../lib/api';
import { formatNumber } from '../lib/format';

interface ScenarioKpiItem {
  kpi_code: string;
  kpi_name: string;
  unit: string | null;
  target_value: number | null;
  baseline_value: number | null;
  baseline_status: string;
  baseline_status_label: string;
  simulated_value: number;
  simulated_status: string;
  simulated_status_label: string;
  delta_abs: number | null;
  delta_pct: number | null;
  notes: string | null;
}

interface ScenarioItem {
  code: string;
  name: string;
  description: string | null;
  base_period: string;
  classification: string;
  classification_label: string;
  status: 'borrador' | 'en_revision' | 'aprobado' | 'rechazado';
  created_by_email: string | null;
  approved_by_email: string | null;
  decision_note: string | null;
  dataset_code?: string | null;
  kpi_count: number;
  kpis: ScenarioKpiItem[];
}

interface AvailableKpi {
  code: string;
  name: string;
  unit: string | null;
  target_value: number | null;
  is_executive: boolean;
}

interface ScenariosResponse {
  items: ScenarioItem[];
  available_kpis: AvailableKpi[];
}

const CODE_REGEX = /^[A-Z0-9][A-Z0-9_-]*$/;

const STATUS_BADGE: Record<ScenarioItem['status'], string> = {
  borrador: 'border-ink-600 bg-ink-800 text-ink-200',
  en_revision: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  aprobado: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  rechazado: 'border-rose-500/40 bg-rose-500/10 text-rose-300',
};

export function ScenariosPage() {
  const { user } = useAuth();
  const canWrite = can(user, PERMISSIONS.scenariosWrite);
  const canApprove = can(user, PERMISSIONS.scenariosApprove);
  const { data, loading, error, reload } = useApi<ScenariosResponse>('/scenarios');

  const [selectedCode, setSelectedCode] = useState<string | null>(null);
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [kpiCode, setKpiCode] = useState('EXEC-PROD');
  const [simulatedValue, setSimulatedValue] = useState('');
  const [draftKpis, setDraftKpis] = useState<Array<{ kpi_code: string; simulated_value: number }>>([]);
  const [actionError, setActionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading && !data) return <LoadingState label="Cargando escenarios simulados…" />;
  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;

  const selected =
    data.items.find((item) => item.code === selectedCode) ?? data.items[0] ?? null;

  function handleAddKpi() {
    setActionError(null);
    const parsedVal = Number(simulatedValue);
    if (!simulatedValue.trim() || !Number.isFinite(parsedVal)) {
      setActionError('Ingresa un valor numérico válido antes de agregar el KPI.');
      return;
    }
    if (draftKpis.some((k) => k.kpi_code === kpiCode)) {
      setActionError(`El KPI ${kpiCode} ya está en la lista.`);
      return;
    }
    setDraftKpis((prev) => [...prev, { kpi_code: kpiCode, simulated_value: parsedVal }]);
    setSimulatedValue('');
  }

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setActionError(null);
    const normalizedCode = code.trim().toUpperCase();
    if (!CODE_REGEX.test(normalizedCode) || normalizedCode.length < 3) {
      setActionError('El código debe tener al menos 3 caracteres (mayúsculas, números, guion o guion bajo).');
      return;
    }

    let kpisToSend = [...draftKpis];
    if (kpisToSend.length === 0) {
      const parsedVal = Number(simulatedValue);
      if (!simulatedValue.trim() || !Number.isFinite(parsedVal)) {
        setActionError('Agrega al menos un KPI con valor numérico válido.');
        return;
      }
      kpisToSend = [{ kpi_code: kpiCode, simulated_value: parsedVal }];
    }

    setSubmitting(true);
    try {
      const created = await apiRequest<ScenarioItem>('/scenarios', {
        method: 'POST',
        body: {
          code: normalizedCode,
          name: name.trim(),
          description: description.trim() || null,
          assumptions: { origen: 'ui_simulador' },
          kpis: kpisToSend,
        },
      });
      setCode('');
      setName('');
      setDescription('');
      setSimulatedValue('');
      setDraftKpis([]);
      setSelectedCode(created.code);
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.detail : 'No se pudo crear el escenario.');
    } finally {
      setSubmitting(false);
    }
  }

  async function runAction(path: string, body?: unknown, method: 'POST' | 'DELETE' = 'POST') {
    setActionError(null);
    try {
      await apiRequest(path, { method, body });
      reload();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.detail : 'No se pudo ejecutar la acción.');
    }
  }

  const chartOption = selected
    ? {
        backgroundColor: 'transparent',
        tooltip: { trigger: 'axis' as const },
        legend: { textStyle: { color: '#CBD5E1' }, bottom: 0 },
        grid: { left: 48, right: 20, top: 20, bottom: 48 },
        xAxis: {
          type: 'category' as const,
          data: selected.kpis.map((k) => k.kpi_code),
          axisLabel: { color: '#94A3B8' },
        },
        yAxis: {
          type: 'value' as const,
          axisLabel: { color: '#94A3B8' },
          splitLine: { lineStyle: { color: '#2B3038' } },
        },
        series: [
          {
            name: 'Base actual',
            type: 'bar' as const,
            data: selected.kpis.map((k) => k.baseline_value ?? 0),
            itemStyle: { color: '#64748B' },
          },
          {
            name: 'Simulado',
            type: 'bar' as const,
            data: selected.kpis.map((k) => k.simulated_value),
            itemStyle: { color: '#A78BFA' },
          },
        ],
      }
    : null;

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow text-violet-300">Planificación hipotética · simulated_scenario</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Escenarios Simulados</h1>
          <p className="mt-1 max-w-2xl text-sm text-ink-300">
            Compara proyecciones multi-KPI contra la línea base actual sin mezclarlas con observaciones históricas.
          </p>
        </div>
        <span className="inline-flex w-fit items-center gap-1.5 rounded-sm border border-violet-500/40 bg-violet-500/10 px-2.5 py-1.5 text-xs text-violet-300">
          <FlaskConical className="h-3.5 w-3.5" aria-hidden />
          {data.items.length} escenario{data.items.length === 1 ? '' : 's'}
        </span>
      </header>

      {actionError && (
        <div role="alert" className="rounded-sm border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
          {actionError}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        {canWrite && (
          <Panel title="Nuevo escenario" subtitle="Agrega uno o varios KPI proyectados" actions={<Plus className="h-4 w-4 text-brand" aria-hidden />}>
            <form onSubmit={handleCreate} className="space-y-3 p-4">
              <div>
                <label htmlFor="sc-code" className="text-xs text-ink-300">Código</label>
                <input
                  id="sc-code"
                  required
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="ESC-REC-2027"
                  className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
              </div>
              <div>
                <label htmlFor="sc-name" className="text-xs text-ink-300">Nombre</label>
                <input
                  id="sc-name"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Plan recuperación +3%"
                  className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
              </div>
              <div>
                <label htmlFor="sc-kpi" className="text-xs text-ink-300">KPI</label>
                <select
                  id="sc-kpi"
                  value={kpiCode}
                  onChange={(e) => setKpiCode(e.target.value)}
                  className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                >
                  {data.available_kpis.map((item) => (
                    <option key={item.code} value={item.code}>
                      {item.code} · {item.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex gap-2">
                <div className="flex-1">
                  <label htmlFor="sc-val" className="text-xs text-ink-300">Valor simulado</label>
                  <input
                    id="sc-val"
                    type="number"
                    step="any"
                    value={simulatedValue}
                    onChange={(e) => setSimulatedValue(e.target.value)}
                    placeholder="51000"
                    className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                  />
                </div>
                <button
                  type="button"
                  onClick={handleAddKpi}
                  className="mt-5 shrink-0 rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 text-xs text-ink-100 hover:border-brand"
                >
                  + Agregar
                </button>
              </div>
              {draftKpis.length > 0 && (
                <ul className="space-y-1 rounded-sm border border-ink-700 bg-ink-900/50 p-2 text-xs">
                  {draftKpis.map((dk) => (
                    <li key={dk.kpi_code} className="flex items-center justify-between text-ink-200">
                      <span className="font-mono">{dk.kpi_code}: {formatNumber(dk.simulated_value)}</span>
                      <button
                        type="button"
                        aria-label={`Quitar ${dk.kpi_code}`}
                        onClick={() => setDraftKpis((prev) => prev.filter((item) => item.kpi_code !== dk.kpi_code))}
                        className="text-ink-400 hover:text-rose-300"
                      >
                        <X className="h-3.5 w-3.5" aria-hidden />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <div>
                <label htmlFor="sc-desc" className="text-xs text-ink-300">Supuestos / nota</label>
                <textarea
                  id="sc-desc"
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-sm bg-brand px-4 py-2 text-sm font-semibold text-ink-950 transition hover:bg-brand-bright disabled:opacity-60"
              >
                <Plus className="h-4 w-4" aria-hidden />
                {submitting ? 'Guardando…' : 'Crear escenario'}
              </button>
            </form>
          </Panel>
        )}

        <Panel
          title="Escenarios registrados"
          subtitle="Selecciona uno para ver el impacto"
          className={canWrite ? 'xl:col-span-2' : 'xl:col-span-3'}
        >
          {data.items.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-ink-400">
              No hay escenarios simulados registrados todavía.
            </p>
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {data.items.map((item) => (
                <li key={item.code} className="px-4 py-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedCode(item.code)}
                      className="text-left"
                    >
                      <p className="text-sm font-semibold text-ink-100 hover:text-brand-bright">{item.name}</p>
                      <p className="font-mono text-[0.65rem] text-ink-400">
                        {item.code} · base {item.base_period} · {item.kpi_count} KPI
                        {item.dataset_code ? ` · dataset ${item.dataset_code}` : ''}
                      </p>
                    </button>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`rounded-sm border px-2 py-0.5 text-[0.65rem] uppercase ${STATUS_BADGE[item.status]}`}>
                        {item.status.replace('_', ' ')}
                      </span>
                      {canWrite && item.status === 'borrador' && (
                        <button
                          type="button"
                          onClick={() => runAction(`/scenarios/${item.code}/submit`)}
                          className="inline-flex items-center gap-1 rounded-sm border border-sky-500/40 bg-sky-500/10 px-2 py-1 text-xs text-sky-300"
                        >
                          <Send className="h-3 w-3" aria-hidden /> Enviar
                        </button>
                      )}
                      {canApprove && item.status === 'en_revision' && (
                        <>
                          <button
                            type="button"
                            onClick={() => runAction(`/scenarios/${item.code}/decision`, { decision: 'approve', note: 'Aprobado desde UI' })}
                            className="inline-flex items-center gap-1 rounded-sm border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 text-xs text-emerald-300"
                          >
                            <Check className="h-3 w-3" aria-hidden /> Aprobar
                          </button>
                          <button
                            type="button"
                            onClick={() => runAction(`/scenarios/${item.code}/decision`, { decision: 'reject', note: 'Rechazado desde UI' })}
                            className="inline-flex items-center gap-1 rounded-sm border border-rose-500/40 bg-rose-500/10 px-2 py-1 text-xs text-rose-300"
                          >
                            <X className="h-3 w-3" aria-hidden /> Rechazar
                          </button>
                        </>
                      )}
                      {canWrite && item.status !== 'aprobado' && (
                        <button
                          type="button"
                          aria-label={`Eliminar ${item.code}`}
                          onClick={() => runAction(`/scenarios/${item.code}`, undefined, 'DELETE')}
                          className="rounded-sm border border-ink-600 p-1 text-ink-400 hover:text-rose-300"
                        >
                          <Trash2 className="h-3.5 w-3.5" aria-hidden />
                        </button>
                      )}
                    </div>
                  </div>
                  {item.decision_note && (
                    <p className="mt-1 text-xs text-ink-400">
                      Nota de decisión ({item.approved_by_email ?? 'dirección'}): {item.decision_note}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      {selected && chartOption && (
        <Panel title={`Comparativa: ${selected.name}`} subtitle={`${selected.code} · Base vs Simulado`}>
          <div className="space-y-4 p-4">
            <EChart option={chartOption} height={260} ariaLabel={`Comparativa ${selected.code}`} />
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-ink-700 text-[0.65rem] uppercase text-ink-400">
                  <tr>
                    <th className="py-2 pr-3">KPI</th>
                    <th className="py-2 pr-3">Base</th>
                    <th className="py-2 pr-3">Simulado</th>
                    <th className="py-2 pr-3">Delta</th>
                    <th className="py-2">Estado proyectado</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-700/60">
                  {selected.kpis.map((row) => (
                    <tr key={row.kpi_code}>
                      <td className="py-2 pr-3 text-ink-100">{row.kpi_code} · {row.kpi_name}</td>
                      <td className="num py-2 pr-3 text-ink-300">
                        {row.baseline_value === null ? 'Sin datos' : `${formatNumber(row.baseline_value)} ${row.unit ?? ''}`}
                      </td>
                      <td className="num py-2 pr-3 font-medium text-violet-300">
                        {formatNumber(row.simulated_value)} {row.unit ?? ''}
                      </td>
                      <td className="num py-2 pr-3 text-ink-200">
                        {row.delta_abs === null ? 'N/A' : `${row.delta_abs > 0 ? '+' : ''}${formatNumber(row.delta_abs)}${row.delta_pct !== null ? ` (${row.delta_pct}%)` : ''}`}
                      </td>
                      <td className="py-2 text-ink-200">{row.simulated_status_label}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </Panel>
      )}
    </div>
  );
}
