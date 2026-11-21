import Link from "next/link";
import type { ComponentProps, ReactNode } from "react";
import { cx } from "@/lib/format";

type Variant = "primary" | "secondary" | "ghost" | "danger" | "stage" | "ink";
type Size = "sm" | "md" | "lg" | "icon";

const base =
  "press inline-flex select-none items-center justify-center gap-2 whitespace-nowrap rounded-none font-medium tracking-[-0.005em] transition-[background-color,color,border-color,box-shadow,transform,opacity] duration-150 ease-out disabled:opacity-45 [&_svg]:shrink-0";
const variants: Record<Variant, string> = {
  primary: "bg-accent font-semibold text-accent-ink hover:bg-[color-mix(in_oklab,var(--accent)_88%,black)]",
  secondary: "border border-fg/70 bg-transparent text-fg hover:border-fg hover:bg-fg/[0.05]",
  ghost: "text-fg-2 hover:bg-elev-2 hover:text-fg",
  danger: "border border-danger/40 bg-danger-soft text-danger hover:bg-danger/15",
  ink: "bg-fg font-semibold text-bg hover:bg-[color-mix(in_oklab,var(--fg)_86%,var(--bg))]",
  stage: "bg-white/10 text-stage-fg backdrop-blur hover:bg-white/20",
};
const sizes: Record<Size, string> = {
  sm: "h-8 px-3 text-[13px] [&_svg]:h-3.5 [&_svg]:w-3.5",
  md: "h-9 px-4 text-[14px] [&_svg]:h-4 [&_svg]:w-4",
  lg: "h-12 px-6 text-[15px] [&_svg]:h-4 [&_svg]:w-4",
  icon: "h-9 w-9 text-sm",
};

export function buttonClass(variant: Variant = "secondary", size: Size = "md", extra?: string) {
  return cx(base, variants[variant], sizes[size], extra);
}

export function Button({
  variant = "secondary",
  size = "md",
  className,
  loading,
  children,
  ...rest
}: ComponentProps<"button"> & { variant?: Variant; size?: Size; loading?: boolean }) {
  return (
    <button type="button" className={buttonClass(variant, size, className)} aria-busy={loading || undefined} {...rest}>
      {loading ? <Spinner /> : null}
      {children}
    </button>
  );
}

export function ButtonLink({
  variant = "secondary",
  size = "md",
  className,
  children,
  ...rest
}: ComponentProps<typeof Link> & { variant?: Variant; size?: Size; children: ReactNode }) {
  return (
    <Link className={buttonClass(variant, size, className)} {...rest}>
      {children}
    </Link>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <svg className={cx("h-4 w-4 animate-spin", className)} viewBox="0 0 24 24" fill="none" aria-hidden>
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}
