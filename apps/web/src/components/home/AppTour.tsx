"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { cx } from "@/lib/format";
import { useMediaQuery } from "@/components/ui/Reveal";
import { scrollPageTo } from "@/lib/smooth-scroll";

/**
 * "Inside BatIQ": real phone screens of the app, in a phone.
 *
 * Wide screens pin the section: the scroll walks the category list (each with its own
 * progress rail) while the page scrolls inside the phone between the app's real header
 * and tab bar, and broadcast captions name what's on screen. Phones and tablets get a
 * swipeable row of phones with a progress segment per step. Reduced motion gets the row
 * with nothing moving on its own.
 *
 * Screens come from scripts/capture_tour.mjs (make tour); heights below are what it prints.
 */

interface Step {
  id: string;
  title: string;
  body: string;
  /** captured content height, CSS px at 390 wide */
  h: number;
  /** lower-third captions shown beside the phone: [code, label] */
  tags: [string, string][];
}

const STEPS: Step[] = [
  {
    id: "clips",
    title: "Start with real shots",
    body: "Real shots from county and premier-league cricket, each run through the same pipeline. See what BatIQ finds, and what it holds back, before you film your own.",
    h: 1236,
    tags: [
      ["LIB", "Real footage, credited"],
      ["FPS", "Frame rate on every clip"],
    ],
  },
  {
    id: "film",
    title: "Film from behind the bowler",
    body: "That view gives the X-factor. Square-on, angled or behind the batter still measure the swing and your base. Pick a clip from your phone, or run one of the real shots.",
    h: 1500,
    tags: [
      ["CAM", "Behind the bowler is best"],
      ["FPS", "60 fps or more times it best"],
    ],
  },
  {
    id: "trim",
    title: "Trim to one shot",
    body: "Drag the handles from the stance to the follow-through. Only that window is analysed, and audio and location are stripped from the copy that's kept.",
    h: 1017,
    tags: [
      ["TRIM", "Only the shot is analysed"],
      ["PRIV", "Audio and location removed"],
    ],
  },
  {
    id: "moments",
    title: "Key moments, found",
    body: "The top of the backlift, the front foot landing and impact, read from how the body moves. Each one can be nudged by a frame if it's off.",
    h: 1400,
    tags: [
      ["TOP", "Top of the backlift"],
      ["FFD", "Front foot down"],
      ["IMP", "Impact, estimated"],
    ],
  },
  {
    id: "measure",
    title: "The X-factor first",
    body: "One reading up front: the X-factor at the top of the backlift, drawn at its angle, then its peak and how much is released by impact. Advanced stats holds the confidence, method and charts.",
    h: 1900,
    tags: [
      ["XF", "The X-factor, drawn to scale"],
      ["ADV", "Advanced stats for the detail"],
    ],
  },
  {
    id: "coach",
    title: "Coaching you can use",
    body: "A short read of the shot in plain words, with drills tied to what was measured. Never a score to chase, never a diagnosis.",
    h: 1273,
    tags: [
      ["CUE", "The swing in plain words"],
      ["DRILL", "Drills tied to the numbers"],
    ],
  },
  {
    id: "progress",
    title: "Progress over time",
    body: "Every shot lands in your history. Watch your X-factor move across sessions filmed from a similar spot.",
    h: 1500,
    tags: [["TREND", "Like-for-like sessions only"]],
  },
];

/* Phone geometry, in CSS px of the 390 x 844 capture. */
const PW = 390;
const PH = 844;
const STATUS = 47;
const HEADER = 57;
const BAR = 63; // tab bar height (its raised button overlaps the content above it)
const BAR_ROOM = 96; // captured strip: bar plus the raised button
const VIEW = PH - STATUS - HEADER - BAR;

const pctH = (px: number) => `${(px / PH) * 100}%`;
/** How far a step's screen scrolls, as a share of its own height. */
const panShare = (s: Step) => Math.max(0, s.h - VIEW) / s.h;

