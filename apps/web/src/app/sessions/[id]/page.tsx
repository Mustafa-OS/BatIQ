import type { Metadata } from "next";
import { Suspense } from "react";
import { SessionView } from "@/components/results/SessionView";
import { ResultsSkeleton } from "@/components/results/ResultsView";

export const metadata: Metadata = { title: "Session" };

export default function SessionPage() {
  return (
    <Suspense fallback={<ResultsSkeleton />}>
      <SessionView />
    </Suspense>
  );
}
