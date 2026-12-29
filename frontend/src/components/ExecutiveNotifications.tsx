import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { KpiRead } from '../types';
import { Panel } from './ui';

export function ExecutiveNotifications({
  alerts, unitCode, asOf,
}: {
  alerts: KpiRead[];
  unitCode: string;
  asOf: string;
}) {
  const storageKey = `mining360:notifications:${unitCode}:${asOf}`;
  const [read, setRead] = useState<string[]>(() => {
    try {
      const stored: unknown = JSON.parse(sessionStorage.getItem(storageKey) ?? '[]');
      return Array.isArray(stored) ? stored.filter((item): item is string => typeof item === 'string') : [];
    } catch {
      return [];
    }
  });
  const alertKey = (alert: KpiRead) => JSON.stringify([alert.code, alert.period_label, alert.status, alert.value]);
  const unread = alerts.filter((alert) => !read.includes(alertKey(alert))).length;

  function markRead(keys: string[]) {
    const next = [...new Set([...read, ...keys])];
    setRead(next);
    try {
      sessionStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      // El estado de lectura sigue disponible mientras la página esté abierta.
    }
  }

  return (
    <Panel title="Notificaciones del corte" subtitle={`${unread} sin leer · derivadas de las desviaciones ejecutivas`}>
      {alerts.length === 0 ? (
        <p className="p-4 text-xs text-ink-400">No hay notificaciones para este corte.</p>
      ) : (
        <div className="space-y-2 p-4">
          <button type="button" disabled={unread === 0} onClick={() => markRead(alerts.map(alertKey))}
            className="rounded-sm border border-ink-600 px-3 py-1.5 text-xs text-brand-bright disabled:opacity-40">
            Marcar todas como leídas
          </button>
          <ul className="divide-y divide-ink-800">
            {alerts.map((alert) => {
              const key = alertKey(alert);
              const isRead = read.includes(key);
              return (
                <li key={key} className="flex flex-wrap items-center gap-3 py-2 text-xs">
                  <span className={isRead ? 'text-ink-400' : 'text-brand-bright'}>{isRead ? 'Leída' : 'Sin leer'}</span>
                  <span className="flex-1 text-ink-100">{alert.name} · {alert.status_label}</span>
                  {alert.area_code && <Link className="text-brand-bright hover:underline" to={`/areas/${alert.area_code}`}>Ver área</Link>}
                  {!isRead && <button type="button" onClick={() => markRead([key])} className="text-brand-bright hover:underline">Marcar leída</button>}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </Panel>
  );
}
