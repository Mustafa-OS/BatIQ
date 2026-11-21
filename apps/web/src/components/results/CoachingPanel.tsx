"use client";

import { useState } from "react";
import Link from "next/link";
import { BookCheck, HeartPulse, ListChecks, RefreshCw, Sparkles, Timer } from "lucide-react";
import type { FeedbackOut, MetricOut } from "@batiq/contracts";
import { Chip } from "@/components/ui/Chip";
import { Button } from "@/components/ui/Button";
import { Disclosure } from "@/components/ui/Disclosure";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Skeleton } from "@/components/ui/Skeleton";

const FALLBACK_REASONS: Record<string, string> = {
  no_provider_configured: "No AI provider is configured on this server, so these notes come from BatIQ's rule-based coach.",
  ai_feedback_disabled_by_user: "AI coaching is off in your settings, so these notes come from BatIQ's rule-based coach.",
  nothing_measured: "Nothing could be measured reliably enough to send for AI coaching.",
  rate_limited: "The AI coach was busy; rule-based notes are shown instead. Try regenerating in a minute.",
};

function fallbackText(reason: string | null | undefined): string | null {
  if (!reason) return null;
  if (FALLBACK_REASONS[reason]) return FALLBACK_REASONS[reason];
  if (reason.startsWith("rejected")) return "The AI response failed BatIQ's safety and accuracy checks, so rule-based notes are shown instead.";
  return "The AI coach was unavailable, so rule-based notes are shown instead.";
}

export function ProviderChip({ fb }: { fb: FeedbackOut }) {
  if (fb.is_ai_generated)
    return (
      <Chip tone="accent" icon={<Sparkles aria-hidden />} title={fb.model ?? undefined}>
        AI coach · {fb.provider}
      </Chip>
    );
  return <Chip icon={<ListChecks aria-hidden />}>Rule-based coach</Chip>;
}

