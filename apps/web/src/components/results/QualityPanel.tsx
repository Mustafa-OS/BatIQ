import { AlertTriangle, Camera, CircleAlert, Info, Users } from "lucide-react";
import type { AnalysisOut, WarningOut } from "@batiq/contracts";
import { Chip } from "@/components/ui/Chip";
import { Meter } from "@/components/ui/Meter";
import { cx, fmtSeconds, gradeLabel, pct, viewLabel } from "@/lib/format";

export function GradeChip({ grade }: { grade: string | null | undefined }) {
  if (!grade) return null;
  const icon = grade === "good" ? <Camera aria-hidden /> : <AlertTriangle aria-hidden />;
  return (
    <Chip tone={grade === "good" ? "neutral" : grade === "fair" ? "note" : "danger"} icon={icon}>
      {gradeLabel(grade)}
    </Chip>
  );
}

export function WarningItem({ w }: { w: WarningOut }) {
  const Icon = w.severity === "critical" ? CircleAlert : w.severity === "warning" ? AlertTriangle : Info;
  return (
    <li className="flex gap-2.5 text-[13px] leading-relaxed">
      <Icon className={cx("mt-0.5 h-4 w-4 shrink-0", w.severity === "critical" ? "text-danger" : w.severity === "warning" ? "text-note" : "text-info")} aria-hidden />
      <span className="text-fg-2">
        <span className="sr-only">{w.severity}: </span>
        {w.message}
      </span>
    </li>
  );
}

const MOTION: Record<string, string> = { static: "Steady", mild: "Slight movement", moving: "Moving", panning: "Panning", unknown: "Unknown" };

export function QualityPanel({ a, model }: { a: AnalysisOut; model?: string }) {
  const q = a.quality;
  const stats: [string, string, number | null][] = [
    // no meter: view_suitability is how square-on the camera is, and for batting down the pitch is best
    ["Camera view", `${viewLabel(q.view_label)}`, null],
    ["Landmark visibility", pct(q.visibility), q.visibility],
    ["Person detected", pct(q.detection_fraction), q.detection_fraction],
    ["Full body in frame", pct(q.full_body_fraction), q.full_body_fraction],
    ["Camera steadiness", MOTION[q.camera_motion] ?? q.camera_motion, q.camera_motion_score],
    ["Athlete selection", q.multiple_people ? "Several people" : "One person", q.athlete_selection_confidence],
  ];
  const roles = a.roles;
  const domLabel = roles.dominant_side ? `${roles.dominant_side}-handed batter` : "batting hand unknown";
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-4">
        <div className="flex-1">
          <div className="mb-1.5 flex items-center justify-between">
            <GradeChip grade={q.grade} />
            <span className="font-mono text-[12px] text-fg-3 tabular">{pct(q.overall)}</span>
          </div>
          <Meter value={q.overall} label="Overall capture quality" />
        </div>
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
        {stats.map(([k, v, s]) => (
          <div key={k}>
            <dt className="text-[12px] text-fg-3">{k}</dt>
            <dd className="mt-0.5 flex items-center gap-2 text-[13px] font-medium text-fg">
              {v}
              {s != null ? <Meter value={s} label={k} size="sm" className="max-w-14" /> : null}
            </dd>
          </div>
        ))}
      </dl>
      {q.warnings.length ? (
        <ul className="space-y-2 border-t border-line pt-4">
          {q.warnings.map((w) => (
            <WarningItem key={w.code} w={w} />
          ))}
        </ul>
      ) : null}
      <div className="space-y-1.5 border-t border-line pt-4 text-[12px] text-fg-3">
        <p className="flex items-center gap-1.5">
          <Users className="h-3.5 w-3.5" aria-hidden /> Analysed as a {domLabel}
          {roles.dominant_source ? ` (${roles.dominant_source === "auto" ? "auto-detected" : "from your profile"}${roles.dominant_confidence != null ? `, ${pct(roles.dominant_confidence)}` : ""})` : ""}
        </p>
        {roles.notes.map((n) => (
          <p key={n}>{n}</p>
        ))}
        <p className="font-mono tabular">
          {a.video.width}×{a.video.height} · {q.fps.toFixed(0)} fps{q.analyzed_fps !== q.fps ? ` (analysed at ${q.analyzed_fps.toFixed(0)})` : ""} · {fmtSeconds(q.duration_ms, 1)} · {q.frames_analyzed} frames
        </p>
        <p className="font-mono">
          analysis {a.analysis_version}
          {model ? ` · ${model}` : ""} · rev {a.revision}
        </p>
      </div>
    </div>
  );
}
