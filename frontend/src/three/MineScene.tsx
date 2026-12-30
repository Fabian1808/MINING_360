import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree, type GLProps, type ThreeEvent } from '@react-three/fiber';
import { Html, OrbitControls, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import type { CameraHome, InstallationSummary, LayerRead, SceneResponse } from '../types';
import {
  HaulTruckModel,
  InstallationModel,
  MODEL_HEIGHT,
  MODEL_RING_RADIUS,
  PIT_BENCHES,
  PIT_BENCH_DROP,
  PIT_BENCH_STEP,
  PIT_CENTER,
  PIT_RIM_RADIUS,
  PIT_WALL_DROP,
  PIT_WALL_RUN,
  surfaceHeightAtRadius,
} from './models';
import { STATUS_META } from '../lib/format';

export interface CameraGoal {
  position: [number, number, number];
  target: [number, number, number];
  nonce: number;
}

interface SceneProps {
  scene: SceneResponse;
  activeLayers: Set<string>;
  showLabels: boolean;
  selectedCode: string | null;
  hoveredCode: string | null;
  onHover: (code: string | null) => void;
  onSelect: (code: string | null) => void;
  cameraGoal: CameraGoal;
}

/** Capa física principal de cada modelo: controla su visibilidad en la escena. */
export const PRIMARY_LAYER: Record<string, string> = {
  open_pit: 'produccion',
  concentrator: 'infraestructura',
  primary_crusher: 'produccion',
  stockpile: 'produccion',
  waste_dump: 'produccion',
  tailings: 'produccion',
  warehouse: 'logistica',
  workshop: 'infraestructura',
  offices: 'infraestructura',
  camp: 'infraestructura',
  laboratory: 'infraestructura',
  substation: 'energia',
  water_plant: 'agua',
  loadout: 'logistica',
  haul_truck: 'transporte',
  drill_rig: 'equipos',
  electric_shovel: 'equipos',
  secondary_crusher: 'produccion',
  conveyor_belt: 'transporte',
  milling_sag: 'produccion',
  sag_mill: 'produccion',
  milling_ball: 'produccion',
  ball_mill: 'produccion',
  flotation: 'produccion',
  flotation_bank: 'produccion',
  thickener: 'produccion',
  thickener_tank: 'produccion',
  filter_press: 'produccion',
  filter_press_unit: 'produccion',
};

/**
 * Crea el renderer WebGL con perfiles compatibles.
 *
 * Algunos navegadores/equipos (GPU integrada, virtualización o aceleración parcial)
 * rechazan el contexto si se solicita `powerPreference: "high-performance"`, que es
 * el valor por defecto de R3F. Se pide `"default"` y, si el antialias falla, se
 * reintenta sin él en lugar de dejar el visor en blanco.
 */
type RendererFactory = Extract<GLProps, (defaults: never) => unknown>;

const createCompatibleRenderer: RendererFactory = (defaults) => {
  const base = { ...defaults, powerPreference: 'default' as const };
  try {
    return new THREE.WebGLRenderer({ ...base, antialias: true });
  } catch (error) {
    console.warn('WebGL con antialias no disponible; reintentando sin antialias.', error);
    return new THREE.WebGLRenderer({ ...base, antialias: false });
  }
};

function GltfModel({ url }: { url: string }) {
  const gltf = useGLTF(url);
  const object = useMemo(() => gltf.scene.clone(true), [gltf.scene]);
  return <primitive object={object} />;
}

export function primaryLayerFor(inst: InstallationSummary, layers: LayerRead[]): string {
  const mapped = PRIMARY_LAYER[inst.model_key];
  if (mapped) return mapped;
  const physical = new Set(layers.filter((layer) => layer.kind === 'physical').map((layer) => layer.code));
  return inst.layers.find((code) => physical.has(code)) ?? '';
}

function terrainYFor(inst: InstallationSummary): number {
  if (inst.model_key !== 'drill_rig' && inst.model_key !== 'electric_shovel') return inst.local_y;
  const radius = Math.hypot(inst.local_x - PIT_CENTER[0], inst.local_z - PIT_CENTER[1]);
  if (radius > PIT_RIM_RADIUS - 1) return inst.local_y;
  const bench = Math.max(0, Math.min(PIT_BENCHES - 1, Math.floor((PIT_RIM_RADIUS - radius) / PIT_BENCH_STEP)));
  const benchTop = -PIT_BENCH_DROP * bench;
  const wallBottomRadius = PIT_RIM_RADIUS - PIT_BENCH_STEP * bench - PIT_WALL_RUN;
  if (radius < wallBottomRadius) {
    const drop = Math.min(1, (PIT_RIM_RADIUS - PIT_BENCH_STEP * bench - radius) / PIT_WALL_RUN);
    return benchTop - drop * PIT_WALL_DROP + 0.15;
  }
  return benchTop + 0.15;
}

export function cameraGoalFor(inst: InstallationSummary, nonce: number): CameraGoal {
  const radius = MODEL_RING_RADIUS[inst.model_key] ?? 8;
  const height = MODEL_HEIGHT[inst.model_key] ?? 6;
  const y = terrainYFor(inst) + height * 0.28;
  const distance = Math.max(24, Math.min(120, radius * 3.3 + 16));
  return {
    target: [inst.local_x, y, inst.local_z],
    position: [inst.local_x + distance * 0.72, y + distance * 0.6, inst.local_z + distance * 0.8],
    nonce,
  };
}

/* ------------------------------------------------------------------ */
/* Terreno                                                             */
/* ------------------------------------------------------------------ */

function Ground() {
  const geometry = useMemo(() => {
    const shape = new THREE.Shape();
    shape.moveTo(-160, -140);
    shape.lineTo(170, -140);
    shape.lineTo(170, 140);
    shape.lineTo(-160, 140);
    shape.closePath();
    const hole = new THREE.Path();
    hole.absarc(PIT_CENTER[0], -PIT_CENTER[1], PIT_RIM_RADIUS + 1.2, 0, Math.PI * 2, true);
    shape.holes.push(hole);
    const geo = new THREE.ShapeGeometry(shape, 32);
    geo.rotateX(-Math.PI / 2);
    return geo;
  }, []);
  const hills = useMemo(
    () => [
      { position: [-125, 0, -95] as [number, number, number], scale: [46, 21, 38] as [number, number, number] },
      { position: [-130, 0, 60] as [number, number, number], scale: [52, 26, 44] as [number, number, number] },
      { position: [-40, 0, 118] as [number, number, number], scale: [64, 22, 42] as [number, number, number] },
      { position: [70, 0, 120] as [number, number, number], scale: [58, 28, 46] as [number, number, number] },
      { position: [140, 0, 75] as [number, number, number], scale: [42, 18, 52] as [number, number, number] },
      { position: [146, 0, -40] as [number, number, number], scale: [44, 24, 46] as [number, number, number] },
      { position: [90, 0, -112] as [number, number, number], scale: [62, 20, 40] as [number, number, number] },
      { position: [-20, 0, -124] as [number, number, number], scale: [56, 17, 38] as [number, number, number] },
    ],
    [],
  );
  return (
    <group>
      <mesh geometry={geometry} receiveShadow>
        <meshStandardMaterial color="#17231d" roughness={1} />
      </mesh>
      {hills.map((hill, index) => (
        <mesh key={index} position={hill.position} scale={hill.scale} castShadow={false} receiveShadow>
          <coneGeometry args={[1, 1, 7]} />
          <meshStandardMaterial color={index % 2 === 0 ? '#1b2a23' : '#1f2f27'} roughness={1} flatShading />
        </mesh>
      ))}
    </group>
  );
}

function Road({
  from,
  to,
  width = 4.2,
}: {
  from: [number, number];
  to: [number, number];
  width?: number;
}) {
  const dx = to[0] - from[0];
  const dz = to[1] - from[1];
  const length = Math.hypot(dx, dz);
  const angle = Math.atan2(-dz, dx);
  return (
    <mesh position={[(from[0] + to[0]) / 2, 0.07, (from[1] + to[1]) / 2]} rotation={[-Math.PI / 2, 0, angle]} receiveShadow>
      <planeGeometry args={[length + width * 0.6, width]} />
      <meshStandardMaterial color="#363833" roughness={1} />
    </mesh>
  );
}

function SurfaceRoads() {
  const roads: Array<{ from: [number, number]; to: [number, number]; width?: number }> = [
    { from: [-17, -5], to: [-3, -14], width: 5 },
    { from: [-3, -14], to: [15, -8], width: 5 },
    { from: [15, -8], to: [26, 0], width: 5 },
    { from: [26, 0], to: [58, 2], width: 5 },
    { from: [58, 2], to: [74, 8], width: 5 },
    { from: [4, 16], to: [58, 6], width: 4.5 },
    { from: [-2, 2], to: [-2, 87], width: 4.5 },
    { from: [-2, 86], to: [35, 86], width: 4 },
    { from: [35, 86], to: [65, 4], width: 4 },
    { from: [52, 0], to: [61, -42], width: 4.5 },
    { from: [10, -42], to: [4, -54], width: 4 },
    { from: [-48, 28], to: [-2, 2], width: 4.5 },
  ];
  return (
    <group>
      {roads.map((road, index) => (
        <Road key={index} from={road.from} to={road.to} width={road.width} />
      ))}
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Flota en movimiento                                                 */
/* ------------------------------------------------------------------ */

function buildTruckRoute(): THREE.CatmullRomCurve3 {
  const points: THREE.Vector3[] = [];
  const [cx, cz] = PIT_CENTER;
  const startAngle = 0.3;
  const addPolar = (angle: number, radius: number, y: number) => {
    points.push(new THREE.Vector3(cx + Math.cos(angle) * radius, y, cz + Math.sin(angle) * radius));
  };

  // Bajada en espiral por el tajo
  for (let k = 0; k <= 34; k += 1) {
    const t = k / 34;
    const angle = startAngle + t * 2.0 * Math.PI * 2;
    const radius = 41.5 - (41.5 - 15) * t;
    addPolar(angle, radius, surfaceHeightAtRadius(radius) + 0.75);
  }
  // Giro en el fondo
  addPolar(startAngle + 4 * Math.PI + 0.6, 11.5, -15.8);
  addPolar(startAngle + 4 * Math.PI + 1.4, 11.5, -15.8);
  addPolar(startAngle + 4 * Math.PI + 2.2, 12.5, -15.6);
  addPolar(startAngle + 4 * Math.PI + 3.0, 13.2, -15.2);
  // Subida en espiral
  for (let k = 0; k <= 32; k += 1) {
    const t = k / 32;
    const angle = startAngle + Math.PI + 0.6 + t * 1.72 * Math.PI * 2;
    const radius = 13.5 + (41.5 - 13.5) * t;
    addPolar(angle, radius, surfaceHeightAtRadius(radius) + 0.75);
  }
  // Recorrido por superficie hasta el área de chancado y retorno al borde del tajo
  const surface: Array<[number, number, number]> = [
    [-44, 0.62, 32],
    [-27, 0.62, 25],
    [-10, 0.62, 11],
    [3, 0.62, -4],
    [14, 0.62, -8],
    [4, 0.62, -18],
    [-8, 0.62, -12],
    [-20, 0.62, -11],
    [-24, 0.62, 0],
  ];
  surface.forEach(([x, y, z]) => points.push(new THREE.Vector3(x, y, z)));
  return new THREE.CatmullRomCurve3(points, true, 'centripetal', 0.4);
}

function FleetTruck({
  route,
  offset,
  speed,
  color,
}: {
  route: THREE.CatmullRomCurve3;
  offset: number;
  speed: number;
  color: string;
}) {
  const group = useRef<THREE.Group | null>(null);
  const progress = useRef(offset);
  const lookTarget = useMemo(() => new THREE.Vector3(), []);

  useFrame((_, delta) => {
    const groupRef = group.current;
    if (!groupRef) return;
    progress.current = (progress.current + Math.min(delta, 0.05) * speed) % 1;
    const point = route.getPointAt(progress.current);
    const tangent = route.getTangentAt(progress.current);
    groupRef.position.copy(point);
    lookTarget.copy(point).add(tangent);
    groupRef.lookAt(lookTarget);
  });

  return (
    <group ref={group} scale={1.05}>
      <HaulTruckModel bodyColor={color} />
    </group>
  );
}

function HaulFleet({ visible }: { visible: boolean }) {
  const route = useMemo(() => buildTruckRoute(), []);
  if (!visible) return null;
  const trucks: Array<{ offset: number; speed: number; color: string }> = [
    { offset: 0.02, speed: 0.0105, color: '#ff5500' },
    { offset: 0.27, speed: 0.0092, color: '#ff7a33' },
    { offset: 0.52, speed: 0.011, color: '#d9d9d9' },
    { offset: 0.77, speed: 0.0086, color: '#ff5500' },
  ];
  return (
    <group>
      {trucks.map((truck) => (
        <FleetTruck key={truck.offset} route={route} {...truck} />
      ))}
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Instalación seleccionable                                           */
/* ------------------------------------------------------------------ */

function StatusRing({
  radius,
  color,
  pulsing = false,
  opacity = 0.7,
}: {
  radius: number;
  color: string;
  pulsing?: boolean;
  opacity?: number;
}) {
  const ring = useRef<THREE.Mesh | null>(null);
  useFrame(({ clock }) => {
    if (!ring.current || !pulsing) return;
    const scale = 1 + Math.sin(clock.elapsedTime * 3.2) * 0.045;
    ring.current.scale.setScalar(scale);
  });
  return (
    <mesh ref={ring} rotation-x={-Math.PI / 2} position-y={0.16}>
      <ringGeometry args={[radius, radius + 0.9, 64]} />
      <meshBasicMaterial
        color={color}
        transparent
        opacity={pulsing ? 0.95 : opacity}
        side={THREE.DoubleSide}
        depthWrite={false}
      />
    </mesh>
  );
}

function InstallationNode({
  inst,
  layers,
  activeLayers,
  showLabels,
  selected,
  hovered,
  onHover,
  onSelect,
}: {
  inst: InstallationSummary;
  layers: LayerRead[];
  activeLayers: Set<string>;
  showLabels: boolean;
  selected: boolean;
  hovered: boolean;
  onHover: (code: string | null) => void;
  onSelect: (code: string) => void;
}) {
  const height = MODEL_HEIGHT[inst.model_key] ?? 6;
  const ringRadius = MODEL_RING_RADIUS[inst.model_key] ?? 6;
  const statusColor = (STATUS_META[inst.status_kind] ?? STATUS_META.sin_datos).color;
  const insightLayers = layers.filter(
    (layer) => layer.kind === 'insight' && activeLayers.has(layer.code) && inst.layers.includes(layer.code),
  );
  const active = selected || hovered;

  const handleClick = (event: ThreeEvent<MouseEvent>) => {
    event.stopPropagation();
    onSelect(inst.code);
  };
  const handleOver = (event: ThreeEvent<PointerEvent>) => {
    event.stopPropagation();
    onHover(inst.code);
  };
  const handleOut = (event: ThreeEvent<PointerEvent>) => {
    event.stopPropagation();
    onHover(null);
  };

  const y = terrainYFor(inst);

  return (
    <group
      position={[inst.local_x, inst.model_key === 'open_pit' ? inst.local_y : y, inst.local_z]}
      rotation-y={inst.rotation_y}
      scale={inst.scale}
      onClick={handleClick}
      onPointerOver={handleOver}
      onPointerOut={handleOut}
    >
      {inst.model_asset_url ? (
        <Suspense fallback={<InstallationModel modelKey={inst.model_key} />}>
          <GltfModel url={inst.model_asset_url} />
        </Suspense>
      ) : (
        <InstallationModel modelKey={inst.model_key} />
      )}
      <StatusRing
        radius={ringRadius}
        color={selected ? '#ff5500' : hovered ? '#ffffff' : statusColor}
        pulsing={selected}
        opacity={selected || hovered ? 0.9 : 0.32}
      />

      {(active || (showLabels && !selected && !hovered) || insightLayers.length > 0) && (
        <Html
          position={[0, height + 1.2, 0]}
          center
          zIndexRange={active ? [30, 10] : [20, 5]}
          style={{ pointerEvents: 'none' }}
        >
          <div className="pointer-events-none flex flex-col items-center gap-1">
            {active ? (
              <div className="w-max max-w-[15rem] rounded-sm border border-brand/60 bg-ink-900/95 px-2.5 py-1.5 shadow-xl">
                <div className="flex items-center gap-1.5">
                  <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: statusColor }} />
                  <span className="text-[0.72rem] font-semibold leading-tight text-white">{inst.name}</span>
                </div>
                <div className="mt-0.5 flex items-center justify-between gap-2">
                  <span className="font-mono text-[0.6rem] text-ink-400">{inst.code}</span>
                  <span className="text-[0.62rem] font-medium" style={{ color: statusColor }}>
                    {inst.status_label}
                  </span>
                </div>
              </div>
            ) : showLabels ? (
              <div className="flex w-max items-center gap-1.5 rounded-sm border border-ink-600/90 bg-ink-950/85 px-2 py-0.5 text-[0.65rem] text-ink-100 shadow-lg">
                <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: statusColor }} />
                {inst.name}
              </div>
            ) : null}
            {insightLayers.length > 0 && (
              <div className="flex w-max max-w-[16rem] flex-wrap justify-center gap-1">
                {insightLayers.map((layer) => (
                  <span
                    key={layer.code}
                    title={`${layer.name}: ${inst.status_label}`}
                    className="inline-flex items-center gap-1 rounded-sm border bg-ink-950/90 px-1.5 py-0.5 text-[0.6rem] font-medium text-ink-100 shadow"
                    style={{ borderColor: `${layer.color}99` }}
                  >
                    <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: layer.color }} />
                    {layer.name}
                    <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: statusColor }} />
                  </span>
                ))}
              </div>
            )}
          </div>
        </Html>
      )}
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Cámara                                                              */
/* ------------------------------------------------------------------ */