export function CueList({ fb, metrics, onMetric }: { fb: FeedbackOut; metrics: MetricOut[]; onMetric: (key: string) => void }) {
  const cues = fb.content?.priority_cues ?? [];
  const label = (k: string) => metrics.find((m) => m.key === k)?.label ?? k;
  if (!cues.length) return <p className="text-sm text-fg-2">No specific cues this time. See the observations below.</p>;
  return (
    <ol className="space-y-3">
      {cues.map((c, i) => (
        <li key={i} className="flex gap-3">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent font-mono text-[13px] font-semibold text-accent-ink">{i + 1}</span>
          <div className="min-w-0">
            <p className="text-[15px] font-semibold leading-snug text-fg">{c.cue}</p>
            <p className="mt-1 text-[13px] leading-relaxed text-fg-2">{c.why}</p>
            {c.metric_keys.length ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {c.metric_keys.map((k) => (
                  <button key={k} type="button" onClick={() => onMetric(k)} className="rounded-md border border-line px-2 py-0.5 text-[11px] font-medium text-fg-2 hover:border-line-strong hover:text-fg">
                    {label(k)} →
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        </li>
      ))}
    </ol>
  );
}

export function CoachingPanel({
  fb,
  pending,
  metrics,
  onMetric,
  onRegenerate,
  aiEnabled,
}: {
  fb: FeedbackOut | null | undefined;
  pending: boolean;
  metrics: MetricOut[];
  onMetric: (key: string) => void;
  /** absent for a read-only result (a library clip): no new notes, no settings link */
  onRegenerate?: () => Promise<void>;
  aiEnabled: boolean;
}) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const content = fb?.content;
  const label = (k: string) => metrics.find((m) => m.key === k)?.label ?? k;
  const fallback = fb && !fb.is_ai_generated ? fallbackText(fb.fallback_reason) : null;

  async function regen() {
    setBusy(true);
    setErr(null);
    try {
      await onRegenerate?.();
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  }

  if (!fb || !content) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-5 w-2/3" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center gap-2">
        <ProviderChip fb={fb} />
        {pending ? (
          <Chip tone="info" icon={<Sparkles aria-hidden className="bq-pulse" />}>
            Writing AI notes…
          </Chip>
        ) : null}
        <span className="font-mono text-[11px] text-fg-3">{fb.prompt_version}</span>
        {!onRegenerate ? null : aiEnabled ? (
          <Button size="sm" variant="ghost" className="ml-auto" onClick={regen} loading={busy} disabled={pending}>
            {!busy ? <RefreshCw className="h-3.5 w-3.5" aria-hidden /> : null}
            Regenerate
          </Button>
        ) : (
          <Link href="/settings#coaching" className="ml-auto text-[12px] font-medium text-fg-2 underline decoration-line-strong underline-offset-4 hover:text-fg">
            AI coaching settings
          </Link>
        )}
      </div>
      {fallback ? <p className="-mt-5 text-[12px] text-fg-3">{fallback}</p> : null}
      {err ? <ErrorNotice error={err} compact /> : null}

      {content.observations.length ? (
        <section aria-labelledby="obs-h">
          <h3 id="obs-h" className="mb-3 label-caps text-fg-3">
            What we saw
          </h3>
          <ul className="divide-y divide-line rounded-2xl border border-line">
            {content.observations.map((o, i) => (
              <li key={i} className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-start sm:gap-4">
                <button type="button" onClick={() => onMetric(o.metric_key)} className="shrink-0 text-left text-[12px] font-medium text-fg-3 hover:text-fg sm:w-44">
                  {label(o.metric_key)}
                </button>
                <div className="min-w-0">
                  <p className="text-[14px] leading-relaxed text-fg">{o.text}</p>
                  {o.evidence ? <p className="mt-0.5 text-[12px] text-fg-3">{o.evidence}</p> : null}
                </div>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {content.drills.length ? (
        <section aria-labelledby="drills-h">
          <h3 id="drills-h" className="mb-3 label-caps text-fg-3">
            Drills to try
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {content.drills.map(({ drill, reason, linked_metric_key }) => (
              <article key={drill.id} className="flex flex-col rounded-2xl border border-line p-4">
                <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1.5">
                  <h4 className="min-w-0 text-[15px] font-semibold">{drill.name}</h4>
                  {drill.review_status === "pending_expert_review" ? (
                    <Chip tone="note" className="shrink-0">
                      Pending expert review
                    </Chip>
                  ) : (
                    <Chip icon={<BookCheck aria-hidden />} className="shrink-0">
                      Reviewed
                    </Chip>
                  )}
                </div>
                <p className="mt-1 text-[13px] leading-relaxed text-fg-2">{drill.purpose}</p>
                <p className="mt-2 text-[12px] text-fg-3">
                  Why: {reason}
                  {linked_metric_key ? ` (${label(linked_metric_key)})` : ""}
                </p>
                <Disclosure summary="How to do it" className="mt-3">
                  <div className="space-y-3 text-[13px] leading-relaxed text-fg-2">
                    <p>
                      <span className="font-medium text-fg">Setup: </span>
                      {drill.setup}
                    </p>
                    <ol className="list-decimal space-y-1 pl-5">
                      {drill.steps.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ol>
                    <p className="flex items-start gap-2">
                      <Timer className="mt-0.5 h-3.5 w-3.5 shrink-0 text-fg-3" aria-hidden />
                      {drill.dosage}
                    </p>
                    <p className="rounded-xl bg-sunken px-3 py-2 text-[12px]">{drill.safety_note}</p>
                  </div>
                </Disclosure>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2">
        {content.limitations.length ? (
          <section aria-labelledby="lim-h" className="rounded-2xl bg-sunken p-4">
            <h3 id="lim-h" className="mb-2 label-caps text-fg-3">
              Read these numbers with care
            </h3>
            <ul className="list-disc space-y-1.5 pl-4 text-[13px] leading-relaxed text-fg-2">
              {content.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </section>
        ) : null}
        {content.when_to_seek_help ? (
          <section aria-labelledby="help-h" className="rounded-2xl border border-line p-4">
            <h3 id="help-h" className="mb-2 flex items-center gap-2 text-[13px] font-semibold">
              <HeartPulse className="h-4 w-4 text-info" aria-hidden />
              When to talk to a professional
            </h3>
            <p className="text-[13px] leading-relaxed text-fg-2">{content.when_to_seek_help}</p>
          </section>
        ) : null}
      </div>
    </div>
  );
}
