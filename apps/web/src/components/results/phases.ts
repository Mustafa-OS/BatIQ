import type { ActionType, EventOut } from "@batiq/contracts";

export interface Band {
  key: string;
  label: string;
  start: number;
  end: number;
}

export const EDITABLE: Record<ActionType, string[]> = {
  batting: ["downswing", "ffc", "impact"],
};

export function eventTime(events: EventOut[], type: string): number | null {
  const e = events.find((x) => x.type === type);
  return e?.t_ms ?? null;
}

/** Phase bands between key events (only where both bounds are known). */
export function phaseBands(action: ActionType, events: EventOut[], duration: number): Band[] {
  const t = (k: string) => eventTime(events, k);
  const out: Band[] = [];
  const push = (key: string, label: string, a: number | null, b: number | null) => {
    if (a != null && b != null && b > a) out.push({ key, label, start: a, end: b });
  };
  if (action !== "batting") return out;
  push("stance", "Stance & backlift", 0, t("downswing"));
  push("downswing", "Downswing", t("downswing"), t("impact"));
  push("follow", "Follow-through", t("impact"), duration);
  return out;
}

export function bandAt(bands: Band[], t: number): Band | null {
  // 2 ms tolerance: a frame presented at an event lands a hair before the event's own timestamp.
  const tt = t + 2;
  return bands.find((b) => tt >= b.start && tt < b.end) ?? (bands.length && tt >= bands[bands.length - 1].end ? bands[bands.length - 1] : null);
}
