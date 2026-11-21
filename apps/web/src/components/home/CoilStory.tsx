"use client";

import { useEffect, useRef, useState } from "react";
import { useMediaQuery } from "@/components/ui/Reveal";
import { COIL_POSES, CoilDial, CoilLegend, mixPose, type CoilPose } from "./CoilDial";
import { ScrollWords } from "./ScrollWords";

const STEPS: { name: string; pose: CoilPose; text: string }[] = [
  {
    name: "Stance",
    pose: COIL_POSES.stance,
    text: "Side-on to the bowler, the hips and the shoulders lie along the line of the pitch, one over the other.",
  },
  {
    name: "Top of the backlift",
    pose: COIL_POSES.top,
    text: "As the front foot goes, the hips start to open toward the bowler while the shoulders stay closed. The angle between the two lines is the X-factor.",
  },
  {
    name: "Down to impact",
    pose: COIL_POSES.release,
    text: "Coming down, the hips lead and the shoulders follow, so the gap closes. BatIQ also reads the largest gap and how much of it is released by impact.",
  },
];

const smooth = (t: number) => t * t * (3 - 2 * t);

/**
 * "The coil, in three positions": the dial stays pinned while three statements scroll past,
 * holding each pose while its statement is read and turning to the next between them.
 * Reduced motion gets three still dials, one beside each statement.
 */
export function CoilStory() {
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const listRef = useRef<HTMLOListElement>(null);
  const [pos, setPos] = useState(0);

  useEffect(() => {
    if (reduced) return;
    const list = listRef.current;
    if (!list) return;
    const steps = Array.from(list.querySelectorAll<HTMLElement>("[data-step]"));
    let raf = 0;
    const paint = () => {
      raf = 0;
      const anchor = window.innerHeight * 0.55;
      const centres = steps.map((el) => {
        const r = el.getBoundingClientRect();
        return r.top + r.height / 2;
      });
      let p = 0;
      if (anchor >= centres[centres.length - 1]) p = centres.length - 1;
      else if (anchor > centres[0]) {
        const i = centres.findIndex((c, k) => k < centres.length - 1 && anchor >= c && anchor < centres[k + 1]);
        const f = (anchor - centres[i]) / (centres[i + 1] - centres[i]);
        // hold the pose while its text is read, then turn to the next
        p = i + smooth(Math.min(1, Math.max(0, (f - 0.3) / 0.4)));
      }
      setPos((old) => (Math.abs(old - p) < 0.002 ? old : p));
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(paint);
    };
    paint();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [reduced]);

  const i = Math.min(STEPS.length - 2, Math.floor(pos));
  const pose = mixPose(STEPS[i].pose, STEPS[i + 1].pose, pos - i);
  const current = STEPS[Math.round(pos)];

  return (
    <section aria-labelledby="coil-h" className="pt-20 md:pt-28">
      <div className="rule-top grid gap-3 pt-4 md:grid-cols-12">
        <h2 id="coil-h" className="h-page md:col-span-7">
          The coil, in three positions
        </h2>
        <p className="max-w-md text-[15px] text-fg-2 md:col-span-5 md:pt-2">
          The X-factor is read at one instant, the top of the backlift. What happens either side of it is what gives the number its meaning.
        </p>
      </div>

      {reduced ? (
        <ol className="mt-10 grid gap-10 md:grid-cols-3 md:gap-8">
          {STEPS.map((s) => (
            <li key={s.name}>
              <div className="mx-auto max-w-[220px]">
                <CoilDial pose={s.pose} labels={false} />
              </div>
              <h3 className="h-section mt-5">{s.name}</h3>
              <p className="mt-2 text-[15px] text-fg-2">{s.text}</p>
            </li>
          ))}
        </ol>
      ) : (
        <div className="relative mt-6 md:mt-10 md:grid md:grid-cols-12 md:gap-10">
          {/* the pinned instrument */}
          {/* on phones the statements scroll up under the dial, so its panel fades out at the bottom edge */}
          <div className="sticky top-[calc(3.5rem+env(safe-area-inset-top))] z-10 -mx-4 bg-bg px-4 pb-2 pt-3 after:pointer-events-none after:absolute after:inset-x-0 after:top-full after:h-10 after:bg-gradient-to-b after:from-bg after:to-transparent md:top-[18vh] md:col-span-6 md:mx-0 md:self-start md:bg-transparent md:p-0 md:after:hidden">
            <figure className="mx-auto flex max-w-[236px] flex-col items-center md:max-w-[440px]">
              <CoilDial pose={pose} />
              <figcaption className="mt-3 flex w-full flex-col items-center gap-2 md:mt-5">
                <span className="font-display text-[19px] italic leading-none md:text-[22px]" aria-live="polite">
                  {current.name}
                </span>
                <CoilLegend className="justify-center" />
                <span className="text-[11px] text-fg-3">Diagram, seen from above. Not a measurement.</span>
              </figcaption>
            </figure>
          </div>
          <ol ref={listRef} className="md:col-span-6">
            {STEPS.map((s) => (
              <li key={s.name} data-step="" className="flex min-h-[62svh] flex-col justify-center py-10 md:min-h-[78vh]">
                <h3 className="font-display text-[18px] italic leading-none text-accent-fg md:text-[20px]">{s.name}</h3>
                <ScrollWords text={s.text} className="mt-3 font-display text-[26px] leading-[1.18] tracking-[-0.01em] md:text-[34px]" />
              </li>
            ))}
          </ol>
        </div>
      )}

      <p className="mt-4 max-w-2xl border-l-2 border-hips pl-4 text-[14px] text-fg-2 md:mt-8">
        <span className="font-semibold text-fg">A reading, not a score.</span> BatIQ never says a bigger X-factor is better or sets a target, and it holds the number back when
        the camera can&apos;t see the turn.
      </p>
    </section>
  );
}
