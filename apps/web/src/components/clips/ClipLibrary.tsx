"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight } from "lucide-react";
import { cx, viewLabel } from "@/lib/format";
import { byXFactorFirst, loadShowcaseIndex, xfactorText, type ShowcaseSummary } from "@/lib/showcase";
import { ButtonLink } from "@/components/ui/Button";
import { useInView, useMediaQuery } from "@/components/ui/Reveal";
import { ClipPlayer } from "@/components/home/ClipPlayer";
import { sourceLabel, useClip } from "@/components/home/Showcase";

type ViewFilter = "all" | "side_on" | "oblique" | "end_on";
type VenueFilter = "all" | "match" | "nets";
type ReadFilter = "all" | "xfactor";

const VIEW_ORDER: Exclude<ViewFilter, "all">[] = ["side_on", "oblique", "end_on"];

/** A clip's view bucket: anything not side-on or end-on counts as angled. */
const bucket = (c: ShowcaseSummary): Exclude<ViewFilter, "all"> => (c.view === "side_on" || c.view === "end_on" ? c.view : "oblique");

export function ClipLibrary() {
  const [clips, setClips] = useState<ShowcaseSummary[] | null>(null);
  const [view, setView] = useState<ViewFilter>("all");
  const [venue, setVenue] = useState<VenueFilter>("all");
  const [read, setRead] = useState<ReadFilter>("all");
  // Cards rise in once, on arrival. Filtering is something people do repeatedly, so it doesn't animate.
  const [intro, setIntro] = useState(true);

  useEffect(() => {
    let alive = true;
    loadShowcaseIndex().then((list) => alive && setClips(list.filter((c) => c.outcome === "analysed").sort(byXFactorFirst)));
    return () => {
      alive = false;
    };
  }, []);

  const all = useMemo(() => clips ?? [], [clips]);
  const byRead = useMemo(() => all.filter((c) => read === "all" || c.xfactor), [all, read]);
  const byVenue = useMemo(() => byRead.filter((c) => venue === "all" || c.venue === venue), [byRead, venue]);
  const shown = useMemo(() => byVenue.filter((c) => view === "all" || bucket(c) === view), [byVenue, view]);
  const viewCount = (v: Exclude<ViewFilter, "all">) => byVenue.filter((c) => bucket(c) === v).length;
  const venueCount = (v: Exclude<VenueFilter, "all">) => byRead.filter((c) => c.venue === v).length;
  const xfCount = all.filter((c) => c.xfactor).length;

  return (
    <div className="bq-fade-up">
      <header className="max-w-2xl">
        <h1 className="h-page">Clip library</h1>
        <p className="mt-3 text-[15px] text-fg-2">
          {clips ? `${all.length} real shots` : "Real shots"}, each run through the same pipeline as your uploads. The match clips are county and premier-league cricket,
          filmed from the boundary. The nets clips are junior practice filmed from in front, the view that reads the X-factor, which is why they&apos;re here. Tap one to watch
          what BatIQ found and the numbers it was sure enough to show.
        </p>
      </header>

      <div className="sticky top-[calc(3.5rem+env(safe-area-inset-top))] z-30 -mx-4 mt-6 border-b border-line bg-glass px-4 py-2.5 backdrop-blur-xl sm:mx-0 sm:rounded-none sm:border sm:px-3">
        <div className="scrollbar-none flex items-center gap-2 overflow-x-auto">
          <FilterGroup<ReadFilter>
            label="Measures"
            value={read}
            onChange={(v) => {
              setIntro(false);
              setRead(v);
            }}
            options={[
              { value: "all", label: "Every clip", count: all.length },
              { value: "xfactor", label: "Reads the X-factor", count: xfCount },
            ]}
          />
          <span aria-hidden className="mx-1 h-5 w-px shrink-0 bg-line-strong" />
          <FilterGroup<ViewFilter>
            label="Camera angle"
            value={view}
            onChange={(v) => {
              setIntro(false);
              setView(v);
            }}
            options={[
              { value: "all", label: "All angles", count: byVenue.length },
              ...VIEW_ORDER.map((v) => ({ value: v, label: viewLabel(v), count: viewCount(v) })),
            ]}
          />
          <span aria-hidden className="mx-1 h-5 w-px shrink-0 bg-line-strong" />
          <FilterGroup<VenueFilter>
            label="Setting"
            value={venue}
            onChange={(v) => {
              setIntro(false);
              setVenue(v);
            }}
            options={[
              { value: "all", label: "Anywhere", count: byRead.length },
              { value: "match", label: "Matches", count: venueCount("match") },
              { value: "nets", label: "Nets", count: venueCount("nets") },
            ]}
          />
        </div>
      </div>

      {!clips ? (
        <ul aria-hidden className="mt-6 grid grid-cols-2 gap-x-3 gap-y-7 sm:grid-cols-3 sm:gap-x-5 lg:grid-cols-4">
          {Array.from({ length: 8 }, (_, i) => (
            <li key={i}>
              <div className="aspect-[4/5] animate-pulse rounded-none bg-elev-2" />
              <div className="mt-3 h-4 w-3/4 rounded-none bg-elev-2" />
            </li>
          ))}
        </ul>
      ) : shown.length ? (
        <ul aria-label="Clips" className="mt-6 grid grid-cols-2 gap-x-3 gap-y-7 sm:grid-cols-3 sm:gap-x-5 lg:grid-cols-4">
          {shown.map((c, i) => (
            <LibraryCard key={c.id} c={c} delay={intro ? Math.min(i, 11) * 45 : null} />
          ))}
        </ul>
      ) : (
        <div className="mt-6 rounded-none border border-dashed border-line-strong bg-sunken px-5 py-10 text-center">
          <p className="font-semibold">No clips match these filters yet.</p>
          <button
            type="button"
            onClick={() => {
              setView("all");
              setVenue("all");
              setRead("all");
            }}
            className="press mt-3 text-[13px] font-medium text-accent-fg underline-offset-2 hover:underline"
          >
            Show every clip
          </button>
        </div>
      )}

      <footer className="mt-12 flex flex-col gap-5 border-t border-line pt-6 sm:flex-row sm:items-center sm:justify-between">
        <p className="max-w-xl text-[13px] text-fg-3">
          Every clip shows its source, credit and licence. Only clips whose key moments land on the right frames are listed; the ones the pipeline couldn&apos;t measure are
          left out.{" "}
          <Link href="/methods" className="font-medium text-fg-2 underline decoration-line-strong underline-offset-2 hover:text-fg">
            How it&apos;s measured
          </Link>
        </p>
        <ButtonLink href="/analyze" variant="primary" size="lg" className="group shrink-0">
          Analyse your own <ArrowRight className="h-4 w-4 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
        </ButtonLink>
      </footer>

    </div>
  );
}

