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
