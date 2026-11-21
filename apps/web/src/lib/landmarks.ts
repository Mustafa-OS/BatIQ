import type { LandmarksPayload } from "@batiq/contracts";

export interface PoseTrack {
  width: number;
  height: number;
  names: string[];
  index: Record<string, number>;
  edges: [number, number][];
  times: Float64Array;
  detected: Uint8Array;
  /** [frame][landmark] → [x, y] in normalised image coords (smoothed for display), NaN if missing */
  xy: Float32Array[];
  /** [frame][landmark] → visibility 0..1 (raw), 0 if missing */
  vis: Float32Array[];
  model: string;
}

export function parseLandmarks(p: LandmarksPayload): PoseTrack {
  const n = p.frames.length;
  const L = p.landmark_names.length;
  const times = new Float64Array(n);
  const detected = new Uint8Array(n);
  const xy: Float32Array[] = new Array(n);
  const vis: Float32Array[] = new Array(n);
  for (let i = 0; i < n; i++) {
    const [t, det, raw, sm] = p.frames[i];
    times[i] = t;
    detected[i] = det;
    const a = new Float32Array(L * 2).fill(NaN);
    const v = new Float32Array(L);
    const src = sm ?? raw;
    if (src) {
      for (let j = 0; j < L; j++) {
        const pt = src[j];
        if (pt && pt[0] != null && pt[1] != null) {
          a[2 * j] = pt[0];
          a[2 * j + 1] = pt[1];
        }
      }
    }
    if (raw) for (let j = 0; j < L; j++) v[j] = raw[j]?.[2] ?? 0;
    else if (sm) v.fill(0.5);
    xy[i] = a;
    vis[i] = v;
  }
  const index: Record<string, number> = {};
  p.landmark_names.forEach((nm, i) => (index[nm] = i));
  return {
    width: p.width,
    height: p.height,
    names: p.landmark_names,
    index,
    edges: p.skeleton_edges,
    times,
    detected,
    xy,
    vis,
    model: [p.model?.name, p.model?.variant].filter(Boolean).join(" "),
  };
}

/** Index of the frame whose timestamp is nearest to t (ms). */
export function nearestFrame(times: ArrayLike<number>, t: number): number {
  const n = times.length;
  if (n === 0) return -1;
  let lo = 0;
  let hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (times[mid] < t) lo = mid + 1;
    else hi = mid;
  }
  if (lo > 0 && Math.abs(times[lo - 1] - t) <= Math.abs(times[lo] - t)) return lo - 1;
  return lo;
}

export function point(track: PoseTrack, frame: number, name: string): [number, number] | null {
  const j = track.index[name];
  if (j == null) return null;
  const a = track.xy[frame];
  const x = a[2 * j];
  const y = a[2 * j + 1];
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  return [x, y];
}

/** Internal angle (degrees) at b between a and c, computed in pixel space so aspect ratio is respected. */
export function angleAt(a: [number, number], b: [number, number], c: [number, number], w: number, h: number): number | null {
  const v1x = (a[0] - b[0]) * w;
  const v1y = (a[1] - b[1]) * h;
  const v2x = (c[0] - b[0]) * w;
  const v2y = (c[1] - b[1]) * h;
  const n1 = Math.hypot(v1x, v1y);
  const n2 = Math.hypot(v2x, v2y);
  if (n1 < 1e-6 || n2 < 1e-6) return null;
  const cos = Math.max(-1, Math.min(1, (v1x * v2x + v1y * v2y) / (n1 * n2)));
  return (Math.acos(cos) * 180) / Math.PI;
}
