import type { ComponentProps, ReactNode } from "react";
import { cx } from "@/lib/format";

export function Card({ className, children, ...rest }: ComponentProps<"section">) {
  return (
    <section className={cx("border border-line bg-elev", className)} {...rest}>
      {children}
    </section>
  );
}

export function CardHeader({ title, eyebrow, actions, id, description }: { title: ReactNode; eyebrow?: ReactNode; actions?: ReactNode; id?: string; description?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-3 px-5 pt-5 sm:px-6">
      <div className="min-w-0">
        {eyebrow ? <p className="label-caps mb-1.5 text-fg-3">{eyebrow}</p> : null}
        <h2 id={id} className="font-display text-[21px] leading-tight text-fg">
          {title}
        </h2>
        {description ? <p className="mt-1 max-w-prose text-sm text-fg-2">{description}</p> : null}
      </div>
      {actions ? <div className="flex shrink-0 items-center gap-2">{actions}</div> : null}
    </header>
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return <p className={cx("label-caps text-fg-3", className)}>{children}</p>;
}
