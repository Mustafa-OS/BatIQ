import type Lenis from "lenis";

/** The home page's Lenis instance while it runs, so scripted scrolls don't fight its easing. */
let active: Lenis | null = null;

export function setSmoothScroller(lenis: Lenis | null) {
  active = lenis;
}

/** Scroll the page to `top` (px): through Lenis when it is running, natively otherwise. */
export function scrollPageTo(top: number) {
  if (active) {
    active.scrollTo(top);
    return;
  }
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top, behavior: reduced ? "auto" : "smooth" });
}
