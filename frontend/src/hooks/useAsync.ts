import { type DependencyList, useCallback, useEffect, useState } from "react";

export interface AsyncResult<T> {
  /** Last successful result. Kept while a new request loads, so the page does not jump. */
  data: T | undefined;
  error: Error | undefined;
  loading: boolean;
  /** Run the request again (for a "Try again" button) */
  retry: () => void;
}

/**
 * Run an async request whenever `deps` change, and track loading / error / data.
 * The previous request is cancelled (AbortController) when deps change or the component unmounts,
 * so a slow old response can never overwrite a newer one.
 */
export function useAsync<T>(load: (signal: AbortSignal) => Promise<T>, deps: DependencyList): AsyncResult<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<Error>();
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(undefined);

    load(controller.signal)
      .then((result) => {
        setData(result);
        setLoading(false);
      })
      .catch((reason: unknown) => {
        if (controller.signal.aborted) return;
        setError(reason instanceof Error ? reason : new Error(String(reason)));
        setLoading(false);
      });

    return () => controller.abort();
    // `load` is a new function on every render; the caller lists what it really depends on in `deps`
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  return { data, error, loading, retry };
}
