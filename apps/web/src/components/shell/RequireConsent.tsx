"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { Check, EyeOff, FileVideo, HeartPulse, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { setCached, useApi } from "@/lib/use-api";
import { Button } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Skeleton } from "@/components/ui/Skeleton";
import { Switch } from "@/components/ui/Switch";
import { CoilMark } from "./Logo";

export function useMe() {
  return useApi("me", api.me);
}

/** Pages that touch personal data render only after the privacy notice has been accepted. */
export function RequireConsent({ children, fallback }: { children: ReactNode; fallback?: ReactNode }) {
  const { data: me, error, reload } = useMe();
  if (error && !me) {
    return (
      <div className="mx-auto max-w-xl py-10">
        <ErrorNotice error={error} onRetry={() => void reload()} />
      </div>
    );
  }
  if (!me) return <>{fallback ?? <PageSkeleton />}</>;
  if (me.consent_required) return <ConsentScreen version={me.current_consent_version} />;
  return <>{children}</>;
}

export function PageSkeleton() {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading">
      <Skeleton className="h-8 w-56" />
      <Skeleton className="h-4 w-80" />
      <div className="grid gap-4 pt-4 md:grid-cols-2">
        <Skeleton className="h-48" />
        <Skeleton className="h-48" />
      </div>
    </div>
  );
}

const POINTS = [
  {
    icon: FileVideo,
    title: "Your clip stays on this machine",
    body: "Video is processed by the BatIQ service running locally. After a playback copy with location and audio stripped is made, the original upload is deleted unless you choose to keep originals.",
  },
  {
    icon: EyeOff,
    title: "AI coaching never sees your video",
    body: "If you turn on AI coaching, only computed measurements, quality flags, key-moment times, your batting hand and your optional goals are sent to the configured provider. No video, images, names or identifiers.",
  },
  {
    icon: HeartPulse,
    title: "A coaching aid, not a medical device",
    body: "Values are approximate 2D estimates. BatIQ cannot diagnose injury or predict your injury risk. If something hurts, speak to a qualified clinician.",
  },
  {
    icon: Trash2,
    title: "Delete anything, any time",
    body: "Remove a single session or everything in Settings. Deletion removes video, landmarks, metrics and coaching notes together.",
  },
];

function ConsentScreen({ version }: { version: string }) {
  const [agreed, setAgreed] = useState(false);
  const [ai, setAi] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  async function accept() {
    setBusy(true);
    setErr(null);
    try {
      const me = await api.consent({ version, accepted: true, ai_feedback: ai });
      setCached("me", me);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="bq-fade-up mx-auto max-w-2xl py-4 md:py-8">
      <div className="mb-6 flex items-center gap-3">
        <CoilMark className="h-10 w-10 text-fg" />
        <div>
          <p className="label-caps text-fg-3">Before you start</p>
          <h1 className="h-page">Your footage, your data</h1>
        </div>
      </div>
      <p className="mb-6 max-w-prose text-[15px] leading-relaxed text-fg-2">
        BatIQ turns a short phone clip into a movement breakdown. Here is exactly what happens to what you upload.
      </p>
      <ul className="grid gap-3 sm:grid-cols-2">
        {POINTS.map(({ icon: Icon, title, body }) => (
          <li key={title} className="rounded-2xl border border-line bg-elev p-4">
            <Icon className="mb-3 h-5 w-5 text-accent-fg" aria-hidden />
            <p className="text-sm font-semibold">{title}</p>
            <p className="mt-1 text-[13px] leading-relaxed text-fg-2">{body}</p>
          </li>
        ))}
      </ul>

      <div className="mt-6 space-y-5 rounded-2xl border border-line bg-elev p-5">
        <Switch
          id="consent-ai"
          checked={ai}
          onChange={setAi}
          label="Enable AI coaching notes (optional)"
          description="Sends computed measurements only, never video, to the AI provider configured on this server. Off by default; rule-based coaching is always available."
        />
        <label className="flex cursor-pointer items-start gap-3">
          <span className="relative mt-0.5 inline-flex">
            <input
              type="checkbox"
              checked={agreed}
              onChange={(e) => setAgreed(e.target.checked)}
              className="peer h-5 w-5 cursor-pointer appearance-none rounded-md border border-line-strong bg-elev-2 checked:border-transparent checked:bg-accent"
            />
            <Check className="pointer-events-none absolute left-0.5 top-0.5 h-4 w-4 text-accent-ink opacity-0 peer-checked:opacity-100" aria-hidden />
          </span>
          <span className="text-sm leading-relaxed text-fg-2">
            I have read the{" "}
            <Link href="/privacy" className="font-medium text-fg underline decoration-line-strong underline-offset-4 hover:decoration-fg">
              privacy notice
            </Link>
            . I will only upload footage of myself, or of people who have agreed to it (a parent or guardian for anyone under 18).
          </span>
        </label>
        {err ? <ErrorNotice error={err} /> : null}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="flex items-center gap-1.5 label-caps text-fg-3">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden /> Notice version {version}
          </p>
          <Button variant="primary" size="lg" disabled={!agreed} loading={busy} onClick={accept}>
            {ai ? <Sparkles className="h-4 w-4" aria-hidden /> : null}
            Agree and continue
          </Button>
        </div>
      </div>
    </div>
  );
}
