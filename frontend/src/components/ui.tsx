import type { ReactNode } from 'react';
import { AlertTriangle, Database, Inbox, LoaderCircle, RefreshCw } from 'lucide-react';
import type { DatasetRef, KpiStatus } from '../types';
import { STATUS_META, statusLabel } from '../lib/format';

export function StatusBadge({
  status,
  label,
  size = 'sm',
}: {
  status: KpiStatus;
  label?: string;
  size?: 'sm' | 'md';
}) {
  const meta = STATUS_META[status] ?? STATUS_META.sin_datos;
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-sm border font-medium uppercase tracking-wide ${meta.bg} ${meta.border} ${meta.text} ${
        size === 'md' ? 'px-2.5 py-1 text-xs' : 'px-2 py-0.5 text-[0.68rem]'
      }`}
      style={{ fontFamily: 'var(--font-display)' }}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: meta.color }} aria-hidden />
      {statusLabel(status, label)}
    </span>
  );
}

export function StatusDot({ status }: { status: KpiStatus }) {
  const meta = STATUS_META[status] ?? STATUS_META.sin_datos;
  return (
    <span
      className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
      style={{ backgroundColor: meta.color, boxShadow: `0 0 8px ${meta.color}66` }}
      aria-hidden
    />
  );
}

export function ClassificationBadge({ dataset }: { dataset: DatasetRef | null | undefined }) {
  if (!dataset) return null;
  const synthetic = dataset.classification === 'synthetic_demo';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-sm border px-1.5 py-0.5 text-[0.65rem] font-medium ${
        synthetic
          ? 'border-brand/40 bg-brand/10 text-brand-bright'
          : 'border-sky-500/40 bg-sky-500/10 text-sky-300'
      }`}
      title={`${dataset.name} · ${dataset.institution}`}
    >
      <Database className="h-3 w-3" aria-hidden />
      {dataset.classification_label}
    </span>
  );
}

export function Panel({
  title,
  subtitle,
  actions,
  children,
  className = '',
  bodyClassName = '',
}: {
  title?: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClassName?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      {(title || actions) && (
        <header className="panel-header">
          <div className="min-w-0">
            {title && <h2 className="headline text-lg text-white">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-ink-300">{subtitle}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className={bodyClassName}>{children}</div>
    </section>
  );
}

export function LoadingState({ label = 'Cargando información…' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-14 text-ink-300" role="status">
      <LoaderCircle className="h-7 w-7 animate-spin text-brand" aria-hidden />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
  title = 'No se pudo cargar la información',
}: {
  message: string;
  onRetry?: () => void;
  title?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-12 text-center" role="alert">
      <AlertTriangle className="h-8 w-8 text-red-400" aria-hidden />
      <div>
        <p className="headline text-lg text-white">{title}</p>
        <p className="mx-auto mt-1 max-w-lg text-sm text-ink-300">{message}</p>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-800 px-3 py-1.5 text-sm text-ink-100 transition hover:border-brand hover:text-white"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden />
          Reintentar
        </button>
      )}
    </div>
  );
}

export function EmptyState({ message, hint }: { message: string; hint?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-10 text-center">
      <Inbox className="h-7 w-7 text-ink-400" aria-hidden />
      <p className="text-sm text-ink-200">{message}</p>
      {hint && <p className="max-w-md text-xs text-ink-400">{hint}</p>}
    </div>
  );
}

export function ProgressBar({
  value,
  max = 100,
  color = '#FF5500',
  label,
}: {
  value: number;
  max?: number;
  color?: string;
  label?: string;
}) {
  const pct = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  return (
    <div
      className="h-1.5 w-full overflow-hidden rounded-full bg-ink-700"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={value}
      aria-label={label}
    >
      <div className="h-full rounded-full transition-[width] duration-500" style={{ width: `${pct}%`, backgroundColor: color }} />
    </div>
  );
}

export function DataBannerStrip({ label, message }: { label: string; message?: string }) {
  return (
    <div className="flex flex-col items-start gap-1.5 rounded-sm border border-brand/30 bg-brand/[0.07] px-3 py-2 text-xs text-ink-200 sm:flex-row sm:flex-wrap sm:items-center sm:gap-x-3 sm:gap-y-1">
      <span className="inline-flex shrink-0 items-center gap-1.5 rounded-sm bg-brand px-2 py-0.5 font-semibold uppercase tracking-wider text-ink-950">
        {label}
      </span>
      {message && <span className="w-full min-w-0 leading-relaxed text-ink-300 sm:w-auto sm:flex-1">{message}</span>}
    </div>
  );
}

export function StatTile({
  label,
  value,
  hint,
  accent = '#FF5500',
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  accent?: string;
  icon?: ReactNode;
}) {
  return (
    <div className="panel overflow-hidden p-4">
      <span className="absolute inset-y-0 left-0 w-1" style={{ backgroundColor: accent }} aria-hidden />
      <div className="flex items-start justify-between gap-2">
        <p className="eyebrow">{label}</p>
        {icon && <span className="text-ink-400">{icon}</span>}
      </div>
      <p className="headline num mt-2 text-3xl text-white">{value}</p>
      {hint && <p className="mt-1 text-xs leading-relaxed text-ink-300">{hint}</p>}
    </div>
  );
}
