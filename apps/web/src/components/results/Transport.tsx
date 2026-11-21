"use client";

import { ChevronLeft, ChevronRight, Maximize2, Pause, Play } from "lucide-react";
import type { EventOut } from "@batiq/contracts";
import { usePlaybackState, usePlaybackTime, type Playback } from "@/lib/playback";
import { cx, eventShort, timecode } from "@/lib/format";
import { nearestFrame } from "@/lib/landmarks";
import type { OverlayOptions } from "./VideoStage";

const RATES = [0.25, 0.5, 1];

export function Transport({
  pb,
  events,
  options,
  setOptions,
  frameTimes,
  onFullscreen,
}: {
  pb: Playback;
  events: EventOut[];
  options: OverlayOptions;
  setOptions: (o: OverlayOptions) => void;
  frameTimes: ArrayLike<number>;
  onFullscreen?: () => void;
}) {
  const st = usePlaybackState(pb);
  const jumpable = events.filter((e) => !e.is_window && e.t_ms != null);
  return (
    <div className="flex flex-col gap-3 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1 rounded-lg border border-line bg-elev p-1">
          <IconBtn label="Previous frame (←)" onClick={() => pb.step(-1)}>
            <ChevronLeft className="h-4 w-4" />
          </IconBtn>
          <button
            type="button"
            onClick={() => pb.toggle()}
            aria-label={st.playing ? "Pause (space)" : "Play (space)"}
            className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-accent text-accent-ink hover:brightness-105"
          >
            {st.playing ? <Pause className="h-4 w-4" fill="currentColor" /> : <Play className="h-4 w-4 translate-x-px" fill="currentColor" />}
          </button>
          <IconBtn label="Next frame (→)" onClick={() => pb.step(1)}>
            <ChevronRight className="h-4 w-4" />
          </IconBtn>
        </div>
        <div role="radiogroup" aria-label="Playback speed" className="flex items-center rounded-lg border border-line bg-elev p-1">
          {RATES.map((r) => (
            <button
              key={r}
              type="button"
              role="radio"
              aria-checked={st.rate === r}
              onClick={() => pb.setRate(r)}
              className={cx(
                "h-7 rounded-md px-2.5 font-mono text-[12px] tabular transition-colors",
                st.rate === r ? "bg-elev-2 text-fg ring-1 ring-line-strong" : "text-fg-3 hover:text-fg",
              )}
            >
              {r}×
            </button>
          ))}
        </div>
        <Clock pb={pb} frameTimes={frameTimes} />
        {onFullscreen ? (
          <button
            type="button"
            onClick={onFullscreen}
            className="ml-auto hidden h-9 w-9 items-center justify-center rounded-md text-fg-2 hover:bg-elev-2 hover:text-fg sm:inline-flex"
            aria-label="Full screen"
          >
            <Maximize2 className="h-4 w-4" />
          </button>
        ) : null}
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 label-caps text-fg-3">Jump to</span>
          {jumpable.map((e, i) => (
            <button
              key={e.type}
              type="button"
              onClick={() => {
                pb.pause();
                pb.seek(e.t_ms!);
              }}
              title={`${e.label} (${i + 1})`}
              className="inline-flex h-7 items-center gap-1.5 rounded-md border border-line bg-elev px-2.5 text-[12px] font-medium text-fg-2 transition-colors hover:border-line-strong hover:text-fg"
            >
              <kbd className="font-mono text-[10px] text-fg-3">{i + 1}</kbd>
              {eventShort(e.type)}
              {e.status === "estimated" ? <span className="text-fg-3">est.</span> : null}
            </button>
          ))}
        </div>
        <fieldset className="flex flex-wrap items-center gap-1.5">
          <legend className="sr-only">Overlay layers</legend>
          <span className="mr-1 label-caps text-fg-3" aria-hidden>
            Layers
          </span>
          <Toggle on={options.skeleton} onClick={() => setOptions({ ...options, skeleton: !options.skeleton })} label="Skeleton">
            <span className="flex gap-0.5" aria-hidden>
              <span className="h-2 w-2 rounded-full bg-[#74c4ff]" />
              <span className="h-2 w-2 rounded-full bg-[#ffb35c]" />
            </span>
          </Toggle>
          <Toggle on={options.trail} onClick={() => setOptions({ ...options, trail: !options.trail })} label="Hand path" />
          <Toggle on={options.lines} onClick={() => setOptions({ ...options, lines: !options.lines })} label="Hips / shoulders" />
        </fieldset>
      </div>
      <p className="text-[11px] text-fg-3">
        Skeleton: <span className="text-[var(--skel-left-text)]">blue = left side</span>, <span className="text-[var(--skel-right-text)]">amber = right side</span>.
        Faded joints had low tracking visibility.
        <span className="hidden [@media(hover:hover)_and_(pointer:fine)]:inline">
          {" "}Keys: space play/pause · ←/→ frame{jumpable.length > 1 ? ` · 1–${jumpable.length} key moments` : jumpable.length === 1 ? " · 1 key moment" : ""}.
        </span>
      </p>
    </div>
  );
}

function IconBtn({ label, onClick, children }: { label: string; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" onClick={onClick} aria-label={label} title={label} className="inline-flex h-9 w-9 items-center justify-center rounded-md text-fg-2 hover:bg-elev-2 hover:text-fg">
      {children}
    </button>
  );
}

function Toggle({ on, onClick, label, children }: { on: boolean; onClick: () => void; label: string; children?: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      className={cx(
        "inline-flex h-7 items-center gap-1.5 rounded-md border px-2.5 text-[12px] font-medium transition-colors",
        on ? "border-line-strong bg-elev-2 text-fg" : "border-line text-fg-3 hover:text-fg-2",
      )}
    >
      {children}
      {label}
    </button>
  );
}

function Clock({ pb, frameTimes }: { pb: Playback; frameTimes: ArrayLike<number> }) {
  const t = usePlaybackTime(pb);
  const st = usePlaybackState(pb);
  const i = frameTimes.length ? nearestFrame(frameTimes, t) : -1;
  return (
    <p className="font-mono text-[12px] text-fg-2 tabular" aria-live="off">
      {timecode(t)} <span className="text-fg-3">/ {timecode(st.duration)}</span>
      {i >= 0 ? (
        <span className="ml-2 text-fg-3">
          frame {i + 1}/{frameTimes.length}
        </span>
      ) : null}
    </p>
  );
}
