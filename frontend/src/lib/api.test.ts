import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, apiRequest, clearSession, onUnauthorized, storeSession } from './api';

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('apiRequest', () => {
  beforeEach(() => {
    localStorage.clear();
    onUnauthorized(null);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    onUnauthorized(null);
    localStorage.clear();
  });

  it('adjunta el token Bearer almacenado en peticiones autenticadas', async () => {
    storeSession('token-abc', { id: 'u1' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }));
    vi.stubGlobal('fetch', fetchMock);

    const result = await apiRequest<{ ok: boolean }>('/auth/me');
    expect(result).toEqual({ ok: true });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/v1/auth/me');
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer token-abc');
  });

  it('no adjunta token en el login', async () => {
    storeSession('token-abc', { id: 'u1' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ access_token: 'nuevo' }));
    vi.stubGlobal('fetch', fetchMock);

    await apiRequest('/auth/login', { method: 'POST', body: { email: 'a' }, authenticated: false });
    const [, init] = fetchMock.mock.calls[0];
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined();
    expect(init.body).toBe(JSON.stringify({ email: 'a' }));
  });

  it('limpia la sesión y notifica en 401 lanzando ApiError con el detalle', async () => {
    storeSession('token-vencido', { id: 'u1' });
    const listener = vi.fn();
    onUnauthorized(listener);
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'Sesión no válida o expirada.' }, 401)));

    await expect(apiRequest('/executive/overview')).rejects.toMatchObject({
      name: 'ApiError',
      status: 401,
      detail: 'Sesión no válida o expirada.',
    });
    expect(localStorage.getItem('mining360.token')).toBeNull();
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it('renueva el token con /auth/refresh y reintenta una vez tras un 401', async () => {
    storeSession('token-vencido', { id: 'u1' });
    const listener = vi.fn();
    onUnauthorized(listener);
    const fetchMock = vi.fn().mockImplementation((input: string, init?: RequestInit) => {
      if (input.endsWith('/auth/refresh')) {
        return Promise.resolve(
          jsonResponse({ access_token: 'token-nuevo', user: { id: 'u1', email: 'u@demo' } }),
        );
      }
      const authorization = (init?.headers as Record<string, string> | undefined)?.Authorization;
      if (authorization === 'Bearer token-vencido') {
        return Promise.resolve(jsonResponse({ detail: 'Sesión no válida o expirada.' }, 401));
      }
      return Promise.resolve(jsonResponse({ items: ['ok'] }));
    });
    vi.stubGlobal('fetch', fetchMock);

    await expect(apiRequest('/areas')).resolves.toEqual({ items: ['ok'] });

    const refreshCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith('/auth/refresh'));
    expect(refreshCall).toBeTruthy();
    expect(refreshCall?.[1]).toMatchObject({ method: 'POST', credentials: 'same-origin' });
    const areasCalls = fetchMock.mock.calls.filter(([url]) => String(url).endsWith('/areas'));
    expect(areasCalls).toHaveLength(2);
    expect((areasCalls[1][1]?.headers as Record<string, string>).Authorization).toBe('Bearer token-nuevo');
    expect(localStorage.getItem('mining360.token')).toBe('token-nuevo');
    expect(listener).not.toHaveBeenCalled();
  });

  it('no intenta refrescar el token cuando el 401 ocurre en el login', async () => {
    storeSession('token-vencido', { id: 'u1' });
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: 'Credenciales inválidas.' }, 401));
    vi.stubGlobal('fetch', fetchMock);

    await expect(
      apiRequest('/auth/login', { method: 'POST', body: { email: 'a' }, authenticated: false }),
    ).rejects.toMatchObject({ status: 401, detail: 'Credenciales inválidas.' });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('traduce errores de red a un mensaje claro', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(apiRequest('/areas')).rejects.toBeInstanceOf(ApiError);
    await expect(apiRequest('/areas')).rejects.toMatchObject({
      status: 0,
      detail: 'No se pudo conectar con el servidor. Verifica que la API esté disponible.',
    });
  });

  it('usa mensajes por defecto según el código HTTP cuando la respuesta no es JSON', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 500 })));
    await expect(apiRequest('/areas')).rejects.toMatchObject({
      status: 500,
      detail: 'Error del servidor (500).',
    });

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 403 })));
    await expect(apiRequest('/areas')).rejects.toMatchObject({
      status: 403,
      detail: 'No tienes permisos para esta sección.',
    });
  });

  it('clearSession elimina token y usuario', () => {
    storeSession('t', { id: 'u' });
    clearSession();
    expect(localStorage.getItem('mining360.token')).toBeNull();
    expect(localStorage.getItem('mining360.user')).toBeNull();
  });
});
