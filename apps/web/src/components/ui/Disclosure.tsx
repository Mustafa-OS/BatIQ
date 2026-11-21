import type { ReactNode } from "react";
import { ChevronDown } from "lucide-react";
import { cx } from "@/lib/format";

/** <details>-based disclosure: keyboard and screen-reader support for free. */
export function Disclosure({ summary, children, className, defaultOpen }: { summary: ReactNode; children: ReactNode; className?: string; defaultOpen?: boolean }) {
  return (
    <details className={cx("group", className)} open={defaultOpen}>
      <summary className="flex list-none items-center gap-1.5 text-[13px] font-medium text-fg-2 hover:text-fg [&::-webkit-details-marker]:hidden">
        <ChevronDown className="h-3.5 w-3.5 -rotate-90 transition-transform group-open:rotate-0" aria-hidden />
        {summary}
      </summary>
      <div className="pt-2">{children}</div>
    </details>
  );
}
