"use client";

import { useEffect, useRef, type ElementType } from "react";

/**
 * A statement that lights up word by word as it scrolls up the screen. The words are real text
 * (screen readers and search read the sentence as written); only their opacity follows the
 * scroll. Under reduced motion, or without JS, every word is fully lit.
 */
export function ScrollWords({ text, as: Tag = "p", className, from = 0.88, to = 0.42 }: { text: string; as?: ElementType; className?: string; from?: number; to?: number }) {
  const ref = useRef<HTMLElement>(null);
  const words = text.split(" ");

  useEffect(() => {
    const el = ref.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const spans = Array.from(el.querySelectorAll<HTMLSpanElement>("[data-w]"));
    let raf = 0;
    let last = -1;
    const paint = () => {
      raf = 0;
      const vh = window.innerHeight;
      const top = el.getBoundingClientRect().top;
      const p = Math.min(1, Math.max(0, (vh * from - top) / (vh * (from - to))));
      if (Math.abs(p - last) < 0.002) return;
      last = p;
      const lit = p * (spans.length + 2);
      spans.forEach((s, i) => {
        s.style.opacity = String(0.16 + 0.84 * Math.min(1, Math.max(0, lit - i)));
      });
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
  }, [from, to]);

  return (
    <Tag ref={ref} className={className}>
      {words.map((w, i) => (
        <span key={i} data-w="">
          {w}
          {i < words.length - 1 ? " " : ""}
        </span>
      ))}
    </Tag>
  );
}
