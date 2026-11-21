"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, CircleAlert, CircleCheck } from "lucide-react";
import { cx } from "@/lib/format";
import { DECISIVE, EVENT_LONG, EVENT_SHORT, loadShowcaseClip, outcomeLine, type ShowcaseClip, type ShowcaseSummary } from "@/lib/showcase";
import { Segmented } from "@/components/ui/Segmented";
import { useInView, useMediaQuery } from "@/components/ui/Reveal";
import { ClipPlayer } from "./ClipPlayer";

type Filter = "all" | "yours" | "online";

export function useClip(id: string, want: boolean) {
  const [clip, setClip] = useState<ShowcaseClip | null>(null);
  useEffect(() => {
    if (!want || clip) return;
    let alive = true;
    loadShowcaseClip(id)
      .then((c) => alive && setClip(c))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [id, want, clip]);
  return clip;
}

const useCanHover = () => useMediaQuery("(hover: hover) and (pointer: fine)");

export function sourceLabel(c: ShowcaseSummary) {
  if (c.kind === "yours") return "Original";
  return c.credit?.url.includes("pexels") ? "Pexels" : "Wikimedia";
}

function ShowcaseCard({ c, index, canHover }: { c: ShowcaseSummary; index: number; canHover: boolean }) {
  const [hover, setHover] = useState(false);
  const [ref, visible] = useInView<HTMLLIElement>({ once: false, threshold: 0.6, rootMargin: "0px" });
  const active = canHover ? hover : visible;
  const clip = useClip(c.id, active);
  const aspect = c.width / c.height;
  const rejected = c.outcome === "rejected";
  return (
    <li
      ref={ref}
      className="bq-fade-up shrink-0 snap-start"
      style={{ "--d": `${index * 45}ms`, width: `calc(var(--rail-h) * ${Math.min(1.78, Math.max(0.56, aspect)).toFixed(3)})` } as React.CSSProperties}
    >
      <Link
        href={`/clips/${c.id}`}
        onMouseEnter={() => setHover(true)}
        onMouseLeave={() => setHover(false)}
        onFocus={() => setHover(true)}
        onBlur={() => setHover(false)}
        aria-label={`Open ${c.title}: ${outcomeLine(c)}`}
        className="press group relative block w-full overflow-hidden text-left outline-offset-4"
      >
        <ClipPlayer summary={c} clip={clip} active={active} hud="card" fit="cover" className="h-[var(--rail-h)] w-full" />
        <span className="absolute left-2.5 top-2.5 flex gap-1.5">
          <span className="bg-black/65 px-1.5 py-1 text-[10px] font-semibold uppercase leading-none tracking-[0.07em] text-white backdrop-blur">{sourceLabel(c)}</span>
          {rejected ? (
            <span className="bg-[#ff7a45] px-1.5 py-1 text-[10px] font-semibold uppercase leading-none tracking-[0.07em] text-black">Rejected</span>
          ) : null}
        </span>
        <span className="absolute bottom-6 right-2.5 flex h-7 items-center gap-1 bg-white/90 px-2 text-[11px] font-semibold text-black opacity-0 transition-opacity duration-200 group-hover:opacity-100 group-focus-visible:opacity-100">
          Details <ArrowRight className="h-3 w-3" aria-hidden />
        </span>
      </Link>
      <div className="mt-3 pr-2">
        <h3 className="font-display text-[21px] leading-tight">{c.title}</h3>
        <p className="mt-1 text-[13px] text-fg-3">{c.setting}</p>
        <p className={cx("mt-2 flex items-start gap-1.5 text-[13px] font-medium", rejected ? "text-coil" : "text-fg-2")}>
          {rejected ? <CircleAlert className="mt-px h-3.5 w-3.5 shrink-0" aria-hidden /> : <CircleCheck className="mt-px h-3.5 w-3.5 shrink-0 text-accent-fg" aria-hidden />}
          {outcomeLine(c)}
        </p>
      </div>
    </li>
  );
}


/** Two or three clips: each player at full height beside what it found, readable without opening anything. */
function FeatureCard({ c, index }: { c: ShowcaseSummary; index: number }) {
  const [ref, visible] = useInView<HTMLLIElement>({ once: false, threshold: 0.45, rootMargin: "0px" });
  const clip = useClip(c.id, visible); // loads on first view, then stays
  const aspect = Math.min(1.78, Math.max(0.56, c.width / c.height));
  const m = clip?.metrics;
  return (
    <li ref={ref} className="bq-fade-up grid items-start gap-5" style={{ "--d": `${index * 60}ms` } as React.CSSProperties}>
      <Link
        href={`/clips/${c.id}`}
        aria-label={`Open ${c.title}: ${outcomeLine(c)}`}
        className="group relative block w-full overflow-hidden text-left outline-offset-4 transition-transform duration-150 ease-out active:scale-[0.99]"
      >
        <ClipPlayer summary={c} clip={clip} active={visible} hud="card" fit="cover" style={{ aspectRatio: aspect }} className="max-h-[min(64vh,460px)] w-full" />
        <span className="absolute left-2.5 top-2.5 bg-black/65 px-1.5 py-1 text-[10px] font-semibold uppercase leading-none tracking-[0.07em] text-white backdrop-blur">
          {sourceLabel(c)}
        </span>
        <span className="absolute bottom-6 right-2.5 flex h-7 items-center gap-1 bg-white/90 px-2 text-[11px] font-semibold text-black opacity-0 transition-opacity duration-200 group-hover:opacity-100 group-focus-visible:opacity-100">
          Open <ArrowRight className="h-3 w-3" aria-hidden />
        </span>
      </Link>
      <div className="min-w-0">
        <h3 className="font-display text-[25px] leading-tight">{c.title}</h3>
        <p className="mt-1 text-[13px] text-fg-3">{c.setting}</p>

        <h4 className="label-caps mt-5 text-fg-3">Key moments</h4>
        <ol className="mt-2 divide-y divide-line border-y border-line">
          {(clip?.events ?? []).map((e) => (
            <li key={e.type} className="flex items-center gap-3 py-1.5">
              <span className={cx("w-9 shrink-0 py-1 text-center font-mono text-[11px] font-medium leading-none", DECISIVE.has(e.type) ? "bg-coil text-bg" : "bg-accent text-accent-ink")}>
                {EVENT_SHORT[e.type] ?? e.type}
              </span>
              <span className="min-w-0 flex-1 truncate text-[13px] text-fg">{EVENT_LONG[e.type] ?? e.label}</span>
              <span className="font-mono text-[12px] tabular text-fg-2">{(e.t_ms / 1000).toFixed(2)} s</span>
            </li>
          ))}
          {!clip ? <li className="py-1.5 text-[13px] text-fg-3">Loading…</li> : null}
        </ol>

        {m && m.shown.length ? (
          <>
            <h4 className="label-caps mt-5 text-fg-3">X-factor</h4>
            <ul className="mt-2 space-y-1.5">
              {m.shown.map((x) => (
                <li key={x.label} className="flex items-baseline justify-between gap-3 text-[13px]">
                  <span className="min-w-0 text-fg">{x.label}</span>
                  <span className="shrink-0 font-mono tabular text-fg">
                    {x.value}
                    {x.availability === "low_confidence" ? <span className="ml-1.5 text-[11px] text-note">low</span> : null}
                  </span>
                </li>
              ))}
            </ul>
          </>
        ) : m ? (
          <>
            <h4 className="label-caps mt-5 text-fg-3">X-factor</h4>
            <p className="mt-2 text-[13px] leading-relaxed text-fg-2">Not measured in this clip. {m.top_reason?.replace(/\.$/, "")}.</p>
          </>
        ) : null}
        <p className="mt-4 text-[12px] text-fg-3">
          {c.credit ? (
            <>
              Footage:{" "}
              <a href={c.credit.url} target="_blank" rel="noreferrer" className="underline decoration-line-strong underline-offset-2 hover:text-fg">
                {c.credit.text}
              </a>
              , {c.credit.licence}.
            </>
          ) : (
            "Original footage filmed for BatIQ."
          )}
        </p>
      </div>
    </li>
  );
}

function ShowcaseFeature({ clips }: { clips: ShowcaseSummary[] }) {
  return (
    <ul aria-label="Showcase clips" className="grid gap-x-10 gap-y-14 lg:grid-cols-2">
      {clips.map((c, i) => (
        <FeatureCard key={c.id} c={c} index={i} />
      ))}
    </ul>
  );
}

/** Each clip opens its results page (the same view as your own analysis), at /clips/<id>. */
export function Showcase({ clips }: { clips: ShowcaseSummary[] }) {
  return clips.length <= 3 ? <ShowcaseFeature clips={clips} /> : <ShowcaseRail clips={clips} />;
}

function ShowcaseRail({ clips }: { clips: ShowcaseSummary[] }) {
  const [filter, setFilter] = useState<Filter>("all");
  const railRef = useRef<HTMLUListElement>(null);
  const canHover = useCanHover();
  const shown = useMemo(() => clips.filter((c) => filter === "all" || c.kind === filter), [clips, filter]);
  const counts = useMemo(() => ({ yours: clips.filter((c) => c.kind === "yours").length, online: clips.filter((c) => c.kind === "online").length }), [clips]);

  const scrollBy = (dir: 1 | -1) => {
    const r = railRef.current;
    if (!r) return;
    r.scrollBy({ left: dir * r.clientWidth * 0.8, behavior: "smooth" });
  };

  return (
    <>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        {counts.yours && counts.online ? (
          <Segmented<Filter>
            label="Filter clips"
            value={filter}
            onChange={setFilter}
            options={[
              { value: "all", label: `All ${clips.length}` },
              { value: "online", label: `Match and pro ${counts.online}` },
              { value: "yours", label: `Net sessions ${counts.yours}` },
            ]}
          />
        ) : (
          <span />
        )}
        <div className="hidden gap-2 md:flex">
          <button type="button" onClick={() => scrollBy(-1)} aria-label="Scroll clips left" className="press flex h-9 w-9 items-center justify-center border border-line-strong text-fg-2 transition-colors hover:border-fg-3 hover:text-fg">
            <ArrowLeft className="h-4 w-4" aria-hidden />
          </button>
          <button type="button" onClick={() => scrollBy(1)} aria-label="Scroll clips right" className="press flex h-9 w-9 items-center justify-center border border-line-strong text-fg-2 transition-colors hover:border-fg-3 hover:text-fg">
            <ArrowRight className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </div>
      <ul
        ref={railRef}
        key={filter}
        aria-label="Showcase clips"
        className="scrollbar-none bleed flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-smooth px-[max(1rem,calc(50vw-37.5rem+1.5rem))] pb-2 [--rail-h:300px] [scroll-padding-inline:max(1rem,calc(50vw-37.5rem+1.5rem))] sm:gap-5 sm:[--rail-h:380px]"
      >
        {shown.map((c, i) => (
          <ShowcaseCard key={c.id} c={c} index={i} canHover={canHover} />
        ))}
      </ul>
    </>
  );
}
