"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cx } from "@/lib/format";

export function ServiceStatus() {
  const { data, error } = useApi("health", api.health, { refreshMs: 30000 });
  const online = !!data && !error;
  const degraded = data?.status === "degraded";
  const label = error ? "Service offline" : !data ? "Connecting…" : degraded ? "Service degraded" : "Service online";
  const provider = data?.feedback_provider;
  return (
    <Link
      href="/settings#service"
      className="hidden items-center gap-2 px-2.5 py-1.5 text-[12px] text-fg-3 transition-colors hover:bg-elev-2 hover:text-fg-2 sm:inline-flex"
      title={provider ? `${label} · coaching: ${provider}` : label}
    >
      <span
        aria-hidden
        className={cx("h-2 w-2 rounded-full", error ? "bg-danger" : !data ? "bg-fg-3 bq-pulse" : degraded ? "bg-note" : "bg-accent-fg")}
      />
      <span className="hidden lg:inline">{label}</span>
      <span className="sr-only lg:hidden">{label}</span>
      {online && provider ? <span className="hidden lg:inline">· {provider === "deterministic" ? "rule-based coach" : provider}</span> : null}
    </Link>
  );
}
