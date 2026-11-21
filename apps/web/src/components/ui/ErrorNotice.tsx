"use client";

import { AlertCircle, RotateCw } from "lucide-react";
import { ApiError } from "@/lib/api";
import { Button } from "./Button";
import { cx } from "@/lib/format";

export function errorParts(err: unknown): { code: string; message: string; fix: string | null } {
  if (err instanceof ApiError) return { code: err.code, message: err.message, fix: err.fix };
  if (err instanceof Error) return { code: "ERROR", message: err.message, fix: null };
  return { code: "ERROR", message: "Something went wrong.", fix: null };
}

export function ErrorNotice({ error, onRetry, className, compact }: { error: unknown; onRetry?: () => void; className?: string; compact?: boolean }) {
  const { code, message, fix } = errorParts(error);
  return (
    <div role="alert" className={cx("flex gap-3 rounded-xl border border-danger/30 bg-danger-soft p-4 text-sm", className)}>
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="font-medium text-fg">{message}</p>
        {fix && !compact ? <p className="mt-1 text-fg-2">{fix}</p> : null}
        <p className="mt-1.5 font-mono text-[11px] uppercase tracking-wider text-fg-3">{code}</p>
      </div>
      {onRetry ? (
        <Button size="sm" variant="secondary" onClick={onRetry} className="self-start">
          <RotateCw className="h-3.5 w-3.5" aria-hidden />
          Retry
        </Button>
      ) : null}
    </div>
  );
}
