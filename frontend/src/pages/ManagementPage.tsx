import { useState, type FormEvent } from 'react';
import { Check, ClipboardCheck, Database, FileSpreadsheet, History, X } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { can, PERMISSIONS } from '../auth/permissions';
import { ErrorState, LoadingState, Panel } from '../components/ui';
import { useApi } from '../hooks/useApi';
import { apiRequest, ApiError } from '../lib/api';
import { formatDate } from '../lib/format';

interface ChangeRequestItem {
  code: string;
  entity_type: 'kpi_target' | 'project_status' | 'contract_status';
  entity_code: string;
  title: string;
  justification: string;
  current_snapshot: Record<string, unknown>;
  proposed_changes: Record<string, unknown>;
  status: 'pendiente' | 'aprobado' | 'rechazado';
  requested_by_email: string | null;
  reviewed_by_email: string | null;
  review_note: string | null;
  created_at: string | null;
}

interface AuditItem {
  id: string;
  actor_email: string | null;
  action: string;
  entity_type: string | null;
  entity_id: string | null;
  created_at: string | null;
}

interface EtlReport {
  connector_code: string;
  row_count: number;
  valid_row_count: number;
  error_count: number;
  warning_count: number;
  valid: boolean;
  periods: string[];
  issues: Array<{ row: number; field: string; severity: string; message: string }>;
}

const SAMPLE_CSV = `periodo,region,producto,volumen_tmf,unidad,fuente_url
2026-12,Arequipa,cobre,42150.5,TMF,https://www.gob.pe/minem`;

