import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { KpiCard } from './KpiCard';
import { makeKpi, noDataKpi } from '../test/fixtures';

vi.mock('./EChart', () => ({ EChart: () => null }));

describe('KpiCard', () => {
  it('muestra valor, meta, estado y dataset trazable de un KPI con dato', () => {
    render(<KpiCard kpi={makeKpi()} />);
    const card = screen.getByTestId('kpi-card-EXEC-PROD');
    expect(card).toBeInTheDocument();
    expect(screen.getByText('Producción procesada')).toBeInTheDocument();
    expect(screen.getByText('EXEC-PROD')).toBeInTheDocument();
    expect(screen.getByText('Desviación moderada')).toBeInTheDocument();
    expect(screen.getByText('Dato sintético de demostración')).toBeInTheDocument();
    expect(card.textContent).toContain('48');
    expect(card.textContent).toContain('96.5');
    expect(card.textContent).toContain('de cumplimiento');
  });

  it('muestra «Sin datos» y no inventa cumplimiento cuando value es null', () => {
    render(<KpiCard kpi={noDataKpi} />);
    const card = screen.getByTestId('kpi-card-EXEC-INV');
    expect(card.textContent).toContain('Sin datos');
    expect(card.textContent).toContain('Sin variación calculable');
    expect(card.textContent).toContain('Sin meta definida');
    // No debe mostrar un porcentaje de cumplimiento ni el badge de dataset.
    expect(card.textContent).not.toContain('%');
    expect(card.textContent).not.toContain('Dato sintético de demostración');
  });

  it('colorea el estado crítico y describe el motivo', () => {
    render(<KpiCard kpi={makeKpi({ status: 'critico', status_label: 'Desviación crítica', status_reason: 'Stock bajo mínimo.' })} />);
    expect(screen.getAllByText('Desviación crítica').length).toBeGreaterThan(0);
    expect(screen.getByText('Stock bajo mínimo.')).toBeInTheDocument();
  });
});
