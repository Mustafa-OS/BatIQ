import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg py-20 text-center">
      <p className="label-caps text-fg-3">404</p>
      <h1 className="mt-2 h-page">Nothing at this crease</h1>
      <p className="mt-2 text-fg-2">The page you were looking for doesn&apos;t exist.</p>
      <Link href="/" className="mt-6 press inline-flex h-10 items-center rounded-lg bg-accent px-5 text-sm font-medium text-accent-ink">
        Go home
      </Link>
    </div>
  );
}
