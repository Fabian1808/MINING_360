import { useState, type ChangeEvent } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  History,
  PlugZap,
  ShieldCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { can, PERMISSIONS } from '../auth/permissions';
import { EmptyState, ErrorState, LoadingState, Panel, StatTile } from '../components/ui';
import { useApi } from '../hooks/useApi';
import { apiRequest, ApiError } from '../lib/api';
import { formatDate, formatNumber } from '../lib/format';
import type {
  DataCenterOverview,
  EtlConnectorRead,
  EtlFormat,
  EtlIngestResponse,
  EtlReport,
  IntegrationAdaptersResponse,
} from '../types';

const SAMPLE_BY_CONNECTOR: Record<string, { code: string; name: string; url: string }> = {
  minem_boletin_v1: {
    code: 'DS-MINEM-CU-2026-12',
    name: 'MINEM Cobre Regional Dic 2026',
    url: 'https://www.gob.pe/minem',
  },
  oefa_monitoreo_v1: {
    code: 'DS-OEFA-AGUA-2026-12',
    name: 'OEFA Monitoreo Agua Dic 2026',
    url: 'https://www.gob.pe/oefa',
  },
};

const STATUS_LABELS: Record<string, string> = {
  completado: 'Completado',
  completado_con_errores: 'Completado con observaciones',
  completado_con_advertencias: 'Completado con advertencias',
};

function statusClass(status: string): string {
  if (status === 'completado') {
    return 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300';
  }
  return 'border-amber-500/40 bg-amber-500/10 text-amber-300';
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let index = 0; index < bytes.length; index += 1) {
    binary += String.fromCharCode(bytes[index]);
  }
  return btoa(binary);
}

