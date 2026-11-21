"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { CircleAlert, RotateCw, Trash2, Upload } from "lucide-react";
import type { SessionOut } from "@batiq/contracts";
import { api } from "@/lib/api";
import { invalidate } from "@/lib/use-api";
import { Button, ButtonLink } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";

const TIPS: Record<string, string[]> = {
  NO_PERSON_DETECTED: ["Make sure the whole body is visible and reasonably large in the frame.", "Avoid heavy backlighting and very dark nets."],
  MULTIPLE_PEOPLE: ["Film with only the athlete in frame, or crop the clip to them.", "Keep other players and umpires out of the shot where possible."],
  LOW_VISIBILITY: ["Use good, even light and a contrasting background.", "Keep the athlete's whole body in frame through the shot."],
  VIDEO_TOO_LONG: ["Trim to one shot: about 2–6 seconds, from the batter's stance to the end of the follow-through."],
  VIDEO_TOO_SHORT: ["Start while the batter is still in their stance and keep filming through the follow-through."],
  LOW_FRAME_RATE: ["Record at 60 fps or higher; 120 fps is better for timing the downswing."],
};

export function FailedView({ session, onChange }: { session: SessionOut; onChange: () => void }) {
  const router = useRouter();
  const [busy, setBusy] = useState<"retry" | "delete" | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const e = session.error;
  const cancelled = session.job?.status === "cancelled";

  async function retry() {
    setBusy("retry");
    setErr(null);
    try {
      await api.analyze(session.id, {});
      onChange();
    } catch (x) {
      setErr(x);
    } finally {
      setBusy(null);
    }
  }
  async function remove() {
    setBusy("delete");
    try {
      await api.deleteSession(session.id);
      invalidate("sessions");
      router.push("/history");
    } catch (x) {
      setErr(x);
      setBusy(null);
    }
  }

  return (
    <div className="bq-fade-up mx-auto max-w-2xl">
      <div className="rounded-3xl border border-line bg-elev p-6 sm:p-8">
        <CircleAlert className="h-7 w-7 text-note" aria-hidden />
        <h1 className="mt-4 h-page">{cancelled ? "Analysis cancelled" : session.status === "uploaded" ? "This clip needs another look" : "We couldn't analyse this clip"}</h1>
        <p className="mt-2 text-[15px] leading-relaxed text-fg-2">{e?.message ?? (cancelled ? "You cancelled the analysis. You can run it again." : "Something went wrong during analysis.")}</p>
        {e?.fix ? <p className="mt-3 rounded-xl bg-sunken px-4 py-3 text-[14px] leading-relaxed text-fg">{e.fix}</p> : null}
        {e && TIPS[e.code] ? (
          <ul className="mt-4 list-disc space-y-1.5 pl-5 text-[14px] text-fg-2">
            {TIPS[e.code].map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        ) : null}
        {e ? <p className="mt-4 font-mono text-[11px] uppercase tracking-wider text-fg-3">{e.code}</p> : null}
        {err ? <ErrorNotice error={err} className="mt-4" /> : null}
        <div className="mt-6 flex flex-wrap gap-2">
          <ButtonLink href={`/analyze?action=${session.action_type}`} variant="primary">
            <Upload className="h-4 w-4" aria-hidden /> Upload another clip
          </ButtonLink>
          {(session.original_retained || cancelled || session.status === "uploaded") && (
            <Button onClick={retry} loading={busy === "retry"}>
              {busy !== "retry" ? <RotateCw className="h-4 w-4" aria-hidden /> : null}
              Run again
            </Button>
          )}
          <Button variant="ghost" onClick={remove} loading={busy === "delete"}>
            {busy !== "delete" ? <Trash2 className="h-4 w-4" aria-hidden /> : null}
            Delete
          </Button>
        </div>
      </div>
    </div>
  );
}
