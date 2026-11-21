import { cx } from "@/lib/format";

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cx("bq-pulse rounded-lg bg-elev-2", className)} />;
}