function CameraRig({ home, goal }: { home: CameraHome; goal: CameraGoal }) {
  const controls = useRef<OrbitControlsImpl | null>(null);
  const { camera } = useThree();
  const animation = useRef<{
    t: number;
    fromPos: THREE.Vector3;
    fromTarget: THREE.Vector3;
    toPos: THREE.Vector3;
    toTarget: THREE.Vector3;
  } | null>(null);

  useEffect(() => {
    const ctrl = controls.current;
    if (!ctrl) return;
    ctrl.target.set(home.target[0], home.target[1], home.target[2]);
    ctrl.update();
  }, [home.target]);

  useEffect(() => {
    if (goal.nonce === 0) return;
    const ctrl = controls.current;
    animation.current = {
      t: 0,
      fromPos: camera.position.clone(),
      fromTarget: ctrl ? ctrl.target.clone() : new THREE.Vector3(home.target[0], home.target[1], home.target[2]),
      toPos: new THREE.Vector3(goal.position[0], goal.position[1], goal.position[2]),
      toTarget: new THREE.Vector3(goal.target[0], goal.target[1], goal.target[2]),
    };
  }, [goal, camera, home.target]);

  useFrame((_, delta) => {
    const anim = animation.current;
    const ctrl = controls.current;
    if (!anim || !ctrl) return;
    anim.t = Math.min(1, anim.t + Math.min(delta, 0.05) / 0.95);
    const eased = 1 - Math.pow(1 - anim.t, 3);
    camera.position.lerpVectors(anim.fromPos, anim.toPos, eased);
    ctrl.target.lerpVectors(anim.fromTarget, anim.toTarget, eased);
    ctrl.update();
    if (anim.t >= 1) animation.current = null;
  });

  return (
    <OrbitControls
      ref={controls}
      makeDefault
      enableDamping
      dampingFactor={0.08}
      minDistance={14}
      maxDistance={280}
      maxPolarAngle={Math.PI / 2 - 0.04}
    />
  );
}

