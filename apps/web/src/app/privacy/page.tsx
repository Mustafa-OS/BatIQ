import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Privacy notice" };

const SECTIONS: [string, string[]][] = [
  [
    "What BatIQ collects",
    [
      "The video clip you upload, the section you trim, and an optional self-report of the camera position.",
      "Optional profile details you choose to give: batting hand, experience level and goals.",
      "Results computed from the clip: body landmarks, key-moment times, measurements, quality flags, your corrections and coaching notes.",
    ],
  ],
  [
    "How it is processed",
    [
      "Everything runs in the BatIQ service on this machine. Video is not sent to any third party.",
      "A playback copy is made with audio and location metadata removed. The original upload is then deleted, unless you turn on “Keep original uploads”.",
      "Media is served through signed links that expire after 15 minutes.",
    ],
  ],
  [
    "AI coaching (optional, off by default)",
    [
      "If you enable it and the server has an AI provider configured (xAI Grok or Anthropic Claude), BatIQ sends only computed measurements (with their definitions, confidence and research context), quality flags, the camera view, the key-moment times, your batting hand, experience level and goals.",
      "It never sends video, images, landmarks, names, file names, dates or identifiers.",
      "AI responses are validated against the measurements and a safety rule set before being shown; otherwise rule-based coaching is used.",
    ],
  ],
  [
    "Not a medical device",
    [
      "BatIQ provides approximate 2D movement estimates for coaching. It does not diagnose injury, predict injury risk or replace a qualified clinician or coach.",
    ],
  ],
  [
    "Your controls",
    [
      "Delete any session from its results page, or everything from Settings → Privacy & storage. Deletion removes video, landmarks, measurements, corrections and coaching notes together.",
      "Only upload footage of yourself, or of people who have agreed (a parent or guardian for anyone under 18).",
    ],
  ],
];

export default function PrivacyPage() {
  return (
    <article className="mx-auto max-w-2xl">
      <p className="label-caps text-fg-3">Notice version 2026-11-01</p>
      <h1 className="mt-2 h-page">Privacy notice</h1>
      <p className="mt-3 text-[15px] leading-relaxed text-fg-2">Plain-language summary of what happens to your footage and data in this BatIQ installation.</p>
      <div className="mt-8 space-y-8">
        {SECTIONS.map(([h, items]) => (
          <section key={h}>
            <h2 className="text-lg font-semibold">{h}</h2>
            <ul className="mt-2 list-disc space-y-2 pl-5 text-[14px] leading-relaxed text-fg-2">
              {items.map((i) => (
                <li key={i}>{i}</li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <p className="mt-10 text-[14px]">
        <Link href="/analyze" className="font-medium text-fg underline decoration-line-strong underline-offset-4 hover:decoration-fg">
          Back to BatIQ
        </Link>
      </p>
    </article>
  );
}
