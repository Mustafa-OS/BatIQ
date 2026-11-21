"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { fmtDateTime, viewLabel } from "@/lib/format";
import { byXFactorFirst, loadShowcaseClip, loadShowcaseIndex, xfactorText, type ShowcaseClip, type ShowcaseSummary } from "@/lib/showcase";
import { ButtonLink } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Reveal, useInView, useMediaQuery } from "@/components/ui/Reveal";
import { useMe } from "@/components/shell/RequireConsent";
import { AngleMatrix } from "./AngleMatrix";
import { AppTour } from "./AppTour";
import { ClipPlayer } from "./ClipPlayer";
import { COIL_POSES, CoilDial, mixPose } from "./CoilDial";
import { CoilStory } from "./CoilStory";
import { HomeMotion } from "./HomeMotion";
import { Showcase } from "./Showcase";

/** Optional hero override; otherwise a clip that shows the X-factor, then the one that measures the most. */
const HERO_ID: string | null = null;

function HeroMonitor({ summary }: { summary: ShowcaseSummary }) {
  const [clip, setClip] = useState<ShowcaseClip | null>(null);
  const [ref, visible] = useInView<HTMLDivElement>({ once: false, rootMargin: "0px", threshold: 0.15 });
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const [userPaused, setUserPaused] = useState<boolean | null>(null);
  useEffect(() => {
    let alive = true;
    loadShowcaseClip(summary.id)
      .then((c) => alive && setClip(c))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [summary.id]);
  const playing = userPaused === null ? !reduced && visible : !userPaused && visible;
  const m = clip?.metrics;
  return (
    <figure className="-mx-4 sm:mx-0">
      <div ref={ref} className="relative mx-auto w-full lg:w-fit">
        <ClipPlayer
          summary={summary}
          clip={clip}
          active={playing}
          priority
          hud="broadcast"
          fit="cover"
          onUserToggle={(p) => setUserPaused(!p)}
          style={{ aspectRatio: `${summary.width} / ${summary.height}` }}
          className="w-full sm:ring-1 sm:ring-line lg:h-[min(64vh,540px)] lg:w-auto lg:max-w-[470px]"
        />
        {/* the instrument, pinned to the specimen */}
        <div className="absolute -bottom-10 right-3 w-[124px] border border-line bg-elev p-2 shadow-float sm:right-4 lg:-left-16 lg:right-auto lg:w-[168px] lg:p-3">
          <HeroDial xfactor={summary.xfactor?.value ?? null} />
          {xfactorText(summary) ? (
            <p className="mt-1 text-center text-[10px] leading-tight text-fg-3">
              <i className="font-display text-[12px] text-fg">X-factor</i> <span className="font-mono text-[12px] font-medium tabular text-hips">{xfactorText(summary)}</span>
              <br />
              measured on this clip
            </p>
          ) : (
            <p className="mt-1 text-center text-[10px] leading-tight text-fg-3">
              <i className="font-display text-[12px] text-fg">X-factor</i>, from above
            </p>
          )}
        </div>
      </div>
      <figcaption className="mt-14 max-w-[34rem] px-4 text-[13px] text-fg-3 sm:px-0 lg:mx-auto lg:mt-14 lg:max-w-[470px]">
        <span className="font-medium text-fg-2">{summary.title}.</span> {summary.setting}.{" "}
        {m ? `${clip?.events?.filter((e) => e.status !== "unavailable").length ?? 0} key moments found, ${m.total - m.withheld} of ${m.total} measurements shown.` : null}
      </figcaption>
    </figure>
  );
}

/**
 * The hero's dial turns once from the stance to the top of the backlift when it first shows.
 * When the hero clip has a shown X-factor, the gap at the top is drawn at that measured angle
 * (the lines' direction stays the diagram's; only the angle between them is measured).
 */
function HeroDial({ xfactor }: { xfactor: number | null }) {
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const [t, setT] = useState(0);
  const [ref, seen] = useInView<HTMLDivElement>({ once: true, threshold: 0.4 });
  const top = xfactor == null ? COIL_POSES.top : { shoulders: COIL_POSES.top.shoulders, hips: COIL_POSES.top.shoulders + xfactor };
  useEffect(() => {
    if (reduced || !seen) return;
    let raf = 0;
    const start = performance.now() + 500;
    const tick = (now: number) => {
      const k = Math.min(1, Math.max(0, (now - start) / 1400));
      setT(1 - Math.pow(1 - k, 3));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [reduced, seen]);
  return (
    <div ref={ref}>
      <CoilDial pose={reduced ? top : mixPose(COIL_POSES.stance, top, t)} labels={false} />
    </div>
  );
}

export function HomeView() {
  const { data: me, error: meErr } = useMe();
  const consented = me && !me.consent_required;
  const recent = useApi(consented ? "sessions:recent" : null, () => api.sessions(null, 4));
  const [clips, setClips] = useState<ShowcaseSummary[]>([]);

  useEffect(() => {
    let alive = true;
    loadShowcaseIndex().then((list) => {
      if (alive) setClips(list.filter((c) => c.outcome === "analysed"));
    });
    return () => {
      alive = false;
    };
  }, []);

  const clipCount = clips.length;
  const hero = clips.find((c) => c.id === HERO_ID) ?? [...clips].sort(byXFactorFirst)[0] ?? null;

  return (
    <div>
      <HomeMotion />
      {/* ---------- Hero: the headline, and a real clip with the instrument pinned to it ---------- */}
      <section className="relative">
        <div className="grid items-end gap-12 pb-16 pt-8 sm:pt-12 md:pb-24 md:pt-16 lg:grid-cols-12 lg:gap-8">
          <div className="hero-lift lg:col-span-7 lg:pb-16">
            <h1 className="h-hero">
              <span className="rise-line">
                <span style={{ "--d": "60ms" } as React.CSSProperties}>Measure</span>
              </span>
              <span className="rise-line">
                <span style={{ "--d": "140ms" } as React.CSSProperties}>
                  <i>the coil.</i>
                </span>
              </span>
            </h1>
            <p className="fade-in mt-7 max-w-[32rem] text-[17px] leading-relaxed text-fg-2" style={{ "--d": "300ms" } as React.CSSProperties}>
              The X-factor is how far the hips have turned past the shoulders at the top of the backlift. BatIQ measures it from one phone video, with the swing and the base around
              it, and says how sure it is of every number.
            </p>
            <div className="fade-in mt-8 grid gap-2.5 sm:flex sm:flex-wrap sm:items-center sm:gap-3" style={{ "--d": "380ms" } as React.CSSProperties}>
              <ButtonLink href="/analyze" variant="primary" size="lg" className="specular group">
                Analyse a shot <ArrowRight className="h-4 w-4 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
              </ButtonLink>
              <ButtonLink href="/clips" size="lg">
                {clipCount ? `Browse ${clipCount} clips` : "Browse the clips"}
              </ButtonLink>
            </div>
            <p className="fade-in mt-5 text-[13px] text-fg-3 sm:mt-6" style={{ "--d": "440ms" } as React.CSSProperties}>
              New here?{" "}
              <Link href="#coil" className="font-medium text-fg-2 underline decoration-line-strong underline-offset-4 transition-colors hover:text-fg hover:decoration-fg-3">
                What the X-factor is
              </Link>{" "}
              or{" "}
              <Link href="#tour" className="font-medium text-fg-2 underline decoration-line-strong underline-offset-4 transition-colors hover:text-fg hover:decoration-fg-3">
                see inside the app
              </Link>
            </p>
            {meErr ? <ErrorNotice error={meErr} className="mt-4" /> : null}
          </div>
          <div className="fade-in lg:col-span-5 lg:flex lg:justify-end" style={{ "--d": "180ms" } as React.CSSProperties}>
            {hero ? <HeroMonitor summary={hero} /> : <div className="aspect-[4/5] w-full bg-stage lg:h-[min(64vh,540px)] lg:w-[460px]" />}
          </div>
        </div>

        {/* what one clip gives you: a ruled row, read like a contents line */}
        <dl className="rule-top grid gap-6 pt-5 sm:grid-cols-3 sm:gap-8">
          {[
            ["The X-factor", "How far your hips have turned ahead of your shoulders at the top of the backlift."],
            ["Where it goes", "Its peak as the bat comes down, and how much of it is released by impact."],
            ["How sure it is", "A confidence on every value, and a plain reason and a fix when it can't be read."],
          ].map(([t, d]) => (
            <div key={t}>
              <dt className="font-display text-[20px] leading-tight">{t}</dt>
              <dd className="mt-1.5 text-[14px] text-fg-2">{d}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* ---------- The coil, explained: a pinned instrument and three statements ---------- */}
      <div id="coil" className="scroll-mt-16">
        <CoilStory />
      </div>

      {/* ---------- Inside the app: the pinned tour ---------- */}
      <div id="tour" className="scroll-mt-14">
        <AppTour />
      </div>

      {/* ---------- The clip library ---------- */}
      <section id="real-clips" aria-labelledby="clips-h" className="scroll-mt-20 pt-24 md:pt-32">
        <div className="mb-7 grid gap-4 lg:grid-cols-12 lg:items-end">
          <Reveal className="lg:col-span-7">
            <h2 id="clips-h" className="h-page">
              The clip library
            </h2>
            <p className="mt-3 max-w-xl text-[15px] text-fg-2">
              {clipCount ? `${clipCount} real shot${clipCount === 1 ? "" : "s"}` : "Real shots"}, run exactly as an upload would be: county and premier-league matches filmed from the boundary, and
              nets practice filmed from in front, where the X-factor can be read. Tap one to watch the moments it found, the numbers it was sure enough to show and why it held the rest back.
            </p>
          </Reveal>
          <Reveal delay={80} className="lg:col-span-5 lg:flex lg:justify-end">
            <Link href="/clips" className="press group inline-flex items-center gap-3 border-b border-line-strong pb-1.5 text-[15px] font-semibold transition-colors hover:border-fg">
              Browse the library
              {clipCount ? (
                <span className="rounded-none bg-trace px-1.5 py-0.5 font-mono text-[12px] font-medium leading-none text-trace-ink tabular">{clipCount}</span>
              ) : null}
              <ArrowRight className="h-4 w-4 transition-transform duration-200 ease-out group-hover:translate-x-1" aria-hidden />
            </Link>
          </Reveal>
        </div>
        {clips.length ? <Showcase clips={clips} /> : <div className="h-[380px] rounded-none bg-elev" />}
      </section>

      <AngleMatrix />

      {/* ---------- Recent ---------- */}
      {consented && recent.data?.items.length ? (
        <section aria-labelledby="recent-h" className="pt-24 md:pt-28">
          <div className="mb-5 flex items-end justify-between">
            <h2 id="recent-h" className="h-section">
              Your recent shots
            </h2>
            <Link href="/history" className="group inline-flex items-center gap-1 text-[13px] font-medium text-fg-2 hover:text-fg">
              All history <ArrowRight className="h-3.5 w-3.5 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
            </Link>
          </div>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {recent.data.items.map((s, i) => (
              <li key={s.id} className="bq-fade-up" style={{ "--d": `${i * 50}ms` } as React.CSSProperties}>
                <Link href={`/sessions/${s.id}`} className="press group flex items-center gap-3 rounded-none border border-line bg-elev p-2 transition-colors hover:border-line-strong">
                  <div className="relative h-14 w-20 shrink-0 overflow-hidden rounded-none bg-stage">
                    {s.poster_url ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={s.poster_url} alt="" className="h-full w-full object-cover transition-transform duration-300 ease-out group-hover:scale-[1.04]" loading="lazy" />
                    ) : null}
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-[13px] font-semibold">{s.status === "complete" ? viewLabel(s.view_label) : s.status}</p>
                    <p className="truncate text-[12px] text-fg-3">{fmtDateTime(s.created_at)}</p>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {/* ---------- Close: the CTA inside a turning protractor ---------- */}
      <section className="pt-24 md:pt-32">
        <Reveal className="bleed relative overflow-hidden bg-stage text-stage-fg">
          <div aria-hidden className="pointer-events-none absolute left-1/2 top-1/2 w-[min(150vw,860px)] -translate-x-1/2 -translate-y-1/2 opacity-50">
            <div className="ring-turn">
              <CoilDial pose={COIL_POSES.top} labels={false} tone="stage" />
            </div>
          </div>
          <div aria-hidden className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,var(--stage)_0%,transparent_46%)]" />
          <div className="relative mx-auto flex max-w-[1200px] flex-col items-center px-4 py-32 text-center sm:px-6 md:py-44">
            <h2 className="h-hero max-w-[13ch] text-[clamp(40px,6vw,80px)]">Bring your phone to the next net session.</h2>
            <p className="mt-5 flex max-w-[22rem] items-center gap-2 text-left text-[13px] text-stage-fg/70 sm:max-w-none">
              <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden /> Video stays on your machine and is never sent to an AI provider.
            </p>
            <ButtonLink href="/analyze" variant="primary" size="lg" className="specular group mt-8">
              Analyse a shot <ArrowRight className="h-4 w-4 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
            </ButtonLink>
          </div>
        </Reveal>
        <p className="mx-auto mt-10 max-w-3xl text-center text-[12px] leading-relaxed text-fg-3">
          BatIQ is a coaching aid, not a medical device. Measurements are estimates from a single phone video and can&apos;t diagnose injury or predict injury risk.
        </p>
      </section>
    </div>
  );
}
