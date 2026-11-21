"use client";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="mx-auto max-w-lg py-20 text-center">
      <h1 className="h-page">Something went wrong</h1>
      <p className="mt-2 text-fg-2">{error.message || "An unexpected error occurred."}</p>
      <button type="button" onClick={reset} className="mt-6 press inline-flex h-10 items-center rounded-lg bg-accent px-5 text-sm font-medium text-accent-ink">
        Try again
      </button>
    </div>
  );
}
