import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import type { KpiRead } from '../types';
import { ExecutiveNotifications } from './ExecutiveNotifications';

const alert: KpiRead = {
  code: 'KPI-1', name: 'Producción', description: null, domain_code: 'OPS',
  domain_name: 'Operaciones', unit: 't/d', period_label: 'Dic 2026',
  value: 80, target_value: 100, assessment_mode: 'higher',
  status: 'alerta', status_label: 'Alerta', status_reason: 'Bajo meta',
  attainment_pct: 80, area_code: 'AREA-1', area_name: null, installation_code: null,
  dataset: null, is_executive: true, sort_order: 1,
};

function renderNotifications() {
  return render(<MemoryRouter><ExecutiveNotifications alerts={[alert]} unitCode="TEST" asOf="2026-12-31" /></MemoryRouter>);
}

describe('ExecutiveNotifications', () => {
  beforeEach(() => sessionStorage.clear());

  it('marca una notificación y conserva la lectura durante la sesión', () => {
    const view = renderNotifications();
    expect(screen.getByText(/1 sin leer/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Marcar leída' }));
    expect(screen.getByText(/0 sin leer/)).toBeInTheDocument();
    view.unmount();
    renderNotifications();
    expect(screen.getByText('Leída')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Marcar todas como leídas' })).toBeDisabled();
  });
});
