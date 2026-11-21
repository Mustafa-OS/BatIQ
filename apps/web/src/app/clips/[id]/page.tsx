import type { Metadata } from "next";
import { Suspense } from "react";
import { LibraryClipView } from "@/components/clips/LibraryClipView";
import { ResultsSkeleton } from "@/components/results/ResultsView";

export const metadata: Metadata = { title: "Clip" };

export default function LibraryClipPage() {
  return (
    <Suspense fallback={<ResultsSkeleton />}>
      <LibraryClipView />
    </Suspense>
  );
}
