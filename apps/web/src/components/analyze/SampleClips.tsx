"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { cx } from "@/lib/format";
import { byXFactorFirst, loadShowcaseIndex, type ShowcaseSummary } from "@/lib/showcase";
import { Spinner } from "@/components/ui/Button";

const SHOWN = 6;

/** Real shots from the showcase, offered as one-click samples that go through the full pipeline. */
export function SampleClips({ busyId, onPick }: { busyId: string | null; onPick: (c: ShowcaseSummary) => void }) {
  const [clips, setClips] = useState<ShowcaseSummary[] | null>(null);
  useEffect(() => {
    let live = true;
    loadShowcaseIndex().then((c) => {
      // the clips that read the X-factor first: they show what the app is for
      if (live) setClips(c.filter((x) => x.outcome === "analysed").sort(byXFactorFirst));
    });
    return () => {
      live = false;
    };
  }, []);
  if (clips && clips.length === 0) return null;
  return (
    <section id="samples" aria-labelledby="samples-h" className="mt-12 scroll-mt-20">
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <h2 id="samples-h" className="text-[15px] font-semibold">
          No clip handy? Run a real one
        </h2>
        {clips && clips.length > SHOWN ? (
          <Link href="/clips" className="group inline-flex shrink-0 items-center gap-1 text-[13px] font-medium text-fg-2 hover:text-fg">
            All {clips.length} in the library <ArrowRight className="h-3.5 w-3.5 transition-transform duration-200 ease-out group-hover:translate-x-0.5" aria-hidden />
          </Link>
        ) : (
          <p className="hidden text-[13px] text-fg-3 sm:block">Each sample goes through the same pipeline as your upload.</p>
        )}
      </div>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-[repeat(auto-fit,minmax(150px,220px))]">
        {(clips?.slice(0, SHOWN) ?? Array.from({ length: SHOWN }, () => null)).map((c, i) => (
          <li key={c?.id ?? i}>
            {c ? (
              <button
                type="button"
                onClick={() => onPick(c)}
                disabled={busyId != null}
                className="press group block w-full text-left disabled:opacity-60"
                aria-label={`Analyse sample: ${c.title}`}
              >
                <span className="relative block aspect-[4/3] overflow-hidden rounded-none bg-stage">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={c.poster} alt="" loading="lazy" className="h-full w-full object-cover opacity-85 transition-[opacity,transform] duration-300 ease-out group-hover:scale-[1.03] group-hover:opacity-100" />
                  <span className={cx("absolute inset-0 flex items-center justify-center bg-black/55 text-white transition-opacity", busyId === c.id ? "opacity-100" : "opacity-0")}>
                    <Spinner />
                  </span>
                </span>
                <span className="mt-2 flex items-center justify-between gap-2 text-[13px] font-medium">
                  <span className="truncate">{c.title}</span>
                  <ArrowRight className="h-3.5 w-3.5 shrink-0 text-fg-3 transition-transform duration-200 ease-out group-hover:translate-x-0.5 group-hover:text-fg" aria-hidden />
                </span>
                <span className="block truncate text-[12px] text-fg-3">{c.kind === "yours" ? "Original footage" : (c.credit?.licence ?? "Licensed")}</span>
              </button>
            ) : (
              <span className="block aspect-[4/3] animate-pulse rounded-none bg-elev-2" />
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
