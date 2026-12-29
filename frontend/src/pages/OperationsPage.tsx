import { useMemo, useState, type ReactNode } from 'react';
import type { EChartsOption } from 'echarts';
import {
  Activity,
  BadgeCheck,
  ClipboardList,
  Database,
  Factory,
  HardHat,
  Leaf,
  PackageCheck,
  ShieldAlert,
  TrendingUp,
  Users,
  Wrench,
} from 'lucide-react';
import { useApi } from '../hooks/useApi';
import type { OperationsOverview, OperationsSeriesResponse } from '../types';
import {
  formatCurrencyUsd,
  formatDate,
  formatDecimal,
  formatNumber,
  formatPercent,
} from '../lib/format';
import { EChart } from '../components/EChart';
import {
  DataBannerStrip,
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  StatTile,
} from '../components/ui';

const TABS = [
  { id: 'resumen', label: 'Resumen' },
  { id: 'mantenimiento', label: 'Mantenimiento' },
  { id: 'logistica', label: 'Logística' },
  { id: 'comercial', label: 'Comercial' },
  { id: 'hse', label: 'HSE y Ambiente' },
  { id: 'rrhh', label: 'RRHH' },
  { id: 'proyectos', label: 'Proyectos' },
  { id: 'gobernanza', label: 'Importaciones' },
] as const;

type TabId = (typeof TABS)[number]['id'];

const KPI_OPTIONS = [
  { code: 'EXEC-PROD', label: 'Producción procesada (t/d)' },
  { code: 'KPI-PLA-REC', label: 'Recuperación de cobre (%)' },
  { code: 'KPI-PLA-ENER', label: 'Consumo específico de energía (kWh/t)' },
  { code: 'KPI-PLA-AGUA', label: 'Consumo específico de agua (m³/t)' },
  { code: 'EXEC-OPEX', label: 'Costo operativo unitario (USD/lb Cu)' },
  { code: 'KPI-MIN-MOV', label: 'Movimiento mina (t/d)' },
];

const WORK_TYPE_LABELS: Record<string, string> = {
  preventivo: 'Preventivo',
  correctivo: 'Correctivo',
  inspeccion: 'Inspección',
};

const STATUS_LABELS: Record<string, string> = {
  abierta: 'Abierta',
  programada: 'Programada',
  en_ejecucion: 'En ejecución',
  cerrada: 'Cerrada',
  vencida: 'Vencida',
  emitida: 'Emitida',
  aprobada: 'Aprobada',
  recibida: 'Recibida',
  recibida_parcial: 'Recibida parcial',
  programado: 'Programado',
  en_transito: 'En tránsito',
  entregado: 'Entregado',
  retrasado: 'Retrasado',
  facturada: 'Facturada',
  pagada: 'Pagada',
  cumplida: 'Cumplida',
};

function labelStatus(value: string): string {
  return STATUS_LABELS[value] ?? value;
}

