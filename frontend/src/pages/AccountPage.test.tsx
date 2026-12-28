import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../auth/AuthContext';
import { AccountPage } from './AccountPage';
import { LoginPage } from './LoginPage';

const USER = {
  id: 'u-ops',
  email: 'operaciones@mining360.demo',
  full_name: 'Operaciones Mina',
  role: 'operaciones',
  role_label: 'Operaciones',
  permissions: ['areas:read', 'digital_twin:read', 'processes:read', 'search:read'],
};

function json(body: unknown): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }),
  );
}

describe('AccountPage', () => {
  beforeEach(() => {
    localStorage.setItem('mining360.token', 'tok-ops');
    localStorage.setItem('mining360.user', JSON.stringify(USER));
  });

  afterEach(() => {
    localStorage.clear();
    vi.unstubAllGlobals();
  });

  it('valida la confirmación y, al cambiar la contraseña, vuelve al login con aviso y sin sesión', async () => {
    const calls: Array<{ url: string; method: string; body: unknown }> = [];
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string, init?: RequestInit) => {
        const url = String(input);
        const method = init?.method ?? 'GET';
        const body = init?.body ? JSON.parse(String(init.body)) : undefined;
        calls.push({ url, method, body });
        if (url.endsWith('/auth/me')) return json(USER);
        if (url.endsWith('/users/me/password') && method === 'POST') {
          return json({ status: 'password_updated' });
        }
        if (url.endsWith('/auth/logout')) return json({ status: 'signed_out' });
        return Promise.resolve(
          new Response(JSON.stringify({ detail: 'No encontrado.' }), {
            status: 404,
            headers: { 'Content-Type': 'application/json' },
          }),
        );
      }),
    );

    render(
      <MemoryRouter initialEntries={['/account']}>
        <AuthProvider>
          <Routes>
            <Route path="/account" element={<AccountPage />} />
            <Route path="/login" element={<LoginPage />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'Mi cuenta' })).toBeInTheDocument();
    expect(await screen.findByText('operaciones@mining360.demo')).toBeInTheDocument();

    const current = screen.getByLabelText('Contraseña actual');
    const next = screen.getByLabelText('Nueva contraseña');
    const confirm = screen.getByLabelText('Confirmar nueva contraseña');
    await userEvent.type(current, 'ClaveInicial#2026');
    await userEvent.type(next, 'ClaveNueva#2026Segura');
    await userEvent.type(confirm, 'OtraConfirmacion#2026');
    await userEvent.click(screen.getByRole('button', { name: /Actualizar contraseña/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'La confirmación no coincide con la nueva contraseña.',
    );
    expect(calls.some((call) => call.url.endsWith('/users/me/password'))).toBe(false);

    await userEvent.clear(confirm);
    await userEvent.type(confirm, 'ClaveNueva#2026Segura');
    await userEvent.click(screen.getByRole('button', { name: /Actualizar contraseña/i }));

    expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument();
    expect(
      await screen.findByText(/Contraseña actualizada\. Inicia sesión nuevamente/i),
    ).toBeInTheDocument();
    const changeCall = calls.find((call) => call.url.endsWith('/users/me/password'));
    expect(changeCall?.body).toEqual({
      current_password: 'ClaveInicial#2026',
      new_password: 'ClaveNueva#2026Segura',
    });
    expect(localStorage.getItem('mining360.token')).toBeNull();
    expect(localStorage.getItem('mining360.user')).toBeNull();
  });
});
