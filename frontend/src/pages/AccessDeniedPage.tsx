import { Link } from 'react-router-dom';
import { ArrowRight, ShieldAlert } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { defaultPathFor } from '../auth/permissions';

export function AccessDeniedPage() {
  const { user } = useAuth();
  const destination = defaultPathFor(user);

  return (
    <section
      className="panel mx-auto max-w-xl p-6 text-center sm:p-8"
      aria-labelledby="access-denied-title"
      data-testid="access-denied"
    >
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-sm border border-brand/40 bg-brand/10 text-brand-bright">
        <ShieldAlert className="h-6 w-6" aria-hidden />
      </div>
      <p className="eyebrow mt-4">Acceso restringido</p>
      <h1 id="access-denied-title" className="headline mt-1 text-3xl text-white">
        Esta sección no está disponible para tu rol
      </h1>
      <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-ink-300">
        El rol <strong className="text-ink-100">{user?.role_label ?? 'actual'}</strong> no tiene permisos para este
        módulo. Puedes continuar en las secciones habilitadas para tu operación.
      </p>
      <Link
        to={destination}
        className="mt-6 inline-flex items-center gap-2 rounded-sm bg-brand px-4 py-2.5 text-sm font-semibold text-ink-950 transition hover:bg-brand-bright"
      >
        Ir a mi sección principal
        <ArrowRight className="h-4 w-4" aria-hidden />
      </Link>
    </section>
  );
}
