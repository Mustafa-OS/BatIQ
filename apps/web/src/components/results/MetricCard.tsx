"use client";

import { BookOpen, Check, CircleCheck, CircleDashed, CircleSlash, Footprints, Info, Move, Play, ScanEye, Timer, Video, X } from "lucide-react";
import type { MetricDefinitionOut, MetricOut } from "@batiq/contracts";
import { cx, pct, splitValue, VIEW_LABELS } from "@/lib/format";
import { Chip } from "@/components/ui/Chip";
import { Meter } from "@/components/ui/Meter";
import { Disclosure } from "@/components/ui/Disclosure";

const FACTOR_LABELS: Record<string, string> = {
  visibility: "Landmark visibility",
  view: "Camera view",
  sampling: "Frame rate",
  event: "Event timing",
  stability: "Value stability",
  selection: "Athlete selection",
  camera_motion: "Camera steadiness",
  depth_consistency: "Depth consistency",
  window_coverage: "Window coverage",
  method_cap: "Method ceiling",
  cross_check: "3D model check",
  turn_direction: "Turn direction",
  calibration: "Width calibration",
};

export function availabilityChip(m: MetricOut) {
  if (m.availability === "available") return <Chip icon={<CircleCheck aria-hidden />}>Measured</Chip>;
  if (m.availability === "low_confidence")
    return (
      <Chip tone="note" icon={<CircleDashed aria-hidden />}>
        Low confidence
      </Chip>
    );
  return (
    <Chip tone="outline" icon={<CircleSlash aria-hidden />}>
      Not measured
    </Chip>
  );
}

/**
 * Plain sentence for the X-factor left at impact (hips minus shoulders; negative means the
 * shoulders have turned past the hips). Shared by this card and the Summary's X-factor panel.
 */
export function atImpactSentence(at: number) {
  if (at <= -1) return `At impact the shoulders were about ${Math.round(-at)}° past the hips`;
  if (at >= 1) return `At impact the shoulders were still about ${Math.round(at)}° behind the hips`;
  return "At impact the hips and shoulders were level";
}

/** Icon for a withheld value's headline (the headline text is the source of truth). */
export function WithheldIcon({ title, className }: { title: string | null | undefined; className?: string }) {
  const t = (title ?? "").toLowerCase();
  const p = { className, "aria-hidden": true } as const;
  if (t.startsWith("needs") || t.startsWith("camera angle")) return <Video {...p} />;
  if (t.includes("frame rate")) return <Timer {...p} />;
  if (t.includes("found") || t.includes("moment") || t.includes("real-time")) return <Footprints {...p} />;
  if (t.includes("moved") || t.includes("unsteady")) return <Move {...p} />;
  if (t.includes("visible") || t.includes("tracking") || t.includes("match") || t.includes("mixed up")) return <ScanEye {...p} />;
  return <CircleSlash {...p} />;
}

const ALL_VIEWS = ["side_on", "oblique", "end_on"] as const;

/** Which camera positions can produce this value, with the clip's own view marked. */
export function ViewSupport({ views, current }: { views: readonly string[]; current?: string | null }) {
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Camera angles this measurement works with">
      {ALL_VIEWS.map((v) => {
        const ok = views.includes(v);
        const here = current === v;
        return (
          <li
            key={v}
            className={cx(
              "inline-flex h-6 items-center gap-1 rounded-none border px-1.5 text-[12px]",
              ok ? "border-accent-fg/40 text-fg" : "border-line text-fg-3",
              here && (ok ? "bg-accent-soft" : "bg-elev-2 no-underline"),
            )}
          >
            {ok ? <Check className="h-3 w-3 text-accent-fg" aria-hidden /> : <X className="h-3 w-3" aria-hidden />}
            <span className={cx(!ok && "line-through decoration-fg-3/60")}>{VIEW_LABELS[v]}</span>
            {here ? <span className="text-fg-3">· this clip</span> : null}
          </li>
        );
      })}
    </ul>
  );
}

