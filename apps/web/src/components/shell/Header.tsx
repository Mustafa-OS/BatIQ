import Link from "next/link";
import { Suspense } from "react";
import { ScanLine, Settings } from "lucide-react";
import { ButtonLink } from "@/components/ui/Button";
import { Logo } from "./Logo";
import { DesktopNav, DesktopNavFallback, MobileNav, MobileNavFallback } from "./Nav";
import { ServiceStatus } from "./ServiceStatus";
import { ThemeToggle } from "./ThemeToggle";

/**
 * A masthead: section links on the left, the wordmark centred, tools and the one main
 * action on the right. Phones get the wordmark and the theme switch; the dock does the rest.
 */
export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-glass pt-[env(safe-area-inset-top)] backdrop-blur-xl backdrop-saturate-150">
      <nav aria-label="Primary" className="mx-auto grid h-14 max-w-[1200px] grid-cols-[1fr_auto] items-center gap-4 px-4 sm:px-6 md:h-16 md:grid-cols-[1fr_auto_1fr]">
        <div className="hidden h-full items-center md:flex">
          <Suspense fallback={<DesktopNavFallback />}>
            <DesktopNav />
          </Suspense>
        </div>
        <Link href="/" aria-label="BatIQ home" className="justify-self-start md:justify-self-center">
          <Logo />
        </Link>
        <div className="flex items-center justify-end gap-1">
          <ServiceStatus />
          <ThemeToggle />
          <Link
            href="/settings"
            aria-label="Settings"
            className="press hidden h-9 w-9 items-center justify-center text-fg-2 transition-colors hover:bg-elev-2 hover:text-fg md:inline-flex"
          >
            <Settings className="h-[18px] w-[18px]" aria-hidden />
          </Link>
          <div className="ml-2 hidden md:block">
            <ButtonLink href="/analyze" variant="primary" size="sm">
              <ScanLine aria-hidden /> Analyse a shot
            </ButtonLink>
          </div>
        </div>
      </nav>
    </header>
  );
}

/** Phones: a floating dock above the home indicator, with Analyse as its own block. */
export function MobileDock() {
  return (
    <nav aria-label="Primary" className="fixed inset-x-3 bottom-[calc(env(safe-area-inset-bottom)+10px)] z-40 md:hidden">
      <Suspense fallback={<MobileNavFallback />}>
        <MobileNav />
      </Suspense>
    </nav>
  );
}