/* ------------------------------------------------------------------ */
/* Escena                                                              */
/* ------------------------------------------------------------------ */

export function MineScene({
  scene,
  activeLayers,
  showLabels,
  selectedCode,
  hoveredCode,
  onHover,
  onSelect,
  cameraGoal,
}: SceneProps) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    setReady(true);
  }, []);

  const visibleInstallations = useMemo(
    () => scene.installations.filter((inst) => activeLayers.has(primaryLayerFor(inst, scene.layers))),
    [scene.installations, scene.layers, activeLayers],
  );

  return (
    <Canvas
      shadows
      dpr={[1, 1.75]}
      camera={{
        position: scene.camera_home.position as [number, number, number],
        fov: scene.camera_home.fov,
        near: 0.5,
        far: 700,
      }}
      gl={createCompatibleRenderer}
      onPointerMissed={() => onSelect(null)}
      onCreated={({ gl }) => {
        gl.toneMapping = THREE.ACESFilmicToneMapping;
        gl.toneMappingExposure = 1.05;
      }}
      aria-label={`Escena 3D del gemelo digital de ${scene.unit_name}`}
    >
      <color attach="background" args={['#080d12']} />
      <fog attach="fog" args={['#080d12', 200, 460]} />

      <hemisphereLight args={['#cfe2ff', '#3a2e26', 1.05]} />
      <directionalLight
        position={[95, 145, 75]}
        intensity={2.3}
        color="#ffe8d2"
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-left={-130}
        shadow-camera-right={130}
        shadow-camera-top={130}
        shadow-camera-bottom={-130}
        shadow-camera-near={1}
        shadow-camera-far={420}
        shadow-bias={-0.0004}
      />
      <directionalLight position={[-90, 45, -70]} intensity={0.55} color="#ff8a4c" />

      {ready && (
        <>
          <Ground />
          <SurfaceRoads />
          {visibleInstallations.map((inst) => (
            <InstallationNode
              key={inst.code}
              inst={inst}
              layers={scene.layers}
              activeLayers={activeLayers}
              showLabels={showLabels}
              selected={selectedCode === inst.code}
              hovered={hoveredCode === inst.code}
              onHover={onHover}
              onSelect={(code) => onSelect(code)}
            />
          ))}
          <HaulFleet visible={activeLayers.has('transporte')} />
          <CameraRig home={scene.camera_home} goal={cameraGoal} />
        </>
      )}
    </Canvas>
  );
}

export const PIT_OPENING = { x: PIT_CENTER[0], z: PIT_CENTER[1], radius: PIT_RIM_RADIUS };