export function MetricCard({
  m,
  def,
  onShow,
  highlight,
  view,
}: {
  m: MetricOut;
  def?: MetricDefinitionOut;
  onShow?: (t: number) => void;
  highlight?: boolean;
  /** the clip's camera view, to mark it among the views a value needs */
  view?: string | null;
}) {
  const split = splitValue(m);
  const unavailable = m.availability === "unavailable" || m.value == null;
  const details = m.details as Record<string, unknown>;
  const { num, unit } = split;
  const atImpact = typeof details.x_factor_at_impact_deg === "number" ? details.x_factor_at_impact_deg : null;
  const viewLimited = !!def && def.views.length < ALL_VIEWS.length;
  return (
    <article
      id={`metric-${m.key}`}
      className={cx(
        "flex min-w-0 scroll-mt-28 flex-col rounded-2xl border p-4 transition-shadow sm:p-5",
        unavailable ? "border-dashed border-line-strong bg-sunken" : "bg-elev",
        highlight ? "border-accent-fg shadow-[0_0_0_3px_var(--accent-soft)]" : !unavailable && "border-line",
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-[14px] font-semibold leading-snug">{def?.short_label ?? m.label}</h3>
          <p className="mt-0.5 truncate text-[12px] text-fg-3" title={m.phase_or_window}>
            {m.phase_or_window.split(";")[0]}
          </p>
        </div>
        <span className="shrink-0">{availabilityChip(m)}</span>
      </div>

      {unavailable ? (
        <div className="mt-4">
          <div className="flex gap-3">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-none border border-line bg-elev text-fg-2">
              <WithheldIcon title={m.unavailable_title} className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <p className="text-[16px] font-semibold leading-snug text-fg">{m.unavailable_title ?? "Not measured in this clip"}</p>
              {m.unavailable_reason ? <p className="mt-1 text-[13px] leading-relaxed text-fg-2">{m.unavailable_reason}</p> : null}
            </div>
          </div>
          {viewLimited && def ? (
            <div className="mt-3">
              <p className="mb-1.5 text-[12px] text-fg-3">Works with</p>
              <ViewSupport views={def.views} current={view} />
            </div>
          ) : null}
          {m.unavailable_fix ? (
            <p className="mt-3 border-l-2 border-accent-fg pl-3 text-[13px] leading-relaxed text-fg-2">
              <span className="font-semibold text-fg">Next time: </span>
              {m.unavailable_fix}
            </p>
          ) : null}
        </div>
      ) : (
        <>
          <div className="mt-4 flex items-end gap-2">
            <p className={cx("font-display text-[52px] font-extrabold leading-[0.85]", m.availability === "low_confidence" ? "text-fg-2" : "text-fg")}>
              {m.availability === "low_confidence" ? <span className="mr-0.5 text-[28px] text-fg-3">≈</span> : null}
              {num}
            </p>
            {unit ? <p className="pb-1 text-[13px] font-medium text-fg-2">{unit}</p> : null}
            {m.category ? (
              <Chip tone="outline" className="mb-1 ml-auto">
                {m.category}
              </Chip>
            ) : null}
          </div>
          {atImpact != null ? (
            <p className="mt-1.5 text-[12px] text-fg-3">{atImpactSentence(atImpact)}.</p>
          ) : null}
        </>
      )}

      {m.flags.length ? (
        <ul className="mt-3 space-y-2">
          {m.flags.map((f) => (
            <li key={f.code} className="flex gap-2 rounded-xl bg-info-soft px-3 py-2 text-[12px] leading-relaxed text-fg-2">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-info" aria-hidden />
              <span>
                <span className="font-semibold text-fg">{f.severity === "info" ? "Note: " : "Worth a look: "}</span>
                {f.message}
              </span>
            </li>
          ))}
        </ul>
      ) : null}

      <div className="mt-auto pt-4">
        {!unavailable ? (
          <div className="mb-3">
            <div className="mb-1.5 flex items-center justify-between text-[12px]">
              {/* the chip above gives the verdict (from this metric's own floor); the bar gives the amount */}
              <span className="text-fg-2">Confidence</span>
              <span className="font-mono text-fg-3 tabular">{pct(m.confidence)}</span>
            </div>
            <Meter value={m.confidence} label={`${m.label} confidence`} size="sm" />
          </div>
        ) : null}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          {onShow && m.anchor_t_ms != null ? (
            <button type="button" onClick={() => onShow(m.anchor_t_ms!)} className="inline-flex items-center gap-1.5 text-[13px] font-medium text-fg-2 hover:text-fg">
              <Play className="h-3.5 w-3.5" aria-hidden /> Show on video
            </button>
          ) : null}
          <Disclosure summary="What this means & how it's measured" className="w-full">
            <div className="space-y-3 text-[13px] leading-relaxed text-fg-2">
              {def ? (
                <>
                  <p className="text-fg">{def.what_it_means}</p>
                  {def.reference_values?.length ? (
                    <div className="rounded-none border border-line bg-sunken px-3 py-2.5">
                      <p className="mb-1 flex items-center gap-1.5 label-caps text-fg-3">
                        <BookOpen className="h-3 w-3" aria-hidden /> Research context, not a target
                      </p>
                      <ul className="space-y-1 text-[12px]">
                        {def.reference_values.map((r) => (
                          <li key={r}>{r}</li>
                        ))}
                      </ul>
                      <p className="mt-1.5 text-[11px] text-fg-3">
                        Lab values from motion capture. A phone estimate isn&apos;t directly comparable, and no value is ideal.
                      </p>
                    </div>
                  ) : null}
                  {viewLimited && !unavailable ? (
                    <div>
                      <p className="mb-1.5 label-caps text-fg-3">Camera angles</p>
                      <ViewSupport views={def.views} current={view} />
                    </div>
                  ) : null}
                  <div>
                    <p className="mb-1 label-caps text-fg-3">How it&apos;s measured</p>
                    <p>{def.how_measured}</p>
                    <p className="mt-2 rounded-lg bg-sunken px-2.5 py-1.5 font-mono text-[11px] text-fg-2">{def.formula}</p>
                    <p className="mt-1.5 text-[12px] text-fg-3">{def.convention}</p>
                  </div>
                </>
              ) : null}
              {m.method ? (
                <p className="text-[12px] text-fg-3">
                  Method: {m.method.replace(/_/g, " ")} · <span className="font-mono">{m.method_version}</span>
                </p>
              ) : null}
              {Object.keys(m.confidence_factors).length ? (
                <div>
                  <p className="mb-1.5 label-caps text-fg-3">Confidence breakdown</p>
                  <ul className="space-y-1.5">
                    {Object.entries(m.confidence_factors).map(([k, v]) => (
                      <li key={k} className="grid grid-cols-[1fr_80px_36px] items-center gap-2 text-[12px]">
                        <span className="truncate">{FACTOR_LABELS[k] ?? k.replace(/_/g, " ")}</span>
                        <Meter value={v} label={FACTOR_LABELS[k] ?? k} size="sm" />
                        <span className="text-right font-mono text-fg-3 tabular">{v.toFixed(2)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
              {details && Object.keys(details).length ? <DetailList details={details} /> : null}
              {m.limitations.length ? (
                <div>
                  <p className="mb-1 label-caps text-fg-3">Limitations</p>
                  <ul className="list-disc space-y-1 pl-4 text-[12px]">
                    {m.limitations.map((l) => (
                      <li key={l}>{l}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          </Disclosure>
        </div>
      </div>
    </article>
  );
}

function DetailList({ details }: { details: Record<string, unknown> }) {
  const rows = Object.entries(details).filter(([, v]) => v == null || ["number", "string", "boolean"].includes(typeof v));
  if (!rows.length) return null;
  return (
    <div>
      <p className="mb-1 label-caps text-fg-3">Details</p>
      <dl className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 text-[12px]">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="truncate text-fg-3">{k.replace(/_/g, " ")}</dt>
            <dd className="text-right font-mono text-fg-2 tabular">{typeof v === "number" ? (Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(1)) : String(v)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
