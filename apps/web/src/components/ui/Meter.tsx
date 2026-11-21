import { cx } from "@/lib/format";

/** Thin single-hue meter (confidence, quality). The track is a lighter step of the same hue. */
export function Meter({ value, label, className, size = "md" }: { value: number; label: string; className?: string; size?: "sm" | "md" }) {
  const v = Math.max(0, Math.min(1, value));
  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(v * 100)}
      className={cx("relative w-full overflow-hidden bg-[var(--series-1-wash)]", size === "sm" ? "h-1" : "h-1.5", className)}
    >
      <div className="bq-meter-fill absolute inset-y-0 left-0 bg-[var(--series-1)]" style={{ width: `${v * 100}%` }} />
    </div>
  );
}
