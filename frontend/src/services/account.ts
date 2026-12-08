import { apiUrl } from './apiBase';

export type AccountMode = 'signin' | 'signup';

// POST /api/account/{signin|signup} with {username, password} (+ email for signup) -> {username, token}, errors as {error}.
// shortcut: the token is returned but not stored or sent yet, so sessions don't survive a reload
export async function submitAccount(
  mode: AccountMode,
  username: string,
  password: string,
  email?: string,
  signal?: AbortSignal
): Promise<{ username: string }> {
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
  if (!body || typeof body !== 'object' || !('username' in body) || typeof body.username !== 'string') {
    throw new Error('Unexpected response from the server.');
  }
  return { username: body.username };
}