export function DataCenterPage() {
  const { user } = useAuth();
  const canEtl = can(user, PERMISSIONS.etlManage);
  const overview = useApi<DataCenterOverview>('/etl/overview');
  const connectorsApi = useApi<{ connectors: EtlConnectorRead[] }>('/etl/connectors');
  const adaptersApi = useApi<IntegrationAdaptersResponse>('/etl/adapters');

  const [connectorCode, setConnectorCode] = useState('minem_boletin_v1');
  const [format, setFormat] = useState<EtlFormat>('csv');
  const [payload, setPayload] = useState('');
  const [fileName, setFileName] = useState('');
  const [datasetCode, setDatasetCode] = useState(SAMPLE_BY_CONNECTOR.minem_boletin_v1.code);
  const [datasetName, setDatasetName] = useState(SAMPLE_BY_CONNECTOR.minem_boletin_v1.name);
  const [sourceUrl, setSourceUrl] = useState(SAMPLE_BY_CONNECTOR.minem_boletin_v1.url);
  const [classification, setClassification] = useState<'public_real' | 'authorized_business' | 'synthetic_demo'>('public_real');
  const [report, setReport] = useState<EtlReport | null>(null);
  const [validating, setValidating] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  function selectConnector(nextCode: string) {
    setReport(null);
    setFeedback(null);
    setErrorMsg(null);
    setConnectorCode(nextCode);
    const sample = SAMPLE_BY_CONNECTOR[nextCode];
    if (sample) {
      setDatasetCode(sample.code);
      setDatasetName(sample.name);
      setSourceUrl(sample.url);
    }
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    setPayload('');
    setFileName('');
    setFormat('csv');
    setReport(null);
    setFeedback(null);
    setErrorMsg(null);
    if (!file) return;
    const extension = file.name.split('.').pop()?.toLowerCase() ?? '';
    let nextFormat: EtlFormat;
    if (extension === 'xlsx') nextFormat = 'xlsx';
    else if (extension === 'json') nextFormat = 'json';
    else if (extension === 'csv' || extension === 'txt') nextFormat = 'csv';
    else {
      setErrorMsg('Formato no soportado. Usa un archivo .csv, .json o .xlsx.');
      return;
    }
    try {
      let content: string;
      if (nextFormat === 'xlsx') {
        content = arrayBufferToBase64(await file.arrayBuffer());
      } else {
        content = await file.text();
        if (content.includes('limite_eca')) selectConnector('oefa_monitoreo_v1');
        else if (content.includes('volumen_tmf')) selectConnector('minem_boletin_v1');
      }
      setFormat(nextFormat);
      setPayload(content);
      setFileName(file.name);
    } catch {
      setErrorMsg('No se pudo leer el archivo seleccionado.');
    }
  }

  async function handleValidate() {
    setErrorMsg(null);
    setFeedback(null);
    setValidating(true);
    try {
      const result = await apiRequest<EtlReport>('/etl/validate', {
        method: 'POST',
        body: { connector_code: connectorCode, format, payload },
      });
      setReport(result);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo validar el archivo ETL.');
    } finally {
      setValidating(false);
    }
  }

  async function handleIngest() {
    setErrorMsg(null);
    setFeedback(null);
    setIngesting(true);
    try {
      const result = await apiRequest<EtlIngestResponse>('/etl/ingest', {
        method: 'POST',
        body: {
          connector_code: connectorCode,
          format,
          payload,
          dataset_code: datasetCode.trim().toUpperCase(),
          dataset_name: datasetName.trim(),
          source_url: sourceUrl.trim(),
          classification,
          file_name: fileName || undefined,
        },
      });
      setReport(result.report);
      setFeedback(
        `Importación ${result.import_job_code} completada: dataset ${result.dataset_code} con ${result.records_persisted} filas persistidas.`,
      );
      overview.reload();
      connectorsApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo ingestar el archivo.');
    } finally {
      setIngesting(false);
    }
  }

  if (overview.loading && !overview.data) return <LoadingState label="Cargando Centro de Datos…" />;
  if (overview.error && !overview.data) {
    return <ErrorState message={overview.error} onRetry={overview.reload} />;
  }
  if (!overview.data) return null;

  const { summary, import_jobs: importJobs } = overview.data;
  const connectors = connectorsApi.data?.connectors ?? [];
  const connectorOptions: Array<{ code: string; name: string }> =
    connectors.length > 0
      ? connectors
      : [
          { code: 'minem_boletin_v1', name: 'MINEM · Boletín Estadístico Minero' },
          { code: 'oefa_monitoreo_v1', name: 'OEFA · Monitoreo Ambiental ECA' },
        ];
  const adapters = adaptersApi.data?.adapters ?? [];
  const adaptersNote = adaptersApi.data?.note ?? '';
  const loadRate = summary.load_rate_pct === null ? 'Sin datos' : `${formatNumber(summary.load_rate_pct, 1)}%`;

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow text-brand-bright">Centro de Datos e integraciones</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Centro de Datos</h1>
          <p className="mt-1.5 max-w-3xl text-sm text-ink-300">
            Importa archivos CSV, JSON o Excel, valida su calidad antes de publicarlos, revisa el historial de cargas
            y consulta el contrato de los adaptadores de integración empresarial.
          </p>
        </div>
        <Link
          to="/governance"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-bright hover:underline"
        >
          Ver catálogo en Gobierno de Datos
          <ArrowRight className="h-3.5 w-3.5" aria-hidden />
        </Link>
      </header>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" aria-label="Resumen del Centro de Datos">
        <StatTile
          label="Importaciones"
          value={summary.imports_total}
          hint={`${summary.completed_imports} completadas · ${summary.imports_with_issues} con observaciones`}
          accent="#38BDF8"
          icon={<History className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Filas cargadas"
          value={formatNumber(summary.rows_loaded)}
          hint={`${formatNumber(summary.rows_total)} filas declaradas en los archivos`}
          accent="#22C55E"
          icon={<Database className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Tasa de carga"
          value={loadRate}
          hint="Filas cargadas sobre filas totales"
          accent="#FF5500"
          icon={<CheckCircle2 className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Duplicadas"
          value={formatNumber(summary.rows_duplicated)}
          hint="Filas duplicadas detectadas y omitidas"
          accent="#F59E0B"
          icon={<AlertTriangle className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Rechazadas"
          value={formatNumber(summary.rows_rejected)}
          hint="Filas con errores de esquema o rango"
          accent="#EF4444"
          icon={<AlertTriangle className="h-4 w-4" aria-hidden />}
        />
        <StatTile
          label="Última importación"
          value={summary.last_import_at ? formatDate(summary.last_import_at) : 'Sin datos'}
          hint="Corte del historial de cargas"
          accent="#A78BFA"
          icon={<FileSpreadsheet className="h-4 w-4" aria-hidden />}
        />
      </section>

      {canEtl ? (
        <Panel
          title="Importar archivo"
          subtitle="Valida la calidad antes de registrar el dataset en Gobierno de Datos"
          actions={<FileSpreadsheet className="h-4 w-4 text-brand" aria-hidden />}
        >
          <div className="space-y-3 p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <label className="flex flex-col gap-1 text-xs text-ink-300">
                Archivo de datos (.csv, .json, .xlsx)
                <input
                  type="file"
                  aria-label="Archivo de datos"
                  accept=".csv,.json,.xlsx,text/csv,application/json,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                  onChange={handleFileChange}
                  className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100 file:mr-3 file:rounded-sm file:border-0 file:bg-brand/15 file:px-2 file:py-1 file:text-xs file:text-brand-bright"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-ink-300">
                Conector de destino
                <select
                  aria-label="Conector de destino"
                  value={connectorCode}
                  onChange={(event) => selectConnector(event.target.value)}
                  className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                >
                  {connectorOptions.map((connector) => (
                    <option key={connector.code} value={connector.code}>
                      {connector.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex flex-col gap-1 text-xs text-ink-300">
                Formato detectado
                <input
                  aria-label="Formato detectado"
                  readOnly
                  value={format.toUpperCase()}
                  className="rounded-sm border border-ink-700 bg-ink-950 px-3 py-2 text-sm text-ink-200"
                />
              </label>
              <label className="flex flex-col gap-1 text-xs text-ink-300">
                Clasificación
                <select
                  aria-label="Clasificación del dataset"
                  value={classification}
                  onChange={(event) => setClassification(event.target.value as typeof classification)}
                  className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
                >
                  <option value="public_real">Dato público real</option>
                  <option value="authorized_business">Dato de negocio autorizado</option>
                  <option value="synthetic_demo">Dato sintético de demostración</option>
                </select>
              </label>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <input
                aria-label="Código de dataset"
                value={datasetCode}
                onChange={(event) => setDatasetCode(event.target.value)}
                placeholder="Código de dataset"
                className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
              />
              <input
                aria-label="Nombre del dataset"
                value={datasetName}
                onChange={(event) => setDatasetName(event.target.value)}
                placeholder="Nombre del dataset"
                className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
              />
              <input
                aria-label="URL de la fuente"
                value={sourceUrl}
                onChange={(event) => setSourceUrl(event.target.value)}
                placeholder="URL oficial (https://...)"
                className="rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100"
              />
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleValidate}
                disabled={!payload || validating}
                className="rounded-sm border border-sky-500/40 bg-sky-500/10 px-4 py-2 text-xs font-medium text-sky-300 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {validating ? 'Validando…' : 'Validar archivo'}
              </button>
              <button
                type="button"
                onClick={handleIngest}
                disabled={!payload || !datasetCode.trim() || !datasetName.trim() || ingesting}
                className="rounded-sm bg-brand px-4 py-2 text-xs font-semibold text-ink-950 hover:bg-brand-bright disabled:cursor-not-allowed disabled:opacity-40"
              >
                {ingesting ? 'Ingestando…' : 'Validar e ingestar'}
              </button>
              <span className="text-xs text-ink-400">
                {fileName ? `Archivo: ${fileName}` : 'Selecciona un archivo para comenzar.'}
              </span>
            </div>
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
            {report && (
              <div className="space-y-2 rounded-sm border border-ink-700 bg-ink-900/60 p-3 text-xs text-ink-200">
                <p className="flex flex-wrap items-center gap-2">
                  {report.valid ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden />
                  ) : (
                    <AlertTriangle className="h-4 w-4 text-amber-400" aria-hidden />
                  )}
                  <strong>Estado del archivo: {report.valid ? 'Archivo válido' : 'Archivo con errores'}</strong>
                  <span>
                    Filas: {report.valid_row_count}/{report.row_count} válidas · Errores: {report.error_count} ·
                    Advertencias: {report.warning_count} · Duplicadas: {report.duplicate_rows} · Rechazadas:{' '}
                    {report.rejected_rows}
                  </span>
                </p>
                <p className="text-ink-400">
                  Checksum SHA-256: <span className="font-mono text-ink-200">{report.checksum_sha256}</span>
                </p>
                {report.periods.length > 0 && (
                  <p className="text-ink-400">
                    Periodos detectados: <span className="text-ink-200">{report.periods.join(', ')}</span>
                  </p>
                )}
                {report.issues.length > 0 && (
                  <ul className="space-y-1 font-mono text-[0.68rem] text-amber-200">
                    {report.issues.map((issue, index) => (
                      <li key={`${issue.row}-${issue.field}-${index}`}>
                        Fila {issue.row} [{issue.field}] ({issue.severity}): {issue.message}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        </Panel>
      ) : (
        <div className="rounded-sm border border-ink-700 bg-ink-900/60 px-4 py-3 text-xs leading-relaxed text-ink-300">
          Tu rol puede consultar el historial y los adaptadores del Centro de Datos. La carga de archivos requiere el
          permiso <span className="font-mono text-ink-100">etl:manage</span>.
        </div>
      )}

      <Panel
        title="Historial de importaciones"
        subtitle={`${importJobs.length} cargas registradas en el Centro de Datos`}
        actions={<History className="h-4 w-4 text-brand" aria-hidden />}
      >
        {importJobs.length === 0 ? (
          <EmptyState message="Sin datos" hint="No hay importaciones registradas todavía." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[960px] text-left text-xs">
              <thead className="bg-ink-900 text-[0.65rem] uppercase tracking-wider text-ink-400">
                <tr className="border-b border-ink-700">
                  <th className="px-3 py-2 font-medium">Código</th>
                  <th className="px-3 py-2 font-medium">Archivo</th>
                  <th className="px-3 py-2 font-medium">Dataset</th>
                  <th className="px-3 py-2 font-medium">Origen</th>
                  <th className="px-3 py-2 font-medium">Estado</th>
                  <th className="px-3 py-2 text-right font-medium">Cargadas / Total</th>
                  <th className="px-3 py-2 text-right font-medium">Duplicadas</th>
                  <th className="px-3 py-2 text-right font-medium">Rechazadas</th>
                  <th className="px-3 py-2 font-medium">Inicio</th>
                  <th className="px-3 py-2 font-medium">Responsable</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-800 text-ink-200">
                {importJobs.map((job) => (
                  <tr key={job.code} className="hover:bg-ink-800/40">
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-brand-bright">{job.code}</td>
                    <td className="max-w-[16rem] truncate px-3 py-2" title={job.file_name}>{job.file_name}</td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-[0.68rem]">{job.dataset_code ?? 'Sin datos'}</td>
                    <td className="whitespace-nowrap px-3 py-2">{job.source_system}</td>
                    <td className="whitespace-nowrap px-3 py-2">
                      <span className={`inline-flex rounded-sm border px-1.5 py-0.5 text-[0.62rem] ${statusClass(job.status)}`}>
                        {STATUS_LABELS[job.status] ?? job.status}
                      </span>
                    </td>
                    <td className="num whitespace-nowrap px-3 py-2 text-right">
                      {formatNumber(job.rows_loaded)} / {formatNumber(job.rows_total)}
                    </td>
                    <td className="num whitespace-nowrap px-3 py-2 text-right">{formatNumber(job.rows_duplicated)}</td>
                    <td className="num whitespace-nowrap px-3 py-2 text-right">{formatNumber(job.rows_rejected)}</td>
                    <td className="whitespace-nowrap px-3 py-2">{formatDate(job.started_at)}</td>
                    <td className="whitespace-nowrap px-3 py-2 text-ink-400">{job.created_by}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <section className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Panel
          title="Conectores ETL activos"
          subtitle="Validadores MINEM y OEFA listos para recibir archivos"
          actions={<Database className="h-4 w-4 text-brand" aria-hidden />}
        >
          {connectorsApi.loading && !connectorsApi.data ? (
            <LoadingState label="Cargando conectores…" />
          ) : connectors.length === 0 ? (
            <EmptyState message="Sin datos" hint="No se registraron conectores ETL." />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {connectors.map((connector) => (
                <li key={connector.code} className="space-y-1 px-4 py-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-medium text-ink-100">{connector.name}</p>
                    <span
                      className={`rounded-sm border px-1.5 py-0.5 text-[0.62rem] ${
                        connector.connector_status === 'active'
                          ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                          : 'border-ink-600 bg-ink-800 text-ink-300'
                      }`}
                    >
                      {connector.connector_status === 'active' ? 'Conector activo' : 'Registrado · sin ingesta reciente'}
                    </span>
                  </div>
                  <p className="font-mono text-[0.65rem] text-ink-400">
                    {connector.code} · {connector.source_code}
                  </p>
                  <p className="text-ink-300">{connector.description}</p>
                  <p className="text-[0.68rem] text-ink-400">
                    Columnas esperadas: {connector.expected_columns.join(', ')}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        <Panel
          title="Adaptadores de integración (stub)"
          subtitle="Contrato documentado sin conexión real a sistemas externos"
          actions={<PlugZap className="h-4 w-4 text-brand" aria-hidden />}
        >
          {adaptersApi.loading && !adaptersApi.data ? (
            <LoadingState label="Cargando adaptadores…" />
          ) : adapters.length === 0 ? (
            <EmptyState message="Sin datos" hint="No hay adaptadores documentados." />
          ) : (
            <>
              <ul className="divide-y divide-ink-700/60">
                {adapters.map((adapter) => (
                  <li key={adapter.code} className="space-y-1.5 px-4 py-3 text-xs">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-medium text-ink-100">{adapter.name}</p>
                        <p className="font-mono text-[0.65rem] text-ink-400">
                          {adapter.code} · {adapter.category}
                        </p>
                      </div>
                      <span className="inline-flex items-center gap-1 rounded-sm border border-ink-600 bg-ink-800 px-1.5 py-0.5 text-[0.62rem] text-ink-300">
                        <ShieldCheck className="h-3 w-3" aria-hidden />
                        {adapter.status_label}
                      </span>
                    </div>
                    <p className="text-ink-300">{adapter.description}</p>
                    <p className="text-[0.68rem] text-ink-400">
                      Protocolo: {adapter.protocol} · Sistema: {adapter.source_system}
                    </p>
                    <p className="text-[0.68rem] text-ink-400">
                      Configuración requerida:{' '}
                      <span className="font-mono text-ink-200">{adapter.required_config.join(', ')}</span>
                    </p>
                    <p className="text-[0.68rem] leading-relaxed text-ink-500">{adapter.notes}</p>
                  </li>
                ))}
              </ul>
              {adaptersNote && (
                <p className="border-t border-ink-700 px-4 py-3 text-[0.68rem] leading-relaxed text-ink-400">
                  {adaptersNote}
                </p>
              )}
            </>
          )}
        </Panel>
      </section>
    </div>
  );
}
