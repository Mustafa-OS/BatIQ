"use client";

import { createContext, useContext, useSyncExternalStore } from "react";

export interface PlaybackState {
  playing: boolean;
  rate: number;
  duration: number;
  ready: boolean;
}

/**
 * Shared playback clock for the results page. The video element drives `time`
 * (via requestVideoFrameCallback); the timeline, charts and readouts subscribe.
 */
export class Playback {
  private time = 0;
  private state: PlaybackState = { playing: false, rate: 1, duration: 0, ready: false };
  private timeListeners = new Set<() => void>();
  private stateListeners = new Set<() => void>();
  video: HTMLVideoElement | null = null;
  /** Frame timestamps (ms) for frame stepping and snapping. */
  frameTimes: ArrayLike<number> = [];

  subscribeTime = (cb: () => void) => {
    this.timeListeners.add(cb);
    return () => this.timeListeners.delete(cb);
  };
  subscribeState = (cb: () => void) => {
    this.stateListeners.add(cb);
    return () => this.stateListeners.delete(cb);
  };
  getTime = () => this.time;

  attach(v: HTMLVideoElement) {
    this.video = v;
  }
  detach(v: HTMLVideoElement) {
    if (this.video === v) this.video = null;
  }
  setFrameTimes(ts: ArrayLike<number>) {
    this.frameTimes = ts;
  }
  getState = () => this.state;

  setTime(t: number) {
    if (t === this.time) return;
    this.time = t;
    for (const l of this.timeListeners) l();
  }
  patchState(p: Partial<PlaybackState>) {
    const next = { ...this.state, ...p };
    if (Object.keys(p).every((k) => next[k as keyof PlaybackState] === this.state[k as keyof PlaybackState])) return;
    this.state = next;
    for (const l of this.stateListeners) l();
  }

  seek(tMs: number) {
    const d = this.state.duration || Infinity;
    const t = Math.max(0, Math.min(tMs, d));
    this.setTime(t);
    if (this.video) this.video.currentTime = t / 1000;
  }
  play() {
    void this.video?.play();
  }
  pause() {
    this.video?.pause();
  }
  toggle() {
    if (!this.video) return;
    if (this.video.paused) void this.video.play();
    else this.video.pause();
  }
  setRate(r: number) {
    if (this.video) this.video.playbackRate = r;
    this.patchState({ rate: r });
  }
  /** Step to the previous/next analysed frame. */
  step(dir: 1 | -1) {
    this.pause();
    const ts = this.frameTimes;
    if (!ts.length) {
      this.seek(this.time + dir * (1000 / 30));
      return;
    }
    const t = this.time;
    let i = 0;
    let lo = 0;
    let hi = ts.length - 1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (ts[mid] <= t + 0.5) {
        i = mid;
        lo = mid + 1;
      } else hi = mid - 1;
    }
    const near = Math.abs(ts[i] - t) < 1 ? i : dir > 0 ? i : i + 1;
    const next = Math.max(0, Math.min(ts.length - 1, near + dir));
    this.seek(ts[next]);
  }
}

export const PlaybackContext = createContext<Playback | null>(null);

export function usePlayback(): Playback {
  const pb = useContext(PlaybackContext);
  if (!pb) throw new Error("usePlayback must be used inside <PlaybackContext>");
  return pb;
}

export function usePlaybackTime(pb: Playback): number {
  return useSyncExternalStore(pb.subscribeTime, pb.getTime, () => 0);
}

export function usePlaybackState(pb: Playback): PlaybackState {
  return useSyncExternalStore(pb.subscribeState, pb.getState, pb.getState);
}
