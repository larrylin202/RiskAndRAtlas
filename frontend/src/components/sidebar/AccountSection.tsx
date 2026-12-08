import React, { useEffect, useRef, useState } from 'react';
import { submitAccount, type AccountMode } from '../../services/account';
import { UserIcon } from './icons';

// Sign in / create account card at the bottom of the sidebar.
// Signed-in state lives here for now; it is lost on reload until the backend issues a session.
export const AccountSection: React.FC = () => {
  const [mode, setMode] = useState<AccountMode>('signin');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [signedInAs, setSignedInAs] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const name = username.trim();
    const address = email.trim();
    if (!name || !password || busy || (mode === 'signup' && !address)) return;

    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setBusy(true);
    setError(null);
    try {
      const account = await submitAccount(mode, name, password, mode === 'signup' ? address : undefined, controller.signal);
      setSignedInAs(account.username);
      setPassword('');
    } catch (err) {
      if (controller.signal.aborted) return;
      setError(err instanceof Error ? err.message : 'Something went wrong.');
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  };

  const switchMode = () => {
    setMode((current) => (current === 'signin' ? 'signup' : 'signin'));
    setError(null);
  };

  const signOut = () => {
    setSignedInAs(null);
    setUsername('');
  };

  return (
    <section aria-labelledby="account-heading" className="account-section">
      <h2 id="account-heading">Your Account</h2>

      <div className="account-card">
        {signedInAs ? (
          <>
            <p className="account-user">
              <UserIcon className="account-user__icon" />
              <span>
                Signed in as <strong>{signedInAs}</strong>
              </span>
            </p>
            <p className="score-caption">Saved locations will appear here.</p>
            <button type="button" className="account-button account-button--secondary" onClick={signOut}>
              Sign out
            </button>
          </>
        ) : (
          <form onSubmit={handleSubmit} noValidate>
            <p className="score-caption">
              {mode === 'signin'
                ? 'Sign in to keep your saved locations.'
                : 'Create an account to save locations.'}
            </p>
            <label className="account-field">
              <span>{mode === 'signin' ? 'Username or email' : 'Username'}</span>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                maxLength={mode === 'signin' ? 254 : 64}
                required
              />
            </label>
            {mode === 'signup' && (
              <label className="account-field">
                <span>Email</span>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="email"
                  maxLength={254}
                  required
                />
              </label>
            )}
            <label className="account-field">
              <span>Password</span>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === 'signin' ? 'current-password' : 'new-password'}
                required
              />
            </label>
            {error && (
              <p role="alert" className="sidebar-error">
                {error}
              </p>
            )}
            <button
              type="submit"
              className="account-button"
              disabled={busy || !username.trim() || !password || (mode === 'signup' && !email.trim())}
            >
              {busy ? 'Please wait…' : mode === 'signin' ? 'Sign in' : 'Create account'}
            </button>
            <button type="button" className="account-link" onClick={switchMode}>
              {mode === 'signin' ? 'New here? Create an account' : 'Already have an account? Sign in'}
            </button>
          </form>
        )}
      </div>
    </section>
  );
};

export default AccountSection;
