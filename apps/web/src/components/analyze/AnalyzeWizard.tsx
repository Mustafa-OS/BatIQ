"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, Check, FileVideo, Upload, X } from "lucide-react";
import type { ActionType, UploadLimits } from "@batiq/contracts";
import { api, isAbort, newIdempotencyKey, uploadClip, type UploadHandle } from "@/lib/api";
import { invalidate, useApi } from "@/lib/use-api";
import { CAMERA_POSITIONS, cx, fmtBytes, fmtSeconds } from "@/lib/format";
import type { ShowcaseSummary } from "@/lib/showcase";
import { Button } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Segmented } from "@/components/ui/Segmented";
import { PageSkeleton, RequireConsent } from "@/components/shell/RequireConsent";
import { CameraDiagram } from "./Illustrations";
import { ClipTrimmer, type Limits } from "./ClipTrimmer";
import { CAPTURE_GUIDE } from "./guide";
import { SampleClips } from "./SampleClips";

export function AnalyzeWizard() {
  return (
    <RequireConsent>
      <Wizard />
    </RequireConsent>
  );
}

const STEPS = ["Clip", "Trim", "Upload"];
const ACTION: ActionType = "batting";

function Steps({ current }: { current: number }) {
  return (
    <ol className="mb-8 flex items-center gap-2 text-[12px]" aria-label="Progress">
      {STEPS.map((s, i) => (
        <li key={s} className="flex items-center gap-2" aria-current={i === current ? "step" : undefined}>
          <span
            className={cx(
              "flex h-6 w-6 items-center justify-center rounded-none font-mono text-[11px]",
              i < current ? "bg-accent text-accent-ink" : i === current ? "border border-accent-fg text-fg" : "border border-line-strong text-fg-3",
            )}
          >
            {i < current ? <Check className="h-3 w-3" aria-hidden /> : i + 1}
          </span>
          <span className={cx("hidden sm:inline", i === current ? "font-medium text-fg" : "text-fg-3")}>{s}</span>
          {i < STEPS.length - 1 ? <span className="h-px w-6 bg-line-strong sm:w-10" aria-hidden /> : null}
        </li>
      ))}
    </ol>
  );
}

function limitsFor(l: UploadLimits | undefined): Limits {
  const x = l?.action_limits[ACTION];
  return {
    // used only if /limits can't be read; the same as ACTION_LIMITS["batting"] in the pipeline
    min: x?.min_ms ?? 1000,
    max: x?.max_ms ?? 12000,
    recMin: x?.recommended_min_ms ?? 2000,
    recMax: x?.recommended_max_ms ?? 6000,
  };
}

