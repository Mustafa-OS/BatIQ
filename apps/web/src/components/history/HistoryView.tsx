"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Inbox, ScanLine } from "lucide-react";
import type { ActionType, SessionListItem } from "@batiq/contracts";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cx, fmtDateTime, fmtShortDate, fmtValueUnit, metricShort, viewLabel } from "@/lib/format";
import { ButtonLink } from "@/components/ui/Button";
import { Chip } from "@/components/ui/Chip";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Skeleton } from "@/components/ui/Skeleton";
import { Disclosure } from "@/components/ui/Disclosure";
import { RequireConsent } from "@/components/shell/RequireConsent";
import { GradeChip } from "@/components/results/QualityPanel";
import { TrendChart } from "@/components/charts/TrendChart";

export function HistoryView() {
  return (
    <RequireConsent>
      <History />
    </RequireConsent>
  );
}


function History() {
  const q = useApi("sessions:all", () => api.sessions(null, 200), {
    refreshMs: (d) => (d?.items.some((s) => s.status === "queued" || s.status === "processing") ? 2000 : 0),
  });
  const items = q.data?.items ?? [];

  return (
    <div className="bq-fade-up space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="h-page">History</h1>
          <p className="mt-1 text-[14px] text-fg-2">Every analysed clip, and how your X-factor moves across comparable sessions.</p>
        </div>
      </header>

      <Trends action="batting" />

      <section aria-labelledby="sessions-h">
        <h2 id="sessions-h" className="h-section mb-4">
          Sessions {q.data ? <span className="font-normal text-fg-3">· {q.data.total}</span> : null}
        </h2>
        {q.error && !q.data ? <ErrorNotice error={q.error} onRetry={() => void q.reload()} /> : null}
        {!q.data && !q.error ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-64" />
            ))}
          </div>
        ) : null}
        {q.data && !items.length ? (
          <div className="flex flex-col items-center rounded-3xl border border-dashed border-line-strong px-6 py-14 text-center">
            <Inbox className="h-8 w-8 text-fg-3" aria-hidden />
            <p className="mt-3 text-lg font-semibold">No sessions yet</p>
            <p className="mt-1 max-w-sm text-[14px] text-fg-2">Analyse a clip, or try one of the sample shots to see what a breakdown looks like.</p>
            <ButtonLink href="/analyze" variant="primary" className="mt-5">
              <ScanLine className="h-4 w-4" aria-hidden /> Analyse a clip
            </ButtonLink>
          </div>
        ) : null}
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((s) => (
            <li key={s.id}>
              <SessionCard s={s} />
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}


function Trends({ action }: { action: ActionType }) {
  const defs = useApi(`defs:${action}`, () => api.definitions(action));
  const [metric, setMetric] = useState<string | null>(null);
  const key = metric ?? defs.data?.[0]?.key ?? null;
  const trend = useApi(key ? `trends:${action}:${key}` : null, () => api.trends(action, key!));
  const def = defs.data?.find((d) => d.key === key);
  const t = trend.data;
  const excluded = t ? t.points.length - t.comparable_count : 0;

  const summary = useMemo(() => {
    if (!t) return null;
    const pts = t.points.filter((p) => p.comparable && p.value != null);
    if (pts.length < 2) return null;
    const first = pts[0].value as number;
    const last = pts[pts.length - 1].value as number;
    return { first, last, delta: last - first, n: pts.length };
  }, [t]);

  return (
    <section id="trends" aria-labelledby="trend-h" className="scroll-mt-24 rounded-none border border-line bg-elev p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="label-caps text-fg-3">Trend</p>
          <h2 id="trend-h" className="h-section mt-2">
            {def?.label ?? "Choose a measurement"}
          </h2>
          {def ? <p className="mt-0.5 max-w-xl text-[13px] text-fg-2">{def.coaching_question}</p> : null}
        </div>
        <label className="flex flex-col gap-1 text-[12px] text-fg-3">
          Measurement
          <select
            value={key ?? ""}
            onChange={(e) => setMetric(e.target.value)}
            className="h-9 rounded-md border border-line-strong bg-elev-2 px-3 text-[13px] font-medium text-fg"
          >
            {(defs.data ?? []).map((d) => (
              <option key={d.key} value={d.key}>
                {d.short_label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="mt-5">
        {trend.error ? <ErrorNotice error={trend.error} compact /> : null}
        {!t && !trend.error ? <Skeleton className="h-[220px]" /> : null}
        {t && t.comparable_count === 0 ? (
          <p className="rounded-none bg-sunken px-5 py-8 text-center text-[14px] text-fg-2">
            No sessions have this measurement yet. Pick another, or film a few shots from the same spot so they compare.
          </p>
        ) : null}
        {t && t.comparable_count > 0 ? (
          <>
            {summary ? (
              <p className="mb-3 text-[13px] text-fg-2">
                <span className="font-semibold text-fg">{fmtValueUnit(summary.last, t.unit)}</span> latest ·{" "}
                <span className="tabular">{fmtValueUnit(summary.delta, t.unit, { signed: true })}</span> since your first of {summary.n} comparable sessions.
                {def?.higher_is === "neutral" || !def?.higher_is ? " Neither direction is “better” on its own; read it with your coach." : null}
              </p>
            ) : null}
            <TrendChart points={t.points} unit={t.unit} label={t.label} />
            <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-[12px] text-fg-3">
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-[var(--series-1)]" aria-hidden /> Measured
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full border-2 border-[var(--series-1)]" aria-hidden /> Low confidence
              </span>
              {excluded ? <span>{excluded} session{excluded > 1 ? "s" : ""} not comparable and left out</span> : null}
            </div>
            <Disclosure summary="Table view" className="mt-3">
              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="w-full text-left text-[13px]">
                  <thead className="bg-sunken text-[11px] uppercase tracking-wider text-fg-3">
                    <tr>
                      <th scope="col" className="px-3 py-2 font-medium">Date</th>
                      <th scope="col" className="px-3 py-2 text-right font-medium">Value</th>
                      <th scope="col" className="px-3 py-2 text-right font-medium">Confidence</th>
                      <th scope="col" className="px-3 py-2 font-medium">Comparable</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {t.points.map((p) => (
                      <tr key={p.session_id}>
                        <td className="px-3 py-2">
                          <Link href={`/sessions/${p.session_id}`} className="underline decoration-line-strong underline-offset-4 hover:decoration-fg">
                            {fmtShortDate(p.created_at)}
                          </Link>
                        </td>
                        <td className="px-3 py-2 text-right font-mono tabular">{p.value == null ? "—" : fmtValueUnit(p.value, t.unit)}</td>
                        <td className="px-3 py-2 text-right font-mono tabular">{Math.round(p.confidence * 100)}%</td>
                        <td className="px-3 py-2 text-fg-2">{p.comparable ? "Yes" : "No"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Disclosure>
            <p className="mt-3 text-[12px] leading-relaxed text-fg-3">{t.note}</p>
          </>
        ) : null}
      </div>
    </section>
  );
}

function SessionCard({ s }: { s: SessionListItem }) {
  const busy = s.status === "queued" || s.status === "processing";
  const failed = s.status === "failed";
  const shown = s.metrics.filter((m) => m.value != null).slice(0, 3);
  return (
    <Link
      href={`/sessions/${s.id}`}
      className="press group flex h-full flex-col overflow-hidden rounded-none border border-line bg-elev transition-colors hover:border-line-strong"
    >
      <div className="relative aspect-video bg-stage">
        {s.poster_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={s.poster_url} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover opacity-90 transition-opacity group-hover:opacity-100" />
        ) : null}
        {busy ? (
          <div className="absolute inset-0 flex items-center justify-center bg-black/50 text-[13px] font-medium text-white">
            <span className="bq-pulse">Analysing…</span>
          </div>
        ) : null}
      </div>
      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-center justify-between gap-2">
          <p className="text-[13px] font-medium text-fg">{fmtDateTime(s.created_at)}</p>
          <ArrowRight className="h-4 w-4 text-fg-3 transition-transform group-hover:translate-x-0.5 group-hover:text-fg" aria-hidden />
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {failed ? <Chip tone="danger">{s.error_code ?? "Failed"}</Chip> : null}
          {s.status === "uploaded" ? <Chip tone="note">Not analysed</Chip> : null}
          {s.view_label ? <Chip tone="outline">{viewLabel(s.view_label)}</Chip> : null}
          {s.quality_grade ? <GradeChip grade={s.quality_grade} /> : null}
          {s.corrections_count ? <Chip tone="accent">Corrected</Chip> : null}
        </div>
        {shown.length ? (
          <dl className="mt-auto grid grid-cols-3 gap-2 border-t border-line pt-3">
            {shown.map((m) => (
              <div key={m.key} className="min-w-0">
                <dt className="truncate text-[11px] text-fg-3">{metricShort(m.key)}</dt>
                <dd className={cx("text-[14px] font-semibold tabular", m.availability === "low_confidence" ? "text-fg-2" : "text-fg")}>
                  {m.availability === "low_confidence" ? "≈" : ""}
                  {fmtValueUnit(m.value as number, m.unit)}
                </dd>
              </div>
            ))}
          </dl>
        ) : null}
        {!shown.length && s.status === "complete" ? <p className="mt-auto border-t border-line pt-3 text-[12px] text-fg-3">No measurements reliable enough to show.</p> : null}
        {!s.comparable && s.status === "complete" && s.comparability_notes.length ? (
          <p className="mt-2 text-[11px] text-fg-3">Not in trends: {s.comparability_notes.join(" · ")}</p>
        ) : null}
      </div>
    </Link>
  );
}
