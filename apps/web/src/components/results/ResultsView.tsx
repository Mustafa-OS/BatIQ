"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, ChartNoAxesColumn, Gauge, Trash2 } from "lucide-react";
import type { LibraryClip } from "@/lib/showcase";
import type { AnalysisOut, EventCorrection, MetricDefinitionOut, MetricOut, SessionOut } from "@batiq/contracts";
import { api } from "@/lib/api";
import { invalidate, setCached, useApi } from "@/lib/use-api";
import { parseLandmarks } from "@/lib/landmarks";
import { Playback, PlaybackContext } from "@/lib/playback";
import { ACTION_LABELS, cx, fmtDateTime, viewLabel } from "@/lib/format";
import { Button } from "@/components/ui/Button";
import { Chip } from "@/components/ui/Chip";
import { Dialog } from "@/components/ui/Dialog";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Skeleton } from "@/components/ui/Skeleton";
import { CoachingPanel, CueList, ProviderChip } from "./CoachingPanel";
import { MetricCard, WithheldIcon } from "./MetricCard";
import { PhaseTimeline } from "./PhaseTimeline";
import { XFactorPanel, withheldHeadline } from "./XFactorPanel";
import { GradeChip, QualityPanel } from "./QualityPanel";
import { SeriesSection } from "./SeriesSection";
import { Transport } from "./Transport";
import { VideoStage, type OverlayOptions } from "./VideoStage";
import { phaseBands } from "./phases";

type Tab = "summary" | "advanced";
/** Links into the detail (a section or a metric card) open Advanced stats. */
const ADVANCED_HASH = /^#(advanced|metric-|measurements|over-time|coaching|quality|moments)/;

const noop = () => {};

/**
 * One shot's results. Your own session comes from the API; a clip from the library comes
 * as static files and is shown read-only (no deleting, marker edits or new coaching notes).
 */
