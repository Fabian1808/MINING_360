import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../auth/AuthContext';
import type { AdminUser, RoleOption } from '../types';
import { UsersPage } from './UsersPage';

const ROLES: RoleOption[] = [
  { value: 'admin', label: 'Administrador' },
  { value: 'ejecutivo', label: 'Dirección Ejecutiva' },
  { value: 'operaciones', label: 'Operaciones' },
  { value: 'analista', label: 'Analista' },
];

const ADMIN_SESSION = {
  id: 'u-admin',
  email: 'admin@mining360.demo',
  full_name: 'Administrador MINING 360',
  role: 'admin' as const,
  role_label: 'Administrador',
  permissions: ['users:manage', 'audit:read'],
};

const ADMIN_USER: AdminUser = {
  id: 'u-admin',
  email: 'admin@mining360.demo',
  full_name: 'Administrador MINING 360',
  role: 'admin',
  role_label: 'Administrador',
  is_active: true,
  last_login_at: '2026-12-28T09:00:00Z',
  created_at: '2026-12-27T10:00:00Z',
  password_changed_at: null,
};

const OTHER_USER: AdminUser = {
  id: 'u-other',
  email: 'analista@mining360.demo',
  full_name: 'Analista Demo',
  role: 'analista',
  role_label: 'Analista',
  is_active: true,
  last_login_at: null,
  created_at: '2026-12-27T10:00:00Z',
  password_changed_at: null,
};

function json(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
}

