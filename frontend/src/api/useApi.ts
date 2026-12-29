import { useEffect, useState } from "react";

interface Loaded<T> {
  key: string;
  data?: T;
  error?: string;
}

/**
 * Load `fetcher(key)` whenever `key` changes; a null key loads nothing. Results are kept
 * with the key they answer, so a slow old answer never shows against new input.
 * `fetcher` should be stable (a module-level function), since it is an effect dependency.
 */
export function useApi<T>(key: string | null, fetcher: (key: string) => Promise<T>) {
  const [state, setState] = useState<Loaded<T> | null>(null);

  useEffect(() => {
    if (key === null) return;
    let live = true;
    fetcher(key).then(
      (data) => live && setState({ key, data }),
      (error: unknown) =>
        live && setState({ key, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, [key, fetcher]);

  const current = state?.key === key ? state : null;
  return {
    data: current?.data,
    error: current?.error,
    loading: key !== null && current === null,
  };
}
