"use client";

import { useParams } from "next/navigation";
import { useApi } from "@/lib/use-api";
import { ClipNotFound, loadLibraryClip } from "@/lib/showcase";
import { ButtonLink } from "@/components/ui/Button";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { ResultsSkeleton, ResultsView } from "@/components/results/ResultsView";

/** A library clip opens the same results page as your own analysis, read-only. */
export function LibraryClipView() {
  const { id } = useParams<{ id: string }>();
  const q = useApi(`library:${id}`, () => loadLibraryClip(id));
  if (q.error && !q.data) {
    if (q.error instanceof ClipNotFound) {
      return (
        <div className="mx-auto max-w-lg py-16 text-center">
          <h1 className="h-page">Clip not found</h1>
          <p className="mt-2 text-fg-2">It may have been removed from the library, or the link is wrong.</p>
          <ButtonLink href="/clips" className="mt-6">
            Go to the clip library
          </ButtonLink>
        </div>
      );
    }
    return <ErrorNotice error={q.error} onRetry={() => void q.reload()} />;
  }
  if (!q.data) return <ResultsSkeleton />;
  return <ResultsView library={q.data} />;
}
