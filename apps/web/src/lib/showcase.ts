/**
 * Landing-page showcase: real clips that were run through the BatIQ pipeline by
 * scripts/make_showcase.py. Static files under /public/showcase — no API needed.
 */

import type { AnalysisOut, LandmarksPayload, MetricDefinitionOut } from "@batiq/contracts";
import { fmtValueUnit } from "./format";

export interface ShowcaseCredit {
  text: string;
  url: string;
  licence: string;
  licence_url: string;
  changes: string;
}

export interface ShowcaseSummary {
  id: string;
  kind: "yours" | "online";
  action: "batting";
  title: string;
  setting: string;
  credit: ShowcaseCredit | null;
  video: string;
  /** full-resolution copy of the analysed frames; what "Run a real one" uploads */
  source?: string;
  poster: string;
  width: number;
  height: number;
  fps?: number;
  duration_ms: number;
  /** camera view the pipeline found: side_on | oblique | end_on | unknown */
  view?: string;
  /** the batter's horizontal position around impact, 0 (left edge) to 1 (right) */
  focus?: number | null;
  venue?: "match" | "nets" | null;
  /** the shot played, e.g. "Square drive" */
  shot?: string | null;
  /** the competition level, e.g. "County T20" */
  level?: string | null;
  outcome: "analysed" | "rejected";
  error: { code: string; message: string; fix: string | null } | null;
  events?: number;
  shown?: number;
  total?: number;
  grade?: string;
  /** the X-factor at the top of the backlift, when the pipeline was sure enough to show it */
  xfactor?: { value: number; confidence: number } | null;
}

export interface ShowcaseEvent {
  type: string;
  label: string;
  t_ms: number;
  status: "detected" | "estimated" | "unavailable";
  confidence: number;
}

export interface ShowcaseDetail extends ShowcaseSummary {
  quality?: { grade: string; overall: number; view: string; camera: string };
  roles?: { side: string | null };
  metrics?: {
    total: number;
    shown: { label: string; value: string | null; confidence: number; availability: string }[];
    withheld: number;
    top_reason: string | null;
  };
  warnings?: string[];
  overlay?: {
    names: string[];
    edges: [number, number][];
    t_ms: number[];
    /** per frame: flat [x0, y0, x1, y1, …] normalised 0–1 (−1 = missing), or null when no athlete */
    frames: (number[] | null)[];
  };
}

/** `events` is a count in the index and a list in the detail file. */
export type ShowcaseClip = Omit<ShowcaseDetail, "events"> & { events?: ShowcaseEvent[] };

/** What a player needs to show a clip. */
export type ClipMeta = Pick<ShowcaseSummary, "video" | "poster" | "width" | "height" | "duration_ms" | "outcome" | "title" | "setting" | "focus">;

let indexPromise: Promise<ShowcaseSummary[]> | null = null;
const detailCache = new Map<string, Promise<ShowcaseClip>>();

export function loadShowcaseIndex(): Promise<ShowcaseSummary[]> {
  indexPromise ??= fetch("/showcase/index.json")
    .then((r) => (r.ok ? r.json() : { clips: [] }))
    .then((d: { clips: ShowcaseSummary[] }) => d.clips)
    .catch(() => {
      indexPromise = null;
      return [];
    });
  return indexPromise;
}

/** Everything a library clip's results page needs: the analysis as the API would serve it, read-only. */
export interface LibraryClip {
  clip: ShowcaseSummary;
  analysis: AnalysisOut;
  landmarks: LandmarksPayload;
  defs: MetricDefinitionOut[];
}

export class ClipNotFound extends Error {}

export async function loadLibraryClip(id: string): Promise<LibraryClip> {
  const json = <T,>(url: string) =>
    fetch(url).then((r) => {
      if (r.status === 404) throw new ClipNotFound(id);
      if (!r.ok) throw new Error(`${url}: ${r.status}`);
      return r.json() as Promise<T>;
    });
  const [index, analysis, landmarks, defs] = await Promise.all([
    loadShowcaseIndex(),
    json<AnalysisOut>(`/showcase/${id}.analysis.json`),
    json<LandmarksPayload>(`/showcase/${id}.landmarks.json`),
    json<MetricDefinitionOut[]>("/showcase/definitions.json"),
  ]);
  const clip = index.find((c) => c.id === id && c.outcome === "analysed");
  if (!clip) throw new ClipNotFound(id);
  return { clip, analysis, landmarks, defs };
}

export function loadShowcaseClip(id: string): Promise<ShowcaseClip> {
  let p = detailCache.get(id);
  if (!p) {
    p = fetch(`/showcase/${id}.json`).then((r) => {
      if (!r.ok) throw new Error(`showcase ${id}: ${r.status}`);
      return r.json() as Promise<ShowcaseClip>;
    });
    p.catch(() => detailCache.delete(id));
    detailCache.set(id, p);
  }
  return p;
}

export const EVENT_SHORT: Record<string, string> = {
  downswing: "TOP",
  ffc: "FFD",
  impact: "IMP",
  follow_through: "F/T",
};

export const EVENT_LONG: Record<string, string> = {
  downswing: "Top of backlift",
  ffc: "Front foot down",
  impact: "Impact (estimated)",
  follow_through: "Follow-through",
};

/** Impact is the decisive moment, drawn in ball red. */
export const DECISIVE = new Set(["impact"]);

/** "23.5°": the shown X-factor at the top of the backlift, formatted as the results page shows it. */
export function xfactorText(c: ShowcaseSummary): string | null {
  return c.xfactor ? fmtValueUnit(c.xfactor.value, "°") : null;
}

/** Clips that show the X-factor first, then the ones that read the most of it. */
export function byXFactorFirst(a: ShowcaseSummary, b: ShowcaseSummary): number {
  return Number(Boolean(b.xfactor)) - Number(Boolean(a.xfactor)) || (b.shown ?? 0) - (a.shown ?? 0);
}

export function outcomeLine(c: ShowcaseSummary): string {
  if (c.outcome === "rejected") return c.error?.message ?? "Rejected";
  const ev = c.events ?? 0;
  const xf = xfactorText(c);
  return `${xf ? `X-factor ${xf}` : "No X-factor from this angle"} · ${ev} key moment${ev === 1 ? "" : "s"}`;
}
