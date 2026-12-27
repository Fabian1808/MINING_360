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
