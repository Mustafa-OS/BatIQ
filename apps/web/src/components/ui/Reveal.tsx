"use client";

import { useEffect, useRef, useState, useSyncExternalStore, type ElementType, type ReactNode } from "react";

/** Live `matchMedia` result; false during SSR. */
export function useMediaQuery(query: string) {
  return useSyncExternalStore(
    (cb) => {
      const mq = window.matchMedia(query);
      mq.addEventListener("change", cb);
      return () => mq.removeEventListener("change", cb);
    },
    () => window.matchMedia(query).matches,
    () => false,
  );
}

/** True once (or while, with `once: false`) the element is in the viewport. */
export function useInView<T extends Element>(opts: { once?: boolean; rootMargin?: string; threshold?: number } = {}) {
  const { once = true, rootMargin = "0px 0px -12% 0px", threshold = 0 } = opts;
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInView(true);
          if (once) io.disconnect();
        } else if (!once) {
          setInView(false);
        }
      },
      { rootMargin, threshold },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [once, rootMargin, threshold]);
  return [ref, inView] as const;
}

/**
 * Fades/rises content in the first time it scrolls into view. Without JS (or with
 * reduced motion) the content is simply visible — see `[data-reveal]` in globals.css.
 */
export function Reveal({
  as: Tag = "div",
  delay = 0,
  variant,
  className,
  children,
  id,
}: {
  as?: ElementType;
  delay?: number;
  variant?: "clip";
  className?: string;
  children: ReactNode;
  id?: string;
}) {
  const [ref, shown] = useInView<HTMLElement>();
  return (
    <Tag
      ref={ref}
      id={id}
      data-reveal={variant ?? ""}
      data-shown={shown ? "" : undefined}
      style={delay ? ({ "--reveal-delay": `${delay}ms` } as React.CSSProperties) : undefined}
      className={className}
    >
      {children}
    </Tag>
  );
}

/** Counts up to `value` once visible (tabular figures, so the width never jumps). */
export function CountUp({ value, duration = 1100, decimals = 0, className }: { value: number; duration?: number; decimals?: number; className?: string }) {
  const [ref, inView] = useInView<HTMLSpanElement>({ rootMargin: "0px 0px -8% 0px" });
  const [shown, setShown] = useState(value);
  const started = useRef(false);
  useEffect(() => {
    if (!inView || started.current) return;
    started.current = true;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 4);
      setShown(value * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, value, duration]);
  return (
    <span ref={ref} className={className} aria-label={value.toFixed(decimals)}>
      <span aria-hidden className="tabular">
        {shown.toFixed(decimals)}
      </span>
    </span>
  );
}
