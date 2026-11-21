"use client";

import { Check, X } from "lucide-react";
import type { SessionOut } from "@batiq/contracts";
import { Button } from "@/components/ui/Button";
import { cx, STAGE_LABELS } from "@/lib/format";
import { useState } from "react";
import { api } from "@/lib/api";
import { ErrorNotice } from "@/components/ui/ErrorNotice";

const ORDER = ["preparing", "pose_tracking", "phase_detection", "metric_calculation", "feedback"];
const HINTS: Record<string, string> = {
  queued: "Your clip is next in line.",
  preparing: "Making a playback copy without audio or location data.",
  pose_tracking: "Finding 33 body landmarks in every frame, then repairing left/right swaps and smoothing jitter.",
  phase_detection: "Finding the top of the backlift and the front foot landing, and estimating impact from the hands.",
  metric_calculation: "Measuring how far the hips turn ahead of the shoulders, with a confidence score for each reading.",
  feedback: "Turning the X-factor into a few cues you can act on.",
};

export function ProcessingView({ session, onChange }: { session: SessionOut; onChange: () => void }) {
  const job = session.job;
  const stage = job?.stage ?? "queued";
  const idx = ORDER.indexOf(stage);
  const progress = Math.max(0.02, job?.progress ?? 0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  async function cancel() {
    setBusy(true);
    try {
      await api.cancel(session.id);
      onChange();
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="bq-fade-up mx-auto max-w-2xl">
      <div className="overflow-hidden rounded-2xl border border-line bg-elev">
        <div className="relative aspect-video bg-stage">
          {session.media.poster_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={session.media.poster_url} alt="" className="absolute inset-0 h-full w-full object-contain opacity-40" />
          ) : null}
          <div aria-hidden className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(5,6,6,0.2),rgba(5,6,6,0.85))]" />
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 p-6 pb-20 text-center">
            <p className="label-caps flex items-center gap-2 text-white/60">
              <span className="live-dot h-1.5 w-1.5 rounded-full bg-[#ff7a45]" aria-hidden /> Analysing {session.action_type}
            </p>
            <p className="font-display text-[88px] font-extrabold leading-none text-white tabular sm:text-[112px]">
              {Math.round(progress * 100)}
              <span className="text-[0.4em] text-white/50">%</span>
            </p>
            <p className="max-w-sm text-[13px] text-white/70" aria-live="polite">
              {HINTS[stage] ?? STAGE_LABELS[stage] ?? "Working…"}
            </p>
          </div>
          {/* progress as a plain rule along the foot of the stage */}
          <div className="absolute inset-x-5 bottom-6 sm:inset-x-8" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(progress * 100)} aria-label="Analysis progress">
            <div className="relative h-[3px] overflow-hidden bg-white/15">
              <div className="absolute inset-0 origin-left bg-trace transition-transform duration-700 ease-out" style={{ transform: `scaleX(${progress})` }} />
            </div>
          </div>
        </div>
        <ol className="grid gap-px bg-line sm:grid-cols-5">
          {ORDER.map((s, i) => {
            const done = idx > i || stage === "done";
            const active = idx === i;
            return (
              <li key={s} className={cx("flex items-center gap-2 bg-elev px-4 py-3 text-[12px]", active ? "text-fg" : done ? "text-fg-2" : "text-fg-3")}>
                <span
                  className={cx(
                    "flex h-5 w-5 shrink-0 items-center justify-center rounded-none border",
                    done ? "border-transparent bg-accent text-accent-ink" : active ? "border-accent-fg" : "border-line-strong",
                  )}
                >
                  {done ? <Check className="h-3 w-3" aria-hidden /> : active ? <span className="bq-pulse h-1.5 w-1.5 rounded-full bg-accent-fg" /> : null}
                </span>
                {STAGE_LABELS[s]}
              </li>
            );
          })}
        </ol>
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-[13px] text-fg-3">You can leave this page. The analysis keeps running and will be in History.</p>
        <Button size="sm" variant="ghost" onClick={cancel} loading={busy}>
          {!busy ? <X className="h-3.5 w-3.5" aria-hidden /> : null}
          Cancel analysis
        </Button>
      </div>
      {err ? <ErrorNotice error={err} className="mt-3" compact /> : null}
    </div>
  );
}
