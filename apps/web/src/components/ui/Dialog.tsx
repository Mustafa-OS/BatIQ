"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { X } from "lucide-react";

/** Native <dialog> modal: focus trap, Esc to close and inert background come from the platform. */
export function Dialog({
  open,
  onClose,
  title,
  children,
  footer,
  wide,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  footer?: ReactNode;
  wide?: boolean | "xl";
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
      aria-labelledby="bq-dialog-title"
      className={`bq-dialog m-auto w-[calc(100%-2rem)] ${wide === "xl" ? "max-w-5xl" : wide ? "max-w-2xl" : "max-w-md"} rounded-2xl border border-line-strong bg-elev p-0 text-fg shadow-2xl`}
    >
      {open ? (
        <div className="flex max-h-[88dvh] flex-col sm:max-h-[90vh]">
          <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-4">
            <h2 id="bq-dialog-title" className="text-base font-semibold">
              {title}
            </h2>
            <button type="button" onClick={onClose} className="press rounded-md p-1.5 text-fg-3 hover:bg-elev-2 hover:text-fg" aria-label="Close">
              <X className="h-4 w-4" />
            </button>
          </div>
          <div className="overflow-y-auto overscroll-contain px-5 py-4 text-sm leading-relaxed text-fg-2">{children}</div>
          {footer ? <div className="flex flex-wrap justify-end gap-2 border-t border-line px-5 py-3">{footer}</div> : null}
        </div>
      ) : null}
    </dialog>
  );
}
