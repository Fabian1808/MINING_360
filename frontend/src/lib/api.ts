const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';
const TOKEN_KEY = 'mining360.token';
const USER_KEY = 'mining360.user';

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

type UnauthorizedListener = () => void;
let unauthorizedListener: UnauthorizedListener | null = null;

export function onUnauthorized(listener: UnauthorizedListener | null) {
  unauthorizedListener = listener;
}

export function getStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getStoredUser<T>(): T | null {
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export function storeSession(token: string, user: unknown) {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
    window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {
    // Almacenamiento no disponible (modo privado): la sesión vive en memoria.
  }
}

export function clearSession() {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
  } catch {
    // ignorar
  }
}

interface RefreshPayload {
  access_token?: string;
  user?: unknown;
}

let refreshInFlight: Promise<string | null> | null = null;

/**
 * Renueva el access token usando la cookie HttpOnly de refresh (POST /auth/refresh).
 * Comparte una única petición entre llamadas concurrentes para no rotar la cookie dos veces.
 * Devuelve `null` si no hay sesión renovable; nunca lanza.
 */
function refreshSession(): Promise<string | null> {
  if (!refreshInFlight) {
    refreshInFlight = (async (): Promise<string | null> => {
      try {
        const response = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { Accept: 'application/json' },
          credentials: 'same-origin',
        });
        if (!response.ok) return null;
        const payload = (await response.json().catch(() => null)) as RefreshPayload | null;
        if (!payload?.access_token) return null;
        const user = payload.user ?? getStoredUser();
        storeSession(payload.access_token, user);
        return payload.access_token;
      } catch {
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

function extractDetail(payload: unknown, fallback: string): string {
  if (typeof payload === 'string' && payload.trim()) {
    const trimmed = payload.trim();
    if (trimmed.startsWith('<')) return fallback;
    return trimmed;
  }
  if (payload && typeof payload === 'object') {
    const record = payload as Record<string, unknown>;
    if (typeof record.detail === 'string') return record.detail;
    if (Array.isArray(record.detail) && record.detail.length > 0) {
      const first = record.detail[0] as Record<string, unknown>;
      if (typeof first.msg === 'string') return first.msg;
    }
  }
  return fallback;
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  authenticated?: boolean;
  signal?: AbortSignal;
}

async function sendRequest(
  path: string,
  method: string,
  body: unknown,
  authenticated: boolean,
  signal: AbortSignal | undefined,
  token: string | null,
): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (authenticated && token) headers.Authorization = `Bearer ${token}`;
  try {
    return await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      credentials: 'same-origin',
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
    });
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error;
    throw new ApiError(0, 'No se pudo conectar con el servidor. Verifica que la API esté disponible.');
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, authenticated = true, signal } = options;

  let response = await sendRequest(path, method, body, authenticated, signal, getStoredToken());

  if (response.status === 401 && authenticated) {
    // El access token expiró (en producción dura 60 min): intentar renovar con la cookie
    // HttpOnly de refresh y repetir la petición una sola vez antes de cerrar la sesión.
    const refreshedToken = await refreshSession();
    if (refreshedToken) {
      response = await sendRequest(path, method, body, authenticated, signal, refreshedToken);
    }
    if (response.status === 401) {
      clearSession();
      unauthorizedListener?.();
    }
  }

  const contentType = response.headers.get('content-type') ?? '';
  const payload: unknown = contentType.includes('application/json')
    ? await response.json().catch(() => null)
    : await response.text().catch(() => '');

  if (!response.ok) {
    const fallback =
      response.status === 401
        ? 'Sesión no válida o expirada.'
        : response.status === 403
          ? 'No tienes permisos para esta sección.'
          : response.status === 404
            ? 'Recurso no encontrado.'
            : response.status === 502 || response.status === 503 || response.status === 504
              ? 'El servidor no está disponible temporalmente. Intenta nuevamente en unos segundos.'
              : `Error del servidor (${response.status}).`;
    throw new ApiError(response.status, extractDetail(payload, fallback));
  }

  return payload as T;
}

export const apiBase = API_BASE;
