import { useState } from 'react';
import type { FlowRead, StageRead } from '../types';

const FLOW_COLORS: Record<string, string> = {
  material: '#FF5500',
  finanzas: '#FACC15',
  informacion: '#38BDF8',
};

const FLOW_LABELS: Record<string, string> = {
  all: 'Todos los flujos',
  material: 'Físico',
  finanzas: 'Financiero',
  informacion: 'Información',
};

interface ValueChainGraphProps {
  stages: StageRead[];
  flows: FlowRead[];
  selectedCode: string | null;
  onSelectStage: (code: string) => void;
}

export function ValueChainGraph({ stages, flows, selectedCode, onSelectStage }: ValueChainGraphProps) {
  const [filter, setFilter] = useState<'all' | 'material' | 'finanzas' | 'informacion'>('all');

  if (stages.length === 0) return null;

  const nodeW = 104;
  const nodeH = 54;
  const gapX = 28;
  const padX = 24;
  const centerY = 92;
  const totalW = padX * 2 + stages.length * nodeW + (stages.length - 1) * gapX;
  const totalH = 184;

  const positions = new Map<string, { x: number; y: number }>();
  stages.forEach((stage, idx) => {
    positions.set(stage.code, {
      x: padX + idx * (nodeW + gapX),
      y: centerY - nodeH / 2,
    });
  });

  const visibleFlows = filter === 'all' ? flows : flows.filter((f) => f.flow_type === filter);

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar flujos del grafo">
        {(['all', 'material', 'finanzas', 'informacion'] as const).map((key) => {
          const active = filter === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              aria-pressed={active}
              className={`rounded-sm border px-2 py-1 text-[0.68rem] transition ${
                active
                  ? 'border-brand bg-brand/15 text-brand-bright'
                  : 'border-ink-600 bg-ink-900 text-ink-300 hover:border-ink-400'
              }`}
            >
              {key !== 'all' && (
                <span
                  className="mr-1.5 inline-block h-2 w-2 rounded-full align-middle"
                  style={{ backgroundColor: FLOW_COLORS[key] }}
                  aria-hidden
                />
              )}
              {FLOW_LABELS[key]}
            </button>
          );
        })}
      </div>

      <div className="scroll-area overflow-x-auto rounded-sm border border-ink-700 bg-ink-950/60 p-2">
        <svg
          viewBox={`0 0 ${totalW} ${totalH}`}
          className="h-[184px] min-w-[960px] w-full"
          role="img"
          aria-label="Grafo interactivo de la cadena de valor minera"
        >
          <defs>
            {Object.entries(FLOW_COLORS).map(([type, color]) => (
              <marker
                key={type}
                id={`arrow-${type}`}
                markerWidth="6"
                markerHeight="6"
                refX="5"
                refY="3"
                orient="auto"
              >
                <path d="M0,0 L6,3 L0,6 Z" fill={color} />
              </marker>
            ))}
          </defs>

          {visibleFlows.map((flow, idx) => {
            const from = positions.get(flow.from_stage_code);
            const to = positions.get(flow.to_stage_code);
            if (!from || !to) return null;
            const x1 = from.x + nodeW;
            const x2 = to.x;
            const yOffset =
              flow.flow_type === 'material' ? -26 : flow.flow_type === 'finanzas' ? 0 : 26;
            const yStart = from.y + nodeH / 2 + yOffset * 0.35;
            const yEnd = to.y + nodeH / 2 + yOffset * 0.35;
            const ctrlY = centerY + yOffset * 1.45;
            const color = FLOW_COLORS[flow.flow_type] ?? '#8b98a2';
            const highlighted =
              selectedCode === flow.from_stage_code || selectedCode === flow.to_stage_code;
            return (
              <path
                key={`${flow.from_stage_code}-${flow.to_stage_code}-${flow.flow_type}-${idx}`}
                d={`M ${x1} ${yStart} Q ${(x1 + x2) / 2} ${ctrlY} ${x2} ${yEnd}`}
                fill="none"
                stroke={color}
                strokeWidth={highlighted ? 2.2 : 1.2}
                strokeOpacity={highlighted ? 0.95 : 0.45}
                markerEnd={`url(#arrow-${flow.flow_type})`}
              />
            );
          })}

          {stages.map((stage) => {
            const pos = positions.get(stage.code);
            if (!pos) return null;
            const isSelected = selectedCode === stage.code;
            return (
              <g
                key={stage.code}
                transform={`translate(${pos.x}, ${pos.y})`}
                onClick={() => onSelectStage(stage.code)}
                role="button"
                tabIndex={0}
                aria-label={`Etapa ${stage.sequence}: ${stage.name}`}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectStage(stage.code);
                  }
                }}
                style={{ cursor: 'pointer' }}
              >
                <rect
                  width={nodeW}
                  height={nodeH}
                  rx="4"
                  fill={isSelected ? 'rgba(255, 85, 0, 0.16)' : '#14191e'}
                  stroke={isSelected ? '#FF5500' : '#3a4650'}
                  strokeWidth={isSelected ? 2 : 1}
                />
                <text
                  x="8"
                  y="16"
                  fill={isSelected ? '#FF8040' : '#8b98a2'}
                  fontSize="10"
                  fontFamily="monospace"
                >
                  {String(stage.sequence).padStart(2, '0')} · {stage.code}
                </text>
                <text x="8" y="34" fill="#eef2f5" fontSize="10.5" fontWeight="600">
                  {stage.name.length > 15 ? `${stage.name.slice(0, 14)}…` : stage.name}
                </text>
                {stage.risks.length > 0 && (
                  <text x="8" y="47" fill="#fca5a5" fontSize="8.5">
                    {stage.risks.length} riesgo{stage.risks.length === 1 ? '' : 's'}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