function FilterGroup<T extends string>({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: T;
  onChange: (v: T) => void;
  options: { value: T; label: string; count: number }[];
}) {
  return (
    <div role="radiogroup" aria-label={label} className="flex shrink-0 gap-1.5">
      {options.map((o) => {
        const on = o.value === value;
        const empty = o.count === 0 && !on;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            disabled={empty}
            onClick={() => onChange(o.value)}
            className={cx(
              "press inline-flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-none border px-2.5 text-[13px] font-medium transition-colors duration-150",
              on ? "border-fg bg-fg text-bg" : "border-line-strong text-fg-2 hover:border-fg-3 hover:text-fg",
              empty && "opacity-40",
            )}
          >
            {o.label}
            <span className={cx("font-mono text-[11px] tabular", on ? "text-bg/70" : "text-fg-3")}>{o.count}</span>
          </button>
        );
      })}
    </div>
  );
}

function LibraryCard({ c, delay }: { c: ShowcaseSummary; delay: number | null }) {
  const canHover = useMediaQuery("(hover: hover) and (pointer: fine)");
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const [hover, setHover] = useState(false);
  const [ref, visible] = useInView<HTMLLIElement>({ once: false, threshold: 0.85, rootMargin: "0px" });
  const [nearRef, near] = useInView<HTMLDivElement>({ once: true, rootMargin: "300px" });
  // Mouse: play on hover. Touch: play while the card is fully on screen.
  const active = !reduced && (canHover ? hover : visible);
  const clip = useClip(c.id, near);
  return (
    <li ref={ref} className={cx(delay != null && "bq-fade-up")} style={delay != null ? ({ "--d": `${delay}ms` } as React.CSSProperties) : undefined}>
      <div ref={nearRef}>
        <Link
          href={`/clips/${c.id}`}
          onMouseEnter={() => setHover(true)}
          onMouseLeave={() => setHover(false)}
          onFocus={() => setHover(true)}
          onBlur={() => setHover(false)}
          aria-label={`Open ${c.title}`}
          className="press group relative block w-full overflow-hidden rounded-none bg-stage text-left outline-offset-4"
        >
          <ClipPlayer summary={c} clip={clip} active={active} hud="card" fit="cover" className="aspect-[4/5] w-full transition-transform duration-500 ease-out group-hover:scale-[1.025]" />
          <span className="pointer-events-none absolute left-2 top-2 rounded-none bg-black/65 px-1.5 py-1 text-[10px] font-semibold uppercase leading-none tracking-[0.07em] text-white backdrop-blur">
            {sourceLabel(c)}
          </span>
          {c.fps ? (
            <span className="pointer-events-none absolute right-2 top-2 rounded-none bg-black/65 px-1.5 py-1 font-mono text-[10px] leading-none text-white backdrop-blur">
              {Math.round(c.fps)} fps
            </span>
          ) : null}
        </Link>
      </div>
      <h2 className="mt-2.5 line-clamp-2 text-[15px] font-semibold leading-snug tracking-[-0.01em]">{c.title}</h2>
      {xfactorText(c) ? (
        <p className="mt-1 whitespace-nowrap text-[13px]" title="X-factor at the top of the backlift">
          <i className="font-display text-fg">X-factor</i> <span className="font-mono font-medium tabular text-hips">{xfactorText(c)}</span>
        </p>
      ) : (
        <p className="mt-1 text-[13px] text-fg-3">No X-factor from this angle</p>
      )}
      <p className="mt-1 text-[12px] text-fg-3">{viewLabel(bucket(c))}</p>
    </li>
  );
}