export function ManagementPage() {
  const { user } = useAuth();
  const canPropose = can(user, PERMISSIONS.managementPropose);
  const canApprove = can(user, PERMISSIONS.managementApprove);
  const canEtl = can(user, PERMISSIONS.etlManage);
  const canAudit = can(user, PERMISSIONS.auditRead);

  const [tab, setTab] = useState<'approvals' | 'etl' | 'audit'>('approvals');
  const requestsApi = useApi<{ items: ChangeRequestItem[] }>('/management/change-requests');
  const auditApi = useApi<{ items: AuditItem[] }>(canAudit ? '/management/audit?limit=40' : null);

  const [entityType, setEntityType] = useState<'kpi_target' | 'project_status' | 'contract_status'>('kpi_target');
  const [entityCode, setEntityCode] = useState('EXEC-PROD');
  const [title, setTitle] = useState('');
  const [justification, setJustification] = useState('');
  const [proposedValue, setProposedValue] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [csvPayload, setCsvPayload] = useState(SAMPLE_CSV);
  const [etlReport, setEtlReport] = useState<EtlReport | null>(null);
  const [datasetCode, setDatasetCode] = useState('DS-MINEM-CU-2026-12');
  const [datasetName, setDatasetName] = useState('MINEM Cobre Regional Dic 2026');

  async function handlePropose(event: FormEvent) {
    event.preventDefault();
    setErrorMsg(null);
    setFeedback(null);
    const proposedChanges =
      entityType === 'kpi_target'
        ? { target_value: Number(proposedValue) }
        : { status: proposedValue.trim() };
    try {
      const created = await apiRequest<ChangeRequestItem>('/management/change-requests', {
        method: 'POST',
        body: {
          entity_type: entityType,
          entity_code: entityCode.trim().toUpperCase(),
          title: title.trim(),
          justification: justification.trim(),
          proposed_changes: proposedChanges,
        },
      });
      setTitle('');
      setJustification('');
      setProposedValue('');
      setFeedback(`Solicitud ${created.code} creada en estado pendiente.`);
      requestsApi.reload();
      if (canAudit) auditApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo crear la solicitud.');
    }
  }

  async function handleReview(code: string, decision: 'approve' | 'reject') {
    setErrorMsg(null);
    setFeedback(null);
    try {
      await apiRequest(`/management/change-requests/${code}/review`, {
        method: 'POST',
        body: { decision, note: decision === 'approve' ? 'Aprobado por gestión' : 'Rechazado por gestión' },
      });
      setFeedback(`Solicitud ${code} ${decision === 'approve' ? 'aprobada' : 'rechazada'}.`);
      requestsApi.reload();
      if (canAudit) auditApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo revisar la solicitud.');
    }
  }

  async function handleEtlValidate() {
    setErrorMsg(null);
    setFeedback(null);
    try {
      const report = await apiRequest<EtlReport>('/etl/validate', {
        method: 'POST',
        body: { connector_code: 'minem_boletin_v1', format: 'csv', payload: csvPayload },
      });
      setEtlReport(report);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo validar el payload ETL.');
    }
  }

  async function handleEtlIngest() {
    setErrorMsg(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ dataset_code: string; report: EtlReport }>('/etl/ingest', {
        method: 'POST',
        body: {
          connector_code: 'minem_boletin_v1',
          format: 'csv',
          payload: csvPayload,
          dataset_code: datasetCode.trim().toUpperCase(),
          dataset_name: datasetName.trim(),
          source_url: 'https://www.gob.pe/minem',
          classification: 'public_real',
        },
      });
      setEtlReport(res.report);
      setFeedback(`Dataset ${res.dataset_code} ingestado y registrado en Gobernanza.`);
      if (canAudit) auditApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo ingestar el dataset.');
    }
  }

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow text-brand-bright">Flujos de aprobación, ETL y auditoría</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Gestión Operativa</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab('approvals')}
            className={`inline-flex items-center gap-1.5 rounded-sm border px-3 py-1.5 text-xs ${tab === 'approvals' ? 'border-brand bg-brand/15 text-brand-bright' : 'border-ink-600 text-ink-300'}`}
          >
            <ClipboardCheck className="h-3.5 w-3.5" aria-hidden /> Aprobaciones
          </button>
          {canEtl && (
            <button
              type="button"
              onClick={() => setTab('etl')}
              className={`inline-flex items-center gap-1.5 rounded-sm border px-3 py-1.5 text-xs ${tab === 'etl' ? 'border-brand bg-brand/15 text-brand-bright' : 'border-ink-600 text-ink-300'}`}
            >
              <FileSpreadsheet className="h-3.5 w-3.5" aria-hidden /> Conector ETL
            </button>
          )}
          {canAudit && (
            <button
              type="button"
              onClick={() => setTab('audit')}
              className={`inline-flex items-center gap-1.5 rounded-sm border px-3 py-1.5 text-xs ${tab === 'audit' ? 'border-brand bg-brand/15 text-brand-bright' : 'border-ink-600 text-ink-300'}`}
            >
              <History className="h-3.5 w-3.5" aria-hidden /> Auditoría
            </button>
          )}
        </div>
      </header>

      {feedback && (
        <div role="status" className="rounded-sm border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          {feedback}
        </div>
      )}
      {errorMsg && (
        <div role="alert" className="rounded-sm border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
          {errorMsg}
        </div>
      )}

      {tab === 'approvals' && (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
          {canPropose && (
            <Panel title="Proponer cambio" subtitle="Requiere aprobación antes de aplicarse">
              <form onSubmit={handlePropose} className="space-y-3 p-4">
                <select
                  aria-label="Tipo de entidad"
                  value={entityType}
                  onChange={(e) => setEntityType(e.target.value as typeof entityType)}
                  className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                >
                  <option value="kpi_target">Meta de KPI</option>
                  <option value="project_status">Estado de proyecto</option>
                  <option value="contract_status">Estado de contrato</option>
                </select>
                <input
                  required
                  placeholder="Código (ej. EXEC-PROD, PRY-001)"
                  value={entityCode}
                  onChange={(e) => setEntityCode(e.target.value)}
                  className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
                <input
                  required
                  placeholder="Título del cambio"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
                <input
                  required
                  placeholder={entityType === 'kpi_target' ? 'Nueva meta numérica' : 'Nuevo estado (ej. en_riesgo)'}
                  value={proposedValue}
                  onChange={(e) => setProposedValue(e.target.value)}
                  className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
                <textarea
                  required
                  rows={2}
                  placeholder="Justificación"
                  value={justification}
                  onChange={(e) => setJustification(e.target.value)}
                  className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                />
                <button
                  type="submit"
                  className="w-full rounded-sm bg-brand px-4 py-2 text-sm font-semibold text-ink-950 hover:bg-brand-bright"
                >
                  Enviar solicitud
                </button>
              </form>
            </Panel>
          )}
          <Panel
            title="Solicitudes de cambio"
            subtitle="Flujo auditado de modificación"
            className={canPropose ? 'xl:col-span-2' : 'xl:col-span-3'}
          >
            {requestsApi.loading && !requestsApi.data ? (
              <LoadingState label="Cargando solicitudes…" />
            ) : requestsApi.error && !requestsApi.data ? (
              <ErrorState message={requestsApi.error} onRetry={requestsApi.reload} />
            ) : (requestsApi.data?.items.length ?? 0) === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-ink-400">Sin solicitudes registradas.</p>
            ) : (
              <ul className="divide-y divide-ink-700/60">
                {requestsApi.data?.items.map((item) => (
                  <li key={item.code} className="space-y-1.5 px-4 py-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold text-ink-100">{item.title}</p>
                        <p className="font-mono text-[0.65rem] text-ink-400">
                          {item.code} · {item.entity_type} · {item.entity_code} · por {item.requested_by_email}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="rounded-sm border border-ink-600 px-2 py-0.5 text-[0.65rem] uppercase text-ink-200">
                          {item.status}
                        </span>
                        {canApprove && item.status === 'pendiente' && (
                          <>
                            <button
                              type="button"
                              onClick={() => handleReview(item.code, 'approve')}
                              className="inline-flex items-center gap-1 rounded-sm border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 text-xs text-emerald-300"
                            >
                              <Check className="h-3 w-3" aria-hidden /> Aprobar
                            </button>
                            <button
                              type="button"
                              onClick={() => handleReview(item.code, 'reject')}
                              className="inline-flex items-center gap-1 rounded-sm border border-rose-500/40 bg-rose-500/10 px-2 py-1 text-xs text-rose-300"
                            >
                              <X className="h-3 w-3" aria-hidden /> Rechazar
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                    <p className="text-xs text-ink-300">{item.justification}</p>
                    <p className="font-mono text-[0.65rem] text-ink-400">
                      Actual: {JSON.stringify(item.current_snapshot)} → Propuesto: {JSON.stringify(item.proposed_changes)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>
      )}

      {tab === 'etl' && canEtl && (
        <Panel
          title="Conector MINEM · Boletín Estadístico Minero"
          subtitle="Valida calidad de esquema antes de registrar en el catálogo"
          actions={<Database className="h-4 w-4 text-brand" aria-hidden />}
        >
          <div className="space-y-3 p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <input
                value={datasetCode}
                onChange={(e) => setDatasetCode(e.target.value)}
                placeholder="Código de dataset"
                className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
              />
              <input
                value={datasetName}
                onChange={(e) => setDatasetName(e.target.value)}
                placeholder="Nombre del dataset"
                className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
              />
            </div>
            <textarea
              rows={6}
              value={csvPayload}
              onChange={(e) => setCsvPayload(e.target.value)}
              aria-label="Payload CSV MINEM"
              className="w-full rounded-sm border border-ink-600 bg-ink-900 p-3 font-mono text-xs text-ink-100"
            />
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleEtlValidate}
                className="rounded-sm border border-sky-500/40 bg-sky-500/10 px-4 py-2 text-xs font-medium text-sky-300"
              >
                Validar CSV
              </button>
              <button
                type="button"
                onClick={handleEtlIngest}
                className="rounded-sm bg-brand px-4 py-2 text-xs font-semibold text-ink-950 hover:bg-brand-bright"
              >
                Validar e ingestar
              </button>
            </div>
            {etlReport && (
              <div className="rounded-sm border border-ink-700 bg-ink-900/60 p-3 text-xs text-ink-200">
                <p>
                  Estado: <strong>{etlReport.valid ? 'Válido' : 'Con errores'}</strong> · Filas válidas:{' '}
                  {etlReport.valid_row_count}/{etlReport.row_count} · Errores: {etlReport.error_count} · Advertencias:{' '}
                  {etlReport.warning_count}
                </p>
                {etlReport.issues.length > 0 && (
                  <ul className="mt-2 space-y-1 font-mono text-[0.68rem] text-amber-200">
                    {etlReport.issues.map((issue, idx) => (
                      <li key={idx}>
                        Fila {issue.row} [{issue.field}] ({issue.severity}): {issue.message}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        </Panel>
      )}

      {tab === 'audit' && canAudit && (
        <Panel title="Registro de auditoría" subtitle="Últimas acciones trazables del sistema">
          {auditApi.loading && !auditApi.data ? (
            <LoadingState label="Cargando auditoría…" />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {(auditApi.data?.items ?? []).map((ev) => (
                <li key={ev.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-xs">
                  <div>
                    <span className="font-mono text-brand-bright">{ev.action}</span>{' '}
                    <span className="text-ink-200">{ev.entity_type} {ev.entity_id}</span>
                  </div>
                  <div className="text-ink-400">
                    {ev.actor_email ?? 'sistema'} · {ev.created_at ? formatDate(ev.created_at) : ''}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      )}
    </div>
  );
}
