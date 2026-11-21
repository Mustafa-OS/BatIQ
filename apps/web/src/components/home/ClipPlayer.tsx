"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Pause, Play } from "lucide-react";
import { cx } from "@/lib/format";
import { DECISIVE, EVENT_LONG, EVENT_SHORT, type ClipMeta, type ShowcaseClip, type ShowcaseEvent } from "@/lib/showcase";

type Hud = "broadcast" | "card" | "none";

const BONE = "rgba(243, 239, 228, 0.95)";
const HALO = "rgba(4, 5, 5, 0.55)";
const JOINT = "#a9b8ff";
const BALL = "#ff7a45";
/** How long a key-moment caption stays up after the moment passes. */
const HOLD_MS = 650;

function frameAt(times: number[], t: number) {
  let lo = 0;
  let hi = times.length - 1;
  if (hi < 0) return -1;
  if (t <= times[0]) return 0;
  if (t >= times[hi]) return hi;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (times[mid] <= t) lo = mid;
    else hi = mid;
  }
  return t - times[lo] < times[hi] - t ? lo : hi;
}

/**
 * A real clip with its analysed skeleton drawn on top, locked to the decoded video
 * frame (requestVideoFrameCallback where supported). Purely presentational: the
 * landmarks and key moments come from the showcase JSON.
 */
