"use client";

import { useEffect, useRef } from "react";
import Lenis from "lenis";
import { setSmoothScroller } from "@/lib/smooth-scroll";
import { isDarkTheme, readColor } from "@/lib/colors";

/**
 * Home-page-only motion for mouse and trackpad users: eased wheel scrolling, a light that
 * follows the pointer across `.specular` buttons, and a faint tracer behind the pointer.
 * Touch keeps native scrolling, and reduced motion gets none of it.
 */
export function HomeMotion() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    if (reduced || !fine) return;

    const lenis = new Lenis({
      autoRaf: true,
      lerp: 0.11,
      anchors: { offset: -64 },
      stopInertiaOnNavigate: true,
      prevent: (node) => !!node.closest("dialog, [data-lenis-prevent]"),
    });
    setSmoothScroller(lenis);

    // the button light: one listener, the position written to the button itself
    const onLight = (e: PointerEvent) => {
      const el = (e.target as Element | null)?.closest<HTMLElement>(".specular");
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${(e.clientX - r.left).toFixed(1)}px`);
      el.style.setProperty("--my", `${(e.clientY - r.top).toFixed(1)}px`);
    };
    document.addEventListener("pointermove", onLight, { passive: true });

    const canvas = canvasRef.current;
    if (canvas) canvas.hidden = false;
    const stopTrail = startTrail(canvas);
    return () => {
      setSmoothScroller(null);
      lenis.destroy();
      document.removeEventListener("pointermove", onLight);
      stopTrail();
    };
  }, []);

  return <canvas ref={canvasRef} hidden aria-hidden className="pointer-events-none fixed inset-0 z-50 h-full w-full" />;
}

type Spark = { x: number; y: number; vx: number; vy: number; life: number; max: number; r: number };

/** A glowing head that trails the pointer and sheds sparks that drift and fade. */
function startTrail(canvas: HTMLCanvasElement | null) {
  if (!canvas) return () => {};
  const ctx = canvas.getContext("2d");
  if (!ctx) return () => {};
  let dpr = 1;
  const resize = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(window.innerWidth * dpr);
    canvas.height = Math.round(window.innerHeight * dpr);
  };
  resize();
  let rgb = "255,255,255";
  let glow = true;
  const retheme = () => {
    glow = isDarkTheme();
    const c = readColor(document.documentElement, glow ? "--stage-fg" : "--fg", "#888").map((v) => Math.round(v * 255));
    rgb = c.join(",");
  };
  retheme();

  const sparks: Spark[] = [];
  const head = { x: -100, y: -100, tx: -100, ty: -100, a: 0, seen: 0 };
  let emitX = NaN,
    emitY = NaN;
  let raf = 0;
  let last = performance.now();

  const onMove = (e: PointerEvent) => {
    if (e.pointerType !== "mouse" && e.pointerType !== "pen") return;
    head.tx = e.clientX;
    head.ty = e.clientY;
    head.seen = performance.now();
    if (Number.isNaN(emitX)) {
      head.x = emitX = e.clientX;
      head.y = emitY = e.clientY;
    }
    const dx = e.clientX - emitX,
      dy = e.clientY - emitY;
    const dist = Math.hypot(dx, dy);
    const steps = Math.min(6, Math.floor(dist / 9));
    for (let k = 1; k <= steps; k++) {
      const max = 520 + Math.random() * 520;
      sparks.push({
        x: emitX + (dx * k) / steps + (Math.random() - 0.5) * 4,
        y: emitY + (dy * k) / steps + (Math.random() - 0.5) * 4,
        vx: (Math.random() - 0.5) * 14,
        vy: (Math.random() - 0.5) * 14 + 6,
        life: max,
        max,
        r: 0.6 + Math.random() * 1.1,
      });
    }
    if (steps) {
      emitX = e.clientX;
      emitY = e.clientY;
    }
    if (sparks.length > 220) sparks.splice(0, sparks.length - 220);
    if (!raf) raf = requestAnimationFrame(tick);
  };

  const tick = (now: number) => {
    raf = 0;
    const dt = Math.min(50, now - last);
    last = now;
    const k = 1 - Math.exp(-dt / 55);
    head.x += (head.tx - head.x) * k;
    head.y += (head.ty - head.y) * k;
    const idle = now - head.seen > 900;
    head.a += ((idle ? 0 : 1) - head.a) * (1 - Math.exp(-dt / 160));

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.globalCompositeOperation = glow ? "lighter" : "source-over";
    for (let i = sparks.length - 1; i >= 0; i--) {
      const s = sparks[i];
      s.life -= dt;
      if (s.life <= 0) {
        sparks.splice(i, 1);
        continue;
      }
      s.x += (s.vx * dt) / 1000;
      s.y += (s.vy * dt) / 1000;
      const a = Math.pow(s.life / s.max, 1.6) * (glow ? 0.75 : 0.45);
      ctx.fillStyle = `rgba(${rgb},${a.toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();
    }
    if (head.a > 0.01) {
      const g = ctx.createRadialGradient(head.x, head.y, 0, head.x, head.y, 14);
      g.addColorStop(0, `rgba(${rgb},${(0.42 * head.a).toFixed(3)})`);
      g.addColorStop(1, `rgba(${rgb},0)`);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(head.x, head.y, 14, 0, Math.PI * 2);
      ctx.fill();
    }
    const settled = Math.hypot(head.tx - head.x, head.ty - head.y) < 0.3 && (idle ? head.a < 0.01 : true);
    if (sparks.length || !settled || (idle && head.a >= 0.01)) raf = requestAnimationFrame(tick);
  };

  const onLeave = () => {
    head.seen = 0;
    if (!raf) raf = requestAnimationFrame(tick);
  };
  window.addEventListener("pointermove", onMove, { passive: true });
  document.documentElement.addEventListener("pointerleave", onLeave);
  window.addEventListener("resize", resize);
  const mo = new MutationObserver(retheme);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  mq.addEventListener("change", retheme);

  return () => {
    cancelAnimationFrame(raf);
    window.removeEventListener("pointermove", onMove);
    document.documentElement.removeEventListener("pointerleave", onLeave);
    window.removeEventListener("resize", resize);
    mo.disconnect();
    mq.removeEventListener("change", retheme);
  };
}
