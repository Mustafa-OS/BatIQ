"use client";

import { cx } from "@/lib/format";

export function Switch({
  checked,
  onChange,
  label,
  description,
  disabled,
  id,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  label: string;
  description?: string;
  disabled?: boolean;
  id: string;
}) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <label htmlFor={id} className="text-sm font-medium text-fg">
          {label}
        </label>
        {description ? (
          <p id={`${id}-desc`} className="mt-0.5 text-[13px] leading-relaxed text-fg-2">
            {description}
          </p>
        ) : null}
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-describedby={description ? `${id}-desc` : undefined}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={cx(
          "relative mt-0.5 inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors",
          checked ? "border-transparent bg-accent" : "border-line-strong bg-elev-2",
        )}
      >
        <span
          className={cx(
            "inline-block h-[18px] w-[18px] rounded-full shadow transition-transform",
            checked ? "translate-x-[22px] bg-accent-ink" : "translate-x-[3px] bg-fg-3",
          )}
        />
      </button>
    </div>
  );
}
