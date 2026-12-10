import { apiUrl } from './apiBase';

export type AccountMode = 'signin' | 'signup';

export interface Session {
  username: string;
  token: string;
}

// shortcut: localStorage is readable by any script on the page (XSS) and tokens last 30 days with no
// server-side revoke; move to an httpOnly cookie if the app ever renders untrusted HTML
const SESSION_KEY = 'atlas-session';

export function loadSession(): Session | null {
  try {
    const raw = JSON.parse(localStorage.getItem(SESSION_KEY) ?? 'null');
    return raw && typeof raw.username === 'string' && typeof raw.token === 'string' ? raw : null;
  } catch {
    return null; // corrupt value or storage blocked
  }
}

export function saveSession(session: Session) {
  try {
    localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  } catch {
    // storage blocked (private mode): the session just won't survive a reload
  }
}

export function clearSession() {
  try {
    localStorage.removeItem(SESSION_KEY);
  } catch {
    // nothing stored if storage is blocked
  }
}

export const authHeaders = (session: Session | null): Record<string, string> =>
  session ? { Authorization: `Bearer ${session.token}` } : {};

export class SessionExpiredError extends Error {}

// Asks the backend whether a stored token is still good (not expired, account still exists)
export async function verifySession(session: Session, signal?: AbortSignal): Promise<string> {
  const res = await fetch(apiUrl('/api/account/me'), { headers: authHeaders(session), signal });
  if (res.status === 401) throw new SessionExpiredError('Session expired.');
  if (!res.ok) throw new Error(`Could not verify session (HTTP ${res.status}).`);
  const body = await res.json();
  if (typeof body?.username !== 'string') throw new Error('Unexpected response from the server.');
  return body.username;
}

// POST /api/account/{signin|signup} with {username, password} (+ email for signup) -> {username, token}, errors as {error}.
export async function submitAccount(
  mode: AccountMode,
  username: string,
  password: string,
  email?: string,
  signal?: AbortSignal
): Promise<Session> {
  const res = await fetch(apiUrl(`/api/account/${mode}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password, email }),
    signal,
  });
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    // non-JSON error page; fall through to the generic message
  }

  if (!res.ok) {
    const message =
      body && typeof body === 'object' && 'error' in body && typeof body.error === 'string'
        ? body.error
        : res.status === 404
          ? 'Accounts are not available yet.'
          : `Request failed (HTTP ${res.status}).`;
    throw new Error(message);
  }
  if (
    !body || typeof body !== 'object' ||
    !('username' in body) || typeof body.username !== 'string' ||
    !('token' in body) || typeof body.token !== 'string'
  ) {
    throw new Error('Unexpected response from the server.');
  }
  return { username: body.username, token: body.token };
}

export type SavedLocations = Record<string, { lat: number; lon: number }>;

// GET/PUT/DELETE /api/account/locations[/<name>]; every call returns the full {name: {lat, lon}} map.
export async function requestLocations(
  session: Session,
  method: 'GET' | 'PUT' | 'DELETE',
  name?: string,
  coords?: { lat: number; lon: number },
  signal?: AbortSignal
): Promise<SavedLocations> {
  const res = await fetch(apiUrl(`/api/account/locations${name ? `/${encodeURIComponent(name)}` : ''}`), {
    method,
    headers: { ...authHeaders(session), ...(coords ? { 'Content-Type': 'application/json' } : {}) },
    body: coords ? JSON.stringify(coords) : undefined,
    signal,
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(typeof body?.error === 'string' ? body.error : `Request failed (HTTP ${res.status}).`);
  return body as SavedLocations;
}
