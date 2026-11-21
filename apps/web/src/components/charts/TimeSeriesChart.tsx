"use client";

import { memo, useMemo, useState } from "react";
import { fmtTick, linear, niceDomain, niceStep } from "./scale";
import { useWidth } from "./useSize";
import { usePlaybackTime, type Playback } from "@/lib/playback";
import { fmtValueUnit } from "@/lib/format";
import { laneRows, monoLabelWidth } from "@/lib/lanes";

export interface TSeries {
  key: string;
  label: string;
  color: string; // CSS color (var(--series-n))
  t: number[];
  v: (number | null)[];
  c?: (number | null)[];
  /** dashed line: a check or reference drawn against the main series */
  dash?: boolean;
}

export interface TMarker {
  t: number;
  label: string;
  corrected?: boolean;
}

const M = { right: 14, bottom: 24, left: 40 };
const LOW_CONF = 0.5;
const ROW_H = 11;

function nearestIdx(t: number[], x: number) {
  let lo = 0;
  let hi = t.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (t[mid] < x) lo = mid + 1;
    else hi = mid;
  }
  if (lo > 0 && Math.abs(t[lo - 1] - x) <= Math.abs(t[lo] - x)) return lo - 1;
  return lo;
}

/** Split a series into SVG path strings by confidence class; gaps (nulls) break the line. */
function paths(s: TSeries, x: (v: number) => number, y: (v: number) => number) {
  let hi = "";
  let lo = "";
  for (let i = 0; i < s.t.length - 1; i++) {
    const a = s.v[i];
    const b = s.v[i + 1];
    if (a == null || b == null || !Number.isFinite(a) || !Number.isFinite(b)) continue;
    const ca = s.c?.[i] ?? 1;
    const cb = s.c?.[i + 1] ?? 1;
    const seg = `M${x(s.t[i]).toFixed(1)},${y(a).toFixed(1)}L${x(s.t[i + 1]).toFixed(1)},${y(b).toFixed(1)}`;
    if (Math.min(ca, cb) >= LOW_CONF) hi += seg;
    else lo += seg;
  }
  return { hi, lo };
}

