import { useState, type FormEvent } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { canAccessPath, defaultPathFor } from '../auth/permissions';
import { ApiError } from '../lib/api';
import { BrandMark } from '../components/Layout';

const DEMO_ACCOUNTS = [
  { role: 'Dirección Ejecutiva', email: 'ejecutivo@mining360.demo', password: 'Mining360!Exec' },
  { role: 'Administrador', email: 'admin@mining360.demo', password: 'Mining360!Admin' },
  { role: 'Operaciones', email: 'operaciones@mining360.demo', password: 'Mining360!Ops' },
  { role: 'Analista', email: 'analista@mining360.demo', password: 'Mining360!Analyst' },
];

// En producción se compila con VITE_DEMO_LOGIN=false (ver docker-compose.prod.yml): no se
// muestran ni precargan cuentas demo con contraseñas públicas.
const DEMO_LOGIN_ENABLED = import.meta.env.VITE_DEMO_LOGIN !== 'false';

export function LoginPage() {
  const { user, initializing, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState(DEMO_LOGIN_ENABLED ? 'ejecutivo@mining360.demo' : '');
  const [password, setPassword] = useState(DEMO_LOGIN_ENABLED ? 'Mining360!Exec' : '');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!initializing && user) {
    return <Navigate to={defaultPathFor(user)} replace />;
  }

  const locationState = location.state as { from?: string; notice?: string } | null;
  const requestedPath = locationState?.from;
  const notice = locationState?.notice;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError('Ingresa tu correo y contraseña.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const loggedUser = await login(email.trim(), password);
      const target =
        requestedPath && canAccessPath(loggedUser, requestedPath)
          ? requestedPath
          : defaultPathFor(loggedUser);
      navigate(target, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'No se pudo iniciar sesión. Intenta nuevamente.');
    } finally {
      setSubmitting(false);
    }
  }

  function useDemo(account: (typeof DEMO_ACCOUNTS)[number]) {
    setEmail(account.email);
    setPassword(account.password);
    setError(null);
  }

  return (
    <div className="relative flex min-h-screen flex-col bg-ink-950 text-ink-100 lg:flex-row">
      {/* Panel de marca */}
      <section className="data-grid relative flex flex-col justify-between overflow-hidden border-b border-ink-700 px-6 py-8 sm:px-10 lg:w-[56%] lg:border-b-0 lg:border-r lg:px-14 lg:py-12">
        <div className="pointer-events-none absolute -right-24 top-1/3 h-80 w-80 rounded-full bg-brand/20 blur-3xl" aria-hidden />
        <div className="pointer-events-none absolute -left-20 bottom-0 h-72 w-72 rounded-full bg-orange-900/20 blur-3xl" aria-hidden />

        <div className="relative">
          <BrandMark />
        </div>

        <div className="relative my-10 max-w-2xl lg:my-0">
          <p className="eyebrow mb-3 text-brand-bright">Enterprise Mining Intelligence &amp; Digital Twin</p>
          <h1 className="headline text-5xl leading-[0.95] text-white sm:text-6xl xl:text-7xl">
            Inteligencia minera
            <br />
            <span className="text-brand">integral</span> en un solo
            <br />
            centro de control
          </h1>
          <p className="mt-5 max-w-xl text-sm leading-relaxed text-ink-300 sm:text-base">
            MINING 360 conecta operación, mantenimiento, finanzas, cadena de suministro, personas y gobierno de datos en
            una plataforma trazable para dirección ejecutiva, análisis operativo y gestión diaria.
          </p>

          <div className="mt-8 grid max-w-xl grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              ['13', 'dominios de gestión'],
              ['185', 'áreas operativas'],
              ['17', 'instalaciones en 3D'],
              ['35', 'indicadores trazables'],
            ].map(([value, label]) => (
              <div key={label} className="rounded-sm border border-ink-700 bg-ink-900/70 px-3 py-2.5 backdrop-blur">
                <p className="headline num text-2xl text-brand-bright">{value}</p>
                <p className="mt-0.5 text-[0.68rem] leading-snug text-ink-300">{label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-ink-400">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-brand" aria-hidden />
            Acceso con JWT y roles
          </span>
          <span>Datos sintéticos de demostración · trazabilidad completa</span>
        </div>
      </section>

      {/* Formulario */}
      <section className="flex flex-1 items-center justify-center px-6 py-10 sm:px-10 lg:px-12">
        <div className="w-full max-w-md">
          <div className="mb-6">
            <p className="eyebrow">Acceso a la plataforma</p>
            <h2 className="headline mt-1 text-3xl text-white">Iniciar sesión</h2>
            <p className="mt-1.5 text-sm text-ink-300">
              {DEMO_LOGIN_ENABLED
                ? 'Ingresa con tu cuenta corporativa de demostración.'
                : 'Ingresa con tu cuenta corporativa.'}
            </p>
          </div>

          {notice && (
            <p
              role="status"
              className="mb-4 rounded-sm border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-200"
            >
              {notice}
            </p>
          )}

          <form onSubmit={handleSubmit} className="panel space-y-4 p-5 sm:p-6" noValidate>
            <div>
              <label htmlFor="email" className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300">
                Correo corporativo
              </label>
              <div className="flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-900 px-3 py-2.5 focus-within:border-brand">
                <Mail className="h-4 w-4 shrink-0 text-ink-400" aria-hidden />
                <input
                  id="email"
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="usuario@empresa.com"
                  className="w-full bg-transparent text-sm text-ink-100 outline-none placeholder:text-ink-500"
                  required
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-ink-300">
                Contraseña
              </label>
              <div className="flex items-center gap-2 rounded-sm border border-ink-600 bg-ink-900 px-3 py-2.5 focus-within:border-brand">
                <Lock className="h-4 w-4 shrink-0 text-ink-400" aria-hidden />
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="••••••••••"
                  className="w-full bg-transparent text-sm text-ink-100 outline-none placeholder:text-ink-500"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  className="shrink-0 text-ink-400 hover:text-ink-100"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
                </button>
              </div>
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-sm border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-sm bg-brand px-4 py-2.5 text-sm font-semibold uppercase tracking-wider text-ink-950 transition hover:bg-brand-bright disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting ? 'Verificando credenciales…' : 'Ingresar a MINING 360'}
              {!submitting && <ArrowRight className="h-4 w-4" aria-hidden />}
            </button>
          </form>

          {DEMO_LOGIN_ENABLED && (
            <div className="mt-5 rounded-sm border border-ink-700 bg-ink-900/60 p-4">
              <p className="eyebrow mb-2.5">Cuentas demo · clic para completar</p>
              <div className="grid grid-cols-2 gap-2">
                {DEMO_ACCOUNTS.map((account) => (
                  <button
                    key={account.email}
                    type="button"
                    onClick={() => useDemo(account)}
                    className={`rounded-sm border px-2.5 py-2 text-left transition ${
                      email === account.email
                        ? 'border-brand/60 bg-brand/10'
                        : 'border-ink-600 bg-ink-850 hover:border-ink-400'
                    }`}
                  >
                    <span className="block text-xs font-semibold text-ink-100">{account.role}</span>
                    <span className="mt-0.5 block truncate font-mono text-[0.62rem] text-ink-400">{account.email}</span>
                  </button>
                ))}
              </div>
              <p className="mt-2.5 text-[0.68rem] leading-relaxed text-ink-400">
                Usuarios ficticios con contraseñas de demostración. La sesión se almacena en este navegador y expira según
                la configuración del servidor.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
