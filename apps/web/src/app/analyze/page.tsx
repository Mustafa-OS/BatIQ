import type { Metadata } from "next";
import { Suspense } from "react";
import { AnalyzeFallback, AnalyzeWizard } from "@/components/analyze/AnalyzeWizard";

export const metadata: Metadata = { title: "Analyze a clip" };

export default function AnalyzePage() {
  return (
    <Suspense fallback={<AnalyzeFallback />}>
      <AnalyzeWizard />
    </Suspense>
  );
}
