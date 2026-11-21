import type { ReactNode } from "react";
import { cx } from "@/lib/format";

export type Tone = "neutral" | "accent" | "note" | "info" | "danger" | "outline" | "coil";

const tones: Record<Tone, string> = {
  neutral: "bg-elev-2 text-fg-2",
  coil: "bg-coil-soft text-coil",
  accent: "bg-accent-soft text-accent-fg",
  note: "bg-note-soft text-note",
  info: "bg-info-soft text-info",
  danger: "bg-danger-soft text-danger",
  outline: "border border-line-strong text-fg-2",
};

export function Chip({ tone = "neutral", icon, children, className, title }: { tone?: Tone; icon?: ReactNode; children: ReactNode; className?: string; title?: string }) {
  return (
    <span
      title={title}
      className={cx("inline-flex h-[22px] max-w-full items-center gap-1.5 truncate whitespace-nowrap px-1.5 text-[12px] font-medium leading-none [&_svg]:h-3.5 [&_svg]:w-3.5", tones[tone], className)}
    >
      {icon}
      {children}
    </span>
  );
}