export function ClipPlayer({
  summary,
  clip,
  active,
  hud = "broadcast",
  fit = "cover",
  rate,
  className,
  priority,
  onUserToggle,
  style,
}: {
  summary: ClipMeta;
  clip: ShowcaseClip | null;
  /** play (true) or hold on the poster frame (false) */
  active: boolean;
  hud?: Hud;
  fit?: "cover" | "contain";
  rate?: number;
  className?: string;
  priority?: boolean;
  onUserToggle?: (playing: boolean) => void;
  style?: React.CSSProperties;
}) {
  const boxRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const progressRef = useRef<HTMLDivElement>(null);
  const frameRef = useRef<HTMLSpanElement>(null);
  const [current, setCurrent] = useState<ShowcaseEvent | null>(null);
  const [passed, setPassed] = useState<number>(-1);
  const [loaded, setLoaded] = useState(!!priority);
  const [paused, setPaused] = useState(!active);

  const events = useMemo(() => clip?.events ?? [], [clip]);
  const overlay = clip?.overlay;
  const duration = summary.duration_ms;
  const focus = summary.focus ?? null;
  const playRate = rate ?? (clip && (clip.fps ?? 0) >= 50 ? 0.5 : 1);

  // Attach the source lazily: cards only download their clip once activated.
  if (active && !loaded) setLoaded(true);

  useEffect(() => {
    const v = videoRef.current;
    if (!v || !loaded) return;
    v.playbackRate = playRate;
    if (active) {
      const p = v.play();
      if (p) p.catch(() => setPaused(true));
    } else {
      v.pause();
    }
  }, [active, loaded, playRate]);

  // Drawing loop, clocked by the decoded frame.
  useEffect(() => {
    const v = videoRef.current;
    const canvas = canvasRef.current;
    const box = boxRef.current;
    if (!v || !canvas || !box) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let w = 0;
    let h = 0;
    let dpr = 1;
    // Horizontal crop position (0–1) when a wide clip fills a narrower box: centred on the batter.
    let fx = 0.5;
    const resize = () => {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      w = box.clientWidth;
      h = box.clientHeight;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      const vw = v.videoWidth || summary.width;
      const vh = v.videoHeight || summary.height;
      const share = w && h && vw && vh ? w / h / (vw / vh) : 1; // visible share of the frame's width
      fx = fit === "cover" && focus != null && share < 1 ? Math.min(1, Math.max(0, (focus - share / 2) / (1 - share))) : 0.5;
      v.style.objectPosition = `${(fx * 100).toFixed(1)}% 50%`;
    };
    resize();
    const ro = new ResizeObserver(() => {
      resize();
      draw(v.currentTime * 1000);
    });
    ro.observe(box);

    let lastEvt = -2;
    let lastPassed = -2;
    // The poster is a different moment of the clip: draw nothing until a real frame is up.
    let presented = !v.paused || v.played.length > 0;

    function draw(tMs: number) {
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      // progress + frame readout (DOM, no React render per frame)
      if (progressRef.current) progressRef.current.style.transform = `scaleX(${Math.min(1, Math.max(0, tMs / duration))})`;

      // caption state (React render only when it changes)
      let evIdx = -1;
      let passedIdx = -1;
      for (let i = 0; i < events.length; i++) {
        if (tMs >= events[i].t_ms) passedIdx = i;
        if (tMs >= events[i].t_ms && tMs < events[i].t_ms + HOLD_MS) evIdx = i;
      }
      if (evIdx !== lastEvt) {
        lastEvt = evIdx;
        setCurrent(evIdx >= 0 ? events[evIdx] : null);
      }
      if (passedIdx !== lastPassed) {
        lastPassed = passedIdx;
        setPassed(passedIdx);
      }

      if (!overlay || !v || !presented) return;
      const k = frameAt(overlay.t_ms, tMs);
      if (frameRef.current) frameRef.current.textContent = `${String(Math.max(0, k) + 1).padStart(3, "0")}/${overlay.t_ms.length}`;
      const fr = k >= 0 ? overlay.frames[k] : null;
      if (!fr) return;
      const vw = v.videoWidth || summary.width;
      const vh = v.videoHeight || summary.height;
      const s = fit === "cover" ? Math.max(w / vw, h / vh) : Math.min(w / vw, h / vh);
      const ox = (w - vw * s) * fx;
      const oy = (h - vh * s) / 2;
      const px = (i: number) => (fr[2 * i] < 0 ? NaN : ox + fr[2 * i] * vw * s);
      const py = (i: number) => (fr[2 * i + 1] < 0 ? NaN : oy + fr[2 * i + 1] * vh * s);
      const n = overlay.names;
      const at = (name: string) => n.indexOf(name);
      const scale = Math.max(0.7, Math.min(1.6, (vh * s) / 520));

      const decisive = evIdx >= 0 && DECISIVE.has(events[evIdx].type);
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? HALO : BONE;
        ctx.lineWidth = (pass === 0 ? 5 : 2.2) * scale;
        ctx.beginPath();
        for (const [a, b] of overlay.edges) {
          const ax = px(a);
          const ay = py(a);
          const bx = px(b);
          const by = py(b);
          if (![ax, ay, bx, by].every(Number.isFinite)) continue;
          ctx.moveTo(ax, ay);
          ctx.lineTo(bx, by);
        }
        ctx.stroke();
      }
      // head ring: centred between nose and the ear midpoint
      const nose = at("nose");
      const le = at("left_ear");
      const re = at("right_ear");
      const ls = at("left_shoulder");
      const lh = at("left_hip");
      if ([px(nose), px(le), px(re), px(ls), px(lh)].every(Number.isFinite)) {
        const cx = (px(nose) + (px(le) + px(re)) / 2) / 2;
        const cy = (py(nose) + (py(le) + py(re)) / 2) / 2;
        const torso = Math.hypot(px(ls) - px(lh), py(ls) - py(lh));
        ctx.lineWidth = 4.5 * scale;
        ctx.strokeStyle = HALO;
        ctx.beginPath();
        ctx.arc(cx, cy, Math.max(5, torso * 0.17), 0, Math.PI * 2);
        ctx.stroke();
        ctx.lineWidth = 2 * scale;
        ctx.strokeStyle = BONE;
        ctx.stroke();
      }
      // joints
      for (let i = 3; i < n.length; i++) {
        const x = px(i);
        const y = py(i);
        if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
        ctx.beginPath();
        ctx.arc(x, y, 2.6 * scale, 0, Math.PI * 2);
        ctx.fillStyle = JOINT;
        ctx.fill();
        ctx.lineWidth = 1.2 * scale;
        ctx.strokeStyle = HALO;
        ctx.stroke();
      }
      // decisive moment: ring the hands
      if (decisive) {
        const age = (tMs - events[evIdx].t_ms) / HOLD_MS;
        for (const nm of ["left_wrist", "right_wrist"]) {
          const j = at(nm);
          const x = px(j);
          const y = py(j);
          if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
          ctx.beginPath();
          ctx.arc(x, y, (8 + 14 * age) * scale, 0, Math.PI * 2);
          ctx.strokeStyle = BALL;
          ctx.globalAlpha = Math.max(0, 1 - age);
          ctx.lineWidth = 2 * scale;
          ctx.stroke();
          ctx.globalAlpha = 1;
        }
      }
    }

    const hasRVFC = "requestVideoFrameCallback" in HTMLVideoElement.prototype;
    let handle = 0;
    let raf = 0;
    const onFrame = (_now: number, meta: VideoFrameCallbackMetadata) => {
      presented = true;
      draw(meta.mediaTime * 1000);
      handle = v.requestVideoFrameCallback(onFrame);
    };
    const onRaf = () => {
      draw(v.currentTime * 1000);
      raf = requestAnimationFrame(onRaf);
    };
    if (hasRVFC) handle = v.requestVideoFrameCallback(onFrame);
    else raf = requestAnimationFrame(onRaf);
    const onSeeked = () => draw(v.currentTime * 1000);
    const onPlaying = () => {
      presented = true;
      draw(v.currentTime * 1000);
    };
    v.addEventListener("seeked", onPlaying);
    v.addEventListener("playing", onPlaying);
    v.addEventListener("loadeddata", onSeeked);
    draw(v.currentTime * 1000);
    return () => {
      ro.disconnect();
      v.removeEventListener("seeked", onPlaying);
      v.removeEventListener("playing", onPlaying);
      v.removeEventListener("loadeddata", onSeeked);
      if (hasRVFC && handle) v.cancelVideoFrameCallback(handle);
      cancelAnimationFrame(raf);
    };
  }, [overlay, events, duration, fit, focus, summary.width, summary.height, loaded]);

  const toggle = () => {
    const v = videoRef.current;
    if (!v) return;
    setLoaded(true);
    if (v.paused) {
      v.playbackRate = playRate;
      void v.play().catch(() => {});
      onUserToggle?.(true);
    } else {
      v.pause();
      onUserToggle?.(false);
    }
  };

  const rejected = summary.outcome === "rejected";
  const decisive = current && DECISIVE.has(current.type);

  return (
    <div ref={boxRef} style={style} className={cx("relative isolate overflow-hidden bg-stage text-stage-fg", className)}>
      <video
        ref={videoRef}
        src={loaded ? summary.video : undefined}
        poster={summary.poster}
        muted
        loop
        playsInline
        preload={priority ? "auto" : "none"}
        aria-label={`${summary.title}: ${summary.setting}`}
        onPlay={() => setPaused(false)}
        onPause={() => setPaused(true)}
        className={cx("absolute inset-0 h-full w-full", fit === "cover" ? "object-cover" : "object-contain", rejected && "opacity-70 saturate-[0.6]")}
      />
      <canvas ref={canvasRef} aria-hidden className="pointer-events-none absolute inset-0" />
      <div aria-hidden className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_top,rgba(4,5,5,0.7),transparent_34%),linear-gradient(to_bottom,rgba(4,5,5,0.45),transparent_22%)]" />

      {hud === "broadcast" ? (
        <>
          <div className="absolute left-3 top-3 flex items-center gap-2 sm:left-4 sm:top-4">
            <span className="flex h-6 items-center gap-1.5 bg-black/55 px-2 text-[11.5px] font-medium backdrop-blur">
              <span className={cx("h-1.5 w-1.5 rounded-full bg-[#ff7a45]", !paused && "live-dot")} />
              {rejected ? "Rejected" : "Replay"}
            </span>
            {!rejected ? (
              <span className="flex h-6 items-center bg-black/50 px-2 font-mono text-[11px] text-white/80 backdrop-blur">{playRate}×</span>
            ) : null}
          </div>
          {!rejected ? (
            <span className="absolute right-3 top-3 hidden h-6 items-center bg-black/50 px-2 font-mono text-[11px] text-white/80 backdrop-blur sm:right-4 sm:top-4 sm:flex">
              <span className="font-sans">Frame</span>&nbsp;<span ref={frameRef}>001</span>
            </span>
          ) : null}

          {/* caption: what the replay has reached, set like a figure caption */}
          <div className="absolute inset-x-3 bottom-9 sm:inset-x-4 sm:bottom-10" aria-live="polite">
            <div className="wipe inline-flex items-start gap-2.5 [text-shadow:0_1px_10px_rgba(0,0,0,0.6)]" data-on={current ? "" : undefined}>
              <span aria-hidden className={cx("mt-[5px] h-2.5 w-2.5 shrink-0", decisive ? "bg-[#ff7a45]" : "bg-[#a9b8ff]")} />
              <span className="flex flex-col">
                <span className="font-display text-[19px] leading-none sm:text-[21px]">{current ? EVENT_LONG[current.type] ?? current.label : ""}</span>
                <span className="mt-1.5 font-mono text-[10.5px] leading-none text-white/75">
                  {current ? `${EVENT_SHORT[current.type] ?? current.type} · ${(current.t_ms / 1000).toFixed(3)} s · ${current.status === "estimated" ? "estimated" : "detected"}` : ""}
                </span>
              </span>
            </div>
          </div>
        </>
      ) : null}

      {hud !== "none" ? (
        <div className="absolute inset-x-3 bottom-3 sm:inset-x-4 sm:bottom-4">
          <div className="relative h-[3px] rounded-full bg-white/18">
            <div ref={progressRef} className="absolute inset-y-0 left-0 w-full origin-left rounded-full bg-white/85" style={{ transform: "scaleX(0)" }} />
            {events.map((e, i) => (
              <span
                key={e.type}
                className={cx(
                  "absolute top-1/2 h-2.5 w-[3px] -translate-x-1/2 -translate-y-1/2 rounded-full transition-colors duration-200",
                  i <= passed ? (DECISIVE.has(e.type) ? "bg-[#ff7a45]" : "bg-[#a9b8ff]") : "bg-white/45",
                )}
                style={{ left: `${(e.t_ms / duration) * 100}%` }}
              />
            ))}
          </div>
        </div>
      ) : null}

      {hud === "broadcast" ? (
        <button
          type="button"
          onClick={toggle}
          aria-label={paused ? "Play clip" : "Pause clip"}
          className="press absolute bottom-7 right-3 flex h-9 w-9 items-center justify-center bg-black/60 text-white backdrop-blur transition-colors hover:bg-black/80 sm:right-4"
        >
          {paused ? <Play className="h-4 w-4 fill-current" aria-hidden /> : <Pause className="h-4 w-4 fill-current" aria-hidden />}
        </button>
      ) : null}
    </div>
  );
}
