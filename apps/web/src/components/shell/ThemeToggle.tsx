"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { useSyncExternalStore } from "react";
import { THEME_KEY as KEY } from "@/lib/theme";

type Theme = "system" | "light" | "dark";

function read(): Theme {
  const t = document.documentElement.dataset.theme;
  return t === "light" || t === "dark" ? t : "system";
}
function subscribe(cb: () => void) {
  window.addEventListener("bq-theme", cb);
  return () => window.removeEventListener("bq-theme", cb);
}
function apply(t: Theme) {
  const el = document.documentElement;
  if (t === "system") delete el.dataset.theme;
  else el.dataset.theme = t;
  try {
    if (t === "system") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, t);
  } catch {
    /* storage unavailable: theme still applies for this page view */
  }
  window.dispatchEvent(new Event("bq-theme"));
}


export function ThemeToggle() {
  const theme = useSyncExternalStore(subscribe, read, () => "system" as Theme);
  const next: Theme = theme === "system" ? "dark" : theme === "dark" ? "light" : "system";
  const Icon = theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;
  const label = theme === "system" ? "Theme: match system" : theme === "dark" ? "Theme: dark" : "Theme: light";
  return (
    <button
      type="button"
      onClick={() => apply(next)}
      className="press inline-flex h-9 w-9 items-center justify-center text-fg-2 transition-colors hover:bg-elev-2 hover:text-fg"
      aria-label={`${label}. Switch to ${next}.`}
      title={label}
    >
      <Icon className="h-[18px] w-[18px]" aria-hidden />
    </button>
  );
}
