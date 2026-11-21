import type { MetricOut } from "@batiq/contracts";

export function fmtSeconds(ms: number | null | undefined, digits = 2): string {
  if (ms == null || !Number.isFinite(ms)) return "—";
  return `${(ms / 1000).toFixed(digits)} s`;
}

/** m:ss.mmm timecode */
export function timecode(ms: number | null | undefined): string {
  if (ms == null || !Number.isFinite(ms)) return "—";
  const total = Math.max(0, ms);
  const m = Math.floor(total / 60000);
  const s = Math.floor((total % 60000) / 1000);
  const r = Math.round(total % 1000);
  return `${m}:${String(s).padStart(2, "0")}.${String(r).padStart(3, "0")}`;
}

export function fmtBytes(n: number | null | undefined): string {
  if (!n) return "0 B";
  const u = ["B", "KB", "MB", "GB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < u.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v < 10 && i ? v.toFixed(1) : Math.round(v)} ${u[i]}`;
}

const dtf = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", year: "numeric" });
const tf = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
const shortDtf = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short" });

export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return dtf.format(new Date(iso));
}
export function fmtShortDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return shortDtf.format(new Date(iso));
}
export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  const now = new Date();
  const sameDay = d.toDateString() === now.toDateString();
  const y = new Date(now);
  y.setDate(now.getDate() - 1);
  if (sameDay) return `Today, ${tf.format(d)}`;
  if (d.toDateString() === y.toDateString()) return `Yesterday, ${tf.format(d)}`;
  return `${dtf.format(d)}, ${tf.format(d)}`;
}

/** Metric value with unit, e.g. 142.9°, 71.3% of height, 1.79 BH/s, 117 ms */
export function fmtMetric(m: Pick<MetricOut, "value" | "unit"> & { display_value?: string | null }, opts: { signed?: boolean } = {}): string {
  if (m.display_value) return m.display_value;
  if (m.value == null) return "—";
  return fmtValueUnit(m.value, m.unit, opts);
}

export function fmtValueUnit(value: number, unit: string, opts: { signed?: boolean } = {}): string {
  const digits = unit === "ms" ? 0 : unit === "BH/s" ? 2 : Math.abs(value) >= 100 ? 0 : 1;
  const num = Math.abs(value) >= 1000 ? Math.round(value).toLocaleString("en-GB") : value.toFixed(digits);
  const sign = opts.signed && value > 0 ? "+" : "";
  if (unit === "°") return `${sign}${num}°`;
  if (unit === "% height") return `${sign}${num}%`;
  if (unit === "%") return `${sign}${num}%`;
  return `${sign}${num} ${unit}`;
}

export function unitSuffix(unit: string): string {
  if (unit === "°") return "°";
  if (unit === "% height") return "% of height";
  return unit;
}

export function splitValue(m: Pick<MetricOut, "value" | "unit">): { num: string; unit: string } {
  if (m.value == null) return { num: "—", unit: "" };
  const v = m.value;
  const digits = m.unit === "ms" ? 0 : m.unit === "BH/s" ? 2 : Math.abs(v) >= 100 ? 0 : 1;
  const num = Math.abs(v) >= 1000 ? Math.round(v).toLocaleString("en-GB") : v.toFixed(digits);
  if (m.unit === "°") return { num: `${num}°`, unit: "" };
  if (m.unit === "% height") return { num, unit: "% height" };
  return { num, unit: m.unit };
}

export function confidenceLabel(c: number | null | undefined): string {
  if (c == null) return "—";
  if (c >= 0.75) return "High";
  if (c >= 0.55) return "Moderate";
  if (c >= 0.3) return "Low";
  return "Very low";
}

export function pct(x: number | null | undefined, digits = 0): string {
  if (x == null || !Number.isFinite(x)) return "—";
  return `${(x * 100).toFixed(digits)}%`;
}

export const VIEW_LABELS: Record<string, string> = {
  side_on: "Square-on",
  oblique: "Angled",
  end_on: "Down the pitch",
  front_on: "Down the pitch",
  unknown: "Unknown view",
};
export const viewLabel = (v: string | null | undefined) => (v ? (VIEW_LABELS[v] ?? v.replace(/_/g, " ")) : "—");

export const GRADE_LABELS: Record<string, string> = { good: "Good capture", fair: "Fair capture", poor: "Poor capture" };
export const gradeLabel = (g: string | null | undefined) => (g ? (GRADE_LABELS[g] ?? g) : "—");

export const ACTION_LABELS = { batting: "Batting" } as const;

export const EVENT_SHORT: Record<string, string> = {
  setup: "Setup",
  downswing: "Top",
  ffc: "Front foot",
  impact: "Impact",
  follow_through: "Follow-through",
};

/** Longer names for key moments, used in lists and editors. */
export const EVENT_LONG: Record<string, string> = {
  setup: "Setup",
  downswing: "Top of backlift",
  ffc: "Front foot down",
  impact: "Impact (estimated)",
  follow_through: "Follow-through",
};
export const eventLong = (t: string) => EVENT_LONG[t] ?? t;
export const eventShort = (t: string) => EVENT_SHORT[t] ?? t;

export const STAGE_LABELS: Record<string, string> = {
  queued: "Waiting in queue",
  upload: "Uploading",
  preparing: "Preparing video",
  pose_tracking: "Tracking body landmarks",
  phase_detection: "Finding key moments",
  metric_calculation: "Calculating measurements",
  feedback: "Writing coaching notes",
  done: "Done",
};

export const CAMERA_POSITIONS = [
  { value: "unsure", label: "Not sure", hint: "We'll work the angle out from the footage" },
  { value: "front", label: "Behind the bowler", hint: "On the line of the pitch, the batter facing the camera. Measures X-factor" },
  { value: "oblique", label: "Angled", hint: "Off the line of the pitch but more down it than square. X-factor at lower confidence" },
  { value: "side_on", label: "Square-on", hint: "Level with the batter, off or leg side. Base, swing and head, no X-factor" },
  { value: "behind", label: "Behind the batter", hint: "Behind the stumps at the batter's end. X-factor from the back" },
] as const;

export function clamp(x: number, lo: number, hi: number) {
  return Math.min(hi, Math.max(lo, x));
}

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}

export const METRIC_SHORT: Record<string, string> = {
  x_factor_top: "X-factor",
  x_factor_max: "Peak",
  x_factor_release: "Released",
};
export const metricShort = (k: string) => METRIC_SHORT[k] ?? k.replace(/_/g, " ");
