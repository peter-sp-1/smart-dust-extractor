import { useEffect, useState } from "react";

/**
 * Call `fetcher` now and then every `intervalMs`, keeping the latest result.
 * IMPORTANT: wrap `fetcher` in useCallback in the caller. The effect restarts whenever the
 * function's identity changes, so a new function on every render would restart the timer
 * on every render.
 */
export function usePolling<T>(fetcher: () => Promise<T>, intervalMs: number) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false; // stops a late response from updating state after unmount

    const tick = async () => {
      try {
        const result = await fetcher();
        if (!cancelled) {
          setData(result);
          setError(null);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Unknown error");
      }
    };

    tick();
    const id = setInterval(tick, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [fetcher, intervalMs]);

  return { data, error };
}