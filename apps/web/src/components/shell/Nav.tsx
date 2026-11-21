"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Clapperboard, History, House, ScanLine, Settings } from "lucide-react";
import { cx } from "@/lib/format";

/** Desktop masthead links (Analyse is the button on the right). */
export const NAV = [
  { href: "/clips", label: "Clips" },
  { href: "/history", label: "History" },
  { href: "/methods", label: "Methods" },
] as const;

/** Phone dock: four places, then Analyse as its own block. */
const DOCK = [
  { href: "/", label: "Home", icon: House },
  { href: "/clips", label: "Clips", icon: Clapperboard },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
] as const;

function isActive(pathname: string | null, href: string) {
  if (!pathname) return false;
  if (href === "/") return pathname === "/";
  if (href === "/analyze") return pathname.startsWith("/analyze") || pathname.startsWith("/sessions");
  if (href === "/settings") return pathname.startsWith("/settings") || pathname.startsWith("/methods") || pathname.startsWith("/privacy");
  return pathname.startsWith(href);
}

function DesktopLinks({ pathname }: { pathname: string | null }) {
  return (
    <ul className="flex items-center gap-6">
      {NAV.map(({ href, label }) => {
        const on = isActive(pathname, href) && !(href === "/methods" && pathname?.startsWith("/settings"));
        return (
          <li key={href}>
            <Link
              href={href}
              aria-current={on ? "page" : undefined}
              className={cx(
                "text-[14px] underline decoration-2 underline-offset-[7px] transition-colors",
                on ? "font-semibold text-fg decoration-accent" : "font-medium text-fg-2 decoration-transparent hover:text-fg hover:decoration-line-strong",
              )}
            >
              {label}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

export function DesktopNav() {
  const pathname = usePathname();
  return <DesktopLinks pathname={pathname} />;
}
export function DesktopNavFallback() {
  return <DesktopLinks pathname={null} />;
}

function MobileLinks({ pathname }: { pathname: string | null }) {
  const analysing = isActive(pathname, "/analyze");
  return (
    <div className="flex h-[60px] items-stretch border border-line-strong bg-glass shadow-float backdrop-blur-xl backdrop-saturate-150">
      <ul className="grid flex-1 grid-cols-4">
        {DOCK.map((t) => {
          const on = isActive(pathname, t.href);
          const Icon = t.icon;
          return (
            <li key={t.href}>
              <Link
                href={t.href}
                aria-current={on ? "page" : undefined}
                className={cx(
                  "tab flex h-full flex-col items-center justify-center gap-1 text-[10.5px] transition-colors duration-200",
                  on ? "bg-fg/[0.07] font-semibold text-fg" : "font-medium text-fg-3",
                )}
              >
                <span className="tab-icon flex h-5 items-center justify-center">
                  <Icon className={cx("h-[19px] w-[19px]", on && "text-accent-fg")} strokeWidth={on ? 2.2 : 1.8} aria-hidden />
                </span>
                {t.label}
              </Link>
            </li>
          );
        })}
      </ul>
      <Link
        href="/analyze"
        aria-current={analysing ? "page" : undefined}
        className="tab flex w-[92px] shrink-0 flex-col items-center justify-center gap-1 bg-accent text-[11px] font-semibold text-accent-ink"
      >
        <span className="tab-icon flex h-5 items-center justify-center">
          <ScanLine className="h-[20px] w-[20px]" strokeWidth={2.2} aria-hidden />
        </span>
        Analyse
      </Link>
    </div>
  );
}

export function MobileNav() {
  const pathname = usePathname();
  return <MobileLinks pathname={pathname} />;
}
export function MobileNavFallback() {
  return <MobileLinks pathname={null} />;
}
