import type { InstallationSummary } from '../types';

export function MiningMap({ installations, selectedCode, onSelect }: {
  installations: InstallationSummary[];
  selectedCode: string | null;
  onSelect: (code: string) => void;
}) {
  const points = installations.map((item) => ({
    item,
    x: item.local_x - item.local_z,
    y: (item.local_x + item.local_z) * 0.48,
  }));
  const minX = Math.min(...points.map((p) => p.x), -1);
  const maxX = Math.max(...points.map((p) => p.x), 1);
  const minY = Math.min(...points.map((p) => p.y), -1);
  const maxY = Math.max(...points.map((p) => p.y), 1);
  const scale = Math.min(680 / (maxX - minX), 310 / (maxY - minY));
  return (
    <div className="flex h-full w-full flex-col bg-[#101b21]">
      <svg viewBox="0 0 800 420" className="min-h-0 flex-1" aria-label="Mapa isométrico de instalaciones">
        <defs>
          <pattern id="mine-grid" width="40" height="24" patternUnits="userSpaceOnUse">
            <path d="M0 12 L20 0 L40 12 L20 24 Z" fill="none" stroke="#29404a" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="800" height="420" fill="url(#mine-grid)" />
        {points.sort((a, b) => a.y - b.y).map(({ item, x, y }) => {
          const px = 400 + (x - (minX + maxX) / 2) * scale;
          const py = 210 + (y - (minY + maxY) / 2) * scale;
          return (
            <g key={item.code} transform={`translate(${px} ${py})`} role="button" tabIndex={0}
              aria-label={item.name} onClick={() => onSelect(item.code)}
              onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect(item.code); } }}
              className="cursor-pointer">
              <path d="M-13 0 L0 -7 L13 0 L0 7 Z" fill={selectedCode === item.code ? '#ff5500' : '#54a4b7'} stroke="#bce5eb" />
              <path d="M-13 0 V7 L0 14 V7 Z" fill="#285461" />
              <path d="M0 7 L13 0 V7 L0 14 Z" fill="#183c47" />
              <title>{item.name} · {item.code}</title>
              {selectedCode === item.code && <text y="-12" textAnchor="middle" fill="white" fontSize="11">{item.name}</text>}
            </g>
          );
        })}
      </svg>
      <p className="px-3 py-2 text-xs text-ink-300">Mapa isométrico · selecciona una instalación para ver su ficha</p>
    </div>
  );
}
