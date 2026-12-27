import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { App } from './App';

describe('App · rutas protegidas', () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.pushState({}, '', '/areas');
  });

  afterEach(() => {
    localStorage.clear();
    window.history.pushState({}, '', '/');
  });

  it('redirige al login cuando no hay sesión almacenada', () => {
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Inventario de Áreas' })).not.toBeInTheDocument();
    expect(window.location.pathname).toBe('/login');
  });

  it('oculta módulos no permitidos y bloquea la ruta de gobernanza para Operaciones', async () => {
    window.history.pushState({}, '', '/governance');
    localStorage.setItem('mining360.token', 'token-ops');
    const user = {
      id: 'u-2',
      email: 'operaciones@mining360.demo',
      full_name: 'Operaciones Mina',
      role: 'operaciones',
      role_label: 'Operaciones',
      permissions: ['areas:read', 'digital_twin:read', 'processes:read', 'search:read'],
    };
    localStorage.setItem('mining360.user', JSON.stringify(user));
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((input: string) => {
        if (input.endsWith('/auth/me')) {
          return Promise.resolve(
            new Response(JSON.stringify(user), {
              status: 200,
              headers: { 'Content-Type': 'application/json' },
            }),
          );
        }
        return Promise.resolve(new Response('', { status: 500 }));
      }),
    );

    render(<App />);
    expect(await screen.findByTestId('access-denied')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Esta sección no está disponible para tu rol' })).toBeInTheDocument();
    expect(screen.getAllByText('Operaciones').length).toBeGreaterThan(0);
    expect(screen.queryByRole('link', { name: 'Centro de Control' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Gobierno de Datos' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Inventario de Áreas' })).toHaveAttribute('href', '/areas');
    expect(screen.getByRole('link', { name: 'Gemelo Digital 3D' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ir a mi sección principal' })).toHaveAttribute('href', '/areas');
    vi.unstubAllGlobals();
  });

  it('renderiza una página 404 dentro del layout para rutas protegidas desconocidas', async () => {
    window.history.pushState({}, '', '/ruta-que-no-existe');
    localStorage.setItem('mining360.token', 'token-de-prueba');
    localStorage.setItem(
      'mining360.user',
      JSON.stringify({
        id: 'u-1',
        email: 'admin@mining360.demo',
        full_name: 'Administrador MINING 360',
        role: 'admin',
        role_label: 'Administrador',
        permissions: [
          'executive:read',
          'areas:read',
          'digital_twin:read',
          'processes:read',
          'governance:read',
          'search:read',
        ],
      }),
    );
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      if (input.endsWith('/auth/me')) {
        return Promise.resolve(
          new Response(JSON.stringify(JSON.parse(localStorage.getItem('mining360.user') ?? '{}')), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ detail: 'No encontrado' }), {
          status: 404,
          headers: { 'Content-Type': 'application/json' },
        }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Sección no encontrada' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Ir al Centro de Control/i })).toHaveAttribute('href', '/');
    vi.unstubAllGlobals();
  });
});
