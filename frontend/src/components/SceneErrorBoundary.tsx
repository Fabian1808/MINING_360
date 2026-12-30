import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Boxes } from 'lucide-react';

interface Props {
  children: ReactNode;
  fallback: ReactNode;
  onError?: () => void;
}

interface State {
  hasError: boolean;
}

/** Evita que un fallo del render 3D (p. ej. sin WebGL) deje en blanco el resto de la aplicación. */
export class SceneErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('No se pudo renderizar la escena 3D:', error, info);
    this.props.onError?.();
  }

  render() {
    if (this.state.hasError) return this.props.fallback;
    return this.props.children;
  }
}

export function webglAvailable(): boolean {
  try {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2') ?? canvas.getContext('webgl');
    if (!context) return false;
    // Libera el contexto de prueba para no agotar el cupo de contextos WebGL del navegador.
    context.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch {
    return false;
  }
}

export function SceneFallback({ reason }: { reason: string }) {
  return (
    <div className="data-grid flex h-full w-full flex-col items-center justify-center gap-3 px-6 py-10 text-center">
      <span className="flex h-14 w-14 items-center justify-center rounded-sm border border-brand/40 bg-brand/10">
        <Boxes className="h-7 w-7 text-brand" aria-hidden />
      </span>
      <div>
        <p className="headline text-2xl text-white">Visor 3D no disponible en este navegador</p>
        <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-ink-300">{reason}</p>
      </div>
      <p className="max-w-md rounded-sm border border-ink-700 bg-ink-900/70 px-3 py-2 text-xs leading-relaxed text-ink-400">
        La información operativa sigue disponible: usa la lista de instalaciones del panel lateral para seleccionar una
        instalación y consultar sus indicadores, activos, contratos, proyectos y datasets trazables.
      </p>
    </div>
  );
}