export const TimeSeriesChart = memo(function TimeSeriesChart({
  series,
  unit,
  duration,
  markers,
  pb,
  height = 168,
  ariaLabel,
}: {
  series: TSeries[];
  unit: string;
  duration: number;
  markers: TMarker[];
  pb: Playback;
  height?: number;
  ariaLabel: string;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const multi = series.length > 1;
  const right = multi ? 74 : M.right;

  const geo = useMemo(() => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of series)
      for (const v of s.v)
        if (v != null && Number.isFinite(v)) {
          lo = Math.min(lo, v);
          hi = Math.max(hi, v);
        }
    const yd = niceDomain(lo, hi, 4);
    const x = linear(0, duration, M.left, width - right);
    // event labels sit above the plot, stacked into as many rows as they need
    const lanes = laneRows(markers.map((m) => ({ key: m.label, x: x(m.t), w: monoLabelWidth(m.label + (m.corrected ? "*" : ""), 6) })));
    const top = 10 + Math.max(2, lanes.count) * ROW_H;
    const y = linear(yd.lo, yd.hi, height - M.bottom, top);
    const xStep = niceStep(duration / 1000, Math.max(2, Math.floor(width / 90)));
    const xTicks: number[] = [];
    for (let s = 0; s <= duration / 1000 + 1e-6; s += xStep) xTicks.push(s);
    const p = series.map((s) => paths(s, x, y));
    const yStep = yd.ticks.length > 1 ? yd.ticks[1] - yd.ticks[0] : 1;
    return { x, y, yd, xTicks, xStep, p, yStep, lanes, top };
  }, [series, markers, duration, width, height, right]);

  const { x, y, yd, xTicks, xStep, p, yStep, lanes, top } = geo;

  // direct end labels: last finite value of each series
  const ends = series.map((s) => {
    for (let i = s.v.length - 1; i >= 0; i--) {
      const v = s.v[i];
      if (v != null && Number.isFinite(v)) return { s, t: s.t[i], v };
    }
    return null;
  });
  // keep end labels from colliding: if too close, drop direct labels (legend still present)
  const endYs = ends.map((e) => (e ? y(e.v) : NaN));
  const collide = multi && endYs.length === 2 && Math.abs(endYs[0] - endYs[1]) < 14;

  const onMove = (e: React.PointerEvent<SVGRectElement>) => {
    const r = (e.currentTarget as SVGRectElement).getBoundingClientRect();
    const px = e.clientX - r.left + M.left;
    const t = Math.max(0, Math.min(duration, x.invert(px)));
    setHover(t);
  };

  const hoverRows =
    hover != null
      ? series.map((s) => {
          const i = nearestIdx(s.t, hover);
          return { s, v: s.v[i], c: s.c?.[i] ?? null, t: s.t[i] };
        })
      : null;

  return (
    <div ref={ref} className="relative w-full min-w-0 select-none">
      <svg width={width} height={height} role="img" aria-label={ariaLabel} className="block overflow-visible">
        {/* grid + y axis */}
        {yd.ticks.map((tk) => (
          <g key={tk}>
            <line x1={M.left} x2={width - right} y1={y(tk)} y2={y(tk)} stroke="var(--chart-grid)" strokeWidth={1} />
            <text x={M.left - 8} y={y(tk)} dy="0.32em" textAnchor="end" className="fill-fg-3 font-mono text-[10px] tabular">
              {fmtTick(tk, yStep)}
            </text>
          </g>
        ))}
        {/* zero line when the domain crosses zero */}
        {yd.lo < 0 && yd.hi > 0 ? <line x1={M.left} x2={width - right} y1={y(0)} y2={y(0)} stroke="var(--chart-axis)" strokeWidth={1} /> : null}
        {/* x axis */}
        <line x1={M.left} x2={width - right} y1={height - M.bottom} y2={height - M.bottom} stroke="var(--chart-axis)" strokeWidth={1} />
        {xTicks.map((s) => (
          <text key={s} x={x(s * 1000)} y={height - M.bottom + 15} textAnchor="middle" className="fill-fg-3 font-mono text-[10px] tabular">
            {fmtTick(s, xStep)}s
          </text>
        ))}
        {/* event markers (labels stack into rows when they would collide) */}
        {markers.map((m) => {
          const row = lanes.rows.get(m.label) ?? 0;
          return (
          <g key={m.label}>
            <line x1={x(m.t)} x2={x(m.t)} y1={top - 4 - row * ROW_H} y2={height - M.bottom} stroke="var(--chart-axis)" strokeWidth={1} />
            <text x={x(m.t)} y={top - 9 - row * ROW_H} textAnchor="middle" className="fill-fg-2 font-mono text-[10px] uppercase">
              {m.label}
              {m.corrected ? "*" : ""}
            </text>
          </g>
          );
        })}
        {/* data */}
        {series.map((s, i) => (
          <g key={s.key}>
            {p[i].lo ? <path d={p[i].lo} fill="none" stroke={s.color} strokeOpacity={0.32} strokeWidth={2} strokeDasharray={s.dash ? "4 4" : undefined} strokeLinecap={s.dash ? "butt" : "round"} strokeLinejoin="round" /> : null}
            <path d={p[i].hi} fill="none" stroke={s.color} strokeWidth={2} strokeDasharray={s.dash ? "4 4" : undefined} strokeLinecap={s.dash ? "butt" : "round"} strokeLinejoin="round" />
          </g>
        ))}
        {/* end markers + direct labels */}
        {ends.map((e) =>
          e ? (
            <g key={e.s.key}>
              <circle cx={x(e.t)} cy={y(e.v)} r={4} fill={e.s.color} stroke="var(--chart-surface)" strokeWidth={2} />
              {multi && !collide ? (
                <text x={x(e.t) + 8} y={y(e.v)} dy="0.32em" className="fill-fg-2 text-[11px]">
                  {e.s.label}
                </text>
              ) : null}
            </g>
          ) : null,
        )}
        <Playhead pb={pb} x={x} top={top - 4} bottom={height - M.bottom} />
        {/* hover crosshair */}
        {hover != null ? (
          <g pointerEvents="none">
            <line x1={x(hover)} x2={x(hover)} y1={top - 4} y2={height - M.bottom} stroke="var(--fg-3)" strokeWidth={1} />
            {hoverRows?.map(({ s, v, t }) =>
              v != null ? <circle key={s.key} cx={x(t)} cy={y(v)} r={4} fill={s.color} stroke="var(--chart-surface)" strokeWidth={2} /> : null,
            )}
          </g>
        ) : null}
        <rect
          x={M.left}
          y={0}
          width={Math.max(0, width - right - M.left)}
          height={height - M.bottom}
          fill="transparent"
          className="cursor-crosshair"
          onPointerMove={onMove}
          onPointerLeave={() => setHover(null)}
          onClick={() => hover != null && pb.seek(hover)}
        />
      </svg>
      {hover != null && hoverRows ? (
        <div
          className="pointer-events-none absolute top-0 z-10 min-w-[128px] rounded-lg border border-line-strong bg-elev px-2.5 py-2 text-[12px] shadow-card"
          style={{ left: Math.min(Math.max(0, x(hover) + 10), width - 150) }}
        >
          <p className="mb-1 font-mono text-[10px] text-fg-3 tabular">{(hover / 1000).toFixed(3)} s · click to seek</p>
          {hoverRows.map(({ s, v, c }) => (
            <p key={s.key} className="flex items-center gap-2">
              <span className="inline-block h-0.5 w-3 rounded-full" style={s.dash ? { backgroundImage: `repeating-linear-gradient(90deg, ${s.color} 0 3px, transparent 3px 5px)` } : { background: s.color }} />
              <span className="font-semibold text-fg tabular">{v == null ? "—" : fmtValueUnit(v, unit)}</span>
              {multi ? <span className="text-fg-3">{s.label}</span> : null}
              {c != null && c < LOW_CONF ? <span className="text-fg-3">· low conf.</span> : null}
            </p>
          ))}
        </div>
      ) : null}
    </div>
  );
});

function Playhead({ pb, x, top, bottom }: { pb: Playback; x: (v: number) => number; top: number; bottom: number }) {
  const t = usePlaybackTime(pb);
  const px = x(t);
  return <line x1={px} x2={px} y1={top} y2={bottom} stroke="var(--accent-fg)" strokeWidth={1.5} pointerEvents="none" />;
}