export function ResultsView(props: { session: SessionOut; reloadSession: () => void } | { library: LibraryClip }) {
  const lib = "library" in props ? props.library : null;
  const session = "session" in props ? props.session : null;
  const reloadSession = "reloadSession" in props ? props.reloadSession : noop;
  const id = lib ? lib.clip.id : session!.id;
  const router = useRouter();
  const analysisQ = useApi<AnalysisOut>(lib ? null : `analysis:${id}`, () => api.analysis(id), {
    refreshMs: (a) => (a?.feedback?.status === "pending" ? 2500 : 0),
  });
  const landmarksQ = useApi(lib ? null : `landmarks:${id}`, () => api.landmarks(id));
  const a = lib?.analysis ?? analysisQ.data;
  const defsQ = useApi(!lib && a ? `defs:${a.action_type}` : null, () => api.definitions(a!.action_type));
  const health = useApi(lib ? null : "health", api.health);
  const { data: me } = useApi(lib ? null : "me", api.me);

  const [pb] = useState(() => new Playback());
  const [options, setOptions] = useState<OverlayOptions>({ skeleton: true, trail: true, lines: true });
  const [highlight, setHighlight] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteErr, setDeleteErr] = useState<unknown>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const tabsRef = useRef<HTMLDivElement>(null);
  const tabsAnchor = useRef<HTMLDivElement>(null);
  const lastMediaRefresh = useRef(0);
  // Summary is the quick read; Advanced stats holds every detail. A link to a section or a
  // metric card opens Advanced directly.
  const [tab, setTabState] = useState<Tab>(() => (typeof window !== "undefined" && ADVANCED_HASH.test(window.location.hash) ? "advanced" : "summary"));
  useEffect(() => {
    const onHash = () => ADVANCED_HASH.test(window.location.hash) && setTabState("advanced");
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  const pendingMetric = useRef<string | null>(null);

  const landmarks = lib?.landmarks ?? landmarksQ.data;
  const track = useMemo(() => (landmarks ? parseLandmarks(landmarks) : null), [landmarks]);
  useEffect(() => {
    if (track) pb.setFrameTimes(track.times);
  }, [pb, track]);

  const duration = a?.video.duration_ms ?? 0;
  const bands = useMemo(() => (a ? phaseBands(a.action_type, a.events, duration) : []), [a, duration]);
  const defList = lib?.defs ?? defsQ.data;
  const defs = useMemo(() => Object.fromEntries((defList ?? []).map((d) => [d.key, d])), [defList]);
  const jumpable = useMemo(() => (a ? a.events.filter((e) => !e.is_window && e.t_ms != null) : []), [a]);

  // keyboard shortcuts
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const el = e.target as HTMLElement | null;
      if (el?.closest("input, textarea, select, [contenteditable], [role=slider], [role=radiogroup], [role=tablist], dialog")) return;
      if (e.key === " " || e.key === "k") {
        if (el?.closest("button, a, summary")) return;
        e.preventDefault();
        pb.toggle();
      } else if (e.key === "ArrowLeft" || e.key === ",") {
        e.preventDefault();
        pb.step(-1);
      } else if (e.key === "ArrowRight" || e.key === ".") {
        e.preventDefault();
        pb.step(1);
      } else if (/^[1-9]$/.test(e.key)) {
        const ev = jumpable[Number(e.key) - 1];
        if (ev?.t_ms != null) {
          pb.pause();
          pb.seek(ev.t_ms);
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [pb, jumpable]);

  const onMetric = useCallback((key: string, jump = false) => {
    const el = document.getElementById(`metric-${key}`);
    if (!el) return;
    const still = jump || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    // Centre the card in the space the pinned tabs and the phone tab bar leave free.
    const tabs = tabsRef.current;
    const top = tabs ? parseFloat(getComputedStyle(tabs).top || "0") + tabs.offsetHeight : 0; // where the tabs sit once pinned
    // The visible height. Mid re-layout a phone can report the page's height for innerHeight
    // and place fixed bars against it, so take the bar's height, not its position.
    const vh = window.visualViewport?.height ?? document.documentElement.clientHeight;
    const bar = document.querySelector<HTMLElement>("nav.fixed");
    const bottom = bar && bar.getClientRects().length ? vh - bar.offsetHeight : vh;
    const r = el.getBoundingClientRect();
    const room = bottom - top;
    const offset = r.height < room ? top + (room - r.height) / 2 : top + 12;
    window.scrollTo({ top: window.scrollY + r.top - offset, behavior: still ? "auto" : "smooth" });
    setHighlight(key);
    window.setTimeout(() => setHighlight((h) => (h === key ? null : h)), 2200);
  }, []);

  const setTab = useCallback((t: Tab) => {
    setTabState(t);
    window.history.replaceState(null, "", t === "advanced" ? "#advanced" : window.location.pathname + window.location.search);
    // If the tabs are pinned, start the new tab from its top. Measured from a marker in the
    // flow, since a pinned bar only reports where it's pinned.
    const bar = tabsRef.current;
    const anchor = tabsAnchor.current;
    if (bar && anchor) {
      const top = anchor.getBoundingClientRect().top + window.scrollY - parseFloat(getComputedStyle(bar).top || "0");
      if (window.scrollY > top) window.scrollTo({ top, behavior: "auto" });
    }
  }, []);

  /** From the summary (a number or a cue): open its full card under Advanced stats. */
  const openMetric = useCallback(
    (key: string) => {
      if (tab === "advanced") return onMetric(key);
      pendingMetric.current = key;
      setTab("advanced");
    },
    [tab, onMetric, setTab],
  );
  useEffect(() => {
    if (tab !== "advanced" || !pendingMetric.current) return;
    const key = pendingMetric.current;
    pendingMetric.current = null;
    // Arriving from Summary the whole page is new, so go straight to the card rather than glide.
    onMetric(key, true);
  }, [tab, onMetric]);

  const onShow = useCallback(
    (t: number) => {
      pb.pause();
      pb.seek(t);
      stageRef.current?.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
    },
    [pb],
  );

  const onSave = useCallback(
    async (corrections: EventCorrection[]) => {
      const next = await api.patchEvents(id, corrections);
      setCached(`analysis:${id}`, next);
      invalidate("sessions");
      reloadSession();
    },
    [id, reloadSession],
  );

  const onRegenerate = useCallback(async () => {
    await api.regenerateFeedback(id);
    await analysisQ.reload();
  }, [id, analysisQ]);

  async function doDelete() {
    setDeleting(true);
    setDeleteErr(null);
    try {
      await api.deleteSession(id);
      invalidate("sessions");
      invalidate("me");
      router.push("/history");
    } catch (e) {
      setDeleteErr(e);
      setDeleting(false);
    }
  }

  if (analysisQ.error && !a) return <ErrorNotice error={analysisQ.error} onRetry={() => void analysisQ.reload()} />;
  if (!a) return <ResultsSkeleton />;

  // only the values the app shows: an older analysis can carry more than today's catalogue
  const metrics = defList ? a.metrics.filter((m) => m.key in defs) : a.metrics;
  const aiEnabled = !!me?.preferences.ai_feedback && !!health.data && health.data.feedback_provider !== "deterministic";
  const fb = a.feedback;
  const aspect = a.video.width / a.video.height || 16 / 9;

  return (
    <PlaybackContext value={pb}>
      <div className="bq-fade-up space-y-8">
        <header className="space-y-4">
          <Link href={lib ? "/clips" : "/history"} className="inline-flex items-center gap-1.5 text-[13px] font-medium text-fg-3 hover:text-fg">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> {lib ? "Clip library" : "All sessions"}
          </Link>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="min-w-0">
              <h1 className="h-page">{lib ? lib.clip.title : `${ACTION_LABELS[a.action_type]} shot`}</h1>
              {lib ? <ClipSource clip={lib.clip} /> : <p className="mt-3 text-[13px] text-fg-3">{fmtDateTime(session!.created_at)}</p>}
              <div className="mt-3 flex flex-wrap items-center gap-1.5">
                <Chip tone="outline">{viewLabel(a.quality.view_label)} view</Chip>
                <GradeChip grade={a.quality.grade} />
                {session?.corrections_count ? <Chip tone="accent">{session.corrections_count} marker correction{session.corrections_count > 1 ? "s" : ""}</Chip> : null}
              </div>
            </div>
            {session ? (
              <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(true)}>
                <Trash2 className="h-3.5 w-3.5" aria-hidden /> Delete session
              </Button>
            ) : null}
          </div>
        </header>

        <div ref={tabsAnchor} aria-hidden className="mb-0" />
        <div
          ref={tabsRef}
          className="sticky top-[calc(3.5rem+env(safe-area-inset-top))] z-30 -mx-4 border-b border-line bg-bg/90 px-4 py-2.5 backdrop-blur-xl backdrop-saturate-150 sm:-mx-6 sm:px-6"
        >
          <div
            role="tablist"
            aria-label="Results"
            className="grid grid-cols-2 gap-1 rounded-none border border-line-strong bg-sunken p-1 sm:inline-grid sm:min-w-[440px]"
            onKeyDown={(e) => {
              if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
              e.preventDefault();
              const next: Tab = tab === "summary" ? "advanced" : "summary";
              setTab(next);
              document.getElementById(`tab-${next}`)?.focus();
            }}
          >
            <TabButton id="summary" active={tab === "summary"} onSelect={setTab} icon={<Gauge aria-hidden />}>
              Summary
            </TabButton>
            <TabButton id="advanced" active={tab === "advanced"} onSelect={setTab} icon={<ChartNoAxesColumn aria-hidden />}>
              Advanced stats
            </TabButton>
          </div>
          {tab === "advanced" ? (
            <nav aria-label="In Advanced stats" className="scrollbar-none -mx-1 mt-2 flex gap-4 overflow-x-auto px-1 text-[12px] sm:gap-5">
              {[
                ["#moments", "Key moments"],
                ["#measurements", "Measurements"],
                ["#over-time", "Over time"],
                ["#coaching", "Coaching"],
                ["#quality", "Capture quality"],
              ].map(([href, label]) => (
                <a key={href} href={href} className="whitespace-nowrap py-1 font-medium text-fg-3 transition-colors hover:text-fg">
                  {label}
                </a>
              ))}
            </nav>
          ) : null}
        </div>

        <div role="tabpanel" id="results-panel" aria-labelledby={`tab-${tab}`} className="space-y-8">
          <div className="grid gap-6 lg:grid-cols-12">
            <section id="replay" aria-label="Replay" className="scroll-mt-44 lg:col-span-8">
              <div ref={stageRef} className="scroll-mt-44">
                <VideoStage
                  pb={pb}
                  track={track}
                  videoUrl={lib ? lib.clip.video : (session!.media.video_url ?? null)}
                  posterUrl={lib ? lib.clip.poster : (session!.media.poster_url ?? null)}
                  aspect={aspect}
                  roles={a.roles}
                  events={a.events}
                  bands={bands}
                  options={options}
                  onMediaError={() => {
                    if (Date.now() - lastMediaRefresh.current > 10000) {
                      lastMediaRefresh.current = Date.now();
                      reloadSession();
                    }
                  }}
                />
              </div>
              <Transport
                pb={pb}
                events={a.events}
                options={options}
                setOptions={setOptions}
                frameTimes={track?.times ?? []}
                onFullscreen={() => void stageRef.current?.requestFullscreen?.()}
              />
              {landmarksQ.error ? <ErrorNotice error={landmarksQ.error} compact className="mb-3" onRetry={() => void landmarksQ.reload()} /> : null}
              {tab === "advanced" ? (
                <div id="moments" className="scroll-mt-44">
                  <PhaseTimeline pb={pb} action={a.action_type} events={a.events} bands={bands} duration={duration} frameTimes={track?.times ?? []} onSave={lib ? undefined : onSave} />
                </div>
              ) : null}
            </section>

            {/* on a phone the X-factor comes before the replay: it is what the page is for */}
            <aside className={cx("space-y-4 lg:col-span-4", tab === "summary" && "max-lg:order-first")}>
              {tab === "summary" ? (
                <XFactorPanel metrics={metrics} defs={defs} onOpen={openMetric} onShow={onShow} />
              ) : (
                <section id="quality" aria-labelledby="quality-h" className="scroll-mt-44 rounded-2xl border border-line bg-elev p-5">
                  <h2 id="quality-h" className="mb-4 label-caps text-fg-3">
                    Capture quality
                  </h2>
                  <QualityPanel a={a} model={track?.model} />
                </section>
              )}
            </aside>
          </div>

          {tab === "summary" ? (
            <div className="grid gap-6 lg:grid-cols-12">
              <section aria-labelledby="summary-h" className="rounded-2xl border border-line bg-elev p-5 lg:col-span-8">
                <div className="mb-3 flex items-center justify-between gap-2">
                  <h2 id="summary-h" className="label-caps text-fg-3">
                    Coach&apos;s summary
                  </h2>
                  {fb ? <ProviderChip fb={fb} /> : null}
                </div>
                {fb?.content ? (
                  <>
                    <p className="text-[15px] leading-relaxed text-fg">{fb.content.summary}</p>
                    <h3 className="mb-3 mt-5 label-caps text-fg-3">Focus on</h3>
                    <CueList fb={fb} metrics={metrics} onMetric={openMetric} />
                  </>
                ) : (
                  <div className="space-y-2">
                    <Skeleton className="h-4 w-full" />
                    <Skeleton className="h-4 w-4/5" />
                  </div>
                )}
              </section>
              <AdvancedTeaser onOpen={() => setTab("advanced")} />
            </div>
          ) : (
            <>
              <section id="measurements" aria-labelledby="m-h" className="scroll-mt-44">
                <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
                  <div>
                    <h2 id="m-h" className="h-section">
                      Measurements
                    </h2>
                    <p className="mt-1 max-w-2xl text-[13px] text-fg-2">
                      Each value is measured at a key moment and carries its own confidence. Values marked ≈ are rough estimates. Anything this clip can&apos;t measure is listed with the
                      reason and what to change.
                    </p>
                  </div>
                </div>
                <WithheldSummary metrics={metrics} defs={defs} />
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  {[...metrics.filter((m) => m.availability !== "unavailable"), ...metrics.filter((m) => m.availability === "unavailable")].map((m) => (
                    <MetricCard key={m.key} m={m} def={defs[m.key]} onShow={onShow} highlight={highlight === m.key} view={a.quality.view_label} />
                  ))}
                </div>
              </section>

              <section id="over-time" aria-labelledby="t-h" className="scroll-mt-44">
                <h2 id="t-h" className="mb-1 h-section">
                  Movement over time
                </h2>
                <p className="mb-4 text-[13px] text-fg-2">Synced to the replay. The blue line is the playhead; labelled lines are the key moments.</p>
                <SeriesSection action={a.action_type} series={a.series} events={a.events} duration={duration} pb={pb} />
              </section>

              <section id="coaching" aria-labelledby="c-h" className="scroll-mt-44 rounded-3xl border border-line bg-elev p-5 sm:p-7">
                <h2 id="c-h" className="mb-5 h-section">
                  Coaching details
                </h2>
                <CoachingPanel fb={fb} pending={fb?.status === "pending"} metrics={metrics} onMetric={onMetric} onRegenerate={lib ? undefined : onRegenerate} aiEnabled={aiEnabled} />
              </section>
            </>
          )}
        </div>

        <p className="rounded-2xl border border-line px-5 py-4 text-[12px] leading-relaxed text-fg-3">{a.disclaimer}</p>
      </div>

      <Dialog
        open={!!session && confirmDelete}
        onClose={() => setConfirmDelete(false)}
        title="Delete this session?"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirmDelete(false)}>
              Keep it
            </Button>
            <Button variant="danger" onClick={doDelete} loading={deleting}>
              Delete permanently
            </Button>
          </>
        }
      >
        <p>The playback video, body landmarks, measurements, corrections and coaching notes for this session are removed from this machine. This can&apos;t be undone.</p>
        {deleteErr ? <ErrorNotice error={deleteErr} className="mt-3" compact /> : null}
      </Dialog>
    </PlaybackContext>
  );
}

