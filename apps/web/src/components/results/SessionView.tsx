"use client";

import { useEffect, useRef } from "react";
import { useParams } from "next/navigation";
import type { SessionOut } from "@batiq/contracts";
import { api, ApiError } from "@/lib/api";
import { invalidate, useApi } from "@/lib/use-api";
import { ButtonLink } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { RequireConsent } from "@/components/shell/RequireConsent";
import { FailedView } from "./FailedView";
import { ProcessingView } from "./ProcessingView";
import { ResultsSkeleton, ResultsView } from "./ResultsView";

export function SessionView() {
  const { id } = useParams<{ id: string }>();
  return (
    <RequireConsent fallback={<ResultsSkeleton />}>
      <SessionLoader id={id} />
    </RequireConsent>
  );
}

const active = (s: SessionOut | undefined) => !!s && (s.status === "queued" || s.status === "processing");

function SessionLoader({ id }: { id: string }) {
  const q = useApi<SessionOut>(`session:${id}`, () => api.session(id), { refreshMs: (s) => (active(s) ? 1000 : 0) });
  const s = q.data;
  const prev = useRef<string | undefined>(undefined);
  useEffect(() => {
    if (prev.current && prev.current !== s?.status) {
      invalidate("sessions");
      invalidate("me");
      if (s?.status === "complete") invalidate(`analysis:${id}`);
    }
    prev.current = s?.status;
  }, [s?.status, id]);

  if (q.error && !s) {
    if (q.error instanceof ApiError && q.error.code === "NOT_FOUND") {
      return (
        <div className="mx-auto max-w-lg py-16 text-center">
          <h1 className="h-page">Session not found</h1>
          <p className="mt-2 text-fg-2">It may have been deleted, or the link is wrong.</p>
          <ButtonLink href="/history" className="mt-6">
            Go to history
          </ButtonLink>
        </div>
      );
    }
    return <ErrorNotice error={q.error} onRetry={() => void q.reload()} />;
  }
  if (!s) return <ResultsSkeleton />;
  const reload = () => void q.reload();
  if (s.status === "complete") return <ResultsView session={s} reloadSession={reload} />;
  if (s.status === "failed" || (s.status === "uploaded" && (s.error || s.job?.status === "cancelled"))) return <FailedView session={s} onChange={reload} />;
  if (s.status === "uploaded") return <FailedView session={{ ...s, error: s.error ?? { code: "NOT_ANALYSED", message: "This clip was uploaded but not analysed yet.", fix: null } }} onChange={reload} />;
  return <ProcessingView session={s} onChange={reload} />;
}
