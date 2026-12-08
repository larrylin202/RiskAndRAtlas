import { useCallback, useEffect, useState } from 'react';
import { requestLocations, type Session, type SavedLocations } from '../services/account';

// The signed-in account's saved locations, with save/remove that surface errors as a message.
export function useSavedLocations(session: Session | null) {
  const [locations, setLocations] = useState<SavedLocations>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLocations({});
    setError(null);
    if (!session) return;
    const controller = new AbortController();
    requestLocations(session, 'GET', undefined, undefined, controller.signal)
      .then(setLocations)
      .catch((err) => !controller.signal.aborted && setError(err.message));
    return () => controller.abort();
  }, [session]);

  const run = useCallback(
    async (method: 'PUT' | 'DELETE', name: string, coords?: { lat: number; lon: number }) => {
      if (!session) return;
      setError(null);
      try {
        setLocations(await requestLocations(session, method, name, coords));
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Something went wrong.');
      }
    },
    [session]
  );

  return {
    locations,
    error,
    save: (name: string, lat: number, lon: number) => run('PUT', name, { lat, lon }),
    remove: (name: string) => run('DELETE', name),
  };
}