function ThemedImg({ base, w, h, eager, className }: { base: string; w: number; h: number; eager?: boolean; className?: string }) {
  const ext = base.endsWith("bar") || base === "top" ? "png" : "jpg";
  return (
    <>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`/tour/${base}-light.${ext}`}
        alt=""
        width={w}
        height={h}
        loading={eager ? "eager" : "lazy"}
        decoding="async"
        className={cx("on-light block w-full", className)}
      />
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`/tour/${base}-dark.${ext}`}
        alt=""
        width={w}
        height={h}
        loading={eager ? "eager" : "lazy"}
        decoding="async"
        className={cx("on-dark block w-full", className)}
      />
    </>
  );
}

function StatusBar() {
  return (
    <div aria-hidden className="absolute inset-x-0 top-0 z-20 flex items-center justify-between bg-bg px-[8%] text-fg" style={{ height: pctH(STATUS) }}>
      <span className="pt-[1.5%] text-[3.9cqw] font-semibold tracking-[-0.01em] tabular">9:41</span>
      <span className="flex items-center gap-[1.4cqw] pt-[1.5%]">
        <svg viewBox="0 0 18 12" className="h-[2.9cqw] fill-current">
          <rect x="0" y="8" width="3" height="4" rx="0.6" />
          <rect x="5" y="5.5" width="3" height="6.5" rx="0.6" />
          <rect x="10" y="3" width="3" height="9" rx="0.6" />
          <rect x="15" y="0" width="3" height="12" rx="0.6" />
        </svg>
        <svg viewBox="0 0 16 12" className="h-[2.9cqw] fill-current">
          <path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.3-1.4A10.5 10.5 0 0 0 8 .3 10.5 10.5 0 0 0 .7 3.2L2 4.6a8.6 8.6 0 0 1 6-2.4Zm0 3.7c1.3 0 2.5.5 3.4 1.3l1.3-1.4A6.8 6.8 0 0 0 8 4a6.8 6.8 0 0 0-4.7 1.8l1.3 1.4c.9-.8 2.1-1.3 3.4-1.3Zm0 3.6c-.6 0-1.1.2-1.5.6L8 11.7l1.5-1.6c-.4-.4-.9-.6-1.5-.6Z" />
        </svg>
        <svg viewBox="0 0 27 12" className="h-[2.9cqw]">
          <rect x="0.5" y="0.5" width="23" height="11" rx="3" fill="none" stroke="currentColor" strokeOpacity="0.4" />
          <rect x="2" y="2" width="17" height="8" rx="1.8" fill="currentColor" />
          <rect x="25" y="4" width="1.6" height="4" rx="0.8" fill="currentColor" fillOpacity="0.4" />
        </svg>
      </span>
    </div>
  );
}

/**
 * A phone: bezel, island and status bar drawn here; header, page and tab bar are captures.
 * Device corners are hardware, so they're rounder than any UI on the page.
 */
function Phone({ children, className, style }: { children: React.ReactNode; className?: string; style?: React.CSSProperties }) {
  return (
    <div
      className={cx(
        "relative rounded-[15%/7%] bg-[#0b0c0c] p-[3%] shadow-[0_40px_80px_-40px_rgba(0,0,0,0.65),0_0_0_1px_rgba(255,255,255,0.06)_inset,0_0_0_1.5px_#2a2d2c]",
        className,
      )}
      style={{ aspectRatio: `${PW + 24} / ${PH + 24}`, ...style }}
    >
      <div className="relative h-full w-full overflow-hidden rounded-[12.5%/5.8%] bg-bg [container-type:inline-size]">
        <StatusBar />
        <span aria-hidden className="absolute left-1/2 top-[1.3%] z-30 h-[3.5%] w-[29%] -translate-x-1/2 rounded-full bg-black" />
        <div className="absolute inset-x-0 z-20" style={{ top: pctH(STATUS) }}>
          <ThemedImg base="top" w={PW} h={HEADER} eager />
        </div>
        {children}
      </div>
    </div>
  );
}

