"use client";

import { useState } from "react";
import { Crosshair, Pencil, RotateCcw, Undo2 } from "lucide-react";
import type { ActionType, EventCorrection, EventOut } from "@batiq/contracts";
import { usePlaybackTime, type Playback } from "@/lib/playback";
import { nearestFrame } from "@/lib/landmarks";
import { cx, eventShort, fmtSeconds, pct } from "@/lib/format";
import { laneRows, monoLabelWidth } from "@/lib/lanes";
import { useWidth } from "@/components/charts/useSize";
import { Button } from "@/components/ui/Button";
import { Chip } from "@/components/ui/Chip";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { EDITABLE, type Band } from "./phases";

type Draft = Record<string, { t_ms: number | null; reset?: boolean }>;

export function PhaseTimeline({
  pb,
  action,
  events,
  bands,
  duration,
  frameTimes,
  onSave,
}: {
  pb: Playback;
  action: ActionType;
  events: EventOut[];
  bands: Band[];
  duration: number;
  frameTimes: ArrayLike<number>;
  /** absent for a read-only result (a library clip): the markers can't be adjusted */
  onSave?: (c: EventCorrection[]) => Promise<void>;
}) {
  const [trackRef, trackW] = useWidth<HTMLDivElement>(640);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<Draft>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const editable = EDITABLE[action];
  const evs = editable.map((k) => events.find((e) => e.type === k)).filter((e): e is EventOut => !!e);
  const dur = Math.max(1, duration);
  const pctOf = (t: number) => `${(Math.max(0, Math.min(dur, t)) / dur) * 100}%`;
  const snap = (t: number) => (frameTimes.length ? frameTimes[nearestFrame(frameTimes, t)] : Math.round(t));

  const current = (e: EventOut) => (draft[e.type] ? (draft[e.type].reset ? e.automatic_t_ms : draft[e.type].t_ms) : e.t_ms);
  const dirty = Object.keys(draft).length > 0;

  const orderProblem = (() => {
    const ts = evs.map((e) => current(e));
    for (let i = 1; i < ts.length; i++) {
      const a = ts[i - 1];
      const b = ts[i];
      if (a != null && b != null && b <= a) return `${eventShort(evs[i].type)} must come after ${eventShort(evs[i - 1].type)}.`;
    }
    return null;
  })();

  const tFromClientX = (clientX: number) => {
    const r = trackRef.current!.getBoundingClientRect();
    return ((clientX - r.left) / r.width) * dur;
  };

  const setTime = (type: string, t: number) => setDraft((d) => ({ ...d, [type]: { t_ms: snap(Math.max(0, Math.min(dur, t))) } }));

  async function save() {
    if (orderProblem) return;
    setSaving(true);
    setError(null);
    try {
      const corrections: EventCorrection[] = Object.entries(draft).map(([type, v]) => (v.reset ? { type, reset: true, t_ms: null } : { type, reset: false, t_ms: v.t_ms }));
      await onSave?.(corrections);
      setDraft({});
      setEditing(false);
    } catch (e) {
      setError(e);
    } finally {
      setSaving(false);
    }
  }

  // scrubbing on empty track
  const onTrackDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest("[data-marker]")) return;
    (e.currentTarget as HTMLDivElement).setPointerCapture(e.pointerId);
    pb.pause();
    pb.seek(tFromClientX(e.clientX));
  };
  const onTrackMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!(e.currentTarget as HTMLDivElement).hasPointerCapture(e.pointerId)) return;
    pb.seek(tFromClientX(e.clientX));
  };

  // Labels of nearby markers stack into rows; a third row (and a taller track)
  // only when three moments sit close together.
  const lanes = laneRows(
    evs.flatMap((e) => {
      const t = current(e);
      return t == null ? [] : [{ key: e.type, x: (t / dur) * trackW, w: monoLabelWidth(eventShort(e.type)) }];
    }),
  );
  const labelRows = lanes.rows;

  return (
    <div className="rounded-2xl border border-line bg-elev p-4 sm:p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold">Key moments</h3>
          <p className="text-[12px] text-fg-3">
            {editing
              ? "Drag a marker, or select it and use ←/→ to move one frame. Metrics recalculate when you save."
              : onSave
                ? "Click the track to scrub. Markers are placed automatically; adjust them if they look off."
                : "Click the track to scrub. Markers were placed automatically and checked against the footage."}
          </p>
        </div>
        {!onSave ? null : !editing ? (
          <Button size="sm" variant="secondary" onClick={() => setEditing(true)}>
            <Pencil className="h-3.5 w-3.5" aria-hidden />
            Adjust markers
          </Button>
        ) : (
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setDraft({});
                setEditing(false);
                setError(null);
              }}
            >
              <Undo2 className="h-3.5 w-3.5" aria-hidden />
              {dirty ? "Discard" : "Done"}
            </Button>
            <Button size="sm" variant="primary" disabled={!dirty || !!orderProblem} loading={saving} onClick={save}>
              Recalculate
            </Button>
          </div>
        )}
      </div>

      <div
        ref={trackRef}
        onPointerDown={onTrackDown}
        onPointerMove={onTrackMove}
        className={cx("relative touch-none select-none overflow-hidden rounded-xl border border-line bg-sunken", editing ? "cursor-default" : "cursor-pointer")}
        aria-label="Clip timeline"
        style={{ height: lanes.count > 2 ? 110 : 92 }}
      >
        {bands.map((b, i) => (
          <div
            key={b.key}
            title={b.label}
            className={cx("absolute inset-y-0 border-r border-line", i % 2 ? "bg-transparent" : "bg-elev-2/70")}
            style={{ left: pctOf(b.start), width: `calc(${pctOf(b.end)} - ${pctOf(b.start)})` }}
          >
            {(b.end - b.start) / dur >= 0.09 ? (
              <span className="absolute left-2 top-1.5 max-w-[calc(100%-12px)] truncate text-[10px] font-medium uppercase tracking-wider text-fg-3">{b.label}</span>
            ) : null}
          </div>
        ))}
        {/* automatic positions of corrected events (ghost ticks) */}
        {evs.map((e) => {
          const cur = current(e);
          const showGhost = e.automatic_t_ms != null && cur != null && Math.abs(e.automatic_t_ms - cur) > 0.5;
          return showGhost ? (
            <div key={`ghost-${e.type}`} className="pointer-events-none absolute inset-y-3 w-px bg-fg-3/50" style={{ left: pctOf(e.automatic_t_ms!) }} title={`Automatic ${eventShort(e.type)}: ${fmtSeconds(e.automatic_t_ms)}`}>
              <span className="absolute -left-[4px] bottom-0 h-2 w-2 rotate-45 border border-fg-3 bg-sunken" />
            </div>
          ) : null;
        })}
        {evs.map((e) => {
          const cur = current(e);
          if (cur == null) return null;
          const row = labelRows.get(e.type) ?? 0;
          const changed = !!draft[e.type];
          const corrected = !changed && e.source === "user_corrected";
          return (
            <Marker
              key={e.type}
              e={e}
              t={cur}
              row={row}
              left={pctOf(cur)}
              editing={editing}
              changed={changed}
              corrected={corrected}
              duration={dur}
              onSeek={() => {
                pb.pause();
                pb.seek(cur);
              }}
              onDrag={(clientX) => setTime(e.type, tFromClientX(clientX))}
              onNudge={(dir, big) => {
                const i = nearestFrame(frameTimes, cur);
                const n = frameTimes.length ? frameTimes[Math.max(0, Math.min(frameTimes.length - 1, i + dir * (big ? 5 : 1)))] : cur + dir * 33;
                setDraft((d) => ({ ...d, [e.type]: { t_ms: n } }));
                pb.pause();
                pb.seek(n);
              }}
            />
          );
        })}
        <TrackPlayhead pb={pb} dur={dur} />
      </div>

      {orderProblem && editing ? <p className="mt-2 text-[12px] font-medium text-note">{orderProblem}</p> : null}
      {error ? <ErrorNotice error={error} className="mt-3" compact /> : null}

      <ul className="mt-3 grid gap-2 sm:grid-cols-3">
        {evs.map((e) => {
          const cur = current(e);
          const changed = !!draft[e.type];
          return (
            <li key={e.type} className="rounded-xl border border-line px-3 py-2.5">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-[13px] font-semibold">
                  {eventShort(e.type)} <span className="font-normal text-fg-3">{e.status === "estimated" ? "· estimated" : ""}</span>
                </p>
                {changed ? (
                  <Chip tone="accent">Unsaved</Chip>
                ) : e.source === "user_corrected" ? (
                  <Chip tone="accent">Corrected</Chip>
                ) : e.status === "unavailable" ? (
                  <Chip tone="note">Not found</Chip>
                ) : (
                  <Chip>Automatic</Chip>
                )}
              </div>
              <p className="mt-1 font-mono text-[12px] text-fg-2 tabular">
                {cur != null ? fmtSeconds(cur, 3) : "—"}
                {e.status !== "unavailable" && !changed ? <span className="text-fg-3"> · {pct(e.confidence)} conf.</span> : null}
              </p>
              {e.status === "unavailable" && e.reason ? <p className="mt-1 text-[12px] text-fg-3">{e.reason}</p> : null}
              {editing ? (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => setTime(e.type, pb.getTime())}
                    className="inline-flex items-center gap-1 rounded-md border border-line px-2 py-1 text-[11px] font-medium text-fg-2 hover:text-fg"
                  >
                    <Crosshair className="h-3 w-3" aria-hidden /> Set to playhead
                  </button>
                  {e.source === "user_corrected" || changed ? (
                    <button
                      type="button"
                      onClick={() =>
                        setDraft((d) => {
                          const next = { ...d };
                          if (e.source === "user_corrected") next[e.type] = { t_ms: null, reset: true };
                          else delete next[e.type];
                          return next;
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-line px-2 py-1 text-[11px] font-medium text-fg-2 hover:text-fg"
                    >
                      <RotateCcw className="h-3 w-3" aria-hidden /> Automatic
                    </button>
                  ) : null}
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function Marker({
  e,
  t,
  row,
  left,
  editing,
  changed,
  corrected,
  duration,
  onSeek,
  onDrag,
  onNudge,
}: {
  e: EventOut;
  t: number;
  row: number;
  left: string;
  editing: boolean;
  changed: boolean;
  corrected: boolean;
  duration: number;
  onSeek: () => void;
  onDrag: (clientX: number) => void;
  onNudge: (dir: 1 | -1, big: boolean) => void;
}) {
  const label = eventShort(e.type);
  const handle = changed ? (
    <span className="block h-3.5 w-3.5 rounded-full border-2 border-accent-fg bg-sunken" />
  ) : corrected ? (
    <span className="block h-3.5 w-3.5 rounded-full border-2 border-bg bg-accent-fg" />
  ) : (
    <span className="block h-3 w-3 rotate-45 border-2 border-fg bg-elev" />
  );
  return (
    <div className="absolute inset-y-0 z-10 -translate-x-1/2" style={{ left }} data-marker>
      <div className={cx("absolute inset-y-0 left-1/2 w-px -translate-x-1/2", changed || corrected ? "bg-accent-fg" : "bg-fg/70")} />
      <span
        className={cx("absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded bg-sunken/90 px-1 font-mono text-[10px] font-semibold uppercase text-fg", row === 2 ? "top-14" : row ? "top-[38px]" : "top-5")}
      >
        {label}
      </span>
      <button
        type="button"
        role={editing ? "slider" : undefined}
        aria-label={editing ? `${e.label} marker` : `Jump to ${e.label}`}
        aria-valuemin={editing ? 0 : undefined}
        aria-valuemax={editing ? Math.round(duration) : undefined}
        aria-valuenow={editing ? Math.round(t) : undefined}
        aria-valuetext={editing ? `${(t / 1000).toFixed(3)} seconds` : undefined}
        onClick={() => !editing && onSeek()}
        onPointerDown={(ev) => {
          if (!editing) return;
          ev.preventDefault();
          ev.stopPropagation();
          (ev.currentTarget as HTMLButtonElement).setPointerCapture(ev.pointerId);
        }}
        onPointerMove={(ev) => {
          if (editing && (ev.currentTarget as HTMLButtonElement).hasPointerCapture(ev.pointerId)) onDrag(ev.clientX);
        }}
        onKeyDown={(ev) => {
          if (!editing) return;
          if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
            ev.preventDefault();
            ev.stopPropagation();
            onNudge(ev.key === "ArrowLeft" ? -1 : 1, ev.shiftKey);
          }
        }}
        className={cx(
          "absolute bottom-2 left-1/2 flex h-7 w-7 -translate-x-1/2 items-center justify-center rounded-full",
          editing ? "cursor-ew-resize touch-none hover:bg-fg/10" : "hover:bg-fg/10",
        )}
      >
        {handle}
      </button>
    </div>
  );
}

function TrackPlayhead({ pb, dur }: { pb: Playback; dur: number }) {
  const t = usePlaybackTime(pb);
  return (
    <div className="pointer-events-none absolute inset-y-0 z-20 w-0.5 -translate-x-1/2 bg-accent-fg" style={{ left: `${(Math.max(0, Math.min(dur, t)) / dur) * 100}%` }}>
      <span className="absolute -top-px left-1/2 h-2 w-2 -translate-x-1/2 rounded-b-sm bg-accent-fg" />
    </div>
  );
}