function Wizard() {
  const router = useRouter();
  const limitsQ = useApi("limits", api.limits);
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  const [duration, setDuration] = useState<number | null>(null);
  const [previewFailed, setPreviewFailed] = useState(false);
  const [range, setRange] = useState<[number, number]>([0, 0]);
  const [camera, setCamera] = useState<string>("unsure");
  const [fileErr, setFileErr] = useState<string | null>(null);
  const [progress, setProgress] = useState<{ loaded: number; total: number } | null>(null);
  const [uploadErr, setUploadErr] = useState<unknown>(null);
  const [sampleBusy, setSampleBusy] = useState<string | null>(null);
  const [sampleErr, setSampleErr] = useState<unknown>(null);
  const [dragOver, setDragOver] = useState(false);
  const keyRef = useRef<string | null>(null);
  const handleRef = useRef<UploadHandle | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [url]);
  useEffect(() => () => handleRef.current?.abort(), []);

  const limits = limitsQ.data;
  const lim = limitsFor(limits);

  function chooseFile(f: File | null | undefined) {
    if (!f) return;
    setFileErr(null);
    setUploadErr(null);
    keyRef.current = null;
    const ext = `.${f.name.split(".").pop()?.toLowerCase() ?? ""}`;
    const exts = limits?.supported_extensions ?? [".mp4", ".mov", ".m4v", ".webm", ".mkv"];
    if (!exts.includes(ext)) {
      setFileErr(`“${f.name}” isn't a supported video type. Use ${exts.join(", ")}.`);
      return;
    }
    const maxMb = limits?.max_upload_mb ?? 400;
    if (f.size > maxMb * 1024 * 1024) {
      setFileErr(`That file is ${fmtBytes(f.size)}; the limit is ${maxMb} MB. Trim it on your phone first, or export at a lower resolution.`);
      return;
    }
    const u = URL.createObjectURL(f);
    setFile(f);
    setUrl(u);
    setDuration(null);
    setPreviewFailed(false);
    const probe = document.createElement("video");
    probe.preload = "metadata";
    probe.muted = true;
    probe.onloadedmetadata = () => {
      const d = probe.duration * 1000;
      if (!Number.isFinite(d) || d <= 0) {
        setPreviewFailed(true);
        return;
      }
      const maxSrc = (limits?.max_source_duration_s ?? 120) * 1000;
      const l = limitsFor(limits);
      if (d > maxSrc) setFileErr(`This clip is ${fmtSeconds(d, 0)} long; the limit is ${maxSrc / 1000} s. Trim it on your phone first.`);
      else if (d < l.min) setFileErr(`This clip is only ${fmtSeconds(d, 1)}; at least ${fmtSeconds(l.min, 1)} is needed for a shot.`);
      setDuration(d);
      setRange([0, Math.min(d, l.recMax)]);
    };
    probe.onerror = () => setPreviewFailed(true);
    probe.src = u;
  }

  function reset() {
    handleRef.current?.abort();
    setFile(null);
    setUrl(null);
    setDuration(null);
    setFileErr(null);
    setUploadErr(null);
    setProgress(null);
    keyRef.current = null;
  }

  function startUpload() {
    if (!file) return;
    keyRef.current ??= newIdempotencyKey();
    setUploadErr(null);
    setProgress({ loaded: 0, total: file.size });
    const h = uploadClip({
      file,
      actionType: ACTION,
      trimStartMs: duration != null ? range[0] : null,
      trimEndMs: duration != null ? range[1] : null,
      cameraPosition: camera,
      idempotencyKey: keyRef.current,
      onProgress: (loaded, total) => setProgress({ loaded, total }),
    });
    handleRef.current = h;
    h.promise.then(
      (s) => {
        invalidate("sessions");
        invalidate("me");
        router.push(`/sessions/${s.id}`);
      },
      (e) => {
        if (isAbort(e)) setProgress(null);
        else {
          setUploadErr(e);
          setProgress(null);
        }
      },
    );
  }

  async function trySample(c: ShowcaseSummary) {
    setSampleBusy(c.id);
    setSampleErr(null);
    try {
      const blob = await fetch(c.source ?? c.video).then((r) => {
        if (!r.ok) throw new Error(`Sample clip unavailable (${r.status})`);
        return r.blob();
      });
      const h = uploadClip({
        file: new File([blob], `${c.id}.mp4`, { type: "video/mp4" }),
        actionType: ACTION,
        trimStartMs: null,
        trimEndMs: null,
        cameraPosition: "unsure",
        idempotencyKey: newIdempotencyKey(),
      });
      handleRef.current = h;
      const s = await h.promise;
      invalidate("sessions");
      invalidate("me");
      router.push(`/sessions/${s.id}`);
    } catch (e) {
      if (!isAbort(e)) setSampleErr(e);
      setSampleBusy(null);
    }
  }

  const guide = CAPTURE_GUIDE;

  // ---- step 1: guide + file
  if (!file || !url) {
    return (
      <div className="bq-fade-up">
        <Steps current={0} />
        <h1 id="guide-h" className="h-page max-w-2xl">
          Analyse a shot
        </h1>
        <p className="mt-2 max-w-xl text-[15px] text-fg-2">One shot, filmed on any phone. Stand behind the bowler&apos;s end to measure X-factor.</p>
        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          <section aria-labelledby="guide-h" className="rounded-xl border border-line bg-elev p-5 sm:p-6">
            <h2 className="text-[15px] font-semibold">{guide.title}</h2>
            <div className="my-5 rounded-none bg-sunken p-3">
              <CameraDiagram />
            </div>
            <ul className="space-y-2.5">
              {guide.points.map((p) => (
                <li key={p} className="flex gap-2.5 text-[14px] leading-relaxed text-fg-2">
                  <Check className="mt-1 h-3.5 w-3.5 shrink-0 text-accent-fg" aria-hidden />
                  {p}
                </li>
              ))}
            </ul>
          </section>
          <section aria-label="Choose a clip" className="flex flex-col">
            <label
              htmlFor="clip-input"
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                chooseFile(e.dataTransfer.files?.[0]);
              }}
              className={cx(
                "flex min-h-72 flex-1 cursor-pointer flex-col items-center justify-center gap-4 rounded-xl border border-dashed p-8 text-center transition-colors",
                dragOver ? "border-accent-fg bg-accent-soft" : "border-line-strong bg-elev hover:border-fg-3",
              )}
            >
              <span className="flex h-11 w-11 items-center justify-center rounded-none bg-accent text-accent-ink">
                <Upload className="h-5 w-5" aria-hidden />
              </span>
              <span>
                <span className="block text-[17px] font-semibold tracking-[-0.01em]">Choose a video</span>
                <span className="mt-1 block text-[13px] text-fg-2">or drop it here · MP4, MOV, WebM · up to {limits?.max_upload_mb ?? 400} MB</span>
              </span>
              <span className="text-[12px] text-fg-3">You&apos;ll trim it to one shot next. Nothing is uploaded until you confirm.</span>
              <input
                ref={inputRef}
                id="clip-input"
                type="file"
                accept="video/*,.mp4,.mov,.m4v,.webm,.mkv"
                className="sr-only"
                onChange={(e) => {
                  chooseFile(e.target.files?.[0]);
                  e.target.value = "";
                }}
              />
            </label>
            {fileErr ? <p className="mt-3 rounded-none bg-danger-soft px-4 py-3 text-[13px] text-danger" role="alert">{fileErr}</p> : null}
            {limitsQ.error ? <ErrorNotice error={limitsQ.error} className="mt-3" compact /> : null}
          </section>
        </div>
        <SampleClips busyId={sampleBusy} onPick={(c) => void trySample(c)} />
        {sampleErr ? <ErrorNotice error={sampleErr} className="mt-3" compact /> : null}
      </div>
    );
  }

  // ---- step 3/4: trim, details, upload
  const uploading = progress != null;
  const sel = range[1] - range[0];
  const trimOk = duration == null || (sel >= lim.min && sel <= lim.max);
  const pctDone = progress ? Math.round((progress.loaded / Math.max(1, progress.total)) * 100) : 0;

  return (
    <div className="bq-fade-up">
      <Steps current={uploading ? 2 : 1} />
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <button type="button" onClick={reset} disabled={uploading} className="inline-flex items-center gap-1.5 text-[13px] font-medium text-fg-3 hover:text-fg disabled:opacity-50">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Choose a different clip
        </button>
        <p className="flex items-center gap-2 text-[13px] text-fg-2">
          <FileVideo className="h-4 w-4 text-fg-3" aria-hidden />
          <span className="max-w-56 truncate">{file.name}</span>
          <span className="font-mono text-[12px] text-fg-3">{fmtBytes(file.size)}</span>
        </p>
      </div>
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <h1 className="mb-3 h-page">Trim to one shot</h1>
          {duration != null ? (
            <ClipTrimmer url={url} duration={duration} start={range[0]} end={range[1]} limits={lim} onChange={(a, b) => {
              keyRef.current = null;
              setRange([a, b]);
            }} />
          ) : previewFailed ? (
            <div className="rounded-xl border border-line bg-elev p-5 text-[14px] text-fg-2">
              This browser can&apos;t preview this file (often HEVC/H.265 from iPhones), but BatIQ can still process it. The whole clip will be analysed, so make sure it&apos;s
              under {(lim.max / 1000).toFixed(0)} s and contains one shot, from the stance to the follow-through.
            </div>
          ) : (
            <div className="aspect-video animate-pulse rounded-xl bg-elev-2" />
          )}
          {fileErr ? <p className="mt-3 rounded-none bg-danger-soft px-4 py-3 text-[13px] text-danger" role="alert">{fileErr}</p> : null}
        </div>
        <aside className="space-y-5 lg:col-span-4">
          <div className="rounded-xl border border-line bg-elev p-5">
            <p className="text-sm font-semibold">Where was the camera?</p>
            <p className="mt-0.5 text-[12px] text-fg-3">Optional. Any angle works, and we work it out from the footage anyway.</p>
            <Segmented
              className="mt-3 flex w-full flex-wrap"
              size="sm"
              label="Camera position"
              value={camera}
              onChange={(v) => {
                keyRef.current = null;
                setCamera(v);
              }}
              options={CAMERA_POSITIONS.map((c) => ({ value: c.value, label: c.label }))}
            />
            <p className="mt-2 text-[12px] text-fg-3">{CAMERA_POSITIONS.find((c) => c.value === camera)?.hint}</p>
          </div>
          <div className="rounded-xl border border-line bg-elev p-5">
            <dl className="space-y-2 text-[13px]">
              <div className="flex justify-between">
                <dt className="text-fg-3">Selection</dt>
                <dd className="font-mono tabular">{duration != null ? fmtSeconds(sel, 1) : "Whole clip"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-fg-3">Upload size</dt>
                <dd className="font-mono tabular">{fmtBytes(file.size)}</dd>
              </div>
            </dl>
            {uploading ? (
              <div className="mt-5">
                <div className="mb-2 flex items-center justify-between text-[13px]">
                  <span className="font-medium">{pctDone < 100 ? "Uploading…" : "Starting analysis…"}</span>
                  <span className="font-mono text-fg-3 tabular">
                    {fmtBytes(progress.loaded)} / {fmtBytes(progress.total)}
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-elev-2" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pctDone} aria-label="Upload progress">
                  {pctDone < 100 ? (
                    <div className="h-full rounded-full bg-accent transition-[width]" style={{ width: `${pctDone}%` }} />
                  ) : (
                    <div className="bq-indeterminate h-full w-1/3 rounded-full bg-accent" />
                  )}
                </div>
                <Button className="mt-4 w-full" variant="ghost" onClick={() => handleRef.current?.abort()}>
                  <X className="h-4 w-4" aria-hidden /> Cancel upload
                </Button>
              </div>
            ) : (
              <>
                {uploadErr ? <ErrorNotice error={uploadErr} className="mt-4" /> : null}
                <Button variant="primary" size="lg" className="mt-5 w-full" onClick={startUpload} disabled={!trimOk || !!fileErr || (duration == null && !previewFailed)}>
                  <Upload className="h-4 w-4" aria-hidden />
                  {uploadErr ? "Retry upload" : "Upload & analyse"}
                </Button>
                <p className="mt-3 text-[12px] leading-relaxed text-fg-3">
                  The clip is sent to the BatIQ service on this machine. Location and audio are stripped from the playback copy; the original is then deleted unless you keep originals in Settings.
                </p>
              </>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export function AnalyzeFallback() {
  return <PageSkeleton />;
}