/** One step's page and tab bar inside the phone. The page scrolls in the window between the chrome. */
function Screen({ s, panRef, live, eager }: { s: Step; panRef?: (n: HTMLDivElement | null) => void; live?: boolean; eager?: boolean }) {
  return (
    <>
      <div className="absolute inset-x-0 overflow-hidden" style={{ top: pctH(STATUS + HEADER), height: pctH(VIEW + BAR) }}>
        <div
          ref={panRef}
          data-live={live ? "" : undefined}
          className="tour-pan will-change-transform"
          style={
            {
              "--pan": `${(-panShare(s) * 100).toFixed(3)}%`,
            } as React.CSSProperties
          }
        >
          <ThemedImg base={s.id} w={PW} h={s.h} eager={eager} />
        </div>
      </div>
      <div className="absolute inset-x-0 bottom-0 z-10" style={{ height: pctH(BAR_ROOM) }}>
        <ThemedImg base={`${s.id}-bar`} w={PW} h={BAR_ROOM} eager={eager} />
      </div>
    </>
  );
}

/** Margin notes naming what's on screen: a coloured square (vermilion for impact) and a short note. */
function Tags({ s }: { s: Step }) {
  return (
    <ul key={s.id} className="flex flex-col items-end gap-2">
      {s.tags.map(([code, label], i) => (
        <li key={code} className="tour-tag flex w-fit items-center gap-2.5 border border-line bg-elev px-3 py-2" style={{ "--d": `${120 + i * 90}ms` } as React.CSSProperties}>
          <span aria-hidden className={cx("h-2 w-2 shrink-0", code === "IMP" ? "bg-coil" : "bg-accent")} />
          <span className="whitespace-nowrap text-[13px] text-fg">{label}</span>
          <span className="font-mono text-[10.5px] text-fg-3">{code.toLowerCase()}</span>
        </li>
      ))}
    </ul>
  );
}

