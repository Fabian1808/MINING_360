import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Boxes,
  ChevronRight,
  Crosshair,
  Eye,
  EyeOff,
  Layers,
  MapPin,
  RotateCcw,
  Tag,
  X,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { InstallationDetail, InstallationSummary, SceneResponse } from '../types';
import {
  formatCurrencyUsd,
  formatDate,
  formatDecimal,
  formatKpiValue,
  formatPercent,
  STATUS_META,
} from '../lib/format';
import { MineScene, cameraGoalFor, primaryLayerFor, type CameraGoal } from '../three/MineScene';
import { SceneErrorBoundary, SceneFallback, webglAvailable } from '../components/SceneErrorBoundary';
import {
  ClassificationBadge,
  ErrorState,
  LoadingState,
  StatusBadge,
  StatusDot,
} from '../components/ui';

const TYPE_LABELS: Record<string, string> = {
  equipo: 'Equipo móvil',
  planta: 'Instalación de planta',
  agua: 'Instalación de agua',
  logistica: 'Logística',
  botadero: 'Depósito de desmonte',
  campamento: 'Campamento',
  oficina: 'Oficina',
  energia: 'Energía',
  taller: 'Taller',
  laboratorio: 'Laboratorio',
  stockpile: 'Stockpile',
  tajo: 'Tajo abierto',
  relaves: 'Depósito de relaves',
};

type DetailTab = 'resumen' | 'activos' | 'negocio' | 'datos';

