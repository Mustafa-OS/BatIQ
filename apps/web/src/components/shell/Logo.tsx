import { cx } from "@/lib/format";

/**
 * The coil, seen from above: the shoulders line (ink), the hips line turned further
 * (vermilion) and the wedge between them, which is the X-factor.
 */
export function CoilMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={cx("h-6 w-6", className)} aria-hidden>
      <circle cx="12" cy="12" r="11.25" fill="none" stroke="currentColor" strokeOpacity="0.28" strokeWidth="1" />
      <path d="M12 12 L20.91 10.75 A9 9 0 0 1 20.09 15.94 Z" fill="var(--hips)" fillOpacity="0.32" />
      <line x1="3.01" y1="7.62" x2="20.99" y2="16.38" stroke="var(--hips)" strokeWidth="2" />
      <line x1="2.1" y1="13.39" x2="21.9" y2="10.61" stroke="currentColor" strokeWidth="2" />
      <circle cx="12" cy="12" r="1.6" fill="var(--bg)" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cx("inline-flex items-center gap-2 text-fg", className)}>
      <CoilMark className="h-[22px] w-[22px]" />
      <span className="font-display text-[22px] font-semibold leading-none tracking-[-0.025em]">BatIQ</span>
    </span>
  );
}
