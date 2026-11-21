"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import type { TrendPoint } from "@batiq/contracts";
import { fmtShortDate, fmtValueUnit, pct, confidenceLabel } from "@/lib/format";
import { fmtTick, linear, niceDomain } from "./scale";
import { useWidth } from "./useSize";

const M = { top: 16, right: 16, bottom: 28, left: 44 };

/** One metric across sessions (ordinal x, evenly spaced). Hollow markers = low confidence. */
export function TrendChart({ points, unit, label, height = 220 }: { points: TrendPoint[]; unit: string; label: string; height?: number }) {
  const router = useRouter();
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const pts = useMemo(() => points.filter((p) => p.comparable && p.value != null), [points]);

  const geo = useMemo(() => {
    const vals = pts.map((p) => p.value as number);
    const yd = niceDomain(Math.min(...vals), Math.max(...vals), 4);
    const n = pts.length;
    const x = (i: number) => (n <= 1 ? (M.left + width - M.right) / 2 : M.left + (i / (n - 1)) * (width - M.left - M.right));
    const y = linear(yd.lo, yd.hi, height - M.bottom, M.top);
    const step = yd.ticks.length > 1 ? yd.ticks[1] - yd.ticks[0] : 1;
    const d = pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value as number).toFixed(1)}`).join("");
    const area = n > 1 ? `${d}L${x(n - 1).toFixed(1)},${height - M.bottom}L${x(0).toFixed(1)},${height - M.bottom}Z` : "";
    return { yd, x, y, step, d, area };
  }, [pts, width, height]);

  if (!pts.length) return null;
  const { yd, x, y, step, d, area } = geo;
  const labelEvery = Math.max(1, Math.ceil(pts.length / Math.max(2, Math.floor(width / 80))));
  const last = pts.length - 1;
  const h = hover != null ? pts[hover] : null;

  return (
    <div ref={ref} className="relative w-full min-w-0">
      <svg width={width} height={height} role="img" aria-label={`${label} across ${pts.length} comparable sessions`} className="block overflow-visible">
        {yd.ticks.map((tk) => (
          <g key={tk}>
            <line x1={M.left} x2={width - M.right} y1={y(tk)} y2={y(tk)} stroke="var(--chart-grid)" />
            <text x={M.left - 8} y={y(tk)} dy="0.32em" textAnchor="end" className="fill-fg-3 font-mono text-[10px] tabular">
              {fmtTick(tk, step)}
            </text>
          </g>
        ))}
        <line x1={M.left} x2={width - M.right} y1={height - M.bottom} y2={height - M.bottom} stroke="var(--chart-axis)" />
        {pts.map((p, i) =>
          i % labelEvery === 0 || i === last ? (
            <text key={p.session_id} x={x(i)} y={height - M.bottom + 16} textAnchor="middle" className="fill-fg-3 font-mono text-[10px]">
              {fmtShortDate(p.created_at)}
            </text>
          ) : null,
        )}
        {area ? <path d={area} fill="var(--series-1-wash)" /> : null}
        <path d={d} fill="none" stroke="var(--series-1)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
        {pts.map((p, i) => {
          const low = p.availability === "low_confidence";
          return (
            <g key={p.session_id}>
              <circle
                cx={x(i)}
                cy={y(p.value as number)}
                r={hover === i ? 6 : 4.5}
                fill={low ? "var(--chart-surface)" : "var(--series-1)"}
                stroke={low ? "var(--series-1)" : "var(--chart-surface)"}
                strokeWidth={2}
              />
              <rect
                x={x(i) - 14}
                y={M.top}
                width={28}
                height={height - M.top - M.bottom}
                fill="transparent"
                tabIndex={0}
                role="link"
                aria-label={`${fmtShortDate(p.created_at)}: ${fmtValueUnit(p.value as number, unit)}, ${confidenceLabel(p.confidence)} confidence. Open session.`}
                className="cursor-pointer outline-none"
                onPointerEnter={() => setHover(i)}
                onPointerLeave={() => setHover(null)}
                onFocus={() => setHover(i)}
                onBlur={() => setHover(null)}
                onClick={() => router.push(`/sessions/${p.session_id}`)}
                onKeyDown={(e) => e.key === "Enter" && router.push(`/sessions/${p.session_id}`)}
              />
            </g>
          );
        })}
        {/* direct label on the latest value */}
        <text x={x(last)} y={y(pts[last].value as number) - 12} textAnchor={pts.length > 1 ? "end" : "middle"} className="fill-fg text-[12px] font-semibold">
          {fmtValueUnit(pts[last].value as number, unit)}
        </text>
      </svg>
      {h && hover != null ? (
        <div
          className="pointer-events-none absolute z-10 min-w-[150px] rounded-lg border border-line-strong bg-elev px-3 py-2 text-[12px] shadow-card"
          style={{ left: Math.min(Math.max(0, x(hover) + 12), width - 170), top: Math.max(0, y(h.value as number) - 30) }}
        >
          <p className="text-[15px] font-semibold text-fg">{fmtValueUnit(h.value as number, unit)}</p>
          <p className="text-fg-3">
            {fmtShortDate(h.created_at)} · {confidenceLabel(h.confidence)} conf. ({pct(h.confidence)})
          </p>
          <p className="text-fg-3">Click to open</p>
        </div>
      ) : null}
    </div>
  );
}
