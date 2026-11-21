"use client";

import { useEffect, useRef, useState } from "react";
import { Pause, Play, Scissors } from "lucide-react";
import { clamp, cx, fmtSeconds } from "@/lib/format";

export interface Limits {
  min: number;
  max: number;
  recMin: number;
  recMax: number;
}

const THUMBS = 10;

/** Local preview with a filmstrip and a two-handle trim window (all in-browser, nothing uploaded yet). */
export function ClipTrimmer({
  url,
  duration,
  start,
  end,
  limits,
  onChange,
}: {
  url: string;
  duration: number;
  start: number;
  end: number;
  limits: Limits;
  onChange: (start: number, end: number) => void;
}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const trackRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ kind: "start" | "end" | "move"; x0: number; s0: number; e0: number } | null>(null);
  const [thumbs, setThumbs] = useState<string[]>([]);
  const [playing, setPlaying] = useState(false);
  const headRef = useRef<HTMLDivElement>(null);

  // filmstrip thumbnails from a hidden second <video>
  useEffect(() => {
    let cancelled = false;
    const v = document.createElement("video");
    v.muted = true;
    v.preload = "auto";
    v.src = url;
    const canvas = document.createElement("canvas");
    const out: string[] = [];
    const seek = (t: number) =>
      new Promise<void>((res, rej) => {
        const ok = () => {
          v.removeEventListener("seeked", ok);
          res();
        };
        v.addEventListener("seeked", ok);
        v.addEventListener("error", () => rej(new Error("decode")), { once: true });
        v.currentTime = t;
      });
    const run = async () => {
      await new Promise<void>((res, rej) => {
        v.addEventListener("loadeddata", () => res(), { once: true });
        v.addEventListener("error", () => rej(new Error("load")), { once: true });
      });
      const ar = v.videoWidth / v.videoHeight || 16 / 9;
      canvas.height = 72;
      canvas.width = Math.round(72 * ar);
      const ctx = canvas.getContext("2d");
      for (let i = 0; i < THUMBS && !cancelled; i++) {
        await seek(((i + 0.5) / THUMBS) * v.duration);
        ctx?.drawImage(v, 0, 0, canvas.width, canvas.height);
        out.push(canvas.toDataURL("image/jpeg", 0.6));
        if (!cancelled) setThumbs([...out]);
      }
    };
    run().catch(() => {
      /* no thumbnails for codecs the browser can't decode; the trim still works */
    });
    return () => {
      cancelled = true;
      v.removeAttribute("src");
      v.load();
    };
  }, [url]);

  // loop the selection while previewing
  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    let raf = 0;
    const tick = () => {
      const t = v.currentTime * 1000;
      if (!v.paused && t >= end) v.currentTime = start / 1000;
      if (headRef.current) headRef.current.style.left = `${((v.currentTime * 1000) / duration) * 100}%`;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [start, end, duration]);

  const set = (s: number, e: number, kind: "start" | "end" | "move") => {
    let a = clamp(s, 0, duration);
    let b = clamp(e, 0, duration);
    if (kind === "move") {
      const w = e - s;
      a = clamp(s, 0, duration - w);
      b = a + w;
    } else if (kind === "start") {
      a = clamp(a, 0, Math.max(0, b - limits.min));
      if (b - a > limits.max) b = Math.min(duration, a + limits.max);
    } else {
      b = clamp(b, Math.min(duration, a + limits.min), duration);
      if (b - a > limits.max) a = Math.max(0, b - limits.max);
    }
    onChange(Math.round(a), Math.round(b));
    const v = videoRef.current;
    if (v && v.paused) v.currentTime = (kind === "end" ? b : a) / 1000;
  };

  const msPerPx = () => duration / (trackRef.current?.getBoundingClientRect().width || 1);
  const startDrag = (kind: "start" | "end" | "move", ev: React.PointerEvent) => {
    ev.preventDefault();
    ev.stopPropagation();
    (ev.currentTarget as HTMLElement).setPointerCapture(ev.pointerId);
    drag.current = { kind, x0: ev.clientX, s0: start, e0: end };
    videoRef.current?.pause();
  };
  const onMove = (ev: React.PointerEvent) => {
    const d = drag.current;
    if (!d) return;
    const dt = (ev.clientX - d.x0) * msPerPx();
    if (d.kind === "start") set(d.s0 + dt, d.e0, "start");
    else if (d.kind === "end") set(d.s0, d.e0 + dt, "end");
    else set(d.s0 + dt, d.e0 + dt, "move");
  };
  const onUp = () => {
    drag.current = null;
  };
  const onKey = (kind: "start" | "end", ev: React.KeyboardEvent) => {
    const step = ev.shiftKey ? 1000 : 100;
    if (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight") return;
    ev.preventDefault();
    const d = ev.key === "ArrowLeft" ? -step : step;
    if (kind === "start") set(start + d, end, "start");
    else set(start, end + d, "end");
  };

  const sel = end - start;
  const p = (t: number) => `${(t / duration) * 100}%`;
  const status = sel < limits.min || sel > limits.max ? "bad" : sel < limits.recMin || sel > limits.recMax ? "ok" : "good";

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-2xl bg-stage ring-1 ring-line">
        <video
          ref={videoRef}
          src={url}
          muted
          playsInline
          preload="auto"
          className="mx-auto block max-h-[46vh] w-full object-contain"
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          aria-label="Clip preview"
        />
        <button
          type="button"
          onClick={() => {
            const v = videoRef.current;
            if (!v) return;
            if (v.paused) {
              if (v.currentTime * 1000 < start || v.currentTime * 1000 >= end - 30) v.currentTime = start / 1000;
              void v.play();
            } else v.pause();
          }}
          className="absolute bottom-3 left-3 inline-flex h-9 items-center gap-2 rounded-md bg-black/60 px-3.5 text-[13px] font-medium text-white backdrop-blur hover:bg-black/75"
        >
          {playing ? <Pause className="h-4 w-4" fill="currentColor" aria-hidden /> : <Play className="h-4 w-4" fill="currentColor" aria-hidden />}
          {playing ? "Pause" : "Play selection"}
        </button>
      </div>

      <div
        ref={trackRef}
        className="relative h-16 touch-none select-none overflow-hidden rounded-xl bg-stage ring-1 ring-line"
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
        onPointerDown={(ev) => {
          const r = trackRef.current!.getBoundingClientRect();
          const t = ((ev.clientX - r.left) / r.width) * duration;
          if (videoRef.current) videoRef.current.currentTime = clamp(t, 0, duration) / 1000;
        }}
      >
        <div className="absolute inset-0 flex">
          {Array.from({ length: THUMBS }).map((_, i) =>
            thumbs[i] ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img key={i} src={thumbs[i]} alt="" className="h-full min-w-0 flex-1 object-cover" draggable={false} />
            ) : (
              <div key={i} className="h-full flex-1 border-r border-white/5 bg-white/[0.03]" />
            ),
          )}
        </div>
        <div className="absolute inset-y-0 left-0 bg-black/65" style={{ width: p(start) }} />
        <div className="absolute inset-y-0 right-0 bg-black/65" style={{ left: p(end) }} />
        <div
          className="absolute inset-y-0 cursor-grab border-y-2 border-accent active:cursor-grabbing"
          style={{ left: p(start), width: `calc(${p(end)} - ${p(start)})` }}
          onPointerDown={(ev) => startDrag("move", ev)}
          aria-hidden
        />
        {(["start", "end"] as const).map((k) => {
          const t = k === "start" ? start : end;
          return (
            <div
              key={k}
              role="slider"
              tabIndex={0}
              aria-label={k === "start" ? "Selection start" : "Selection end"}
              aria-valuemin={0}
              aria-valuemax={Math.round(duration)}
              aria-valuenow={Math.round(t)}
              aria-valuetext={`${(t / 1000).toFixed(1)} seconds`}
              onPointerDown={(ev) => startDrag(k, ev)}
              onKeyDown={(ev) => onKey(k, ev)}
              className={cx(
                "absolute inset-y-0 z-10 flex w-4 cursor-ew-resize items-center justify-center bg-accent",
                k === "start" ? "-translate-x-full rounded-l-lg" : "rounded-r-lg",
              )}
              style={{ left: p(t) }}
            >
              <span className="h-5 w-0.5 rounded-full bg-accent-ink/60" />
            </div>
          );
        })}
        <div ref={headRef} className="pointer-events-none absolute inset-y-0 w-0.5 bg-white" style={{ left: 0 }} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[13px]">
        <p className="flex items-center gap-2 text-fg-2">
          <Scissors className="h-4 w-4 text-fg-3" aria-hidden />
          <span className="font-semibold text-fg tabular">{fmtSeconds(sel, 1)}</span> selected
          <span className="font-mono text-[12px] text-fg-3 tabular">
            {fmtSeconds(start, 1)} → {fmtSeconds(end, 1)}
          </span>
        </p>
        <p className={cx("text-[12px]", status === "good" ? "text-fg-3" : status === "ok" ? "text-note" : "text-danger")} aria-live="polite">
          {status === "good"
            ? "Good length"
            : status === "ok"
              ? `Works, but ${(limits.recMin / 1000).toFixed(0)}–${(limits.recMax / 1000).toFixed(0)} s around one shot is ideal`
              : `Must be ${(limits.min / 1000).toFixed(1)}–${(limits.max / 1000).toFixed(0)} s`}
        </p>
      </div>
    </div>
  );
}
