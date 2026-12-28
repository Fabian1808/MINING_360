import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Check, Plus, ShieldCheck, X } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { EmptyState, ErrorState, LoadingState, Panel } from '../components/ui';
import { useApi } from '../hooks/useApi';
import { ApiError, apiRequest } from '../lib/api';
import { formatDate } from '../lib/format';
import type { AdminUser, RoleOption, UserRole, UsersListResponse } from '../types';

const MIN_PASSWORD_LENGTH = 12;

const FALLBACK_ROLES: RoleOption[] = [
  { value: 'admin', label: 'Administrador' },
  { value: 'ejecutivo', label: 'Dirección Ejecutiva' },
  { value: 'operaciones', label: 'Operaciones' },
  { value: 'analista', label: 'Analista' },
];

const inputClass =
  'w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100 outline-none focus:border-brand';

const EMPTY_FORM = {
  full_name: '',
  email: '',
  role: 'analista' as UserRole,
  password: '',
};

function roleLabel(roles: RoleOption[], role: UserRole): string {
  return roles.find((item) => item.value === role)?.label ?? role;
}

export function UsersPage() {
  const { user: currentUser } = useAuth();
  const usersApi = useApi<UsersListResponse>('/users');
  const roles = usersApi.data?.roles?.length ? usersApi.data.roles : FALLBACK_ROLES;
  const users = usersApi.data?.items ?? [];

  const [form, setForm] = useState(EMPTY_FORM);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [resetFor, setResetFor] = useState<string | null>(null);
  const [resetPassword, setResetPassword] = useState('');

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setErrorMsg(null);
    setFeedback(null);
    if (form.password.length < MIN_PASSWORD_LENGTH) {
      setErrorMsg(`La contraseña inicial debe tener al menos ${MIN_PASSWORD_LENGTH} caracteres.`);
      return;
    }
    try {
      const created = await apiRequest<AdminUser>('/users', {
        method: 'POST',
        body: {
          full_name: form.full_name.trim(),
          email: form.email.trim(),
          role: form.role,
          password: form.password,
        },
      });
      setForm(EMPTY_FORM);
      setFeedback(`Usuario ${created.email} creado con rol ${created.role_label}.`);
      usersApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo crear el usuario.');
    }
  }

  async function handleUpdate(target: AdminUser, changes: { role?: UserRole; is_active?: boolean }) {
    setErrorMsg(null);
    setFeedback(null);
    setBusyId(target.id);
    try {
      await apiRequest<AdminUser>(`/users/${target.id}`, { method: 'PATCH', body: changes });
      const parts: string[] = [];
      if (changes.role) parts.push(`rol actualizado a ${roleLabel(roles, changes.role)}`);
      if (changes.is_active !== undefined) {
        parts.push(changes.is_active ? 'cuenta reactivada' : 'cuenta desactivada');
      }
      setFeedback(`Usuario ${target.email}: ${parts.join(' · ')}.`);
      usersApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo actualizar el usuario.');
    } finally {
      setBusyId(null);
    }
  }

  async function handleResetPassword(event: FormEvent, target: AdminUser) {
    event.preventDefault();
    setErrorMsg(null);
    setFeedback(null);
    if (resetPassword.length < MIN_PASSWORD_LENGTH) {
      setErrorMsg(`La nueva contraseña debe tener al menos ${MIN_PASSWORD_LENGTH} caracteres.`);
      return;
    }
    setBusyId(target.id);
    try {
      await apiRequest(`/users/${target.id}/password`, {
        method: 'POST',
        body: { new_password: resetPassword },
      });
      setFeedback(
        `Contraseña de ${target.email} restablecida. Sus sesiones activas quedaron invalidadas.`,
      );
      setResetFor(null);
      setResetPassword('');
      usersApi.reload();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : 'No se pudo restablecer la contraseña.');
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <header>
        <p className="eyebrow text-brand-bright">Administración de acceso</p>
        <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Usuarios</h1>
        <p className="mt-1.5 max-w-3xl text-sm text-ink-300">
          Alta de cuentas, cambio de rol, activación/desactivación y restablecimiento de contraseñas. Cada acción queda
          registrada en la auditoría del sistema; las cuentas se desactivan en lugar de eliminarse.
        </p>
      </header>

      {feedback && (
        <div
          role="status"
          className="rounded-sm border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200"
        >
          {feedback}
        </div>
      )}
      {errorMsg && (
        <div
          role="alert"
          className="rounded-sm border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200"
        >
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Panel
          title="Nuevo usuario"
          subtitle="Contraseña inicial de al menos 12 caracteres"
          actions={<Plus className="h-4 w-4 text-brand" aria-hidden />}
        >
          <form onSubmit={handleCreate} className="space-y-3 p-4">
            <div>
              <label
                htmlFor="new-user-full-name"
                className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
              >
                Nombre completo
              </label>
              <input
                id="new-user-full-name"
                type="text"
                autoComplete="off"
                value={form.full_name}
                onChange={(event) => setForm({ ...form, full_name: event.target.value })}
                className={inputClass}
                required
              />
            </div>
            <div>
              <label
                htmlFor="new-user-email"
                className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
              >
                Correo electrónico
              </label>
              <input
                id="new-user-email"
                type="email"
                autoComplete="off"
                value={form.email}
                onChange={(event) => setForm({ ...form, email: event.target.value })}
                placeholder="usuario@empresa.com"
                className={inputClass}
                required
              />
            </div>
            <div>
              <label
                htmlFor="new-user-role"
                className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
              >
                Rol
              </label>
              <select
                id="new-user-role"
                value={form.role}
                onChange={(event) => setForm({ ...form, role: event.target.value as UserRole })}
                className={inputClass}
              >
                {roles.map((role) => (
                  <option key={role.value} value={role.value}>
                    {role.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label
                htmlFor="new-user-password"
                className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
              >
                Contraseña inicial
              </label>
              <input
                id="new-user-password"
                type="password"
                autoComplete="new-password"
                minLength={MIN_PASSWORD_LENGTH}
                value={form.password}
                onChange={(event) => setForm({ ...form, password: event.target.value })}
                className={inputClass}
                required
              />
            </div>
            <button
              type="submit"
              className="inline-flex w-full items-center justify-center gap-2 rounded-sm bg-brand px-4 py-2 text-sm font-semibold text-ink-950 transition hover:bg-brand-bright"
            >
              <Plus className="h-4 w-4" aria-hidden />
              Crear usuario
            </button>
          </form>
        </Panel>

        <Panel
          title="Usuarios registrados"
          subtitle={`${users.length} cuentas · los cambios quedan auditados`}
          className="xl:col-span-2"
          actions={<ShieldCheck className="h-4 w-4 text-brand" aria-hidden />}
        >
          {usersApi.loading && !usersApi.data ? (
            <LoadingState label="Cargando usuarios…" />
          ) : usersApi.error && !usersApi.data ? (
            <ErrorState message={usersApi.error} onRetry={usersApi.reload} />
          ) : users.length === 0 ? (
            <EmptyState message="No hay usuarios registrados." />
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {users.map((item) => {
                const isSelf = item.id === currentUser?.id;
                const busy = busyId === item.id;
                return (
                  <li key={item.id} className="space-y-3 px-4 py-3.5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex min-w-0 items-start gap-3">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-sm bg-brand/15 font-display text-sm font-semibold text-brand-bright">
                          {item.full_name.slice(0, 1).toUpperCase()}
                        </div>
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-ink-100">
                            {item.full_name}
                            {isSelf && <span className="ml-2 text-xs font-normal text-brand-bright">(tú)</span>}
                          </p>
                          <p className="break-all font-mono text-[0.68rem] text-ink-400">{item.email}</p>
                          <p className="mt-0.5 text-[0.68rem] text-ink-400">
                            Último acceso: {item.last_login_at ? formatDate(item.last_login_at) : 'nunca'} · Alta:{' '}
                            {item.created_at ? formatDate(item.created_at) : '—'}
                          </p>
                        </div>
                      </div>
                      <span
                        className={`inline-flex shrink-0 items-center gap-1 rounded-sm border px-2 py-0.5 text-[0.65rem] font-medium uppercase tracking-wide ${
                          item.is_active
                            ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                            : 'border-ink-600 bg-ink-800 text-ink-400'
                        }`}
                      >
                        {item.is_active ? 'Activo' : 'Inactivo'}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-end gap-2.5">
                      <div>
                        <label
                          htmlFor={`role-${item.id}`}
                          className="mb-1 block text-[0.62rem] font-medium uppercase tracking-wider text-ink-400"
                        >
                          Rol
                        </label>
                        <select
                          id={`role-${item.id}`}
                          aria-label={`Rol de ${item.email}`}
                          value={item.role}
                          disabled={isSelf || busy}
                          title={isSelf ? 'No puedes cambiar tu propio rol.' : undefined}
                          onChange={(event) =>
                            handleUpdate(item, { role: event.target.value as UserRole })
                          }
                          className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 text-xs text-ink-100 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {roles.map((role) => (
                            <option key={role.value} value={role.value}>
                              {role.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <button
                        type="button"
                        disabled={isSelf || busy}
                        aria-label={`${item.is_active ? 'Desactivar' : 'Reactivar'} ${item.email}`}
                        title={isSelf ? 'No puedes desactivar tu propia cuenta.' : undefined}
                        onClick={() => handleUpdate(item, { is_active: !item.is_active })}
                        className={`inline-flex items-center gap-1 rounded-sm border px-2.5 py-1.5 text-xs transition disabled:cursor-not-allowed disabled:opacity-50 ${
                          item.is_active
                            ? 'border-rose-500/40 bg-rose-500/10 text-rose-300 hover:border-rose-400'
                            : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300 hover:border-emerald-400'
                        }`}
                      >
                        {item.is_active ? (
                          <X className="h-3 w-3" aria-hidden />
                        ) : (
                          <Check className="h-3 w-3" aria-hidden />
                        )}
                        {item.is_active ? 'Desactivar' : 'Reactivar'}
                      </button>
                      <button
                        type="button"
                        disabled={isSelf || busy}
                        aria-label={`Restablecer contraseña de ${item.email}`}
                        title={isSelf ? 'Usa «Mi cuenta» para cambiar tu propia contraseña.' : undefined}
                        onClick={() => {
                          setResetFor(resetFor === item.id ? null : item.id);
                          setResetPassword('');
                          setErrorMsg(null);
                        }}
                        className="inline-flex items-center gap-1 rounded-sm border border-ink-600 px-2.5 py-1.5 text-xs text-ink-200 transition hover:border-brand hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Restablecer contraseña
                      </button>
                      {isSelf && (
                        <Link to="/account" className="text-xs text-brand-bright underline-offset-2 hover:underline">
                          Ir a Mi cuenta
                        </Link>
                      )}
                    </div>

                    {resetFor === item.id && !isSelf && (
                      <form
                        onSubmit={(event) => handleResetPassword(event, item)}
                        className="flex flex-wrap items-end gap-2 rounded-sm border border-ink-700 bg-ink-900/60 p-3"
                      >
                        <div className="min-w-[220px] flex-1">
                          <label
                            htmlFor={`reset-${item.id}`}
                            className="mb-1 block text-[0.62rem] font-medium uppercase tracking-wider text-ink-400"
                          >
                            Nueva contraseña (mín. {MIN_PASSWORD_LENGTH} caracteres)
                          </label>
                          <input
                            id={`reset-${item.id}`}
                            type="password"
                            autoComplete="new-password"
                            minLength={MIN_PASSWORD_LENGTH}
                            aria-label={`Nueva contraseña para ${item.email}`}
                            value={resetPassword}
                            onChange={(event) => setResetPassword(event.target.value)}
                            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-1.5 text-xs text-ink-100 outline-none focus:border-brand"
                            required
                          />
                        </div>
                        <button
                          type="submit"
                          disabled={busy}
                          className="rounded-sm bg-brand px-3 py-1.5 text-xs font-semibold text-ink-950 transition hover:bg-brand-bright disabled:opacity-60"
                        >
                          {busy ? 'Guardando…' : 'Guardar contraseña'}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setResetFor(null);
                            setResetPassword('');
                          }}
                          className="rounded-sm border border-ink-600 px-3 py-1.5 text-xs text-ink-300 hover:text-white"
                        >
                          Cancelar
                        </button>
                      </form>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>
      </div>
    </div>
  );
}