function renderPage() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <UsersPage />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe('UsersPage', () => {
  beforeEach(() => {
    localStorage.setItem('mining360.token', 'tok-admin');
    localStorage.setItem('mining360.user', JSON.stringify(ADMIN_SESSION));
  });

  afterEach(() => {
    localStorage.clear();
    vi.unstubAllGlobals();
  });

  it('lista usuarios, crea una cuenta y permite cambiar rol, desactivar y restablecer contraseña', async () => {
    const users: AdminUser[] = [{ ...ADMIN_USER }, { ...OTHER_USER }];
    const calls: Array<{ url: string; method: string; body: unknown }> = [];

    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string, init?: RequestInit) => {
        const url = String(input);
        const method = init?.method ?? 'GET';
        const body: Record<string, unknown> | undefined = init?.body
          ? JSON.parse(String(init.body))
          : undefined;
        calls.push({ url, method, body });

        if (url.endsWith('/auth/me')) return json(ADMIN_SESSION);
        if (url.endsWith('/users') && method === 'GET') return json({ items: users, roles: ROLES });
        if (url.endsWith('/users') && method === 'POST' && body) {
          const role = body.role as AdminUser['role'];
          const created: AdminUser = {
            id: 'u-new',
            full_name: String(body.full_name),
            email: String(body.email),
            role,
            role_label: ROLES.find((item) => item.value === role)?.label ?? role,
            is_active: true,
            last_login_at: null,
            created_at: '2026-12-28T10:00:00Z',
            password_changed_at: null,
          };
          users.push(created);
          return json(created, 201);
        }
        const patchMatch = url.match(/\/users\/([^/]+)$/);
        if (patchMatch && method === 'PATCH' && body) {
          const target = users.find((item) => item.id === patchMatch[1]);
          if (!target) return json({ detail: 'Usuario no encontrado.' }, 404);
          if (typeof body.role === 'string') {
            const role = body.role as AdminUser['role'];
            target.role = role;
            target.role_label = ROLES.find((item) => item.value === role)?.label ?? role;
          }
          if (typeof body.is_active === 'boolean') target.is_active = body.is_active;
          return json(target);
        }
        if (/\/users\/[^/]+\/password$/.test(url) && method === 'POST') {
          const id = url.split('/').slice(-2)[0];
          const target = users.find((item) => item.id === id);
          if (target) target.password_changed_at = '2026-12-28T10:05:00Z';
          return json({ status: 'password_updated', user_id: id });
        }
        return json({ detail: 'No encontrado.' }, 404);
      }),
    );

    renderPage();

    expect(await screen.findByText('Analista Demo')).toBeInTheDocument();
    // El administrador actual no puede cambiarse el rol ni desactivarse/restablecerse a sí mismo.
    expect(screen.getByLabelText('Rol de admin@mining360.demo')).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Desactivar admin@mining360.demo' })).toBeDisabled();
    expect(
      screen.getByRole('button', { name: 'Restablecer contraseña de admin@mining360.demo' }),
    ).toBeDisabled();

    await userEvent.type(screen.getByLabelText('Nombre completo'), 'Nuevo Usuario');
    await userEvent.type(screen.getByLabelText('Correo electrónico'), 'nuevo@mining360.test');
    await userEvent.type(screen.getByLabelText('Contraseña inicial'), 'ClaveInicial#2026');
    await userEvent.click(screen.getByRole('button', { name: /Crear usuario/i }));

    expect(
      await screen.findByText(/Usuario nuevo@mining360\.test creado con rol Analista/i),
    ).toBeInTheDocument();
    expect(await screen.findByText('Nuevo Usuario')).toBeInTheDocument();
    const createCall = calls.find((call) => call.method === 'POST' && call.url.endsWith('/users'));
    expect(createCall?.body).toEqual({
      full_name: 'Nuevo Usuario',
      email: 'nuevo@mining360.test',
      role: 'analista',
      password: 'ClaveInicial#2026',
    });

    await userEvent.selectOptions(
      screen.getByLabelText('Rol de nuevo@mining360.test'),
      'ejecutivo',
    );
    expect(await screen.findByText(/rol actualizado a Dirección Ejecutiva/i)).toBeInTheDocument();
    const patchCall = calls.find(
      (call) => call.method === 'PATCH' && call.url.endsWith('/users/u-new'),
    );
    expect(patchCall?.body).toEqual({ role: 'ejecutivo' });

    await userEvent.click(screen.getByRole('button', { name: 'Desactivar nuevo@mining360.test' }));
    expect(await screen.findByText(/cuenta desactivada/i)).toBeInTheDocument();
    expect(
      await screen.findByRole('button', { name: 'Reactivar nuevo@mining360.test' }),
    ).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole('button', { name: 'Restablecer contraseña de nuevo@mining360.test' }),
    );
    await userEvent.type(
      screen.getByLabelText('Nueva contraseña para nuevo@mining360.test'),
      'ClaveReseteada#2026',
    );
    await userEvent.click(screen.getByRole('button', { name: /Guardar contraseña/i }));
    expect(
      await screen.findByText(/Contraseña de nuevo@mining360\.test restablecida/i),
    ).toBeInTheDocument();
    const resetCall = calls.find(
      (call) => call.method === 'POST' && call.url.endsWith('/users/u-new/password'),
    );
    expect(resetCall?.body).toEqual({ new_password: 'ClaveReseteada#2026' });
  });

  it('muestra el detalle de error de la API cuando el alta es rechazada', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string, init?: RequestInit) => {
        const url = String(input);
        const method = init?.method ?? 'GET';
        if (url.endsWith('/auth/me')) return json(ADMIN_SESSION);
        if (url.endsWith('/users') && method === 'GET') return json({ items: [ADMIN_USER], roles: ROLES });
        if (url.endsWith('/users') && method === 'POST') {
          return json({ detail: 'Ya existe un usuario con ese correo electrónico.' }, 409);
        }
        return json({ detail: 'No encontrado.' }, 404);
      }),
    );

    renderPage();
    expect(await screen.findByText('Administrador MINING 360')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Nombre completo'), 'Duplicado');
    await userEvent.type(screen.getByLabelText('Correo electrónico'), 'admin@mining360.demo');
    await userEvent.type(screen.getByLabelText('Contraseña inicial'), 'ClaveInicial#2026');
    await userEvent.click(screen.getByRole('button', { name: /Crear usuario/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Ya existe un usuario con ese correo electrónico.',
    );
  });
});
