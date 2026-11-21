"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { EventOut, RolesOut } from "@batiq/contracts";
import { nearestFrame, type PoseTrack } from "@/lib/landmarks";
import { usePlaybackTime, type Playback } from "@/lib/playback";
import { eventShort, timecode } from "@/lib/format";
import { bandAt, type Band } from "./phases";

export interface OverlayOptions {
  skeleton: boolean;
  trail: boolean;
  lines: boolean;
}

const COL = {
  left: "#74c4ff",
  right: "#ffb35c",
  center: "#f2efe8",
  trail: "#a9b8ff",
  hips: "#ff7a45",
  shoulders: "#8b9bff",
  halo: "rgba(5,5,6,0.62)",
};

function sideOf(name: string): "left" | "right" | "center" {
  if (name.startsWith("left_")) return "left";
  if (name.startsWith("right_")) return "right";
  return "center";
}

interface Geo {
  w: number;
  h: number;
  ox: number;
  oy: number;
  dw: number;
  dh: number;
  dpr: number;
}

function drawOverlay(ctx: CanvasRenderingContext2D, g: Geo, track: PoseTrack, t: number, opts: OverlayOptions, roles: RolesOut) {
  ctx.setTransform(g.dpr, 0, 0, g.dpr, 0, 0);
  ctx.clearRect(0, 0, g.w, g.h);
  const i = nearestFrame(track.times, t);
  if (i < 0 || Math.abs(track.times[i] - t) > 150 || !track.detected[i]) return;
  const xy = track.xy[i];
  const vis = track.vis[i];
  const P = (j: number): [number, number] | null => {
    const x = xy[2 * j];
    const y = xy[2 * j + 1];
    return Number.isFinite(x) && Number.isFinite(y) ? [g.ox + x * g.dw, g.oy + y * g.dh] : null;
  };
  const J = (name: string) => {
    const j = track.index[name];
    return j == null ? null : P(j);
  };
  const scale = Math.max(0.75, Math.min(1.6, g.dh / 520));
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  // path of the hands (midway between the wrists; one wrist when the other is hidden), the last 450 ms
  if (opts.trail) {
    const handPts: [number, number][] = [];
    const lw = track.index.left_wrist;
    const rw = track.index.right_wrist;
    const lead = roles.dominant_side === "left" ? rw : lw;
    for (let k = i; k >= 0 && track.times[i] - track.times[k] <= 450; k--) {
      const fa = track.xy[k];
      const okL = Number.isFinite(fa[2 * lw]);
      const okR = Number.isFinite(fa[2 * rw]);
      let hx: number, hy: number;
      if (okL && okR) {
        hx = (fa[2 * lw] + fa[2 * rw]) / 2;
        hy = (fa[2 * lw + 1] + fa[2 * rw + 1]) / 2;
      } else if (Number.isFinite(fa[2 * lead])) {
        hx = fa[2 * lead];
        hy = fa[2 * lead + 1];
      } else continue;
      handPts.unshift([g.ox + hx * g.dw, g.oy + hy * g.dh]);
    }
    for (let k = 1; k < handPts.length; k++) {
      const a = k / handPts.length;
      ctx.strokeStyle = `rgba(169,184,255,${(a * a * 0.95).toFixed(3)})`;
      ctx.lineWidth = (1.5 + a * 3) * scale;
      ctx.beginPath();
      ctx.moveTo(handPts[k - 1][0], handPts[k - 1][1]);
      ctx.lineTo(handPts[k][0], handPts[k][1]);
      ctx.stroke();
    }
  }

  // hip and shoulder lines (transverse alignment proxy); labels are drawn last so the skeleton never covers them
  const lineLabels: { text: string; color: string; x: number; y: number }[] = [];
  if (opts.lines) {
    const pairs: [string, string, string, string][] = [
      ["left_hip", "right_hip", COL.hips, "Hips"],
      ["left_shoulder", "right_shoulder", COL.shoulders, "Shoulders"],
    ];
    for (const [a, b, color, label] of pairs) {
      const pa = J(a);
      const pb = J(b);
      if (!pa || !pb) continue;
      const mx = (pa[0] + pb[0]) / 2;
      const my = (pa[1] + pb[1]) / 2;
      let dx = pb[0] - pa[0];
      let dy = pb[1] - pa[1];
      const len = Math.hypot(dx, dy);
      const half = Math.max(len * 0.9, 34 * scale);
      if (len < 1e-3) {
        dx = 1;
        dy = 0;
      } else {
        dx /= len;
        dy /= len;
      }
      if (dx < 0) {
        // label always goes past the right-hand end
        dx = -dx;
        dy = -dy;
      }
      ctx.strokeStyle = COL.halo;
      ctx.lineWidth = 5 * scale;
      ctx.beginPath();
      ctx.moveTo(mx - dx * half, my - dy * half);
      ctx.lineTo(mx + dx * half, my + dy * half);
      ctx.stroke();
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.2 * scale;
      ctx.stroke();
      lineLabels.push({ text: label, color, x: mx + dx * half + 6 * scale, y: my + dy * half + 4 * scale });
    }
  }

  if (opts.skeleton) {
    // halo pass then colour pass so lines stay legible on any footage
    for (const pass of [0, 1] as const) {
      for (const [a, b] of track.edges) {
        const pa = P(a);
        const pb = P(b);
        if (!pa || !pb) continue;
        const v = Math.min(vis[a], vis[b]);
        const sa = sideOf(track.names[a]);
        const sb = sideOf(track.names[b]);
        const side = sa === sb ? sa : "center";
        ctx.globalAlpha = v >= 0.5 ? 1 : 0.38;
        ctx.strokeStyle = pass === 0 ? COL.halo : COL[side];
        ctx.lineWidth = (pass === 0 ? 5.5 : 2.6) * scale;
        ctx.beginPath();
        ctx.moveTo(pa[0], pa[1]);
        ctx.lineTo(pb[0], pb[1]);
        ctx.stroke();
      }
    }
    const joints = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32];
    for (const j of joints) {
      const p = P(j);
      if (!p) continue;
      ctx.globalAlpha = vis[j] >= 0.5 ? 1 : 0.38;
      ctx.fillStyle = COL.halo;
      ctx.beginPath();
      ctx.arc(p[0], p[1], 4.4 * scale, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = COL[sideOf(track.names[j])];
      ctx.beginPath();
      ctx.arc(p[0], p[1], 2.6 * scale, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  if (lineLabels.length) {
    ctx.font = `600 ${Math.round(11 * scale)}px ui-sans-serif, system-ui`;
    ctx.lineJoin = "round";
    for (const l of lineLabels) {
      ctx.strokeStyle = "rgba(5,5,6,0.85)";
      ctx.lineWidth = 3.5 * scale;
      ctx.strokeText(l.text, l.x, l.y);
      ctx.fillStyle = l.color;
      ctx.fillText(l.text, l.x, l.y);
    }
  }
}

export function VideoStage({
  pb,
  track,
  videoUrl,
  posterUrl,
  aspect,
  roles,
  events,
  bands,
  options,
  onMediaError,
}: {
  pb: Playback;
  track: PoseTrack | null;
  videoUrl: string | null;
  posterUrl: string | null;
  aspect: number;
  roles: RolesOut;
  events: EventOut[];
  bands: Band[];
  options: OverlayOptions;
  onMediaError: () => void;
}) {
  const boxRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const geoRef = useRef<Geo | null>(null);
  const drawRef = useRef<(t: number) => void>(() => {});
  const [failed, setFailed] = useState(false);
  const [frameReady, setFrameReady] = useState(false);

  // keep the latest draw closure (options/track/roles) without re-binding the frame loop
  useLayoutEffect(() => {
    drawRef.current = (t: number) => {
      const c = canvasRef.current;
      const g = geoRef.current;
      if (!c || !g || !track) return;
      const ctx = c.getContext("2d");
      if (ctx) drawOverlay(ctx, g, track, t, options, roles);
    };
    drawRef.current(pb.getTime());
  });

  // canvas geometry follows the box (object-fit: contain maths)
  useEffect(() => {
    const box = boxRef.current;
    const c = canvasRef.current;
    if (!box || !c) return;
    const ro = new ResizeObserver(() => {
      const w = box.clientWidth;
      const h = box.clientHeight;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      c.width = Math.round(w * dpr);
      c.height = Math.round(h * dpr);
      c.style.width = `${w}px`;
      c.style.height = `${h}px`;
      const va = track ? track.width / track.height : aspect;
      let dw = w;
      let dh = w / va;
      if (dh > h) {
        dh = h;
        dw = h * va;
      }
      geoRef.current = { w, h, dpr, dw, dh, ox: (w - dw) / 2, oy: (h - dh) / 2 };
      drawRef.current(pb.getTime());
    });
    ro.observe(box);
    return () => ro.disconnect();
  }, [track, aspect, pb]);

  // frame-accurate clock: requestVideoFrameCallback where available
  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    pb.attach(v);
    let handle = 0;
    let raf = 0;
    const hasRVFC = "requestVideoFrameCallback" in HTMLVideoElement.prototype;
    const onFrame: VideoFrameRequestCallback = (_now, meta) => {
      const t = meta.mediaTime * 1000;
      pb.setTime(t);
      drawRef.current(t);
      handle = v.requestVideoFrameCallback(onFrame);
    };
    const loop = () => {
      const t = v.currentTime * 1000;
      pb.setTime(t);
      drawRef.current(t);
      raf = requestAnimationFrame(loop);
    };
    if (hasRVFC) handle = v.requestVideoFrameCallback(onFrame);
    else raf = requestAnimationFrame(loop);
    const onSeeked = () => {
      const t = v.currentTime * 1000;
      pb.setTime(t);
      drawRef.current(t);
    };
    const onMeta = () => pb.patchState({ duration: v.duration * 1000, ready: true });
    const onPlay = () => pb.patchState({ playing: true });
    const onPause = () => pb.patchState({ playing: false });
    const onRate = () => pb.patchState({ rate: v.playbackRate });
    v.addEventListener("seeked", onSeeked);
    v.addEventListener("loadedmetadata", onMeta);
    v.addEventListener("play", onPlay);
    v.addEventListener("pause", onPause);
    v.addEventListener("ended", onPause);
    v.addEventListener("ratechange", onRate);
    if (v.readyState >= 1) onMeta();
    return () => {
      if (hasRVFC) v.cancelVideoFrameCallback(handle);
      cancelAnimationFrame(raf);
      v.removeEventListener("seeked", onSeeked);
      v.removeEventListener("loadedmetadata", onMeta);
      v.removeEventListener("play", onPlay);
      v.removeEventListener("pause", onPause);
      v.removeEventListener("ended", onPause);
      v.removeEventListener("ratechange", onRate);
      pb.detach(v);
    };
  }, [pb, videoUrl]);

  return (
    <div className="relative flex w-full justify-center overflow-hidden rounded-2xl bg-stage ring-1 ring-line">
      <div
        ref={boxRef}
        className="relative w-full"
        style={{ aspectRatio: String(aspect), maxHeight: "68vh", maxWidth: `calc(68vh * ${aspect})` }}
      >
        {videoUrl ? (
          <video
            ref={videoRef}
            src={videoUrl}
            // The poster is a mid-clip frame; once data is loaded, drop it so the element
            // shows the frame at currentTime, which is what the overlay is drawn for.
            poster={frameReady ? undefined : (posterUrl ?? undefined)}
            playsInline
            muted
            preload="auto"
            className="absolute inset-0 h-full w-full object-contain"
            onError={() => {
              setFailed(true);
              onMediaError();
            }}
            onLoadedData={() => {
              setFailed(false);
              setFrameReady(true);
            }}
            aria-label="Analysed clip"
          />
        ) : null}
        <canvas
          ref={canvasRef}
          className={`pointer-events-none absolute inset-0 transition-opacity duration-200 ${frameReady ? "opacity-100" : "opacity-0"}`}
          aria-hidden
        />
        <Hud pb={pb} events={events} bands={bands} />
        {failed ? (
          <div className="absolute inset-0 flex items-center justify-center bg-stage/80 p-6 text-center text-sm text-stage-fg/80">
            Playback link expired or the video could not load. Refreshing…
          </div>
        ) : null}
      </div>
    </div>
  );
}

function Hud({ pb, events, bands }: { pb: Playback; events: EventOut[]; bands: Band[] }) {
  const t = usePlaybackTime(pb);
  const band = bandAt(bands, t);
  const near = events.find((e) => !e.is_window && e.t_ms != null && Math.abs(e.t_ms - t) <= 24);
  return (
    <>
      <div className="pointer-events-none absolute left-3 top-3 flex flex-col items-start gap-1.5">
        <span className="rounded-md bg-black/60 px-2 py-1 font-mono text-[11px] text-white/90 tabular backdrop-blur">{timecode(t)}</span>
        {band ? <span className="rounded-md bg-black/60 px-2 py-1 text-[11px] font-medium text-white/90 backdrop-blur">{band.label}</span> : null}
      </div>
      {near ? (
        <span
          key={near.type}
          className="bq-fade-up pointer-events-none absolute bottom-2 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-none bg-accent px-2.5 py-0.5 text-[11px] sm:bottom-3 sm:px-3 sm:py-1 sm:text-[12px] font-semibold text-accent-ink shadow-lg"
        >
          {/* "Top of backlift", not "Top · Top of backlift" */}
          {near.label.toLowerCase().startsWith(eventShort(near.type).toLowerCase()) ? near.label : `${eventShort(near.type)} · ${near.label}`}
        </span>
      ) : null}
    </>
  );
}
