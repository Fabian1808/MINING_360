import { useMemo, type ComponentType } from 'react';
import * as THREE from 'three';

export const PIT_CENTER: [number, number] = [-55, -18];
export const PIT_RIM_RADIUS = 45;
export const PIT_BENCHES = 8;
export const PIT_BENCH_DROP = 2.0;
export const PIT_BENCH_STEP = 4.5;
export const PIT_WALL_RUN = 1.5;
export const PIT_WALL_DROP = 1.5;

export const MODEL_HEIGHT: Record<string, number> = {
  open_pit: 10,
  concentrator: 16,
  primary_crusher: 13,
  stockpile: 10,
  tailings: 9,
  waste_dump: 12,
  warehouse: 9,
  workshop: 9,
  offices: 11,
  camp: 7,
  laboratory: 8,
  substation: 8,
  water_plant: 8,
  loadout: 14,
  haul_truck: 6,
  electric_shovel: 11,
  drill_rig: 13,
  secondary_crusher: 10,
  conveyor_belt: 5,
  milling_sag: 10,
  sag_mill: 8,
  milling_ball: 9,
  ball_mill: 7,
  flotation: 9,
  flotation_bank: 6,
  thickener: 7,
  thickener_tank: 6,
  filter_press: 7,
  filter_press_unit: 6,
};

export const MODEL_RING_RADIUS: Record<string, number> = {
  open_pit: 48,
  concentrator: 24,
  primary_crusher: 11,
  stockpile: 10,
  tailings: 24,
  waste_dump: 17,
  warehouse: 11,
  workshop: 10,
  offices: 10,
  camp: 11,
  laboratory: 8,
  substation: 9,
  water_plant: 12,
  loadout: 11,
  haul_truck: 6,
  electric_shovel: 7,
  drill_rig: 6,
  secondary_crusher: 10,
  conveyor_belt: 11,
  milling_sag: 10,
  sag_mill: 9,
  milling_ball: 9,
  ball_mill: 8,
  flotation: 11,
  flotation_bank: 8,
  thickener: 11,
  thickener_tank: 10,
  filter_press: 9,
  filter_press_unit: 8,
};

export function surfaceHeightAtRadius(radius: number): number {
  const inner = PIT_RIM_RADIUS - PIT_BENCH_STEP * PIT_BENCHES - PIT_WALL_RUN;
  const t = Math.max(0, Math.min(1, (PIT_RIM_RADIUS - radius) / (PIT_RIM_RADIUS - inner)));
  return -t * (PIT_BENCHES * PIT_BENCH_DROP + 0.6);
}

const C = {
  concrete: '#9c988e',
  concreteDark: '#6f6c65',
  steel: '#8795a0',
  steelDark: '#4d5b66',
  steelBlue: '#5d7285',
  roof: '#3a4650',
  roofRed: '#8a3a24',
  orange: '#ff5500',
  orangeDark: '#b8420c',
  yellow: '#f2b705',
  rubber: '#15191c',
  glass: '#7cb8d6',
  earth: '#6e5d4b',
  earthDark: '#54463a',
  sand: '#a08e6c',
  copper: '#b06a3b',
  ore: '#7b6a5c',
  water: '#2b8c8a',
  waterDeep: '#1d6b73',
  green: '#33523f',
  white: '#d8dde1',
};

function Mat({
  color,
  roughness = 0.85,
  metalness = 0.1,
  emissive,
}: {
  color: string;
  roughness?: number;
  metalness?: number;
  emissive?: string;
}) {
  return (
    <meshStandardMaterial
      color={color}
      roughness={roughness}
      metalness={metalness}
      emissive={emissive}
      emissiveIntensity={emissive ? 0.6 : 0}
    />
  );
}

/* ------------------------------------------------------------------ */
/* Tajo abierto                                                        */
/* ------------------------------------------------------------------ */

export function OpenPitGeometry() {
  return useMemo(() => {
    const points: THREE.Vector2[] = [new THREE.Vector2(PIT_RIM_RADIUS + 0.8, 0.35)];
    for (let i = 0; i < PIT_BENCHES; i += 1) {
      const rTop = PIT_RIM_RADIUS - PIT_BENCH_STEP * i;
      const yTop = -PIT_BENCH_DROP * i;
      const rWallBottom = rTop - PIT_WALL_RUN;
      const yWallBottom = yTop - PIT_WALL_DROP;
      points.push(new THREE.Vector2(rTop, yTop));
      points.push(new THREE.Vector2(rWallBottom, yWallBottom));
      const rLedgeEnd = rTop - PIT_BENCH_STEP;
      points.push(new THREE.Vector2(rLedgeEnd, yWallBottom));
    }
    const bottomRadius = PIT_RIM_RADIUS - PIT_BENCH_STEP * PIT_BENCHES - PIT_WALL_RUN;
    const bottomY = -PIT_BENCHES * PIT_BENCH_DROP - 0.6;
    points.push(new THREE.Vector2(bottomRadius, bottomY));
    points.push(new THREE.Vector2(bottomRadius * 0.55, bottomY - 0.1));
    points.push(new THREE.Vector2(0.01, bottomY - 0.2));
    const geometry = new THREE.LatheGeometry(points, 72);
    geometry.computeVertexNormals();
    return geometry;
  }, []);
}

