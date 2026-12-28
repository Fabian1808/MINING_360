import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, ShieldCheck } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { Panel } from '../components/ui';
import { ApiError, apiRequest } from '../lib/api';

const MIN_PASSWORD_LENGTH = 12;

const inputClass =
  'w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-ink-100 outline-none focus:border-brand';

export function AccountPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!currentPassword) {
      setError('Ingresa tu contraseña actual.');
      return;
    }
    if (newPassword.length < MIN_PASSWORD_LENGTH) {
      setError(`La nueva contraseña debe tener al menos ${MIN_PASSWORD_LENGTH} caracteres.`);
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('La confirmación no coincide con la nueva contraseña.');
      return;
    }
    if (newPassword === currentPassword) {
      setError('La nueva contraseña debe ser distinta de la actual.');
      return;
    }
    setSubmitting(true);
    try {
      await apiRequest('/users/me/password', {
        method: 'POST',
        body: { current_password: currentPassword, new_password: newPassword },
      });
      // Cambiar la contraseña invalida los tokens previos: cerrar sesión y volver al login.
      logout();
      navigate('/login', {
        replace: true,
        state: { notice: 'Contraseña actualizada. Inicia sesión nuevamente con tu nueva contraseña.' },
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'No se pudo actualizar la contraseña.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <header>
        <p className="eyebrow text-brand-bright">Seguridad de la cuenta</p>
        <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">Mi cuenta</h1>
        <p className="mt-1.5 max-w-2xl text-sm text-ink-300">
          Consulta tus datos de acceso y cambia tu contraseña. Al actualizarla, el resto de sesiones abiertas con la
          contraseña anterior dejan de ser válidas.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        <Panel
          title="Datos de la cuenta"
          subtitle="Rol y permisos asignados por un administrador"
          className="lg:col-span-2"
          actions={<ShieldCheck className="h-4 w-4 text-brand" aria-hidden />}
        >
          <dl className="space-y-3 p-4 text-sm">
            <div>
              <dt className="eyebrow">Nombre</dt>
              <dd className="mt-0.5 text-ink-100">{user?.full_name ?? '—'}</dd>
            </div>
            <div>
              <dt className="eyebrow">Correo</dt>
              <dd className="mt-0.5 break-all font-mono text-xs text-ink-100">{user?.email ?? '—'}</dd>
            </div>
            <div>
              <dt className="eyebrow">Rol</dt>
              <dd className="mt-0.5 text-ink-100">{user?.role_label ?? '—'}</dd>
            </div>
            <div>
              <dt className="eyebrow">Permisos</dt>
              <dd className="mt-1 flex flex-wrap gap-1.5">
                {(user?.permissions ?? []).map((permission) => (
                  <span
                    key={permission}
                    className="rounded-sm border border-ink-600 bg-ink-900 px-1.5 py-0.5 font-mono text-[0.65rem] text-ink-300"
                  >
                    {permission}
                  </span>
                ))}
              </dd>
            </div>
          </dl>
        </Panel>

        <Panel
          title="Cambiar contraseña"
          subtitle="Se exige la contraseña actual para confirmar el cambio"
          className="lg:col-span-3"
          actions={<Lock className="h-4 w-4 text-brand" aria-hidden />}
        >
          <form onSubmit={handleSubmit} className="space-y-3 p-4" noValidate>
            <div>
              <label
                htmlFor="account-current-password"
                className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
              >
                Contraseña actual
              </label>
              <input
                id="account-current-password"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                className={inputClass}
                required
              />
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="account-new-password"
                  className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
                >
                  Nueva contraseña
                </label>
                <input
                  id="account-new-password"
                  type="password"
                  autoComplete="new-password"
                  minLength={MIN_PASSWORD_LENGTH}
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  className={inputClass}
                  required
                />
              </div>
              <div>
                <label
                  htmlFor="account-confirm-password"
                  className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300"
                >
                  Confirmar nueva contraseña
                </label>
                <input
                  id="account-confirm-password"
                  type="password"
                  autoComplete="new-password"
                  minLength={MIN_PASSWORD_LENGTH}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  className={inputClass}
                  required
                />
              </div>
            </div>
            <p className="text-xs text-ink-400">
              Mínimo {MIN_PASSWORD_LENGTH} caracteres. No reutilices contraseñas de otros servicios.
            </p>

            {error && (
              <p
                role="alert"
                className="rounded-sm border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-sm bg-brand px-4 py-2 text-sm font-semibold text-ink-950 transition hover:bg-brand-bright disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Lock className="h-3.5 w-3.5" aria-hidden />
              {submitting ? 'Actualizando…' : 'Actualizar contraseña'}
            </button>
          </form>
        </Panel>
      </div>
    </div>
  );
}