function DetailPanel({
  detail,
  loading,
  error,
  onRetry,
  onFocus,
  onClose,
}: {
  detail: InstallationDetail | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onFocus: () => void;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<DetailTab>('resumen');

  useEffect(() => {
    setTab('resumen');
  }, [detail?.installation.code]);

  if (loading && !detail) return <LoadingState label="Cargando detalle de la instalación…" />;
  if (error && !detail) return <ErrorState message={error} onRetry={onRetry} />;
  if (!detail) return null;

  const inst = detail.installation;
  const meta = STATUS_META[inst.status_kind] ?? STATUS_META.sin_datos;
  const tabs: Array<{ id: DetailTab; label: string; count: number }> = [
    { id: 'resumen', label: 'Resumen', count: detail.kpis.length },
    { id: 'activos', label: 'Activos', count: detail.assets.length + detail.materials.length },
    { id: 'negocio', label: 'Negocio', count: detail.contracts.length + detail.projects.length + detail.incidents.length },
    { id: 'datos', label: 'Datos', count: detail.datasets.length },
  ];

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="relative shrink-0 border-b border-ink-700 bg-ink-900/80 p-4">
        <span className="absolute inset-y-0 left-0 w-1" style={{ backgroundColor: meta.color }} aria-hidden />
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={inst.status_kind} label={inst.status_label} />
              <span className="font-mono text-[0.65rem] text-ink-400">{inst.code}</span>
            </div>
            <h2 className="headline mt-2 text-2xl leading-tight text-white">{inst.name}</h2>
            <p className="mt-1 text-xs text-ink-300">
              {TYPE_LABELS[inst.installation_type] ?? inst.installation_type} ·{' '}
              <Link to={`/areas/${detail.area_code}`} className="text-brand-bright hover:underline">
                {detail.area_name}
              </Link>
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-1">
            <button
              type="button"
              onClick={onFocus}
              title="Enfocar en la escena 3D"
              aria-label="Enfocar en la escena 3D"
              className="rounded-sm border border-ink-600 p-1.5 text-ink-300 transition hover:border-brand hover:text-brand-bright"
            >
              <Crosshair className="h-4 w-4" aria-hidden />
            </button>
            <button
              type="button"
              onClick={onClose}
              title="Cerrar selección"
              aria-label="Cerrar selección"
              className="rounded-sm border border-ink-600 p-1.5 text-ink-300 transition hover:border-ink-400 hover:text-white"
            >
              <X className="h-4 w-4" aria-hidden />
            </button>
          </div>
        </div>
        {inst.description && <p className="mt-2 text-xs leading-relaxed text-ink-300">{inst.description}</p>}
        <div className="mt-3 flex flex-wrap gap-1">
          {detail.layers.map((layer) => (
            <span
              key={layer.code}
              className="inline-flex items-center gap-1 rounded-sm border border-ink-600 bg-ink-850 px-1.5 py-0.5 text-[0.62rem] text-ink-300"
            >
              <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: layer.color }} aria-hidden />
              {layer.name}
            </span>
          ))}
        </div>
      </div>

      {!detail.data_available && (
        <div className="mx-4 mt-3 shrink-0 rounded-sm border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs leading-relaxed text-amber-200">
          {detail.availability_note}
        </div>
      )}

      <div className="flex shrink-0 gap-1 overflow-x-auto border-b border-ink-700 px-3 pt-2" role="tablist">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            onClick={() => setTab(item.id)}
            className={`inline-flex shrink-0 items-center gap-1.5 border-b-2 px-2.5 py-2 text-xs font-medium transition ${
              tab === item.id
                ? 'border-brand text-white'
                : 'border-transparent text-ink-400 hover:text-ink-100'
            }`}
          >
            {item.label}
            <span className="num rounded-sm bg-ink-800 px-1.5 text-[0.62rem] text-ink-300">{item.count}</span>
          </button>
        ))}
      </div>

      <div className="scroll-area min-h-0 flex-1 p-4">
        {tab === 'resumen' && (
          <div className="space-y-3">
            {detail.kpis.length === 0 ? (
              <p className="rounded-sm border border-dashed border-ink-600 px-3 py-4 text-sm text-ink-400">
                Sin indicadores asociados a esta instalación en el periodo de corte. No se estiman valores.
              </p>
            ) : (
              detail.kpis.map((kpi) => {
                const kpiValue = formatKpiValue(kpi.value, kpi.unit);
                return (
                  <div key={kpi.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="text-sm font-medium leading-snug text-ink-100">{kpi.name}</p>
                        <p className="mt-0.5 font-mono text-[0.62rem] text-ink-400">{kpi.code}</p>
                      </div>
                      <StatusBadge status={kpi.status} />
                    </div>
                    <div className="mt-2 flex items-baseline justify-between gap-2">
                      <p className="num text-lg font-semibold text-white">
                        {kpiValue.text}
                        {kpiValue.unit ? <span className="ml-1 text-xs font-normal text-ink-300">{kpiValue.unit}</span> : null}
                      </p>
                      {kpi.target_value !== null && (
                        <p className="num text-[0.68rem] text-ink-400">
                          Meta {formatDecimal(kpi.target_value, 2)} {kpi.unit ?? ''}
                        </p>
                      )}
                    </div>
                    <p className="mt-1.5 text-[0.7rem] leading-relaxed text-ink-300">{kpi.status_reason}</p>
                  </div>
                );
              })
            )}
          </div>
        )}

        {tab === 'activos' && (
          <div className="space-y-4">
            <div>
              <p className="eyebrow mb-2">Activos ({detail.assets.length})</p>
              {detail.assets.length === 0 ? (
                <p className="text-sm text-ink-400">Sin activos vinculados a esta instalación.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.assets.map((asset) => (
                    <li key={asset.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-2.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="text-sm text-ink-100">{asset.name}</p>
                          <p className="mt-0.5 font-mono text-[0.62rem] text-ink-400">{asset.code} · {asset.asset_type}</p>
                        </div>
                        <span className="shrink-0 rounded-sm border border-ink-600 px-1.5 py-0.5 text-[0.62rem] text-ink-300">
                          {asset.status_label}
                        </span>
                      </div>
                      <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-[0.7rem] text-ink-300">
                        <span>Disponibilidad: <strong className="num text-ink-100">{asset.availability_pct !== null ? formatPercent(asset.availability_pct, 1) : 'Sin datos'}</strong></span>
                        <span>Horas YTD: <strong className="num text-ink-100">{asset.operating_hours_ytd !== null ? formatDecimal(asset.operating_hours_ytd, 0) : 'Sin datos'}</strong></span>
                        <span>MTBF: <strong className="num text-ink-100">{asset.mtbf_hours !== null ? `${formatDecimal(asset.mtbf_hours, 0)} h` : 'Sin datos'}</strong></span>
                        <span>MTTR: <strong className="num text-ink-100">{asset.mttr_hours !== null ? `${formatDecimal(asset.mttr_hours, 1)} h` : 'Sin datos'}</strong></span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="eyebrow mb-2">Materiales en almacén ({detail.materials.length})</p>
              {detail.materials.length === 0 ? (
                <p className="text-sm text-ink-400">Sin materiales asociados a esta instalación.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.materials.map((mat) => (
                    <li key={mat.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-2.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="text-sm text-ink-100">{mat.name}</p>
                          <p className="mt-0.5 font-mono text-[0.62rem] text-ink-400">{mat.code}</p>
                        </div>
                        <span
                          className={`shrink-0 rounded-sm border px-1.5 py-0.5 text-[0.62rem] ${
                            mat.stock_status === 'bajo_minimo'
                              ? 'border-red-500/40 text-red-300'
                              : mat.stock_status === 'en_riesgo'
                                ? 'border-amber-500/40 text-amber-300'
                                : 'border-emerald-500/40 text-emerald-300'
                          }`}
                        >
                          {mat.stock_status_label}
                        </span>
                      </div>
                      <p className="num mt-1.5 text-xs text-ink-300">
                        Stock {formatDecimal(mat.stock_quantity, 0)} {mat.unit} · Reorden {formatDecimal(mat.reorder_point, 0)} {mat.unit} · Lead time {mat.lead_time_days} d
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {tab === 'negocio' && (
          <div className="space-y-4">
            <div>
              <p className="eyebrow mb-2">Contratos ({detail.contracts.length})</p>
              {detail.contracts.length === 0 ? (
                <p className="text-sm text-ink-400">Sin contratos asociados al área de la instalación.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.contracts.map((contract) => (
                    <li key={contract.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-2.5">
                      <p className="text-sm text-ink-100">{contract.name}</p>
                      <p className="mt-0.5 text-[0.68rem] text-ink-400">{contract.code} · {contract.supplier_name}</p>
                      <p className="num mt-1 text-xs text-ink-200">
                        {formatCurrencyUsd(contract.amount, true)} · vence {formatDate(contract.end_date)} · <span className="text-amber-300">{contract.expiry_label}</span>
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="eyebrow mb-2">Proyectos ({detail.projects.length})</p>
              {detail.projects.length === 0 ? (
                <p className="text-sm text-ink-400">Sin proyectos asociados al área de la instalación.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.projects.map((project) => (
                    <li key={project.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-2.5">
                      <p className="text-sm text-ink-100">{project.name}</p>
                      <p className="mt-0.5 font-mono text-[0.62rem] text-ink-400">{project.code}</p>
                      <p className="num mt-1 text-xs text-ink-300">
                        Avance {formatPercent(project.actual_progress_pct, 1)} (plan {formatPercent(project.planned_progress_pct, 1)}) · SPI {formatDecimal(project.spi, 2)} · CPI {formatDecimal(project.cpi, 2)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="eyebrow mb-2">Incidentes HSE ({detail.incidents.length})</p>
              {detail.incidents.length === 0 ? (
                <p className="text-sm text-ink-400">Sin incidentes HSE registrados para el área.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.incidents.map((incident) => (
                    <li key={incident.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-2.5">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-sm text-ink-100">{incident.incident_type_label}</p>
                        <span className="font-mono text-[0.62rem] text-ink-400">{incident.code}</span>
                      </div>
                      <p className="mt-1 text-xs leading-relaxed text-ink-300">{incident.description}</p>
                      <p className="mt-1 text-[0.65rem] text-ink-400">{formatDate(incident.incident_date)} · severidad {incident.severity}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {tab === 'datos' && (
          <div className="space-y-2">
            {detail.datasets.length === 0 ? (
              <p className="text-sm text-ink-400">Sin datasets referenciados para esta instalación.</p>
            ) : (
              detail.datasets.map((dataset) => (
                <div key={dataset.code} className="rounded-sm border border-ink-700 bg-ink-900/50 p-3">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm text-ink-100">{dataset.name}</p>
                    <ClassificationBadge dataset={dataset} />
                  </div>
                  <p className="mt-1 font-mono text-[0.65rem] text-brand-bright">{dataset.code}</p>
                  <p className="mt-1 text-[0.68rem] text-ink-400">{dataset.institution}</p>
                  <p className="mt-1 text-[0.68rem] text-ink-400">Periodo: {dataset.period_covered ?? 'No especificado'}</p>
                  {dataset.quality_note && <p className="mt-1.5 text-[0.68rem] leading-relaxed text-ink-300">{dataset.quality_note}</p>}
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function DigitalTwinPage() {
  const { data: scene, loading, error, reload } = useApi<SceneResponse>('/digital-twin/scene');
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedCode, setSelectedCode] = useState<string | null>(searchParams.get('installation'));
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);
  const [activeLayers, setActiveLayers] = useState<Set<string>>(new Set());
  const [layersInitialized, setLayersInitialized] = useState(false);
  const [showLabels, setShowLabels] = useState(false);
  const [cameraGoal, setCameraGoal] = useState<CameraGoal>({ position: [92, 78, 122], target: [4, -6, 2], nonce: 0 });
  const nonceRef = useRef(0);
  const [glSupported] = useState<boolean>(() => webglAvailable());

  const detail = useApi<InstallationDetail>(
    selectedCode ? `/digital-twin/installations/${encodeURIComponent(selectedCode)}` : null,
  );

  useEffect(() => {
    if (!scene || layersInitialized) return;
    setActiveLayers(new Set(scene.layers.filter((layer) => layer.kind === 'physical').map((layer) => layer.code)));
    setLayersInitialized(true);
  }, [scene, layersInitialized]);

  // Mantiene el parámetro de URL alineado con la selección actual.
  useEffect(() => {
    const current = searchParams.get('installation');
    if (selectedCode && current !== selectedCode) {
      setSearchParams({ installation: selectedCode }, { replace: true });
    } else if (!selectedCode && current) {
      setSearchParams({}, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCode]);

  // Si la URL cambia (por ejemplo, desde el buscador global), sincroniza la selección.
  useEffect(() => {
    const fromUrl = searchParams.get('installation');
    if (fromUrl && fromUrl !== selectedCode) {
      setSelectedCode(fromUrl);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const installationsByCode = useMemo(() => {
    const map = new Map<string, InstallationSummary>();
    scene?.installations.forEach((inst) => map.set(inst.code, inst));
    return map;
  }, [scene]);

  const focusInstallation = useCallback(
    (inst: InstallationSummary) => {
      nonceRef.current += 1;
      setCameraGoal(cameraGoalFor(inst, nonceRef.current));
    },
    [],
  );

  const handleSelect = useCallback(
    (code: string | null) => {
      if (!code) {
        setSelectedCode(null);
        return;
      }
      const inst = installationsByCode.get(code);
      setSelectedCode(code);
      if (inst && scene) {
        const required = primaryLayerFor(inst, scene.layers);
        setActiveLayers((previous) => {
          if (previous.has(required)) return previous;
          const next = new Set(previous);
          next.add(required);
          return next;
        });
      }
    },
    [installationsByCode, scene],
  );

  // Al seleccionar desde la URL por primera vez, enfoca la instalación cuando la escena está lista.
  const initialFocusDone = useRef(false);
  useEffect(() => {
    if (!scene || initialFocusDone.current) return;
    initialFocusDone.current = true;
    const fromUrl = searchParams.get('installation');
    if (fromUrl) {
      const inst = scene.installations.find((item) => item.code === fromUrl);
      if (inst) {
        nonceRef.current += 1;
        setCameraGoal(cameraGoalFor(inst, nonceRef.current));
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scene]);

  const toggleLayer = (code: string) => {
    setActiveLayers((previous) => {
      const next = new Set(previous);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  };

  const resetView = () => {
    if (!scene) return;
    nonceRef.current += 1;
    setCameraGoal({
      position: scene.camera_home.position as [number, number, number],
      target: scene.camera_home.target as [number, number, number],
      nonce: nonceRef.current,
    });
  };

  const toggleLabels = () => setShowLabels((value) => !value);

  if (loading && !scene) return <LoadingState label="Cargando gemelo digital…" />;
  if (error && !scene) return <ErrorState message={error} onRetry={reload} />;
  if (!scene) return null;

  const physicalLayers = scene.layers.filter((layer) => layer.kind === 'physical');
  const insightLayers = scene.layers.filter((layer) => layer.kind === 'insight');
  const visibleCount = scene.installations.filter((inst) => activeLayers.has(primaryLayerFor(inst, scene.layers))).length;
  const selectedInst = selectedCode ? installationsByCode.get(selectedCode) ?? null : null;

  return (
    <div className="mx-auto max-w-[1700px] space-y-4">
      <header className="flex flex-col gap-3 xl:flex-row xl:items-end xl:justify-between">
        <div className="min-w-0">
          <p className="eyebrow text-brand-bright">Digital Twin · Gemelo Digital Minero 3D</p>
          <h1 className="headline mt-1 text-3xl text-white sm:text-4xl">{scene.scene_name}</h1>
          <p className="mt-1.5 max-w-3xl text-sm text-ink-300">{scene.data_banner}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-sm border border-brand/30 bg-brand/10 px-2.5 py-1.5 text-xs text-brand-bright">
            Datos sintéticos de demostración · corte {formatDate(scene.as_of)}
          </span>
          <span className="rounded-sm border border-ink-600 bg-ink-900 px-2.5 py-1.5 font-mono text-[0.68rem] text-ink-300">
            {scene.scene_code}
          </span>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1fr)_25rem]">
        {/* Visor 3D */}
        <section className="space-y-3">
          <div className="panel relative h-[62vh] min-h-[440px] overflow-hidden xl:h-[calc(100vh-14.5rem)] xl:min-h-[560px]">
            <div className="absolute inset-0">
              {glSupported ? (
                <SceneErrorBoundary
                  fallback={
                    <SceneFallback reason="El navegador no pudo inicializar el contexto WebGL necesario para el gemelo digital. Habilita la aceleración por hardware o usa un navegador compatible." />
                  }
                >
                  <MineScene
                    scene={scene}
                    activeLayers={activeLayers}
                    showLabels={showLabels}
                    selectedCode={selectedCode}
                    hoveredCode={hoveredCode}
                    onHover={setHoveredCode}
                    onSelect={handleSelect}
                    cameraGoal={cameraGoal}
                  />
                </SceneErrorBoundary>
              ) : (
                <SceneFallback reason="Este navegador o entorno no expone WebGL, por lo que no es posible dibujar la escena 3D. En un navegador con aceleración gráfica activa la vista se renderiza automáticamente." />
              )}
            </div>

            {/* Controles superpuestos */}
            <div className="pointer-events-none absolute inset-x-0 top-0 z-10 flex flex-wrap items-start justify-between gap-2 bg-gradient-to-b from-ink-950/80 to-transparent p-3">
              <div className="pointer-events-auto flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={resetView}
                  className="inline-flex items-center gap-1.5 rounded-sm border border-ink-600 bg-ink-900/90 px-2.5 py-1.5 text-xs text-ink-200 backdrop-blur transition hover:border-brand hover:text-white"
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden />
                  Vista general
                </button>
                <button
                  type="button"
                  onClick={toggleLabels}
                  aria-pressed={showLabels}
                  className={`inline-flex items-center gap-1.5 rounded-sm border px-2.5 py-1.5 text-xs backdrop-blur transition ${
                    showLabels
                      ? 'border-brand/60 bg-brand/15 text-brand-bright'
                      : 'border-ink-600 bg-ink-900/90 text-ink-200 hover:border-ink-400 hover:text-white'
                  }`}
                >
                  <Tag className="h-3.5 w-3.5" aria-hidden />
                  Etiquetas
                </button>
                {selectedInst && (
                  <button
                    type="button"
                    onClick={() => focusInstallation(selectedInst)}
                    className="inline-flex items-center gap-1.5 rounded-sm border border-brand/50 bg-brand/15 px-2.5 py-1.5 text-xs text-brand-bright backdrop-blur transition hover:bg-brand/25"
                  >
                    <Crosshair className="h-3.5 w-3.5" aria-hidden />
                    Enfocar selección
                  </button>
                )}
              </div>
              <span className="rounded-sm border border-ink-600/80 bg-ink-900/80 px-2 py-1 text-[0.65rem] text-ink-300 backdrop-blur">
                {hoveredCode ? `${hoveredCode}` : 'Arrastra para orbitar · rueda para acercar · clic para seleccionar'}
              </span>
            </div>

            {/* Leyenda */}
            <div className="pointer-events-none absolute bottom-3 left-3 z-10 rounded-sm border border-ink-600/80 bg-ink-950/85 px-3 py-2 backdrop-blur">
              <p className="eyebrow mb-1.5">Estado operativo</p>
              <div className="flex flex-wrap gap-x-3 gap-y-1">
                {(['en_plan', 'alerta', 'critico', 'sin_datos'] as const).map((status) => (
                  <span key={status} className="inline-flex items-center gap-1.5 text-[0.65rem] text-ink-300">
                    <StatusDot status={status} />
                    {STATUS_META[status].label}
                  </span>
                ))}
              </div>
            </div>

            <div
              data-testid="visible-count"
              className="pointer-events-none absolute right-3 bottom-3 z-10 rounded-sm border border-ink-600/80 bg-ink-950/85 px-2.5 py-1.5 text-right text-[0.65rem] text-ink-300 backdrop-blur"
            >
              <span className="num font-semibold text-ink-100">{visibleCount}</span> / {scene.installations.length} instalaciones visibles
            </div>
          </div>

          <div className="hidden flex-wrap items-center gap-x-4 gap-y-1 text-[0.68rem] text-ink-400 xl:flex">
            <span className="inline-flex items-center gap-1.5"><Layers className="h-3.5 w-3.5 text-brand" aria-hidden /> Las capas físicas muestran u ocultan instalaciones.</span>
            <span className="inline-flex items-center gap-1.5"><Boxes className="h-3.5 w-3.5 text-brand" aria-hidden /> Las capas analíticas añaden marcadores de estado sobre las instalaciones.</span>
            <span>Posiciones y estado provienen de PostgreSQL/PostGIS a través de la API.</span>
          </div>
        </section>

        {/* Panel lateral */}
        <aside className="panel flex min-h-[30rem] flex-col overflow-hidden xl:h-[calc(100vh-14.5rem)] xl:min-h-[560px]">
          {selectedCode ? (
            <DetailPanel
              detail={detail.data && detail.data.installation.code === selectedCode ? detail.data : null}
              loading={detail.loading}
              error={detail.error}
              onRetry={detail.reload}
              onFocus={() => selectedInst && focusInstallation(selectedInst)}
              onClose={() => setSelectedCode(null)}
            />
          ) : (
            <div className="scroll-area min-h-0 flex-1">
              <div className="border-b border-ink-700 p-4">
                <p className="eyebrow flex items-center gap-1.5">
                  <Layers className="h-3.5 w-3.5 text-brand" aria-hidden />
                  Capas de la escena
                </p>
                <h2 className="headline mt-1 text-xl text-white">Capas físicas</h2>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {physicalLayers.map((layer) => {
                    const enabled = activeLayers.has(layer.code);
                    return (
                      <button
                        key={layer.code}
                        type="button"
                        onClick={() => toggleLayer(layer.code)}
                        aria-pressed={enabled}
                        title={layer.description ?? layer.name}
                        className={`inline-flex items-center gap-1.5 rounded-sm border px-2 py-1 text-xs transition ${
                          enabled
                            ? 'border-ink-500 bg-ink-800 text-ink-100'
                            : 'border-ink-700 bg-ink-900 text-ink-500 line-through'
                        }`}
                      >
                        {enabled ? <Eye className="h-3.5 w-3.5" style={{ color: layer.color }} aria-hidden /> : <EyeOff className="h-3.5 w-3.5" aria-hidden />}
                        {layer.name}
                      </button>
                    );
                  })}
                </div>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => setActiveLayers(new Set(physicalLayers.map((layer) => layer.code)))}
                    className="rounded-sm border border-ink-600 px-2 py-1 text-[0.65rem] text-ink-300 transition hover:border-ink-400 hover:text-white"
                  >
                    Activar todas
                  </button>
                  <span className="text-[0.65rem] leading-relaxed text-ink-400">Oculta o muestra familias de instalaciones.</span>
                </div>

                <p className="eyebrow mt-4 flex items-center gap-1.5">
                  <Layers className="h-3.5 w-3.5 text-brand" aria-hidden />
                  Capas analíticas
                </p>
                <h3 className="headline mt-1 text-xl text-white">Capas de insight</h3>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {insightLayers.map((layer) => {
                    const enabled = activeLayers.has(layer.code);
                    return (
                      <button
                        key={layer.code}
                        type="button"
                        onClick={() => toggleLayer(layer.code)}
                        aria-pressed={enabled}
                        title={layer.description ?? layer.name}
                        className={`inline-flex items-center gap-1.5 rounded-sm border px-2 py-1 text-xs transition ${
                          enabled
                            ? 'border-brand/60 bg-brand/15 text-brand-bright'
                            : 'border-ink-700 bg-ink-900 text-ink-400 hover:border-ink-500 hover:text-ink-200'
                        }`}
                      >
                        <span className="h-2 w-2 rounded-full" style={{ backgroundColor: layer.color }} aria-hidden />
                        {layer.name}
                      </button>
                    );
                  })}
                </div>
                <p className="mt-2 text-[0.65rem] leading-relaxed text-ink-400">
                  Activa una capa analítica para ver sobre el modelo qué instalaciones tienen ese dominio y su estado.
                </p>
              </div>

              <div className="p-2">
                <p className="eyebrow px-2 py-1.5">Instalaciones del gemelo digital</p>
                <ul className="space-y-0.5">
                  {scene.installations.map((inst) => {
                    const hidden = !activeLayers.has(primaryLayerFor(inst, scene.layers));
                    return (
                      <li key={inst.code}>
                        <button
                          type="button"
                          onClick={() => handleSelect(inst.code)}
                          className={`flex w-full items-center gap-2.5 rounded-sm px-2.5 py-2 text-left transition hover:bg-ink-800 ${
                            hidden ? 'opacity-45' : ''
                          }`}
                        >
                          <StatusDot status={inst.status_kind} />
                          <span className="min-w-0 flex-1">
                            <span className="block truncate text-sm text-ink-100">{inst.name}</span>
                            <span className="block truncate font-mono text-[0.62rem] text-ink-400">
                              {inst.code} · {TYPE_LABELS[inst.installation_type] ?? inst.installation_type}
                            </span>
                          </span>
                          <span className="shrink-0 text-[0.62rem] font-medium" style={{ color: STATUS_META[inst.status_kind].color }}>
                            {inst.status_label}
                          </span>
                          <ChevronRight className="h-4 w-4 shrink-0 text-ink-500" aria-hidden />
                        </button>
                      </li>
                    );
                  })}
                </ul>
                <div className="mt-2 rounded-sm border border-ink-700 bg-ink-900/60 px-3 py-2 text-[0.68rem] leading-relaxed text-ink-400">
                  <MapPin className="mr-1 inline h-3.5 w-3.5 text-brand" aria-hidden />
                  Selecciona una instalación en la lista o directamente en el modelo 3D para consultar sus indicadores y
                  registros trazables.
                </div>
              </div>
            </div>
          )}
        </aside>
      </div>

      {selectedCode && (
        <div className="xl:hidden">
          <Link to="/areas" className="text-xs text-ink-400 hover:text-brand-bright">
            ← Volver al inventario de áreas
          </Link>
        </div>
      )}
    </div>
  );
}
