"use client";

import { useCallback, useEffect, useEffectEvent, useSyncExternalStore } from "react";

/**
 * Tiny shared request cache (stale-while-revalidate) built on useSyncExternalStore.
 * Components that use the same key share one request and one snapshot.
 */
interface Snapshot<T> {
  data: T | undefined;
  error: unknown;
  validating: boolean;
}

interface Entry {
  snapshot: Snapshot<unknown>;
  inflight: Promise<void> | null;
  listeners: Set<() => void>;
}

const EMPTY: Snapshot<never> = Object.freeze({ data: undefined, error: undefined, validating: false });
const cache = new Map<string, Entry>();

function entry(key: string): Entry {
  let e = cache.get(key);
  if (!e) {
    e = { snapshot: EMPTY, inflight: null, listeners: new Set() };
    cache.set(key, e);
  }
  return e;
}

function emit(e: Entry) {
  for (const l of e.listeners) l();
}

function revalidate<T>(key: string, fetcher: () => Promise<T>): Promise<void> {
  const e = entry(key);
  if (e.inflight) return e.inflight;
  e.snapshot = { ...e.snapshot, validating: true };
  emit(e);
  e.inflight = fetcher()
    .then(
      (data) => {
        e.snapshot = { data, error: undefined, validating: false };
      },
      (error) => {
        e.snapshot = { data: e.snapshot.data, error, validating: false };
      },
    )
    .finally(() => {
      e.inflight = null;
      emit(e);
    });
  return e.inflight;
}

/** Replace cached data for a key (optimistic update or server response). */
export function setCached<T>(key: string, data: T) {
  const e = entry(key);
  e.snapshot = { data, error: undefined, validating: false };
  emit(e);
}

/** Drop cached data for every key starting with `prefix`; mounted hooks refetch. */
export function invalidate(prefix: string) {
  for (const [key, e] of cache) {
    if (!key.startsWith(prefix)) continue;
    if (e.listeners.size === 0) {
      cache.delete(key);
      continue;
    }
    e.snapshot = { ...e.snapshot, validating: true };
    emit(e);
    window.dispatchEvent(new CustomEvent("bq:revalidate", { detail: key }));
  }
}

export interface UseApi<T> {
  data: T | undefined;
  error: unknown;
  isLoading: boolean;
  isValidating: boolean;
  reload: () => Promise<void>;
  mutate: (data: T) => void;
}

export function useApi<T>(
  key: string | null,
  fetcher: () => Promise<T>,
  opts: { refreshMs?: number | ((data: T | undefined) => number) } = {},
): UseApi<T> {
  const subscribe = useCallback(
    (cb: () => void) => {
      if (!key) return () => {};
      const e = entry(key);
      e.listeners.add(cb);
      return () => e.listeners.delete(cb);
    },
    [key],
  );
  const snap = useSyncExternalStore(
    subscribe,
    () => (key ? (entry(key).snapshot as Snapshot<T>) : EMPTY),
    () => EMPTY,
  );

  const run = useEffectEvent(() => (key ? revalidate(key, fetcher) : Promise.resolve()));

  useEffect(() => {
    if (!key) return;
    void run();
    const onRevalidate = (ev: Event) => {
      if ((ev as CustomEvent<string>).detail === key) void run();
    };
    const onFocus = () => {
      if (document.visibilityState === "visible") void run();
    };
    window.addEventListener("bq:revalidate", onRevalidate);
    document.addEventListener("visibilitychange", onFocus);
    return () => {
      window.removeEventListener("bq:revalidate", onRevalidate);
      document.removeEventListener("visibilitychange", onFocus);
    };
  }, [key]);

  const { refreshMs } = opts;
  const interval = typeof refreshMs === "function" ? refreshMs(snap.data) : (refreshMs ?? 0);
  useEffect(() => {
    if (!key || !interval) return;
    const id = window.setInterval(() => void run(), interval);
    return () => window.clearInterval(id);
  }, [key, interval]);

  const reload = useCallback(() => (key ? revalidate(key, fetcher) : Promise.resolve()), [key, fetcher]);
  const mutate = useCallback((data: T) => key && setCached(key, data), [key]);

  return {
    data: snap.data,
    error: snap.error,
    isLoading: snap.data === undefined && snap.error === undefined,
    isValidating: snap.validating,
    reload,
    mutate,
  };
}
