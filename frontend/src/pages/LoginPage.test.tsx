import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '../auth/AuthContext';
import { LoginPage } from './LoginPage';

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/login']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<div>Centro de Control de Prueba</div>} />
          <Route path="/areas" element={<div>Inventario de Prueba</div>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  );
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('LoginPage', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('renderiza el formulario con cuenta demo precargada y cuentas clicables', async () => {
    renderLogin();
    expect(screen.getByRole('heading', { name: /Iniciar sesión/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/Correo corporativo/i)).toHaveValue('ejecutivo@mining360.demo');
    expect(screen.getByRole('button', { name: /Ingresar a MINING 360/i })).toBeEnabled();

    await userEvent.click(screen.getByRole('button', { name: /Analista/i }));
    expect(screen.getByLabelText(/Correo corporativo/i)).toHaveValue('analista@mining360.demo');
  });

  it('muestra el error del API cuando las credenciales son inválidas', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: 'Credenciales inválidas.' }, 401));
    vi.stubGlobal('fetch', fetchMock);
    renderLogin();

    await userEvent.click(screen.getByRole('button', { name: /Ingresar a MINING 360/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Credenciales inválidas.');
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/v1/auth/login');
  });

  it('inicia sesión, guarda el token y navega al centro de control', async () => {
    const user = {
      id: 'u-1',
      email: 'ejecutivo@mining360.demo',
      full_name: 'Dirección Ejecutiva',
      role: 'ejecutivo',
      role_label: 'Dirección Ejecutiva',
      permissions: [
        'executive:read',
        'areas:read',
        'digital_twin:read',
        'processes:read',
        'governance:read',
        'search:read',
      ],
    };
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      if (input.endsWith('/auth/me')) {
        return Promise.resolve(jsonResponse(user));
      }
      return Promise.resolve(
        jsonResponse({
          access_token: 'jwt-de-prueba',
          token_type: 'bearer',
          expires_in_minutes: 480,
          user,
        }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);
    renderLogin();

    await userEvent.click(screen.getByRole('button', { name: /Ingresar a MINING 360/i }));
    await waitFor(() => expect(screen.getByText('Centro de Control de Prueba')).toBeInTheDocument());
    expect(localStorage.getItem('mining360.token')).toBe('jwt-de-prueba');
    expect(JSON.parse(localStorage.getItem('mining360.user') ?? '{}')).toMatchObject({ email: user.email });
  });

  it('lleva al rol Operaciones a su sección permitida y no al centro ejecutivo', async () => {
    const user = {
      id: 'u-2',
      email: 'operaciones@mining360.demo',
      full_name: 'Operaciones Mina',
      role: 'operaciones',
      role_label: 'Operaciones',
      permissions: ['areas:read', 'digital_twin:read', 'processes:read', 'search:read'],
    };
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      if (input.endsWith('/auth/me')) return Promise.resolve(jsonResponse(user));
      return Promise.resolve(
        jsonResponse({
          access_token: 'jwt-ops',
          token_type: 'bearer',
          expires_in_minutes: 480,
          user,
        }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);
    renderLogin();

    await userEvent.click(screen.getByRole('button', { name: /Operaciones/i }));
    await userEvent.click(screen.getByRole('button', { name: /Ingresar a MINING 360/i }));
    expect(await screen.findByText('Inventario de Prueba')).toBeInTheDocument();
    expect(screen.queryByText('Centro de Control de Prueba')).not.toBeInTheDocument();
  });

  it('valida campos vacíos sin llamar al API', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    renderLogin();
    await userEvent.clear(screen.getByLabelText(/Correo corporativo/i));
    await userEvent.click(screen.getByRole('button', { name: /Ingresar a MINING 360/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Ingresa tu correo y contraseña.');
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
