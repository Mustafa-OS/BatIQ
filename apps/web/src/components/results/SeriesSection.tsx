"use client";

import { useMemo } from "react";
import type { ActionType, EventOut, SeriesOut } from "@batiq/contracts";
import type { Playback } from "@/lib/playback";
import { eventShort, fmtValueUnit } from "@/lib/format";
import { TimeSeriesChart, type TMarker, type TSeries } from "@/components/charts/TimeSeriesChart";
import { Disclosure } from "@/components/ui/Disclosure";

interface Panel {
  key: string;
  title: string;
  subtitle: string;
  unit: string;
  series: TSeries[];
}

function toSeries(s: SeriesOut, color: string, label?: string, dash = false): TSeries {
  return { key: s.key, label: label ?? s.label, color, t: s.t_ms, v: s.values, c: s.confidence, dash };
}

function valueAt(s: SeriesOut, t: number): number | null {
  let best = -1;
  let bd = Infinity;
  for (let i = 0; i < s.t_ms.length; i++) {
    const d = Math.abs(s.t_ms[i] - t);
    if (d < bd) {
      bd = d;
      best = i;
    }
  }
  return best >= 0 && bd < 60 ? s.values[best] : null;
}

export function SeriesSection({ series, events, duration, pb }: { action?: ActionType; series: SeriesOut[]; events: EventOut[]; duration: number; pb: Playback }) {
  const panels = useMemo(() => {
    const by = Object.fromEntries(series.map((s) => [s.key, s]));
    const out: Panel[] = [];
    const used = new Set<string>();
    const single = (key: string) => {
      const s = by[key];
      if (!s) return;
      used.add(key);
      out.push({ key, title: s.label, subtitle: s.unit, unit: s.unit, series: [toSeries(s, "var(--series-1)")] });
    };
    if (by.x_factor) {
      used.add("x_factor");
      const check = by.x_factor_check;
      if (check) used.add("x_factor_check");
      out.push({
        key: "x_factor",
        title: "X-factor",
        subtitle: check
          ? "Hips minus shoulders, + = hips ahead. Dashed: the pose model's 3D estimate, kept as a check"
          : "Hips minus shoulders, + = hips ahead",
        unit: by.x_factor.unit,
        series: [toSeries(by.x_factor, "var(--series-1)", "From the picture"), ...(check ? [toSeries(check, "var(--series-2)", "3D model", true)] : [])],
      });
    }
    if (by.hip_turn && by.shoulder_turn) {
      used.add("hip_turn");
      used.add("shoulder_turn");
      out.push({
        key: "turn",
        title: "Hips vs shoulders",
        subtitle: "How far each has turned from side-on to the camera, + = opening",
        unit: by.hip_turn.unit,
        // the coil's meaning, in the validated chart palette: shoulders ultramarine, hips vermilion
        series: [toSeries(by.shoulder_turn, "var(--series-1)", "Shoulders"), toSeries(by.hip_turn, "var(--series-2)", "Hips")],
      });
    }
    for (const s of series) if (!used.has(s.key)) single(s.key);
    return out;
  }, [series]);

  const markers: TMarker[] = useMemo(
    () => events.filter((e) => !e.is_window && e.t_ms != null && e.type !== "setup").map((e) => ({ t: e.t_ms!, label: eventShort(e.type), corrected: e.source === "user_corrected" })),
    [events],
  );

  if (!panels.length) return <p className="text-sm text-fg-2">No time series were produced for this clip.</p>;

  const keyMoments = events.filter((e) => !e.is_window && e.t_ms != null);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {panels.map((p) => (
          <figure key={p.key} className="min-w-0 rounded-2xl border border-line bg-elev p-4">
            <figcaption className="mb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-[14px] font-semibold">{p.title}</p>
                {p.series.length > 1 ? (
                  <ul className="flex items-center gap-3 text-[12px] text-fg-2" aria-label="Legend">
                    {p.series.map((s) => (
                      <li key={s.key} className="flex items-center gap-1.5">
                        <span
                          className="inline-block h-0.5 w-3.5 rounded-full"
                          style={s.dash ? { backgroundImage: `repeating-linear-gradient(90deg, ${s.color} 0 3px, transparent 3px 6px)` } : { background: s.color }}
                          aria-hidden
                        />
                        {s.label}
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
              <p className="text-[12px] text-fg-3">
                {p.subtitle} · <span className="font-mono">{p.unit}</span>
              </p>
            </figcaption>
            <TimeSeriesChart series={p.series} unit={p.unit} duration={duration} markers={markers} pb={pb} ariaLabel={`${p.title} over the clip`} />
          </figure>
        ))}
      </div>
      <p className="text-[12px] text-fg-3">Fainter line segments had lower tracking confidence. Hover to read values; click a chart to move the video there.</p>
      <Disclosure summary="Values at key moments (table)">
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full min-w-[480px] text-left text-[13px]">
            <thead className="bg-sunken text-[11px] uppercase tracking-wider text-fg-3">
              <tr>
                <th scope="col" className="px-3 py-2 font-medium">
                  Series
                </th>
                {keyMoments.map((e) => (
                  <th key={e.type} scope="col" className="px-3 py-2 text-right font-medium">
                    {eventShort(e.type)}
                    <span className="block font-mono normal-case tracking-normal">{(e.t_ms! / 1000).toFixed(3)} s</span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {series.map((s) => (
                <tr key={s.key}>
                  <th scope="row" className="px-3 py-2 font-medium text-fg">
                    {s.label}
                  </th>
                  {keyMoments.map((e) => {
                    const v = valueAt(s, e.t_ms!);
                    return (
                      <td key={e.type} className="px-3 py-2 text-right font-mono text-fg-2 tabular">
                        {v == null ? "—" : fmtValueUnit(v, s.unit)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Disclosure>
    </div>
  );
}
