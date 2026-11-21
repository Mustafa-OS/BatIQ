"use client";

import { ChevronRight, Play } from "lucide-react";
import type { MetricDefinitionOut, MetricOut } from "@batiq/contracts";
import { clamp, cx, fmtValueUnit } from "@/lib/format";
import { COIL_POSES, CoilDial } from "@/components/home/CoilDial";
import { atImpactSentence, WithheldIcon } from "./MetricCard";

/** One headline for several withheld values: identical reasons said once. */
export function withheldHeadline(titles: string[]) {
  const t = [...new Set(titles)];
  if (t.length === 1) return t[0];
  if (t.every((x) => x.endsWith("found"))) return "Key moments not found";
  return t.join(" · ");
}

const shown = (m: MetricOut | undefined): m is MetricOut & { value: number } => !!m && m.availability !== "unavailable" && m.value != null;
const num = (x: unknown) => (typeof x === "number" && Number.isFinite(x) ? x : null);

function meaning(v: number) {
  if (v >= 0.5) return `Your hips were ${fmtValueUnit(v, "°")} more open than your shoulders as the bat started down.`;
  if (v <= -0.5) return `Your shoulders were ${fmtValueUnit(-v, "°")} more open than your hips as the bat started down: the hips hadn't started ahead yet.`;
  return "Your hips and shoulders were level as the bat started down.";
}

function peakNote(m: MetricOut) {
  const grew = num(m.details.grew_after_top_deg);
  const after = num(m.details.after_top_ms);
  if (grew == null || grew < 0.5) return "Highest at the top of the backlift";
  return `${fmtValueUnit(grew, "°")} more, ${after != null ? `${Math.round(after)} ms ` : ""}after the top`;
}

function releaseNote(m: MetricOut) {
  const at = num(m.details.x_factor_at_impact_deg);
  return at == null ? "From the peak to impact" : atImpactSentence(at);
}

/**
 * The Summary's one reading: the X-factor at the top of the backlift, drawn on the coil dial at
 * the measured angle, then the two values that follow it through the swing (its peak in the
 * downswing, and how much is released by impact). Tapping a value opens its full card under
 * Advanced stats.
 */
export function XFactorPanel({
  metrics,
  defs,
  onOpen,
  onShow,
}: {
  metrics: MetricOut[];
  defs: Record<string, MetricDefinitionOut>;
  onOpen: (key: string) => void;
  onShow: (t: number) => void;
}) {
  const by = Object.fromEntries(metrics.map((m) => [m.key, m])) as Record<string, MetricOut | undefined>;
  const top = by.x_factor_top;
  const rows = [
    { m: by.x_factor_max, label: "Peak in the downswing", note: peakNote },
    { m: by.x_factor_release, label: "Released by impact", note: releaseNote },
  ].filter((r): r is { m: MetricOut; label: string; note: (m: MetricOut) => string } => !!r.m);
  const anyShown = shown(top) || rows.some((r) => shown(r.m));
  const rough = top?.availability === "low_confidence";
  const context = top ? defs[top.key]?.reference_values?.[0] : undefined;

  return (
    <section id="xfactor" aria-labelledby="xf-h" className="scroll-mt-44 border border-line bg-elev">
      <div className="px-4 pb-4 pt-4 sm:px-5">
        <div className="flex items-baseline justify-between gap-3">
          <h2 id="xf-h" className="h-section">
            X-factor
          </h2>
          {shown(top) ? (
            <span className="flex items-center gap-1.5 text-[12px] text-fg-3">
              <span aria-hidden className={cx("h-1.5 w-1.5 rounded-full", rough ? "border border-fg-3" : "bg-accent-fg")} />
              {rough ? "Rough estimate" : "Measured"}
            </span>
          ) : null}
        </div>
        <p className="text-[13px] text-fg-3">At the top of the backlift, as the hands start down</p>

        {shown(top) ? (
          <>
            <div className="mt-3 flex items-center justify-between gap-4">
              <button
                type="button"
                onClick={() => onOpen(top.key)}
                aria-label={`X-factor ${rough ? "about " : ""}${fmtValueUnit(top.value, "°")}. Open how it was measured.`}
                className="press -ml-1 px-1 text-left"
              >
                <span className={cx("font-display text-[64px] leading-none tabular sm:text-[72px]", rough ? "text-fg-2" : "text-fg")}>
                  {rough ? <span className="mr-1 text-[36px] text-fg-3">≈</span> : null}
                  {fmtValueUnit(top.value, "°")}
                </span>
              </button>
              <div className="w-[104px] shrink-0 sm:w-[116px]">
                <CoilDial pose={{ shoulders: COIL_POSES.top.shoulders, hips: COIL_POSES.top.shoulders + clamp(top.value, -40, 60) }} labels={false} />
              </div>
            </div>
            <p className="mt-3 text-[14px] leading-snug text-fg">{meaning(top.value)}</p>
            {context ? (
              <p className="mt-2 text-[12px] leading-relaxed text-fg-3">
                <span className="text-fg-2">Research context, not a target:</span> {context}.
              </p>
            ) : null}
            <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-[13px] font-medium">
              {top.anchor_t_ms != null ? (
                <button type="button" onClick={() => onShow(top.anchor_t_ms!)} className="press inline-flex items-center gap-1.5 py-1 text-accent-fg hover:text-fg">
                  <Play className="h-3.5 w-3.5" aria-hidden /> See it on the replay
                </button>
              ) : null}
              <button type="button" onClick={() => onOpen(top.key)} className="press group inline-flex items-center gap-1 py-1 text-fg-2 hover:text-fg">
                How it&apos;s measured <ChevronRight className="h-3.5 w-3.5 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
              </button>
            </div>
          </>
        ) : (
          <div className="mt-4 flex gap-3">
            <WithheldIcon title={top?.unavailable_title} className="mt-1 h-5 w-5 shrink-0 text-fg-3" />
            <div className="min-w-0">
              <p className="font-display text-[26px] leading-tight text-fg">Not measured in this clip</p>
              <p className="mt-1 text-[14px] font-semibold text-fg">{top?.unavailable_title ?? "The hips and shoulders weren't clear"}</p>
              {top?.unavailable_fix ? (
                <p className="mt-3 border-l-2 border-accent-fg pl-3 text-[13px] leading-relaxed text-fg-2">
                  <span className="font-semibold text-fg">Next time: </span>
                  {top.unavailable_fix}
                </p>
              ) : null}
            </div>
          </div>
        )}
      </div>

      {anyShown && rows.length ? (
        <ul className="divide-y divide-line border-t border-line">
          {rows.map(({ m, label, note }) => (
            <li key={m.key}>
              <button type="button" onClick={() => onOpen(m.key)} className="press group flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-elev-2 sm:px-5">
                <span className="min-w-0 flex-1">
                  <span className="block text-[14px] font-medium text-fg">{label}</span>
                  <span className="mt-0.5 block text-[12px] leading-snug text-fg-3">{shown(m) ? note(m) : (m.unavailable_title ?? "Not measured in this clip")}</span>
                </span>
                {shown(m) ? (
                  <span className={cx("font-display text-[26px] leading-none tabular", m.availability === "low_confidence" ? "text-fg-2" : "text-fg")}>
                    {m.availability === "low_confidence" ? "≈" : ""}
                    {fmtValueUnit(m.value, "°")}
                  </span>
                ) : (
                  <span className="text-[12px] text-fg-3">Not measured</span>
                )}
                <ChevronRight className="h-3.5 w-3.5 shrink-0 text-fg-3 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
