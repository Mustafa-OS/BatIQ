"use client";

import { useRef, type ReactNode } from "react";
import { cx } from "@/lib/format";

export interface SegOption<T extends string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
}

/** Radio-group segmented control with roving arrow-key focus. */
export function Segmented<T extends string>({
  options,
  value,
  onChange,
  label,
  size = "md",
  className,
}: {
  options: SegOption<T>[];
  value: T | null | undefined;
  onChange: (v: T) => void;
  label: string;
  size?: "sm" | "md";
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const onKey = (e: React.KeyboardEvent, i: number) => {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const dir = e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 1;
    const enabled = options.map((o, j) => (o.disabled ? -1 : j)).filter((j) => j >= 0);
    const pos = enabled.indexOf(i);
    const next = enabled[(pos + dir + enabled.length) % enabled.length];
    onChange(options[next].value);
    const btn = ref.current?.querySelectorAll<HTMLButtonElement>("[role=radio]")[next];
    btn?.focus();
  };
  return (
    <div ref={ref} role="radiogroup" aria-label={label} className={cx("inline-flex divide-x divide-line-strong border border-line-strong", className)}>
      {options.map((o, i) => {
        const on = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            tabIndex={on || (value == null && i === 0) ? 0 : -1}
            disabled={o.disabled}
            onKeyDown={(e) => onKey(e, i)}
            onClick={() => onChange(o.value)}
            className={cx(
              "inline-flex items-center justify-center gap-1.5 font-medium transition-colors disabled:opacity-40",
              size === "sm" ? "h-7 px-3 text-[12px]" : "h-9 px-3.5 text-[13px]",
              on ? "bg-fg text-bg" : "text-fg-2 hover:bg-fg/[0.05] hover:text-fg",
            )}
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