function HaulRoadRibbon() {
  // Rampa en espiral que baja por los bancos del tajo.
  const geometry = useMemo(() => {
    const segments = 150;
    const turns = 2.15;
    const startAngle = -0.6;
    const outer = PIT_RIM_RADIUS - 4.2;
    const inner = PIT_RIM_RADIUS - PIT_BENCH_STEP * PIT_BENCHES - 2.2;
    const vertices: number[] = [];
    const indices: number[] = [];
    const halfWidth = 1.15;
    for (let i = 0; i <= segments; i += 1) {
      const t = i / segments;
      const angle = startAngle + t * turns * Math.PI * 2;
      const radius = outer - (outer - inner) * t;
      const y = surfaceHeightAtRadius(radius) + 0.55;
      const cx = Math.cos(angle) * radius;
      const cz = Math.sin(angle) * radius;
      const nx = Math.cos(angle);
      const nz = Math.sin(angle);
      vertices.push(cx - nx * halfWidth, y, cz - nz * halfWidth);
      vertices.push(cx + nx * halfWidth, y, cz + nz * halfWidth);
      if (i < segments) {
        const a = i * 2;
        indices.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    return geo;
  }, []);
  return (
    <mesh geometry={geometry} receiveShadow>
      <meshStandardMaterial color="#8b7558" roughness={1} side={THREE.DoubleSide} />
    </mesh>
  );
}

export function OpenPitModel() {
  const geometry = OpenPitGeometry();
  const floorGeometry = useMemo(() => {
    const inner = PIT_RIM_RADIUS - PIT_BENCH_STEP * PIT_BENCHES - PIT_WALL_RUN;
    return new THREE.CircleGeometry(inner * 0.92, 40);
  }, []);
  const bottomY = -PIT_BENCHES * (PIT_BENCH_DROP + 0.08) - 0.35;
  return (
    <group>
      <mesh geometry={geometry} castShadow receiveShadow>
        <meshStandardMaterial color={C.earth} roughness={0.98} side={THREE.DoubleSide} flatShading />
      </mesh>
      <HaulRoadRibbon />
      <mesh geometry={floorGeometry} rotation-x={-Math.PI / 2} position-y={bottomY - 0.5} receiveShadow>
        <meshStandardMaterial color={C.earthDark} roughness={1} />
      </mesh>
      {/* Poza de bombeo en el fondo del tajo */}
      <mesh position={[3.5, bottomY - 0.32, -2.5]} rotation-x={-Math.PI / 2}>
        <circleGeometry args={[4.2, 28]} />
        <meshStandardMaterial color={C.waterDeep} roughness={0.25} metalness={0.25} />
      </mesh>
      {/* Bancos con mineral expuesto */}
      <mesh position={[-9, surfaceHeightAtRadius(21) + 0.12, 7]} rotation-x={-Math.PI / 2}>
        <ringGeometry args={[5.2, 7.6, 28]} />
        <meshStandardMaterial color={C.copper} roughness={0.9} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Planta concentradora                                                */
/* ------------------------------------------------------------------ */

function Cylinder({
  args,
  position,
  rotation,
  color,
  metalness = 0.25,
  roughness = 0.7,
}: {
  args: [number, number, number, number?];
  position: [number, number, number];
  rotation?: [number, number, number];
  color: string;
  metalness?: number;
  roughness?: number;
}) {
  return (
    <mesh position={position} rotation={rotation} castShadow receiveShadow>
      <cylinderGeometry args={args} />
      <Mat color={color} metalness={metalness} roughness={roughness} />
    </mesh>
  );
}

function Box({
  args,
  position,
  rotation,
  color,
  roughness = 0.85,
  metalness = 0.1,
}: {
  args: [number, number, number];
  position: [number, number, number];
  rotation?: [number, number, number];
  color: string;
  roughness?: number;
  metalness?: number;
}) {
  return (
    <mesh position={position} rotation={rotation} castShadow receiveShadow>
      <boxGeometry args={args} />
      <Mat color={color} roughness={roughness} metalness={metalness} />
    </mesh>
  );
}

export function ConcentratorModel() {
  return (
    <group>
      {/* Plataforma industrial */}
      <Box args={[36, 0.5, 26]} position={[0, 0.25, 0]} color={C.concreteDark} />
      {/* Edificio de molienda SAG */}
      <Box args={[11, 9, 12]} position={[-10, 5, -3]} color={C.steel} />
      <Box args={[11.6, 0.9, 12.6]} position={[-10, 9.8, -3]} color={C.roof} />
      <Box args={[2.2, 5, 0.2]} position={[-12.4, 2.9, 3.05]} color={C.steelDark} />
      <Box args={[2.2, 5, 0.2]} position={[-7.6, 2.9, 3.05]} color={C.steelDark} />
      {/* Molinos cilíndricos */}
      <Cylinder args={[1.7, 1.7, 6.5, 20]} position={[-13.5, 3.2, 8.4]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      <Cylinder args={[1.7, 1.7, 6.5, 20]} position={[-5.5, 3.2, 8.4]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      {/* Nave de flotación */}
      <Box args={[16, 10, 12]} position={[6, 5.5, -4]} color={C.steelBlue} />
      <Box args={[16.6, 1, 12.6]} position={[6, 10.8, -4]} color={C.roofRed} />
      {[-1, 2, 5, 8, 11, 13].map((x, index) => (
        <Box key={index} args={[0.9, 2.2, 0.15]} position={[x, 7.6, 2.08]} color={C.glass} roughness={0.2} metalness={0.4} />
      ))}
      {/* Chimenea y torre de control */}
      <Cylinder args={[0.8, 1.1, 15, 14]} position={[13.5, 7.8, -9]} color={C.concrete} />
      <Cylinder args={[0.82, 0.82, 1.2, 14]} position={[13.5, 15.2, -9]} color={C.orange} />
      <Box args={[3.4, 13, 3.4]} position={[14.5, 6.8, 6.5]} color={C.concrete} />
      <Box args={[3.8, 0.7, 3.8]} position={[14.5, 13.6, 6.5]} color={C.steelDark} />
      {/* Espesador */}
      <Cylinder args={[5, 5, 4.4, 32]} position={[6, 2.5, 9]} color={C.steel} metalness={0.4} />
      <Cylinder args={[4.1, 4.1, 0.25, 32]} position={[6, 4.8, 9]} color={C.water} metalness={0.2} roughness={0.2} />
      <Cylinder args={[0.25, 0.25, 3.4, 10]} position={[6, 5.6, 9]} color={C.steelDark} />
      {/* Tuberías y correas */}
      <Box args={[10, 0.7, 1.4]} position={[-2, 7.5, 5.5]} rotation={[0, 0.35, 0.28]} color={C.orangeDark} />
      <Box args={[8, 0.5, 1.0]} position={[13, 5.2, 11]} rotation={[0, -0.6, 0.15]} color={C.steelDark} />
      {/* Almacén de reactivos */}
      <Box args={[5, 4.5, 5]} position={[-15, 2.7, 8.5]} color={C.concrete} />
      <Box args={[5.5, 0.6, 5.5]} position={[-15, 5.25, 8.5]} color={C.roof} />
      <Cylinder args={[1.1, 1.1, 4.8, 16]} position={[-16.2, 2.6, 12.2]} color={C.white} />
      <Cylinder args={[1.1, 1.1, 4.8, 16]} position={[-13.6, 2.6, 12.2]} color={C.white} />
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Chancadora primaria                                                 */
/* ------------------------------------------------------------------ */

export function PrimaryCrusherModel() {
  return (
    <group>
      <Box args={[13, 0.5, 12]} position={[0, 0.25, 0]} color={C.concreteDark} />
      {/* Tolva de recepción */}
      <mesh position={[0, 7, -1]} castShadow>
        <cylinderGeometry args={[5.2, 1.7, 7, 4, 1]} />
        <Mat color={C.steelDark} metalness={0.35} roughness={0.7} />
      </mesh>
      <Box args={[8.5, 0.8, 8.5]} position={[0, 10.8, -1]} color={C.steel} />
      {/* Cuerpo de chancadora */}
      <Box args={[7, 6.5, 7]} position={[0, 3.6, -1]} color={C.steel} />
      <Box args={[7.6, 0.7, 7.6]} position={[0, 7.1, -1]} color={C.orange} />
      {/* Patas */}
      {[
        [-3, 3],
        [3, 3],
        [-3, -5],
        [3, -5],
      ].map(([x, z], index) => (
        <Box key={index} args={[0.8, 6, 0.8]} position={[x, 3, z]} color={C.steelDark} />
      ))}
      {/* Corrector / pasarela */}
      <Box args={[10, 0.4, 1.2]} position={[0, 8.6, 4.2]} color={C.steelDark} />
      {/* Correa transportadora hacia la planta */}
      <Box args={[16, 0.55, 1.5]} position={[15, 3.4, -1]} rotation={[0, 0, 0.06]} color={C.steelDark} />
      <Box args={[16, 0.18, 1.62]} position={[15, 3.78, -1]} rotation={[0, 0, 0.06]} color={C.orange} />
      {[8, 12, 16, 20].map((x, index) => (
        <Box key={index} args={[0.45, 3.2, 0.45]} position={[x, 1.6, -1]} color={C.steelDark} />
      ))}
      {/* Caseta de control */}
      <Box args={[3, 2.6, 3]} position={[-5.5, 1.6, 4]} color={C.concrete} />
      <Box args={[3.4, 0.35, 3.4]} position={[-5.5, 3.05, 4]} color={C.roof} />
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Stockpile, botadero y relaves                                       */
/* ------------------------------------------------------------------ */

export function StockpileModel() {
  return (
    <group>
      <mesh position={[0, 4.2, 0]} castShadow receiveShadow>
        <coneGeometry args={[7.5, 8.4, 26]} />
        <Mat color={C.ore} roughness={1} />
      </mesh>
      <mesh position={[5.5, 2.4, 3]} castShadow receiveShadow>
        <coneGeometry args={[4.6, 4.8, 22]} />
        <Mat color={C.copper} roughness={1} />
      </mesh>
      <mesh position={[-4.8, 1.7, 4.2]} castShadow receiveShadow>
        <coneGeometry args={[3.4, 3.4, 20]} />
        <Mat color={C.earth} roughness={1} />
      </mesh>
      {/* Cargador sobre orugas estilizado */}
      <Box args={[2.4, 1.1, 3.6]} position={[-5.5, 0.9, -5]} rotation={[0, 0.5, 0]} color={C.yellow} />
      <Box args={[1.6, 0.9, 1.6]} position={[-5.5, 1.8, -5.4]} rotation={[0, 0.5, 0]} color={C.steelDark} />
      <Box args={[1.2, 0.5, 1.8]} position={[-4.2, 0.8, -4.2]} rotation={[0, 0.5, 0]} color={C.steelDark} />
    </group>
  );
}

export function WasteDumpModel() {
  return (
    <group>
      {[0, 1, 2, 3].map((level) => {
        const width = 30 - level * 5.6;
        const depth = 22 - level * 4.2;
        const height = 2.4;
        return (
          <mesh key={level} position={[0, level * height + height / 2, 0]} castShadow receiveShadow>
            <boxGeometry args={[width, height, depth]} />
            <Mat color={level % 2 === 0 ? C.earth : C.earthDark} roughness={1} />
          </mesh>
        );
      })}
      {/* Bermas verdes */}
      <Box args={[24, 0.35, 16.2]} position={[0, 4.85, 0]} color={C.green} roughness={1} />
      <Box args={[18.4, 0.35, 12.2]} position={[0, 7.25, 0]} color={C.green} roughness={1} />
      {/* Canal de drenaje */}
      <Box args={[30, 0.25, 0.8]} position={[0, 0.15, 11.6]} color={C.concrete} />
    </group>
  );
}

export function TailingsModel() {
  const damShape = useMemo(() => {
    const shape = new THREE.Shape();
    shape.moveTo(-17, -10);
    shape.lineTo(17, -10);
    shape.lineTo(13, 6);
    shape.lineTo(-13, 6);
    shape.closePath();
    return shape;
  }, []);
  const damGeometry = useMemo(() => {
    const geo = new THREE.ExtrudeGeometry(damShape, { depth: 3.2, bevelEnabled: false });
    geo.rotateX(-Math.PI / 2);
    return geo;
  }, [damShape]);
  return (
    <group>
      {/* Dique de relaves */}
      <mesh geometry={damGeometry} position={[0, 0, 4]} castShadow receiveShadow>
        <Mat color={C.concrete} roughness={0.95} />
      </mesh>
      {/* Espejo de agua / depósito */}
      <mesh position={[0, 0.55, -8]} rotation-x={-Math.PI / 2} receiveShadow>
        <circleGeometry args={[15.5, 36]} />
        <meshStandardMaterial color={C.water} roughness={0.18} metalness={0.35} />
      </mesh>
      <mesh position={[-4, 0.6, -5]} rotation-x={-Math.PI / 2}>
        <circleGeometry args={[8.5, 28]} />
        <meshStandardMaterial color={C.waterDeep} roughness={0.15} metalness={0.4} />
      </mesh>
      {/* Playas de relave */}
      <mesh position={[8, 0.35, -13]} rotation-x={-Math.PI / 2} receiveShadow>
        <circleGeometry args={[5.6, 24]} />
        <Mat color={C.sand} roughness={1} />
      </mesh>
      <Box args={[6, 2.2, 4]} position={[15.5, 1.1, 6]} color={C.concreteDark} />
      <Cylinder args={[1.5, 1.5, 4.4, 16]} position={[-14, 2.2, 7.5]} color={C.steel} metalness={0.4} />
      {/* Canal perimetral */}
      <Box args={[38, 0.3, 0.9]} position={[0, 0.2, -22.8]} color={C.concrete} />
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Edificaciones e infraestructura                                     */
/* ------------------------------------------------------------------ */

function WarehouseModel() {
  return (
    <group>
      <Box args={[17, 0.4, 11]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[15, 6.5, 9]} position={[0, 3.6, 0]} color={C.steel} />
      <Box args={[15.6, 0.45, 5.8]} position={[0, 8.35, -2.35]} rotation={[0.42, 0, 0]} color={C.roofRed} />
      <Box args={[15.6, 0.45, 5.8]} position={[0, 8.35, 2.35]} rotation={[-0.42, 0, 0]} color={C.roofRed} />
      {[-4.5, 0, 4.5].map((x, index) => (
        <Box key={index} args={[3.2, 4.4, 0.2]} position={[x, 2.4, 4.56]} color={C.steelDark} />
      ))}
      {/* Patio de contenedores */}
      <Box args={[3, 2.4, 2.4]} position={[11.5, 1.4, 3]} color={C.orangeDark} />
      <Box args={[3, 2.4, 2.4]} position={[11.5, 1.4, -1]} color={C.steelBlue} />
    </group>
  );
}

function WorkshopModel() {
  return (
    <group>
      <Box args={[17, 0.4, 12]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[15, 7.2, 9.5]} position={[0, 4, -0.5]} color={C.steelBlue} />
      <Box args={[15.8, 0.8, 10.3]} position={[0, 8, -0.5]} color={C.roof} />
      {[-4.4, 4.4].map((x, index) => (
        <Box key={index} args={[5.6, 5.6, 0.2]} position={[x, 3.2, 4.32]} color={C.steelDark} />
      ))}
      {/* Puente grúa y tanque */}
      <Box args={[2, 5.2, 2]} position={[10.5, 2.8, 3.4]} color={C.orangeDark} />
      <Cylinder args={[1.6, 1.6, 4.6, 18]} position={[-10.5, 2.5, 4]} color={C.steel} metalness={0.45} />
      <Box args={[4, 1.4, 2.2]} position={[7.5, 0.9, 5.6]} color={C.yellow} />
    </group>
  );
}

function OfficesModel() {
  return (
    <group>
      <Box args={[20, 0.4, 16]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[15, 9.4, 9]} position={[0, 5, -1]} color={C.concrete} />
      <Box args={[15.8, 0.6, 9.8]} position={[0, 10, -1]} color={C.roof} />
      {/* Franja de ventanas */}
      {[2.6, 5.4, 8.2].map((y) => (
        <Box key={y} args={[13.2, 0.95, 0.18]} position={[0, y, 3.6]} color={C.glass} roughness={0.15} metalness={0.5} />
      ))}
      <Box args={[0.18, 9.4, 7]} position={[7.55, 5, -1]} color={C.roof} />
      {/* Bloque anexo */}
      <Box args={[5.5, 5.4, 6.5]} position={[-10.5, 3, 2]} color={C.steel} />
      <Box args={[6, 4.6, 4]} position={[11.5, 2.5, 4.5]} color={C.steelBlue} />
      <Box args={[6.3, 0.4, 4.3]} position={[11.5, 4.95, 4.5]} color={C.roof} />
      {/* Estacionamiento y mástil */}
      <Cylinder args={[0.12, 0.12, 9, 8]} position={[8, 4.5, 7]} color={C.steelDark} />
      <Box args={[2.2, 1.2, 0.08]} position={[9, 8.2, 7]} color={C.orange} />
      {[-2, 1.2, 4.4].map((x, index) => (
        <Box key={index} args={[2, 0.9, 3.4]} position={[x, 0.7, 7]} color={index === 1 ? C.white : C.steel} />
      ))}
    </group>
  );
}

function CampModel() {
  const modules: Array<[number, number, number, string]> = [
    [-7, -3, 0, C.white],
    [0, -3, 0, C.white],
    [7, -3, 0, C.steel],
    [-7, 3, 0, C.steel],
    [0, 3, 0, C.white],
    [7, 3, 0, C.white],
    [-3.5, 9, 0, C.white],
    [3.5, 9, 0, C.white],
  ];
  return (
    <group>
      <Box args={[23, 0.3, 22]} position={[0, 0.15, 1]} color={C.earthDark} />
      {modules.map(([x, z, , color], index) => (
        <group key={index} position={[x, 0, z]}>
          <Box args={[5.4, 2.8, 3.8]} position={[0, 1.8, 0]} color={color} />
          <Box args={[5.9, 0.3, 4.3]} position={[0, 3.35, 0]} color={C.roof} />
          <Box args={[1.2, 1.2, 0.12]} position={[-1.4, 2.1, z > 0 ? 1.95 : -1.95]} color={C.glass} roughness={0.2} />
          <Box args={[2.2, 1.9, 0.12]} position={[1, 1.4, z > 0 ? 1.95 : -1.95]} color={C.steelDark} />
        </group>
      ))}
      {/* Comedor / patio central */}
      <Box args={[9, 0.12, 5]} position={[0, 0.35, 0]} color={C.steelDark} />
      <Box args={[3, 2.2, 2.2]} position={[-10.4, 1.4, 8]} color={C.orangeDark} />
    </group>
  );
}

function LaboratoryModel() {
  return (
    <group>
      <Box args={[13, 0.35, 11]} position={[0, 0.18, 0]} color={C.concreteDark} />
      <Box args={[9, 5.4, 7.5]} position={[-1.5, 3, 0]} color={C.white} />
      <Box args={[9.6, 0.6, 8.1]} position={[-1.5, 6, 0]} color={C.roof} />
      <Box args={[7, 2.2, 0.15]} position={[-1.5, 3.8, 3.83]} color={C.glass} roughness={0.2} metalness={0.35} />
      <Cylinder args={[1.1, 1.1, 5.2, 14]} position={[5.2, 2.8, -2.5]} color={C.steel} metalness={0.4} />
      <Cylinder args={[0.9, 0.9, 4, 14]} position={[5.2, 2.2, 1.2]} color={C.steelBlue} metalness={0.4} />
    </group>
  );
}

function SubstationModel() {
  return (
    <group>
      <Box args={[15, 0.3, 12]} position={[0, 0.15, 0]} color={C.concreteDark} />
      {/* Transformadores */}
      {[-4, 1, 6].map((x, index) => (
        <group key={index} position={[x, 0, -1.5]}>
          <Box args={[3.2, 2.6, 2.6]} position={[0, 1.6, 0]} color={C.steel} />
          {[-0.9, 0, 0.9].map((offset) => (
            <Cylinder key={offset} args={[0.14, 0.14, 1.5, 8]} position={[offset, 3.4, 0]} color={C.roofRed} />
          ))}
        </group>
      ))}
      {/* Pórticos */}
      {[-5.5, 0, 5.5].map((x, index) => (
        <group key={index} position={[x, 0, 4]}>
          <Box args={[0.35, 7.4, 0.35]} position={[-1.6, 3.7, 0]} color={C.steelDark} />
          <Box args={[0.35, 7.4, 0.35]} position={[1.6, 3.7, 0]} color={C.steelDark} />
          <Box args={[3.8, 0.3, 0.3]} position={[0, 7.3, 0]} color={C.steelDark} />
        </group>
      ))}
      <Box args={[14, 0.12, 0.12]} position={[0, 6.7, 4]} color={C.yellow} />
      {/* Caseta */}
      <Box args={[3.2, 2.8, 2.6]} position={[-5.2, 1.6, -4.2]} color={C.concrete} />
      <Box args={[3.5, 0.3, 2.9]} position={[-5.2, 3.1, -4.2]} color={C.roof} />
    </group>
  );
}

function WaterPlantModel() {
  return (
    <group>
      <Box args={[21, 0.3, 17]} position={[0, 0.15, 0]} color={C.concreteDark} />
      {/* Tanques de agua */}
      {[-6, 1].map((x, index) => (
        <group key={index} position={[x, 0, -3.5]}>
          <Cylinder args={[3.4, 3.4, 5.6, 26]} position={[0, 3, 0]} color={C.steel} metalness={0.35} />
          <Cylinder args={[3.5, 3.5, 0.3, 26]} position={[0, 5.85, 0]} color={C.roof} />
          <Cylinder args={[2.9, 2.9, 0.15, 26]} position={[0, 6.0, 0]} color={C.water} roughness={0.2} metalness={0.3} />
        </group>
      ))}
      {/* Piscinas de tratamiento */}
      <Box args={[8.5, 1.6, 5]} position={[7, 0.9, 4]} color={C.concrete} />
      <Box args={[7.5, 0.2, 4]} position={[7, 1.65, 4]} color={C.water} roughness={0.2} metalness={0.3} />
      <Box args={[5.5, 1.2, 3.4]} position={[-6.2, 0.8, 4.8]} color={C.concrete} />
      <Box args={[4.7, 0.2, 2.6]} position={[-6.2, 1.35, 4.8]} color={C.waterDeep} roughness={0.2} metalness={0.3} />
      {/* Caseta de bombeo y tubería */}
      <Box args={[3.2, 2.8, 3]} position={[-9, 1.6, -6.8]} color={C.steelBlue} />
      <Box args={[3.5, 0.3, 3.3]} position={[-9, 3.1, -6.8]} color={C.roof} />
      <Cylinder args={[0.35, 0.35, 12, 10]} position={[0, 1.1, 8]} rotation={[0, 0, Math.PI / 2]} color={C.steel} metalness={0.5} />
    </group>
  );
}

function LoadoutModel() {
  return (
    <group>
      <Box args={[18, 0.35, 16]} position={[0, 0.18, 0]} color={C.concreteDark} />
      {/* Silos de concentrado */}
      {[-4.5, 0, 4.5].map((x, index) => (
        <group key={index} position={[x, 0, -2]}>
          <Cylinder args={[2.3, 2.3, 7, 22]} position={[0, 6.8, 0]} color={C.steel} metalness={0.35} />
          <mesh position={[0, 2.1, 0]} castShadow>
            <coneGeometry args={[2.3, 2.6, 22]} />
            <Mat color={C.steelDark} metalness={0.3} />
          </mesh>
          {[3.2, 4.4, 5.6, 6.8, 8, 9.2].map((y) => (
            <Cylinder key={y} args={[2.36, 2.36, 0.14, 22]} position={[0, y, 0]} color={C.orangeDark} />
          ))}
        </group>
      ))}
      {/* Torre de carga y correa */}
      <Box args={[11, 2.2, 3.6]} position={[0, 10.6, -2]} color={C.steelDark} />
      <Box args={[12, 0.6, 1.4]} position={[0, 11.9, -2]} color={C.orange} />
      <Box args={[10, 0.5, 1.2]} position={[-9, 8.8, -2]} rotation={[0, 0, 0.36]} color={C.steelDark} />
      {/* Vía y plataforma de despacho */}
      <Box args={[18, 0.15, 0.45]} position={[0, 0.45, 5.4]} color={C.steelDark} />
      <Box args={[18, 0.15, 0.45]} position={[0, 0.45, 6.6]} color={C.steelDark} />
      <Box args={[5, 1.2, 2.4]} position={[6.5, 0.9, 4.6]} color={C.yellow} />
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Equipos móviles                                                     */
/* ------------------------------------------------------------------ */

export function HaulTruckModel({ bodyColor = C.orange }: { bodyColor?: string }) {
  return (
    <group>
      {/* Chasis */}
      <Box args={[4.2, 0.9, 7.4]} position={[0, 1.9, 0]} color={C.steelDark} metalness={0.3} />
      {/* Tolva / balde */}
      <mesh position={[0, 3.6, -0.7]} castShadow>
        <boxGeometry args={[5, 2.6, 5.2]} />
        <Mat color={bodyColor} roughness={0.7} />
      </mesh>
      <Box args={[4.3, 0.8, 4.6]} position={[0, 4.7, -0.7]} color={C.earthDark} roughness={1} />
      <Box args={[5.1, 0.35, 0.9]} position={[0, 5.05, -3.3]} color={bodyColor} />
      {/* Cabina */}
      <Box args={[2.8, 2.2, 2]} position={[0, 4.2, 3]} color={C.steel} />
      <Box args={[2.4, 1.1, 0.15]} position={[0, 4.5, 4.02]} color={C.glass} roughness={0.15} metalness={0.5} />
      <Box args={[3.1, 0.3, 2.3]} position={[0, 5.4, 3]} color={C.steelDark} />
      {/* Ruedas */}
      {[
        [-2.4, 2.6],
        [2.4, 2.6],
        [-2.4, -2.4],
        [2.4, -2.4],
      ].map(([x, z], index) => (
        <Cylinder
          key={index}
          args={[1.45, 1.45, 1.2, 20]}
          position={[x, 1.45, z]}
          rotation={[0, 0, Math.PI / 2]}
          color={C.rubber}
          roughness={0.95}
          metalness={0.05}
        />
      ))}
      <Box args={[1.6, 0.8, 0.3]} position={[0, 2.4, 4.1]} color={C.yellow} />
    </group>
  );
}

function ElectricShovelModel() {
  return (
    <group>
      {/* Orugas */}
      {[-1.9, 1.9].map((x, index) => (
        <Box key={index} args={[1.5, 1.5, 5.6]} position={[x, 0.85, 0]} color={C.steelDark} />
      ))}
      {/* Casa giratoria */}
      <Box args={[5.2, 3, 6.2]} position={[0, 3.1, -0.5]} color={C.orange} />
      <Box args={[5.4, 0.35, 6.4]} position={[0, 4.75, -0.5]} color={C.steelDark} />
      {/* Cabina y contrapeso */}
      <Box args={[2.2, 2.2, 2.2]} position={[2.1, 5, 0.6]} color={C.steel} />
      <Box args={[2.1, 1.4, 0.2]} position={[2.1, 5.2, 1.72]} color={C.glass} roughness={0.2} />
      <Box args={[4.6, 2.6, 1.4]} position={[0, 3.3, -4.1]} color={C.orangeDark} />
      {/* Pluma y balde */}
      <Box args={[1.1, 1.1, 10]} position={[0, 7.5, 4]} rotation={[-0.62, 0, 0]} color={C.steel} />
      <Box args={[0.35, 0.35, 7.4]} position={[0, 8.8, 5.4]} rotation={[-0.2, 0, 0]} color={C.steelDark} />
      <mesh position={[0, 4.1, 9.6]} rotation={[0.3, 0, 0]} castShadow>
        <boxGeometry args={[2.8, 2.4, 2.6]} />
        <Mat color={C.steelDark} roughness={0.8} />
      </mesh>
      <Box args={[2.8, 0.4, 2.6]} position={[0, 6.9, 9.2]} color={C.yellow} />
    </group>
  );
}

function DrillRigModel() {
  return (
    <group>
      {/* Orugas */}
      {[-1.4, 1.4].map((x, index) => (
        <Box key={index} args={[1.15, 1.2, 4.6]} position={[x, 0.7, 0]} color={C.steelDark} />
      ))}
      {/* Chasis y cabina */}
      <Box args={[4.2, 1.6, 4.4]} position={[0, 2, 0]} color={C.yellow} />
      <Box args={[2, 2.1, 1.8]} position={[-1.3, 3.6, 1]} color={C.steel} />
      <Box args={[1.8, 1, 0.15]} position={[-1.3, 3.8, 1.92]} color={C.glass} roughness={0.2} />
      {/* Mástil de perforación */}
      <Box args={[0.8, 12.5, 0.8]} position={[1, 7.4, -0.6]} rotation={[-0.08, 0, 0]} color={C.orange} />
      <Box args={[0.35, 12.5, 0.35]} position={[1.55, 7.4, -0.6]} rotation={[-0.08, 0, 0]} color={C.steelDark} />
      <Box args={[1.3, 0.7, 1.4]} position={[1.1, 1.9, -0.7]} color={C.steelDark} />
      <Box args={[1.6, 0.9, 1.6]} position={[1.2, 13.4, -1.15]} color={C.steelDark} />
    </group>
  );
}


/* ------------------------------------------------------------------ */
/* Subinstalaciones y equipos de planta concentradora (niveles 3 y 4)  */
/* ------------------------------------------------------------------ */

function SecondaryCrusherModel() {
  return (
    <group>
      <Box args={[11, 0.4, 10]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <mesh position={[0, 4.2, 0]} castShadow receiveShadow>
        <cylinderGeometry args={[3.4, 2.4, 5.4, 18]} />
        <Mat color={C.steel} metalness={0.35} />
      </mesh>
      <Cylinder args={[2.1, 2.1, 5.2, 18]} position={[0, 6.1, 0]} rotation={[Math.PI / 2, 0, 0]} color={C.steelDark} />
      <Box args={[8, 0.5, 7]} position={[0, 7.6, -1]} color={C.steelDark} />
      {[[-3.6, 2.4], [3.6, 2.4], [-3.6, -2.4], [3.6, -2.4]].map(([x, z], i) => (
        <Box key={i} args={[0.55, 4, 0.55]} position={[x, 2.2, z]} color={C.steelDark} />
      ))}
      <Box args={[7, 0.25, 1.1]} position={[0, 8.3, 3]} color={C.orange} />
    </group>
  );
}

function ConveyorBeltModel() {
  return (
    <group>
      <Box args={[16, 0.35, 2.1]} position={[0, 3.2, 0]} rotation={[0, 0, 0.1]} color={C.rubber} />
      <Box args={[16, 0.12, 0.35]} position={[0, 3.48, -0.95]} rotation={[0, 0, 0.1]} color={C.orange} />
      <Box args={[16, 0.12, 0.35]} position={[0, 3.48, 0.95]} rotation={[0, 0, 0.1]} color={C.orange} />
      {[-7, -4, -1, 2, 5, 7.2].map((x) => {
        const y = 3.2 + x * 0.1;
        return (
          <group key={x}>
            <Box args={[0.45, y, 0.45]} position={[x, y / 2, -0.9]} color={C.steelDark} />
            <Box args={[0.45, y, 0.45]} position={[x, y / 2, 0.9]} color={C.steelDark} />
          </group>
        );
      })}
      <Cylinder args={[0.7, 0.7, 2.4, 16]} position={[8, 4, 0]} rotation={[Math.PI / 2, 0, 0]} color={C.steel} />
      <Cylinder args={[0.6, 0.6, 2.4, 16]} position={[-8, 2.4, 0]} rotation={[Math.PI / 2, 0, 0]} color={C.steel} />
      <Box args={[3.2, 3.4, 3.2]} position={[9, 1.7, 0]} color={C.steelBlue} />
      <Box args={[3.6, 0.3, 3.6]} position={[9, 3.5, 0]} color={C.roof} />
    </group>
  );
}

function MillingSagModel() {
  return (
    <group>
      <Box args={[15, 0.4, 13]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[13, 7.5, 9]} position={[0, 4, -1.5]} color={C.steel} />
      <Box args={[13.8, 0.7, 9.8]} position={[0, 8.1, -1.5]} color={C.roof} />
      <Cylinder args={[2.7, 2.7, 9.5, 22]} position={[-5, 4.4, 5]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      <Box args={[4, 5.5, 4]} position={[5.5, 3, 4.5]} color={C.orangeDark} />
      <Cylinder args={[1.1, 1.1, 5.6, 16]} position={[8, 2.8, -4]} color={C.steel} />
    </group>
  );
}

function SagMillModel() {
  return (
    <group>
      <Box args={[14, 0.4, 10]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Cylinder args={[3.6, 3.6, 10, 28]} position={[0, 4, 0]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      {[-4.5, -2.2, 0, 2.2, 4.5].map((x) => (
        <Cylinder key={x} args={[3.7, 3.7, 0.28, 28]} position={[x, 4, 0]} rotation={[0, 0, Math.PI / 2]} color={C.orangeDark} />
      ))}
      <Cylinder args={[3.1, 3.1, 0.7, 28]} position={[5.7, 4, 0]} rotation={[0, 0, Math.PI / 2]} color={C.steel} />
      <Box args={[5, 4.5, 4.5]} position={[8.2, 2.5, 0]} color={C.steelBlue} />
      <Cylinder args={[1.4, 1.4, 4.2, 18]} position={[-7, 2.3, 0]} rotation={[Math.PI / 2, 0, 0]} color={C.steel} />
      {[-4, 4].map((x) => (
        <Box key={x} args={[1.2, 4.6, 5.6]} position={[x, 1.8, 0]} color={C.concrete} />
      ))}
    </group>
  );
}

function MillingBallModel() {
  return (
    <group>
      <Box args={[14, 0.4, 11]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[11, 6.2, 8]} position={[-1, 3.4, -1]} color={C.steelBlue} />
      <Box args={[11.6, 0.6, 8.6]} position={[-1, 6.9, -1]} color={C.roof} />
      {[-5, 0].map((x) => (
        <Cylinder key={x} args={[2.1, 2.1, 7.2, 22]} position={[x, 3.2, 5]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      ))}
      <Cylinder args={[1.3, 1.3, 5, 18]} position={[6, 2.8, 3.5]} color={C.steel} />
    </group>
  );
}

function BallMillModel() {
  return (
    <group>
      <Box args={[12, 0.35, 8]} position={[0, 0.18, 0]} color={C.concreteDark} />
      <Cylinder args={[2.8, 2.8, 8.4, 26]} position={[0, 3.4, 0]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      {[-3.4, 0, 3.4].map((x) => (
        <Cylinder key={x} args={[2.9, 2.9, 0.24, 26]} position={[x, 3.4, 0]} rotation={[0, 0, Math.PI / 2]} color={C.orangeDark} />
      ))}
      <Box args={[3.6, 3.2, 3.4]} position={[-6, 1.8, 0]} color={C.steelBlue} />
      <Cylinder args={[1.1, 1.1, 3.6, 16]} position={[5.4, 2.2, 0]} rotation={[Math.PI / 2, 0, 0]} color={C.steel} />
      {[-2.8, 2.8].map((x) => (
        <Box key={x} args={[1.1, 3.5, 4.6]} position={[x, 1.4, 0]} color={C.concrete} />
      ))}
    </group>
  );
}

function FlotationModel() {
  return (
    <group>
      <Box args={[16, 0.4, 12]} position={[0, 0.2, 0]} color={C.concreteDark} />
      <Box args={[13, 7.6, 8]} position={[0, 4, -1.5]} color={C.steelBlue} />
      <Box args={[13.8, 0.7, 8.8]} position={[0, 8.2, -1.5]} color={C.roofRed} />
      {[-4.5, -1.5, 1.5, 4.5].map((x) => (
        <Box key={x} args={[2.2, 3.2, 2.8]} position={[x, 2, 5]} color={C.steel} />
      ))}
      {[-4.5, -1.5, 1.5, 4.5].map((x) => (
        <Cylinder key={`a${x}`} args={[0.25, 0.25, 3.2, 10]} position={[x, 4.8, 5]} color={C.steelDark} />
      ))}
      <Cylinder args={[1.5, 1.5, 4.4, 18]} position={[8, 2.4, 3]} color={C.white} />
    </group>
  );
}

function FlotationBankModel() {
  return (
    <group>
      <Box args={[14, 0.35, 7]} position={[0, 0.18, 0]} color={C.concreteDark} />
      {[-5, -2.5, 0, 2.5, 5].map((x) => (
        <group key={x}>
          <Box args={[2.15, 2.5, 4.2]} position={[x, 1.5, 0]} color={C.steel} />
          <Box args={[1.8, 0.2, 3.7]} position={[x, 2.82, 0]} color={C.water} roughness={0.2} metalness={0.3} />
          <Cylinder args={[0.18, 0.18, 2.4, 10]} position={[x, 3.9, 0]} color={C.steelDark} />
          <Cylinder args={[0.55, 0.55, 0.35, 12]} position={[x, 5.1, 0]} color={C.orange} />
        </group>
      ))}
      <Box args={[12, 0.35, 0.5]} position={[0, 5.4, 0]} color={C.steelDark} />
    </group>
  );
}

function ThickenerModel() {
  return (
    <group>
      <Box args={[15, 0.35, 13]} position={[0, 0.18, 0]} color={C.concreteDark} />
      <Cylinder args={[5.6, 5.8, 4.2, 34]} position={[-2.4, 2.3, 0]} color={C.steel} metalness={0.4} />
      <Cylinder args={[4.9, 4.9, 0.2, 34]} position={[-2.4, 4.5, 0]} color={C.water} roughness={0.2} metalness={0.3} />
      <Box args={[11, 0.25, 0.5]} position={[-2.4, 4.9, 0]} color={C.steelDark} />
      <Cylinder args={[0.35, 0.35, 5.8, 12]} position={[-2.4, 3.1, 0]} color={C.steelDark} />
      <Box args={[4, 4.4, 3.4]} position={[5.6, 2.4, 2.5]} color={C.steelBlue} />
      <Box args={[4.4, 0.4, 3.8]} position={[5.6, 4.8, 2.5]} color={C.roof} />
    </group>
  );
}

function ThickenerTankModel() {
  return (
    <group>
      <Cylinder args={[6, 6, 4.6, 36]} position={[0, 2.5, 0]} color={C.steel} metalness={0.4} />
      <Cylinder args={[5.2, 5.2, 0.22, 36]} position={[0, 4.9, 0]} color={C.water} roughness={0.2} metalness={0.3} />
      <Box args={[11.6, 0.24, 0.55]} position={[0, 5.3, 0]} color={C.steelDark} />
      <Cylinder args={[0.4, 0.4, 6, 12]} position={[0, 3.3, 0]} color={C.steelDark} />
      <Box args={[2.6, 2.6, 2.6]} position={[6.8, 1.5, 0]} color={C.steelBlue} />
      <Cylinder args={[0.5, 0.5, 1.5, 12]} position={[0, 6.6, 0]} color={C.orange} />
    </group>
  );
}

function FilterPressModel() {
  return (
    <group>
      <Box args={[13, 0.35, 10]} position={[0, 0.18, 0]} color={C.concreteDark} />
      <Box args={[10, 5.4, 6.5]} position={[-1, 3, 0]} color={C.steel} />
      <Box args={[10.6, 0.55, 7.1]} position={[-1, 6, 0]} color={C.roof} />
      {[-3.5, 0, 3.5].map((x) => (
        <Box key={x} args={[2.2, 3.2, 0.6]} position={[x, 2, 3.6]} color={C.orangeDark} />
      ))}
      <Cylinder args={[1.4, 1.4, 4.2, 18]} position={[6.2, 2.3, 2]} color={C.white} />
      <Cylinder args={[0.45, 0.45, 5.2, 10]} position={[6.2, 2.8, -3]} color={C.steelDark} />
    </group>
  );
}

function FilterPressUnitModel() {
  return (
    <group>
      <Box args={[11, 0.3, 6]} position={[0, 0.15, 0]} color={C.concreteDark} />
      <Box args={[2.6, 5, 4.6]} position={[-4.2, 2.7, 0]} color={C.steelBlue} />
      <Box args={[2.6, 5, 4.6]} position={[4.2, 2.7, 0]} color={C.steelBlue} />
      <Box args={[6.2, 0.55, 3.8]} position={[0, 4.9, 0]} color={C.orangeDark} />
      {[-1.8, -0.6, 0.6, 1.8].map((x) => (
        <Box key={x} args={[0.7, 3.5, 3.4]} position={[x, 2.1, 0]} color={C.steel} />
      ))}
      <Cylinder args={[0.65, 0.65, 3.6, 16]} position={[0, 2.1, 2.4]} rotation={[0, 0, Math.PI / 2]} color={C.steelDark} />
      <Box args={[1.5, 1.8, 1.8]} position={[5.8, 1.2, 0]} color={C.yellow} />
    </group>
  );
}

const MODEL_COMPONENTS: Record<string, ComponentType> = {
  open_pit: OpenPitModel,
  concentrator: ConcentratorModel,
  primary_crusher: PrimaryCrusherModel,
  stockpile: StockpileModel,
  waste_dump: WasteDumpModel,
  tailings: TailingsModel,
  warehouse: WarehouseModel,
  workshop: WorkshopModel,
  offices: OfficesModel,
  camp: CampModel,
  laboratory: LaboratoryModel,
  substation: SubstationModel,
  water_plant: WaterPlantModel,
  loadout: LoadoutModel,
  haul_truck: () => <HaulTruckModel />,
  electric_shovel: ElectricShovelModel,
  drill_rig: DrillRigModel,
  secondary_crusher: SecondaryCrusherModel,
  conveyor_belt: ConveyorBeltModel,
  milling_sag: MillingSagModel,
  sag_mill: SagMillModel,
  milling_ball: MillingBallModel,
  ball_mill: BallMillModel,
  flotation: FlotationModel,
  flotation_bank: FlotationBankModel,
  thickener: ThickenerModel,
  thickener_tank: ThickenerTankModel,
  filter_press: FilterPressModel,
  filter_press_unit: FilterPressUnitModel,
};

export function InstallationModel({ modelKey }: { modelKey: string }) {
  const Component = MODEL_COMPONENTS[modelKey];
  if (!Component) {
    return (
      <Box args={[4, 3, 4]} position={[0, 1.5, 0]} color={C.steel} />
    );
  }
  return <Component />;
}