function PinnedTour() {
  const sectionRef = useRef<HTMLDivElement>(null);
  const railRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const panRefs = useRef<(HTMLDivElement | null)[]>([]);
  const [active, setActive] = useState(0);

  useEffect(() => {
    let raf = 0;
    const update = () => {
      raf = 0;
      const el = sectionRef.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      const travel = r.height - window.innerHeight;
      const p = Math.min(0.99999, Math.max(0, -r.top / travel));
      const f = p * STEPS.length;
      const i = Math.floor(f);
      const local = f - i;
      STEPS.forEach((s, k) => {
        const rail = railRefs.current[k];
        if (rail) rail.style.transform = `scaleY(${k < i ? 1 : k === i ? local : 0})`;
        const pan = panRefs.current[k];
        if (pan) {
          // the page scrolls inside the phone while its step is live
          const t = k < i ? 1 : k === i ? Math.min(1, Math.max(0, (local - 0.15) / 0.7)) : 0;
          const e = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2; // ease in-out
          pan.style.transform = `translate3d(0, ${(-panShare(s) * 100 * e).toFixed(3)}%, 0)`;
        }
      });
      setActive((prev) => (prev === i ? prev : i));
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    raf = requestAnimationFrame(update);
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  function jump(k: number) {
    const el = sectionRef.current;
    if (!el) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    const travel = el.offsetHeight - window.innerHeight;
    scrollPageTo(top + ((k + 0.02) / STEPS.length) * travel);
  }

  const s = STEPS[active];
  return (
    <div ref={sectionRef} className="relative" style={{ height: `calc(100svh + ${STEPS.length * 70}svh)` }}>
      <div className="sticky top-14 flex h-[calc(100svh-3.5rem)] items-center">
        <div className="grid w-full grid-cols-12 items-center gap-8">
          <div className="col-span-5">
            <h2 id="tour-h" className="h-page">
              Inside BatIQ
            </h2>
            <ol className="mt-8">
              {STEPS.map((st, k) => (
                <li key={st.id}>
                  <button
                    type="button"
                    onClick={() => jump(k)}
                    aria-current={active === k ? "step" : undefined}
                    className="group grid w-full grid-cols-[2px_minmax(0,1fr)] gap-4 py-2 text-left"
                  >
                    <span aria-hidden className="relative h-full overflow-hidden bg-line-strong">
                      <span
                        ref={(n) => void (railRefs.current[k] = n)}
                        className="absolute inset-0 origin-top bg-accent-fg"
                        style={{ transform: "scaleY(0)" }}
                      />
                    </span>
                    <span
                      className={cx(
                        "font-display text-[19px] transition-colors duration-200",
                        active === k ? "text-fg" : "text-fg-3 group-hover:text-fg-2",
                      )}
                    >
                      {st.title}
                    </span>
                  </button>
                </li>
              ))}
            </ol>
            <div className="relative mt-6 min-h-[5.5rem]" aria-live="polite">
              <p key={s.id} className="bq-fade-up max-w-[24rem] text-[15px] text-fg-2">
                {s.body}
              </p>
            </div>
          </div>
          <div className="col-span-7 flex h-[calc(100svh-3.5rem)] items-center justify-end pr-[9%]">
            <div className="relative">
              <PitchStrip />
              {/* lower-thirds sit beside the phone, meeting its edge, never over its screen */}
              <div className="absolute right-full top-[22%] z-10 mr-5">
                <Tags s={s} />
              </div>
              <Phone className="relative h-[min(80svh,720px)]">
                {STEPS.map((st, k) => (
                  <div
                    key={st.id}
                    aria-hidden={k !== active}
                    className="absolute inset-0 transition-[clip-path] duration-700 ease-[var(--ease-in-out)]"
                    style={{
                      zIndex: k,
                      clipPath: k <= active ? "inset(0 0 0 0)" : "inset(100% 0 0 0)",
                    }}
                  >
                    <Screen s={st} eager={k < 2} panRef={(n) => void (panRefs.current[k] = n)} />
                  </div>
                ))}
              </Phone>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/** A pitch seen from above, drawn faintly behind the phone: the strip and its creases. */
/** A faint protractor behind the phone, the same instrument as the coil diagrams. */
function PitchStrip() {
  return (
    <svg aria-hidden viewBox="0 0 200 200" className="pointer-events-none absolute left-1/2 top-1/2 w-[150%] -translate-x-1/2 -translate-y-1/2 text-fg opacity-[0.12]">
      <circle cx="100" cy="100" r="96" fill="none" stroke="currentColor" strokeWidth="0.5" />
      {Array.from({ length: 72 }, (_, i) => {
        const a = (i * 5 * Math.PI) / 180;
        const long = i % 18 === 0 ? 7 : i % 3 === 0 ? 4.5 : 2.5;
        return (
          <line
            key={i}
            x1={(100 + 96 * Math.sin(a)).toFixed(2)}
            y1={(100 - 96 * Math.cos(a)).toFixed(2)}
            x2={(100 + (96 - long) * Math.sin(a)).toFixed(2)}
            y2={(100 - (96 - long) * Math.cos(a)).toFixed(2)}
            stroke="currentColor"
            strokeWidth={i % 3 === 0 ? 0.7 : 0.45}
          />
        );
      })}
    </svg>
  );
}

/** Phones and tablets: swipe through the steps; each segment fills as its phone comes in. */
function SwipeTour({ still }: { still: boolean }) {
  const scrollerRef = useRef<HTMLOListElement>(null);
  const slideRefs = useRef<(HTMLLIElement | null)[]>([]);
  const fillRefs = useRef<(HTMLSpanElement | null)[]>([]);
  const [active, setActive] = useState(0);
  const canHover = useMediaQuery("(hover: hover) and (pointer: fine)");

  useEffect(() => {
    const sc = scrollerRef.current;
    if (!sc) return;
    let raf = 0;
    const update = () => {
      raf = 0;
      const first = slideRefs.current[0];
      const second = slideRefs.current[1];
      if (!first || !second) return;
      const pitch = second.offsetLeft - first.offsetLeft;
      const f = Math.min(STEPS.length - 1, Math.max(0, sc.scrollLeft / pitch));
      fillRefs.current.forEach((n, k) => {
        if (n) n.style.transform = `scaleX(${Math.min(1, Math.max(0, f - k + 1))})`;
      });
      if (!still) {
        slideRefs.current.forEach((n, k) => {
          const phone = n?.firstElementChild as HTMLElement | null;
          if (!phone) return;
          const d = Math.min(1, Math.abs(k - f));
          phone.style.transform = `scale(${(1 - 0.07 * d).toFixed(4)})`;
          phone.style.opacity = (1 - 0.4 * d).toFixed(3);
        });
      }
      const i = Math.round(f);
      setActive((prev) => (prev === i ? prev : i));
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    raf = requestAnimationFrame(update);
    sc.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(raf);
      sc.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [still]);

  function go(k: number) {
    const sc = scrollerRef.current;
    const n = slideRefs.current[Math.max(0, Math.min(STEPS.length - 1, k))];
    if (!sc || !n) return;
    sc.scrollTo({
      left: n.offsetLeft - (sc.clientWidth - n.offsetWidth) / 2,
      behavior: still ? "auto" : "smooth",
    });
  }

  return (
    <div>
      <div className="flex items-end justify-between gap-4">
        <div>
          <h2 id="tour-h" className="h-page">
            Inside BatIQ
          </h2>
          <p className="mt-2 text-[15px] text-fg-2">The app on a phone, one step at a time.</p>
        </div>
        {canHover ? (
          <div className="flex shrink-0 gap-2">
            <button
              type="button"
              onClick={() => go(active - 1)}
              disabled={active === 0}
              aria-label="Previous step"
              className="press flex h-9 w-9 items-center justify-center border border-line-strong text-fg-2 transition-colors hover:border-fg-3 hover:text-fg disabled:opacity-35"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden />
            </button>
            <button
              type="button"
              onClick={() => go(active + 1)}
              disabled={active === STEPS.length - 1}
              aria-label="Next step"
              className="press flex h-9 w-9 items-center justify-center border border-line-strong text-fg-2 transition-colors hover:border-fg-3 hover:text-fg disabled:opacity-35"
            >
              <ArrowRight className="h-4 w-4" aria-hidden />
            </button>
          </div>
        ) : null}
      </div>

      <div
        className="mt-6 grid gap-1.5"
        style={{
          gridTemplateColumns: `repeat(${STEPS.length}, minmax(0, 1fr))`,
        }}
      >
        {STEPS.map((s, k) => (
          <button
            key={s.id}
            type="button"
            onClick={() => go(k)}
            aria-label={`Step ${k + 1}: ${s.title}`}
            aria-current={active === k ? "step" : undefined}
            className="group py-2"
          >
            <span className="block h-[3px] overflow-hidden bg-line-strong">
              <span
                ref={(n) => void (fillRefs.current[k] = n)}
                className="block h-full origin-left bg-accent-fg"
                style={{ transform: k === 0 ? "scaleX(1)" : "scaleX(0)" }}
              />
            </span>
          </button>
        ))}
      </div>

      <ol
        ref={scrollerRef}
        aria-label="Steps"
        className="scrollbar-none bleed mt-4 flex snap-x snap-mandatory gap-5 overflow-x-auto overscroll-x-contain pb-2"
        style={
          {
            // Sized from the screen's height as well as its width, so the whole phone and its step title
            // fit between the app header and tab bar (390/844 is the phone's aspect).
            "--slide": "min(68vw, 300px, max(190px, calc((100svh - 360px) * 0.462)))",
            paddingInline: "calc(50vw - var(--slide) / 2)",
          } as React.CSSProperties
        }
      >
        {STEPS.map((s, k) => (
          <li key={s.id} ref={(n) => void (slideRefs.current[k] = n)} className="w-[var(--slide)] shrink-0 snap-center">
            <Phone className="w-full origin-bottom transition-opacity duration-300">
              <Screen s={s} live={!still && active === k} eager={k < 2} />
            </Phone>
            <div className={cx("mt-5 transition-opacity duration-300", active === k ? "opacity-100" : "opacity-40")}>
              <h3 className="font-display text-[22px] leading-tight">{s.title}</h3>
              <p className="mt-1.5 text-[15px] text-fg-2">{s.body}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function AppTour() {
  const wide = useMediaQuery("(min-width: 1024px)");
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  return (
    <section aria-labelledby="tour-h" className="pt-20 md:pt-28 lg:pt-12">
      {wide && !reduced ? <PinnedTour /> : <SwipeTour still={reduced} />}
    </section>
  );
}
