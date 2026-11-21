"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, ChevronRight, Database, HardDrive, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import type { PreferencesPatch, UserOut } from "@batiq/contracts";
import { api } from "@/lib/api";
import { invalidate, setCached, useApi } from "@/lib/use-api";
import { fmtBytes, fmtDateTime } from "@/lib/format";
import { Button } from "@/components/ui/Button";
import { Chip } from "@/components/ui/Chip";
import { Dialog } from "@/components/ui/Dialog";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Segmented } from "@/components/ui/Segmented";
import { Switch } from "@/components/ui/Switch";
import { RequireConsent, useMe } from "@/components/shell/RequireConsent";

export function SettingsView() {
  return (
    <RequireConsent>
      <Settings />
    </RequireConsent>
  );
}

const EXPERIENCE = [
  { value: "beginner", label: "Beginner" },
  { value: "club", label: "Club" },
  { value: "academy", label: "Academy" },
  { value: "elite", label: "Elite" },
  { value: "coach", label: "Coach" },
] as const;

function Section({ id, title, description, children }: { id: string; title: string; description?: string; children: React.ReactNode }) {
  return (
    <section id={id} aria-labelledby={`${id}-h`} className="scroll-mt-20 grid gap-4 border-t border-line py-8 md:grid-cols-3">
      <div>
        <h2 id={`${id}-h`} className="text-[15px] font-semibold">
          {title}
        </h2>
        {description ? <p className="mt-1 text-[13px] leading-relaxed text-fg-3">{description}</p> : null}
      </div>
      {/* min-w-0: a truncated line inside must not widen the grid column past the screen */}
      <div className="min-w-0 space-y-5 md:col-span-2">{children}</div>
    </section>
  );
}

function SavedMark({ show }: { show: boolean }) {
  return show ? (
    <span className="inline-flex items-center gap-1 text-[12px] text-accent-fg" role="status">
      <Check className="h-3.5 w-3.5" aria-hidden /> Saved
    </span>
  ) : null;
}

