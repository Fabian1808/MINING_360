import { Link } from 'react-router-dom';
import { ArrowLeft, Compass } from 'lucide-react';

export function NotFoundPage() {
  return (
    <div className="panel mx-auto flex max-w-xl flex-col items-center px-6 py-14 text-center">
      <Compass className="h-10 w-10 text-brand" aria-hidden />
      <p className="eyebrow mt-4">Error 404</p>
      <h1 className="headline mt-1 text-3xl text-white">Sección no encontrada</h1>
      <p className="mt-2 max-w-md text-sm leading-relaxed text-ink-300">
        La dirección solicitada no corresponde a ningún módulo de MINING 360. Revisa el enlace o vuelve al centro de
        control.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex items-center gap-2 rounded-sm bg-brand px-4 py-2 text-sm font-semibold uppercase tracking-wider text-ink-950 transition hover:bg-brand-bright"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden />
        Ir al Centro de Control
      </Link>
    </div>
  );
}