function TableShell({ headers, children }: { headers: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-xs">
        <thead>
          <tr className="border-b border-ink-700 text-[0.65rem] uppercase tracking-wider text-ink-400">
            {headers.map((header) => (
              <th key={header} className="whitespace-nowrap px-3 py-2 font-medium">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-800 text-ink-200">{children}</tbody>
      </table>
    </div>
  );
}

function EmptyBlock() {
  return <EmptyState message="Sin datos" hint="No existe información registrada para esta sección." />;
}

function ResumenTab({
  data,
  kpiCode,
  onKpiChange,
  seriesData,
  seriesLoading,
  seriesError,
}: {
  data: OperationsOverview;
  kpiCode: string;
  onKpiChange: (value: string) => void;
  seriesData: OperationsSeriesResponse | null;
  seriesLoading: boolean;
  seriesError: string | null;
}) {
  const series = seriesData?.series?.[0] ?? null;
  const chartOption = useMemo<EChartsOption>(() => {
    const points = series?.points ?? [];
    return {
      backgroundColor: 'transparent',
      grid: { left: 52, right: 24, top: 32, bottom: 36 },
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: points.map((point) => point.period_label.split(' · ')[0]),
        axisLabel: { color: '#9ca7af', fontSize: 10 },
        axisLine: { lineStyle: { color: '#2a3640' } },
      },
      yAxis: {
        type: 'value',
        scale: true,
        axisLabel: { color: '#9ca7af', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } },
      },
      series: [
        {
          name: series?.name ?? kpiCode,
          type: 'line',
          smooth: true,
          symbolSize: 5,
          data: points.map((point) => point.value),
          lineStyle: { color: '#FF5500', width: 2.5 },
          itemStyle: { color: '#FF5500' },
          areaStyle: { color: 'rgba(255,85,0,0.12)' },
          markLine: series?.target_value
            ? {
                symbol: 'none',
                label: { color: '#9ca7af', fontSize: 10 },
                lineStyle: { color: '#F59E0B', type: 'dashed' },
                data: [{ name: 'Meta', yAxis: series.target_value }],
              }
            : undefined,
        },
      ],
    };
  }, [series, kpiCode]);

  return (
    <div className="space-y-4">
      <Panel
        title={`Tendencia 12 meses · ${series?.name ?? kpiCode}`}
        subtitle="Serie mensual sintética trazable; la meta se muestra como línea discontinua."
        actions={
          <select
            aria-label="Indicador de tendencia"
            value={kpiCode}
            onChange={(event) => onKpiChange(event.target.value)}
            className="rounded-sm border border-ink-600 bg-ink-900 px-2 py-1 text-xs text-ink-100"
          >
            {KPI_OPTIONS.map((option) => (
              <option key={option.code} value={option.code}>
                {option.label}
              </option>
            ))}
          </select>
        }
      >
        {seriesLoading ? (
          <LoadingState label="Cargando serie mensual…" />
        ) : seriesError ? (
          <ErrorState message={seriesError} />
        ) : !series || series.points.length === 0 ? (
          <EmptyBlock />
        ) : (
          <EChart option={chartOption} height={300} ariaLabel={`Tendencia de ${series.name}`} />
        )}
      </Panel>

      <Panel
        title="Cadena operativa mensual"
        subtitle="Tajo → planta → recuperación → concentrado → energía/agua → costo unitario."
      >
        <TableShell
          headers={[
            'Mes',
            'Días',
            'Movimiento mina (t)',
            'Procesado (t)',
            'Prod. (t/d)',
            'Ley (% Cu)',
            'Recuperación',
            'Concentrado (t)',
            'Energía (kWh/t)',
            'Agua (m³/t)',
            'Costo (USD/lb)',
          ]}
        >
          {data.monthly_production.map((row) => (
            <tr key={row.month}>
              <td className="whitespace-nowrap px-3 py-2 font-medium text-ink-100">{row.label}</td>
              <td className="px-3 py-2">{row.days}</td>
              <td className="px-3 py-2">{formatNumber(row.mined_tonnes, 0)}</td>
              <td className="px-3 py-2">{formatNumber(row.processed_tonnes, 0)}</td>
              <td className="px-3 py-2">{formatNumber(row.processed_tpd, 0)}</td>
              <td className="px-3 py-2">{formatDecimal(row.head_grade_pct, 2)}</td>
              <td className="px-3 py-2">{formatPercent(row.recovery_pct)}</td>
              <td className="px-3 py-2">{formatNumber(row.concentrate_tonnes, 0)}</td>
              <td className="px-3 py-2">{formatDecimal(row.energy_kwh_per_t, 2)}</td>
              <td className="px-3 py-2">{formatDecimal(row.water_m3_per_t, 2)}</td>
              <td className="px-3 py-2">{formatDecimal(row.unit_cost_usd_lb, 2)}</td>
            </tr>
          ))}
        </TableShell>
      </Panel>
    </div>
  );
}

function MantenimientoTab({ data }: { data: OperationsOverview }) {
  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <StatTile label="Órdenes totales" value={data.summary.work_orders_total} icon={<Wrench className="h-4 w-4" />} />
        <StatTile label="Abiertas / en curso" value={data.summary.work_orders_open} accent="#F59E0B" icon={<ClipboardList className="h-4 w-4" />} />
        <StatTile label="Vencidas" value={data.summary.work_orders_overdue} accent="#EF4444" icon={<ShieldAlert className="h-4 w-4" />} />
      </div>
      <Panel title="Órdenes de trabajo" subtitle="Preventivo, correctivo e inspección en activos críticos.">
        {data.work_orders.items.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Activo', 'Área', 'Título', 'Tipo', 'Prioridad', 'Estado', 'Programada', 'Costo (USD)']}>
            {data.work_orders.items.map((order) => (
              <tr key={order.code}>
                <td className="whitespace-nowrap px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{order.code}</td>
                <td className="px-3 py-2">
                  <span className="font-medium text-ink-100">{order.asset_code ?? 'Sin activo'}</span>
                  <span className="block text-[0.68rem] text-ink-400">{order.asset_name}</span>
                </td>
                <td className="px-3 py-2">{order.area_code ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{order.title}</td>
                <td className="px-3 py-2">{WORK_TYPE_LABELS[order.work_type] ?? order.work_type}</td>
                <td className="px-3 py-2 capitalize">{order.priority}</td>
                <td className="px-3 py-2">{labelStatus(order.status)}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(order.scheduled_date)}</td>
                <td className="px-3 py-2">{formatCurrencyUsd(order.cost_usd)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
    </div>
  );
}

function LogisticaTab({ data }: { data: OperationsOverview }) {
  return (
    <div className="space-y-4">
      <Panel title="Proveedores" subtitle={`${data.supply.suppliers.length} proveedores sintéticos evaluados.`}>
        {data.supply.suppliers.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Proveedor', 'Categoría', 'País', 'Evaluación', 'Crítico', 'Estado']}>
            {data.supply.suppliers.map((supplier) => (
              <tr key={supplier.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{supplier.code}</td>
                <td className="px-3 py-2 font-medium text-ink-100">{supplier.name}</td>
                <td className="px-3 py-2">{supplier.category}</td>
                <td className="px-3 py-2">{supplier.country}</td>
                <td className="px-3 py-2">{formatDecimal(supplier.rating, 2)} / 5</td>
                <td className="px-3 py-2">{supplier.is_critical ? 'Sí' : 'No'}</td>
                <td className="px-3 py-2 capitalize">{supplier.status}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
      <Panel title="Órdenes de compra" subtitle={`Compromiso total: ${formatCurrencyUsd(data.summary.purchase_orders_committed_usd)}`}>
        {data.supply.purchase_orders.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Proveedor', 'Área', 'Descripción', 'Monto (USD)', 'Emisión', 'Entrega esperada', 'Estado']}>
            {data.supply.purchase_orders.map((order) => (
              <tr key={order.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{order.code}</td>
                <td className="px-3 py-2">{order.supplier_name ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{order.area_code ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{order.description}</td>
                <td className="px-3 py-2">{formatCurrencyUsd(order.total_amount)}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(order.issue_date)}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(order.expected_date)}</td>
                <td className="px-3 py-2">{labelStatus(order.status)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
    </div>
  );
}

function ComercialTab({ data }: { data: OperationsOverview }) {
  return (
    <div className="space-y-4">
      <Panel title="Despachos de concentrado" subtitle={`${data.summary.shipments_delivered} entregados de ${data.summary.shipments_total} despachos.`}>
        {data.commercial.shipments.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Cliente', 'Toneladas secas', 'Ley Cu (%)', 'Puerto destino', 'Salida', 'Estado']}>
            {data.commercial.shipments.map((shipment) => (
              <tr key={shipment.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{shipment.code}</td>
                <td className="px-3 py-2 font-medium text-ink-100">{shipment.customer_name ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{formatNumber(shipment.quantity_dry_tonnes, 0)}</td>
                <td className="px-3 py-2">{formatDecimal(shipment.copper_grade_pct, 2)}</td>
                <td className="px-3 py-2">{shipment.destination_port}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(shipment.departure_date)}</td>
                <td className="px-3 py-2">{labelStatus(shipment.status)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
      <Panel title="Ventas" subtitle={`Ingresos sintéticos 12 meses: ${formatCurrencyUsd(data.summary.sales_revenue_usd)}`}>
        {data.commercial.sales.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Factura', 'Cliente', 'Despacho', 'Fecha', 'Toneladas', 'Precio (USD/t)', 'Ingreso (USD)', 'Estado']}>
            {data.commercial.sales.map((sale) => (
              <tr key={sale.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{sale.code}</td>
                <td className="px-3 py-2">{sale.customer_code ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{sale.shipment_code ?? 'Sin datos'}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(sale.sale_date)}</td>
                <td className="px-3 py-2">{formatNumber(sale.quantity_tonnes, 0)}</td>
                <td className="px-3 py-2">{formatCurrencyUsd(sale.price_usd_per_tonne)}</td>
                <td className="px-3 py-2">{formatCurrencyUsd(sale.revenue_usd)}</td>
                <td className="px-3 py-2">{labelStatus(sale.status)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
    </div>
  );
}

function HseTab({ data }: { data: OperationsOverview }) {
  const resourcesByPeriod = useMemo(() => {
    const grouped = new Map<string, typeof data.hse.resource_consumption>();
    for (const item of data.hse.resource_consumption) {
      const key = item.period_label;
      if (!grouped.has(key)) grouped.set(key, []);
      grouped.get(key)!.push(item);
    }
    return Array.from(grouped.entries()).slice(-6);
  }, [data.hse.resource_consumption]);

  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <StatTile label="Monitoreos ambientales" value={data.summary.environmental_records} icon={<Leaf className="h-4 w-4" />} />
        <StatTile label="No conformidades" value={data.summary.environmental_non_compliant} accent="#EF4444" icon={<ShieldAlert className="h-4 w-4" />} />
        <StatTile label="Acciones SSOMA abiertas" value={data.summary.safety_actions_open} accent="#F59E0B" icon={<BadgeCheck className="h-4 w-4" />} />
      </div>
      <Panel title="Monitoreo ambiental" subtitle="Últimos 12 registros de agua superficial, calidad de aire y ruido.">
        {data.hse.monitoring.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Estación', 'Tipo', 'Fecha', 'Parámetro', 'Valor', 'Límite', 'Cumplimiento']}>
            {data.hse.monitoring.slice(0, 12).map((item) => (
              <tr key={item.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{item.code}</td>
                <td className="px-3 py-2">{item.station_name}</td>
                <td className="px-3 py-2 capitalize">{item.station_type}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(item.monitoring_date)}</td>
                <td className="px-3 py-2">{item.parameter}</td>
                <td className="px-3 py-2">{formatDecimal(item.value, 2)} {item.unit}</td>
                <td className="px-3 py-2">{item.regulatory_limit !== null ? formatDecimal(item.regulatory_limit, 2) : 'Sin límite'}</td>
                <td className={`px-3 py-2 capitalize ${item.compliance === 'no_cumple' ? 'text-red-400' : 'text-emerald-400'}`}>
                  {item.compliance === 'no_cumple' ? 'No cumple' : 'Cumple'}
                </td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
      <Panel title="Consumo de recursos" subtitle="Últimos 6 meses: energía, agua, diésel, residuos y emisiones.">
        {resourcesByPeriod.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Periodo', 'Energía (kWh)', 'Agua (m³)', 'Diésel (L)', 'Residuos (t)', 'Emisiones (tCO₂e)']}>
            {resourcesByPeriod.map(([period, items]) => {
              const find = (type: string) => items.find((item) => item.resource_type === type)?.quantity ?? null;
              return (
                <tr key={period}>
                  <td className="whitespace-nowrap px-3 py-2 font-medium text-ink-100">{period}</td>
                  <td className="px-3 py-2">{formatNumber(find('energia'), 0)}</td>
                  <td className="px-3 py-2">{formatNumber(find('agua'), 0)}</td>
                  <td className="px-3 py-2">{formatNumber(find('combustible'), 0)}</td>
                  <td className="px-3 py-2">{formatNumber(find('residuos'), 0)}</td>
                  <td className="px-3 py-2">{formatNumber(find('emisiones'), 0)}</td>
                </tr>
              );
            })}
          </TableShell>
        )}
      </Panel>
      <Panel title="Acciones de seguridad y salud" subtitle="Capacitaciones, inspecciones, acciones correctivas y simulacros.">
        {data.hse.safety_actions.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Área', 'Acción', 'Tipo', 'Responsable', 'Vencimiento', 'Avance', 'Estado']}>
            {data.hse.safety_actions.map((action) => (
              <tr key={action.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{action.code}</td>
                <td className="px-3 py-2">{action.area_code ?? 'Sin datos'}</td>
                <td className="px-3 py-2">{action.title}</td>
                <td className="px-3 py-2 capitalize">{action.action_type.replace('_', ' ')}</td>
                <td className="px-3 py-2">{action.owner_name}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(action.due_date)}</td>
                <td className="px-3 py-2">{formatPercent(action.completion_pct, 0)}</td>
                <td className="px-3 py-2">{labelStatus(action.status)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
    </div>
  );
}

function RrhhTab({ data }: { data: OperationsOverview }) {
  return (
    <div className="space-y-4">
      <Panel title="Headcount por gerencia" subtitle={`Último corte: ${data.hr.latest_period_label ?? 'Sin datos'}.`}>
        {data.hr.latest_headcount.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Gerencia', 'Headcount', 'Activos', 'Ausentismo', 'Horas extra']}>
            {data.hr.latest_headcount.map((item) => (
              <tr key={item.gerencia_code}>
                <td className="px-3 py-2 font-medium text-ink-100">{item.gerencia_name}</td>
                <td className="px-3 py-2">{item.headcount}</td>
                <td className="px-3 py-2">{item.active_headcount}</td>
                <td className="px-3 py-2">{formatPercent(item.absenteeism_pct)}</td>
                <td className="px-3 py-2">{formatNumber(item.overtime_hours, 1)}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
      <Panel title="Capacitaciones" subtitle={`${data.summary.trainings_total} programas registrados en el año.`}>
        {data.hr.trainings.length === 0 ? (
          <EmptyBlock />
        ) : (
          <TableShell headers={['Código', 'Capacitación', 'Tipo', 'Gerencia', 'Inicio', 'Horas', 'Participantes', 'Cumplimiento', 'Estado']}>
            {data.hr.trainings.map((training) => (
              <tr key={training.code}>
                <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{training.code}</td>
                <td className="px-3 py-2 font-medium text-ink-100">{training.title}</td>
                <td className="px-3 py-2 capitalize">{training.training_type}</td>
                <td className="px-3 py-2">{training.gerencia_name}</td>
                <td className="whitespace-nowrap px-3 py-2">{formatDate(training.start_date)}</td>
                <td className="px-3 py-2">{training.hours}</td>
                <td className="px-3 py-2">{training.participants}</td>
                <td className="px-3 py-2">{formatPercent(training.completion_pct)}</td>
                <td className="px-3 py-2 capitalize">{training.status}</td>
              </tr>
            ))}
          </TableShell>
        )}
      </Panel>
    </div>
  );
}

function ProyectosTab({ data }: { data: OperationsOverview }) {
  return (
    <Panel title="Hitos de proyectos" subtitle="Avance de hitos CAPEX vinculados al portafolio de proyectos.">
      {data.projects.milestones.length === 0 ? (
        <EmptyBlock />
      ) : (
        <TableShell headers={['Hito', 'Proyecto', 'Nombre', 'Vencimiento', 'Peso plan', 'Avance', 'Estado', 'Responsable']}>
          {data.projects.milestones.map((milestone) => (
            <tr key={milestone.code}>
              <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{milestone.code}</td>
              <td className="px-3 py-2">{milestone.project_code ?? 'Sin datos'}</td>
              <td className="px-3 py-2 font-medium text-ink-100">{milestone.name}</td>
              <td className="whitespace-nowrap px-3 py-2">{formatDate(milestone.due_date)}</td>
              <td className="px-3 py-2">{formatPercent(milestone.planned_weight_pct, 0)}</td>
              <td className="px-3 py-2">{formatPercent(milestone.completion_pct, 0)}</td>
              <td className={`px-3 py-2 capitalize ${milestone.status === 'retrasado' ? 'text-red-400' : ''}`}>
                {labelStatus(milestone.status)}
              </td>
              <td className="px-3 py-2">{milestone.owner_role ?? 'Sin datos'}</td>
            </tr>
          ))}
        </TableShell>
      )}
    </Panel>
  );
}

function GobernanzaTab({ data }: { data: OperationsOverview }) {
  return (
    <Panel
      title="Historial de importaciones"
      subtitle={`${data.summary.import_rows_loaded} filas cargadas · ${data.summary.import_rows_duplicated} duplicadas · ${data.summary.import_rows_rejected} rechazadas.`}
    >
      {data.governance.import_jobs.length === 0 ? (
        <EmptyBlock />
      ) : (
        <TableShell headers={['Código', 'Origen', 'Dataset', 'Archivo', 'Estado', 'Total', 'Cargadas', 'Duplicadas', 'Rechazadas', 'Inicio']}>
          {data.governance.import_jobs.map((job) => (
            <tr key={job.code}>
              <td className="px-3 py-2 font-mono text-[0.7rem] text-brand-bright">{job.code}</td>
              <td className="px-3 py-2">{job.source_system}</td>
              <td className="px-3 py-2 font-mono text-[0.7rem]">{job.dataset_code ?? 'Sin datos'}</td>
              <td className="px-3 py-2">{job.file_name}</td>
              <td className="px-3 py-2 capitalize">{job.status.replaceAll('_', ' ')}</td>
              <td className="px-3 py-2">{job.rows_total}</td>
              <td className="px-3 py-2">{job.rows_loaded}</td>
              <td className="px-3 py-2">{job.rows_duplicated}</td>
              <td className="px-3 py-2">{job.rows_rejected}</td>
              <td className="whitespace-nowrap px-3 py-2">{formatDate(job.started_at)}</td>
            </tr>
          ))}
        </TableShell>
      )}
    </Panel>
  );
}

export function OperationsPage() {
  const overview = useApi<OperationsOverview>('/operations/overview');
  const [kpiCode, setKpiCode] = useState('EXEC-PROD');
  const series = useApi<OperationsSeriesResponse>(
    `/operations/series?kpi_codes=${encodeURIComponent(kpiCode)}&months=12`,
  );
  const [tab, setTab] = useState<TabId>('resumen');

  if (overview.loading) {
    return <LoadingState label="Cargando datos operativos de 12 meses…" />;
  }
  if (overview.error || !overview.data) {
    return <ErrorState message={overview.error ?? 'No se pudo cargar la información operativa.'} onRetry={overview.reload} />;
  }
  const data = overview.data;
  const summary = data.summary;

  return (
    <div className="space-y-5">
      <header className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="eyebrow">MINERA ANDES 360 · {data.unit_code}</p>
          <h1 className="headline mt-1 text-3xl text-white">Datos Operativos</h1>
          <p className="mt-1 text-sm text-ink-300">
            Historia coherente de 12 meses al corte {formatDate(data.as_of)} · {data.unit_name}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs text-ink-300">
          <span className="inline-flex items-center gap-1.5 rounded-sm border border-ink-700 bg-ink-900 px-2.5 py-1">
            <Factory className="h-3.5 w-3.5 text-brand" aria-hidden />
            {summary.production_days} días de operación
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-sm border border-ink-700 bg-ink-900 px-2.5 py-1">
            <Database className="h-3.5 w-3.5 text-brand" aria-hidden />
            dataset sintético trazable
          </span>
        </div>
      </header>

      <DataBannerStrip label="Datos sintéticos de demostración" message={data.banner} />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label="Producción procesada (dic)"
          value={`${formatNumber(summary.latest_processed_tpd, 0)} t/d`}
          hint={`Recuperación ${formatPercent(summary.latest_recovery_pct)} · costo ${formatDecimal(summary.latest_unit_cost_usd_lb, 2)} USD/lb`}
          icon={<Factory className="h-4 w-4" />}
        />
        <StatTile
          label="Procesado 12 meses"
          value={`${formatNumber(summary.total_processed_tonnes / 1_000_000, 2)} Mt`}
          hint={`${formatNumber(summary.total_mined_tonnes / 1_000_000, 2)} Mt movidas · ${formatNumber(summary.total_concentrate_tonnes, 0)} t concentrado`}
          icon={<TrendingUp className="h-4 w-4" />}
        />
        <StatTile
          label="Mantenimiento"
          value={`${summary.work_orders_open} abiertas`}
          hint={`${summary.work_orders_total} órdenes totales · ${summary.work_orders_overdue} vencidas`}
          accent="#F59E0B"
          icon={<Wrench className="h-4 w-4" />}
        />
        <StatTile
          label="Ingresos por ventas"
          value={formatCurrencyUsd(summary.sales_revenue_usd, true)}
          hint={`${summary.shipments_delivered}/${summary.shipments_total} despachos entregados`}
          icon={<PackageCheck className="h-4 w-4" />}
        />
        <StatTile
          label="HSE y ambiente"
          value={`${summary.environmental_non_compliant} no conformes`}
          hint={`${summary.environmental_records} monitoreos · ${summary.safety_actions_open} acciones SSOMA abiertas`}
          accent={summary.environmental_non_compliant > 0 ? '#EF4444' : '#22C55E'}
          icon={<Leaf className="h-4 w-4" />}
        />
        <StatTile
          label="Personal activo"
          value={formatNumber(summary.latest_active_headcount, 0)}
          hint={`Headcount ${summary.latest_headcount} · ${summary.trainings_total} capacitaciones`}
          icon={<Users className="h-4 w-4" />}
        />
        <StatTile
          label="Proyectos"
          value={`${summary.milestones_completed}/${summary.milestones_total} hitos`}
          hint={`${summary.milestones_overdue} hito retrasado`}
          accent={summary.milestones_overdue > 0 ? '#F59E0B' : '#FF5500'}
          icon={<Activity className="h-4 w-4" />}
        />
        <StatTile
          label="Importaciones"
          value={formatNumber(summary.import_rows_loaded, 0)}
          hint={`${summary.import_jobs_total} cargas · ${summary.import_rows_rejected} filas rechazadas`}
          icon={<HardHat className="h-4 w-4" />}
        />
      </div>

      <div className="flex flex-wrap gap-1.5 border-b border-ink-700 pb-2" role="tablist" aria-label="Bloques de datos operativos">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            onClick={() => setTab(item.id)}
            className={`rounded-sm border px-3 py-1.5 text-xs font-medium transition ${
              tab === item.id
                ? 'border-brand bg-brand/15 text-white'
                : 'border-ink-700 bg-ink-900/60 text-ink-300 hover:border-ink-500 hover:text-ink-100'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === 'resumen' && (
        <ResumenTab
          data={data}
          kpiCode={kpiCode}
          onKpiChange={setKpiCode}
          seriesData={series.data}
          seriesLoading={series.loading}
          seriesError={series.error}
        />
      )}
      {tab === 'mantenimiento' && <MantenimientoTab data={data} />}
      {tab === 'logistica' && <LogisticaTab data={data} />}
      {tab === 'comercial' && <ComercialTab data={data} />}
      {tab === 'hse' && <HseTab data={data} />}
      {tab === 'rrhh' && <RrhhTab data={data} />}
      {tab === 'proyectos' && <ProyectosTab data={data} />}
      {tab === 'gobernanza' && <GobernanzaTab data={data} />}
    </div>
  );
}