function Settings() {
  const { data: me } = useMe();
  const health = useApi("health", api.health);
  const [saving, setSaving] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const [goals, setGoals] = useState<string>(me?.preferences.goals ?? "");
  const [confirm, setConfirm] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleted, setDeleted] = useState<{ sessions: number; bytes: number } | null>(null);

  if (!me) return null;
  const p = me.preferences;

  async function patch(field: string, body: PreferencesPatch) {
    setSaving(field);
    setErr(null);
    try {
      const next: UserOut = await api.updatePreferences(body);
      setCached("me", next);
      setSaved(field);
      window.setTimeout(() => setSaved((s) => (s === field ? null : s)), 1600);
    } catch (e) {
      setErr(e);
    } finally {
      setSaving(null);
    }
  }

  async function deleteAll() {
    setDeleting(true);
    try {
      const r = await api.deleteAllData();
      setDeleted({ sessions: r.sessions_deleted, bytes: r.bytes_deleted });
      setConfirm(false);
      invalidate("sessions");
      invalidate("trends");
      invalidate("me");
    } catch (e) {
      setErr(e);
    } finally {
      setDeleting(false);
    }
  }

  const provider = health.data?.feedback_provider;
  const providerReady = provider && provider !== "deterministic";

  return (
    <div className="bq-fade-up mx-auto max-w-4xl">
      <h1 className="h-page">Settings</h1>
      <p className="mt-1 text-[14px] text-fg-2">Profile details improve role detection and scaling. Everything stays on this machine.</p>
      {err ? <ErrorNotice error={err} className="mt-4" /> : null}
      {deleted ? (
        <p className="mt-4 rounded-xl bg-accent-soft px-4 py-3 text-[13px] text-fg" role="status">
          Deleted {deleted.sessions} session{deleted.sessions === 1 ? "" : "s"} and {fmtBytes(deleted.bytes)} of files. Your preferences were reset.
        </p>
      ) : null}

      <div className="mt-8">
        <Section id="profile" title="Batter profile" description="Used when the clip can't tell us (e.g. which way you bat). Auto-detection still runs and is shown on each session.">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm font-medium">Batting hand</p>
            <div className="flex items-center gap-2">
              <SavedMark show={saved === "batting_hand"} />
              <Segmented
                label="Batting hand"
                value={p.batting_hand ?? "auto"}
                onChange={(v) => patch("batting_hand", { batting_hand: v === "auto" ? null : v })}
                options={[
                  { value: "auto", label: "Auto" },
                  { value: "right", label: "Right" },
                  { value: "left", label: "Left" },
                ]}
              />
            </div>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm font-medium">Experience</p>
            <div className="flex items-center gap-2">
              <SavedMark show={saved === "experience_level"} />
              <select
                aria-label="Experience level"
                value={p.experience_level ?? ""}
                onChange={(e) => patch("experience_level", { experience_level: (e.target.value || null) as PreferencesPatch["experience_level"] })}
                className="h-9 rounded-md border border-line-strong bg-elev-2 px-3 text-[13px] font-medium text-fg"
              >
                <option value="">Prefer not to say</option>
                {EXPERIENCE.map((x) => (
                  <option key={x.value} value={x.value}>
                    {x.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </Section>

        <Section id="coaching" title="AI coaching" description="Rule-based coaching is always available. AI coaching rewrites the same measurements into more natural notes, then is checked against the numbers before it's shown.">
          <Switch
            id="ai-feedback"
            checked={p.ai_feedback}
            onChange={(v) => patch("ai_feedback", { ai_feedback: v })}
            disabled={saving === "ai_feedback"}
            label="Use AI coaching notes"
            description="Sends computed measurements, quality flags, the camera view, key-moment times, your batting hand, experience level and goals to the provider below. Never video, images, names or identifiers."
          />
          <div className="flex flex-wrap items-center gap-2 rounded-xl bg-sunken px-4 py-3 text-[13px]">
            <Sparkles className="h-4 w-4 text-fg-3" aria-hidden />
            Provider on this server:
            {providerReady ? (
              <Chip tone="accent">
                {provider}
                {health.data?.feedback_model ? ` · ${health.data.feedback_model}` : ""}
              </Chip>
            ) : (
              <Chip>none configured</Chip>
            )}
            {!providerReady ? <span className="text-fg-3">Set XAI_API_KEY or ANTHROPIC_API_KEY in .env to enable.</span> : null}
            <SavedMark show={saved === "ai_feedback"} />
          </div>
          <div>
            <label htmlFor="goals" className="text-sm font-medium">
              Goals <span className="font-normal text-fg-3">(optional, shared with the AI coach only)</span>
            </label>
            <textarea
              id="goals"
              maxLength={280}
              rows={3}
              value={goals}
              onChange={(e) => setGoals(e.target.value)}
              onBlur={() => goals !== (p.goals ?? "") && void patch("goals", { goals: goals || null })}
              placeholder="e.g. More consistent front-foot landing"
              className="mt-2 w-full rounded-2xl border border-line-strong bg-elev-2 px-3.5 py-2.5 text-[14px] text-fg placeholder:text-fg-3"
            />
            <div className="mt-1 flex justify-between text-[11px] text-fg-3">
              <SavedMark show={saved === "goals"} />
              <span className="ml-auto font-mono">{goals.length}/280</span>
            </div>
          </div>
        </Section>

        <Section id="privacy" title="Privacy & storage" description="Originals are deleted after a metadata-stripped playback copy is made, unless you keep them. Media links expire after 15 minutes.">
          <Switch
            id="keep-original"
            checked={p.keep_original}
            onChange={(v) => patch("keep_original", { keep_original: v })}
            label="Keep original uploads"
            description="Lets you re-trim a clip later. Originals may contain location data from your phone."
          />
          <dl className="grid grid-cols-2 gap-3 text-[13px] sm:grid-cols-3">
            <div className="rounded-xl bg-sunken px-4 py-3">
              <dt className="flex items-center gap-1.5 text-fg-3">
                <Database className="h-3.5 w-3.5" aria-hidden /> Sessions
              </dt>
              <dd className="mt-1 text-lg font-semibold tabular">{me.session_count}</dd>
            </div>
            <div className="rounded-xl bg-sunken px-4 py-3">
              <dt className="flex items-center gap-1.5 text-fg-3">
                <HardDrive className="h-3.5 w-3.5" aria-hidden /> Storage
              </dt>
              <dd className="mt-1 text-lg font-semibold tabular">{fmtBytes(me.storage_bytes)}</dd>
            </div>
            <div className="col-span-2 rounded-xl bg-sunken px-4 py-3 sm:col-span-1">
              <dt className="flex items-center gap-1.5 text-fg-3">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden /> Notice accepted
              </dt>
              <dd className="mt-1 text-[13px] font-medium">{fmtDateTime(me.consent_at)}</dd>
              <dd className="font-mono text-[11px] text-fg-3">v{me.consent_version}</dd>
            </div>
          </dl>
          <div className="flex flex-wrap items-center gap-3">
            <Button variant="danger" onClick={() => setConfirm(true)}>
              <Trash2 className="h-4 w-4" aria-hidden /> Delete all my data
            </Button>
            <Link href="/privacy" className="text-[13px] font-medium text-fg-2 underline decoration-line-strong underline-offset-4 hover:text-fg">
              Read the privacy notice
            </Link>
          </div>
        </Section>

        <Section id="service" title="Service" description="The analysis service running on this machine.">
          {health.error ? <ErrorNotice error={health.error} compact onRetry={() => void health.reload()} /> : null}
          {health.data ? (
            <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-[13px] sm:grid-cols-3">
              {[
                ["Status", health.data.status],
                ["API", `${health.data.api_version} · schema ${health.data.schema_version}`],
                ["Analysis", health.data.analysis_version],
                ["Video tools (ffmpeg)", health.data.ffmpeg ? "Available" : "Missing"],
                ["Pose model", health.data.pose_model ? "Installed" : "Missing: run make models"],
                ["Jobs", `${health.data.jobs_running} running · ${health.data.jobs_queued} queued`],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt className="text-fg-3">{k}</dt>
                  <dd className="mt-0.5 font-medium">{v}</dd>
                </div>
              ))}
            </dl>
          ) : null}
        </Section>

        <Section id="about" title="About BatIQ" description="How each number is measured, how sure it can be, and what happens to your video.">
          <ul className="divide-y divide-line overflow-hidden rounded-none border border-line bg-elev">
            {[
              ["/methods", "Methods & validation", "Formulas, camera angles, confidence and what is not measured"],
              ["/privacy", "Privacy", "What is stored, for how long, and what never leaves your machine"],
              ["/clips", "Clip library", "Real shots run through the same pipeline"],
            ].map(([href, title, sub]) => (
              <li key={href}>
                <Link href={href} className="press group flex items-center justify-between gap-3 px-4 py-3.5 transition-colors hover:bg-elev-2">
                  <span className="min-w-0">
                    <span className="block text-[14px] font-medium">{title}</span>
                    <span className="block truncate text-[12px] text-fg-3">{sub}</span>
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-fg-3 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      </div>

      <Dialog
        open={confirm}
        onClose={() => setConfirm(false)}
        title="Delete all your data?"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirm(false)}>
              Cancel
            </Button>
            <Button variant="danger" onClick={deleteAll} loading={deleting}>
              Delete everything
            </Button>
          </>
        }
      >
        <p>
          This permanently removes all {me.session_count} session{me.session_count === 1 ? "" : "s"} ({fmtBytes(me.storage_bytes)}): videos, landmarks, measurements, corrections and coaching notes. It also resets your preferences and privacy acceptance. It can&apos;t be undone.
        </p>
      </Dialog>
    </div>
  );
}