export function ResultsSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading results">
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-9 w-72" />
      <div className="grid gap-6 lg:grid-cols-12">
        <Skeleton className="aspect-video lg:col-span-8" />
        <div className="space-y-4 lg:col-span-4">
          <Skeleton className="h-64" />
          <Skeleton className="h-48" />
        </div>
      </div>
    </div>
  );
}

/** One line per reason a value was withheld, so "not measured" is clear before reading every card. */
function WithheldSummary({ metrics, defs }: { metrics: MetricOut[]; defs: Record<string, MetricDefinitionOut> }) {
  const withheld = metrics.filter((m) => m.availability === "unavailable");
  if (!withheld.length) return null;
  // Group by the advice, so one fix is said once even when several headlines share it.
  const groups = new Map<string, { titles: string[]; fix: string | null; items: MetricOut[] }>();
  for (const m of withheld) {
    const title = m.unavailable_title ?? "Not measured in this clip";
    const key = m.unavailable_fix ?? title;
    const g = groups.get(key) ?? { titles: [], fix: m.unavailable_fix ?? null, items: [] };
    if (!g.titles.includes(title)) g.titles.push(title);
    g.items.push(m);
    groups.set(key, g);
  }
  const measured = metrics.length - withheld.length;
  return (
    <div className="mb-4 overflow-hidden rounded-2xl border border-line bg-elev">
      <p className="border-b border-line px-4 py-3 text-[13px] text-fg-2 sm:px-5">
        <span className="font-semibold text-fg">
          {measured} of {metrics.length} measured.
        </span>{" "}
        {withheld.length === metrics.length ? "Nothing could be measured from this clip:" : `${withheld.length} not measured in this clip:`}
      </p>
      <ul className="divide-y divide-line">
        {[...groups.entries()].map(([key, g]) => {
          const title = withheldHeadline(g.titles);
          return (
            <li key={key} className="flex gap-3 px-4 py-3 sm:px-5">
              <WithheldIcon title={g.titles[0]} className="mt-0.5 h-4 w-4 shrink-0 text-fg-3" />
              <div className="min-w-0 text-[13px] leading-relaxed">
                <p>
                  <span className="font-semibold text-fg">{title}</span>
                  <span className="text-fg-3"> · </span>
                  {g.items.map((m, i) => (
                    <span key={m.key}>
                      {i ? ", " : ""}
                      <a href={`#metric-${m.key}`} className="text-fg-2 underline decoration-line-strong underline-offset-2 hover:text-fg">
                        {defs[m.key]?.short_label ?? m.label}
                      </a>
                    </span>
                  ))}
                </p>
                {g.fix ? <p className="text-fg-3">{g.fix}</p> : null}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function TabButton({
  id,
  active,
  onSelect,
  icon,
  children,
}: {
  id: Tab;
  active: boolean;
  onSelect: (t: Tab) => void;
  icon: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      role="tab"
      id={`tab-${id}`}
      aria-selected={active}
      aria-controls="results-panel"
      tabIndex={active ? 0 : -1}
      onClick={() => onSelect(id)}
      className={cx(
        "press flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-none px-2 text-[14px] font-semibold transition-colors duration-150 [&_svg]:h-4 [&_svg]:w-4 [&_svg]:shrink-0",
        active ? "bg-fg text-bg shadow-sm" : "text-fg-2 hover:bg-elev hover:text-fg",
      )}
    >
      {icon}
      {children}
    </button>
  );
}

/** The way into the detail: what Advanced stats holds, and what this clip couldn't measure. */
function AdvancedTeaser({ onOpen }: { onOpen: () => void }) {
  return (
    <section aria-labelledby="adv-h" className="flex flex-col rounded-2xl border border-line bg-elev p-5 lg:col-span-4">
      <h2 id="adv-h" className="label-caps text-fg-3">
        In advanced stats
      </h2>
      <ul className="mt-3 space-y-2 text-[13px] leading-snug text-fg-2">
        {[
          "How each X-factor value was measured, and how sure it is",
          "The hips and shoulders turning through the shot, as charts",
          "Key-moment markers to adjust frame by frame",
          "Drills and the capture check",
        ].map((t) => (
          <li key={t} className="flex gap-2.5">
            <span aria-hidden className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-fg-3" />
            {t}
          </li>
        ))}
      </ul>
      <Button variant="primary" size="lg" onClick={onOpen} className="group mt-5 w-full lg:mt-auto">
        Open advanced stats <ArrowRight className="h-4 w-4 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
      </Button>
    </section>
  );
}

/** Where a library clip came from: the credit and licence for public footage. */
function ClipSource({ clip }: { clip: LibraryClip["clip"] }) {
  const c = clip.credit;
  if (!c) return <p className="mt-3 text-[13px] text-fg-3">{clip.setting}</p>;
  return (
    <p className="mt-3 max-w-2xl text-[13px] leading-relaxed text-fg-3">
      {clip.setting}.{" "}
      <a href={c.url} target="_blank" rel="noreferrer" className="underline decoration-line-strong underline-offset-2 hover:text-fg">
        {c.text}
      </a>
      ,{" "}
      <a href={c.licence_url} target="_blank" rel="noreferrer" className="underline decoration-line-strong underline-offset-2 hover:text-fg">
        {c.licence}
      </a>
      . {c.changes}
    </p>
  );
}
