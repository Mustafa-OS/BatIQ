"use client";

import { BookCheck, FlaskConical } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { Chip } from "@/components/ui/Chip";
import { ErrorNotice } from "@/components/ui/ErrorNotice";
import { Skeleton } from "@/components/ui/Skeleton";
import { ViewSupport } from "@/components/results/MetricCard";
import { Disclosure } from "@/components/ui/Disclosure";

const TOC = [
  ["#x-factor", "X-factor"],
  ["#camera", "Where to film"],
  ["#pipeline", "Pipeline"],
  ["#moments", "Key moments"],
  ["#measurements", "Measurements"],
  ["#confidence", "Confidence"],
  ["#validation", "Validation status"],
  ["#drills", "Drill library"],
  ["#credits", "Research & credits"],
];

export function MethodsView() {
  const defs = useApi("defs:batting", () => api.definitions("batting"));
  const drills = useApi("drills:batting", () => api.drills("batting"));

  return (
    <div className="bq-fade-up grid gap-10 lg:grid-cols-[200px_1fr]">
      <nav aria-label="On this page" className="hidden lg:block">
        <ul className="sticky top-24 space-y-1 text-[13px]">
          {TOC.map(([h, l]) => (
            <li key={h}>
              <a href={h} className="block rounded-lg px-3 py-1.5 text-fg-2 hover:bg-elev-2 hover:text-fg">
                {l}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <article className="min-w-0 max-w-3xl space-y-14">
        <header>
          <p className="label-caps text-fg-3">Methods</p>
          <h1 className="mt-2 h-page">How BatIQ measures, and how far to trust it</h1>
          <p className="mt-4 text-[15px] leading-relaxed text-fg-2">
            Everything here is computed from a single phone video. That makes it convenient and repeatable, and also approximate. Each measurement below says how it is
            calculated, where it is taken, and what limits its accuracy.
          </p>
        </header>

        <section id="x-factor" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">X-factor</h2>
          <p className="text-[14px] leading-relaxed text-fg-2">
            Seen from above, a batter has a line across the hips and a line across the shoulders. <b className="text-fg">X-factor is the angle between them</b>: how far
            the hips have turned toward the bowler ahead of the shoulders. The name comes from golf coaching in the early 1990s, where it described the gap between hip and
            shoulder turn at the top of the backswing.
          </p>
          <XFactorDiagram />
          <p className="text-[14px] leading-relaxed text-fg-2">
            In cricket, Loughborough University filmed 20 male batters, from club players to internationals, hitting for maximum carry against a bowling machine, with an
            18-camera motion-capture system (Peploe and colleagues, <i>Human Movement Science</i>, 2019). The X-factor at the start of the downswing (the top of the backlift)
            was the single measure most closely linked to how fast each batter&apos;s bat was moving, explaining 28% of the differences in maximum bat speed between them.
            Adding how much the front elbow straightened and the wrists uncocked in the downswing raised that to 78%. Their batters averaged a peak X-factor of about 25°,
            far less than in golf.
          </p>
          <div className="rounded-none border border-line bg-sunken p-4 text-[13px] leading-relaxed text-fg-2">
            <p className="font-semibold text-fg">What it isn&apos;t</p>
            <ul className="mt-2 list-disc space-y-1 pl-4">
              <li>
                <b className="text-fg">Not a power score.</b> The link was found between different batters in a lab. Nobody has shown that changing one batter&apos;s
                separation adds bat speed or distance, so BatIQ never grades it or sets a target.
              </li>
              <li>
                <b className="text-fg">No value is ideal.</b> University and international batters showed no clear difference in it, and female batters used a different
                pattern (McErlain-Naylor and colleagues, 2021). Reference values appear on each card as context only.
              </li>
              <li>
                <b className="text-fg">Not the lab number.</b> The lab measured the pelvis and upper thorax with markers at 250 frames a second. BatIQ estimates hips and
                shoulders from one phone video, which reads differently.
              </li>
            </ul>
          </div>
          <p className="text-[14px] leading-relaxed text-fg-2">
            BatIQ reports three readings from the same angle: X-factor at the top of the backlift, the peak X-factor between the top and impact, and how much of the peak
            had unwound by impact. Each is read from how wide the hips and shoulders look in the picture. That is most precise filmed down the pitch, where they start
            out pointing at the lens, and it is calibrated on the frame where the batter turns square to the camera. The pose model&apos;s 3D estimate of the same angle
            is kept as a cross-check: when it disagrees, the value&apos;s confidence goes down.
          </p>
        </section>

        <section id="camera" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Where to film</h2>
          <p className="text-[14px] leading-relaxed text-fg-2">
            <b className="text-fg">Behind the bowler&apos;s end, on the line of the pitch, at about hip height.</b> From there the hips and shoulders turn across the picture,
            so their widths show the turn and the 3D estimate can be checked. Up to about 30° off that line still works, with lower confidence.
          </p>
          <p className="text-[14px] leading-relaxed text-fg-2">
            <b className="text-fg">Square-on never gives an X-factor.</b> Level with the batter, the hips and shoulders turn toward and away from the lens; the picture
            can&apos;t check the turn and a single camera&apos;s depth guess isn&apos;t good enough on its own, so BatIQ says so rather than guess.
          </p>
          <p className="text-[14px] leading-relaxed text-fg-2">
            Film at 60 fps or more. The downswing lasts about a fifth of a second, so at lower frame rates the top of the backlift can fall between frames.
          </p>
        </section>

        <section id="pipeline" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Pipeline</h2>
          <ol className="list-decimal space-y-2 pl-5 text-[14px] leading-relaxed text-fg-2">
            <li>
              <b className="text-fg">Normalise.</b> ffmpeg makes an H.264 playback copy at the clip&apos;s native frame rate, applies phone rotation, and strips audio and
              location metadata. The original is deleted unless you choose to keep it.
            </li>
            <li>
              <b className="text-fg">Track.</b> MediaPipe Pose Landmarker (heavy) finds 33 landmarks per frame in video mode, with a metric 3D estimate centred on the hips.
              When several people are visible (an umpire, a keeper, the bowler) the batter is chosen by size, position and how they move, and the choice carries a confidence.
              A small batter is read from zoomed sections of each frame.
            </li>
            <li>
              <b className="text-fg">Clean.</b> Left/right swaps are repaired with a Viterbi pass over limb-length consistency, small gaps are bridged, and landmarks are
              smoothed with a time-aware Gaussian local-linear filter weighted by visibility. Sizes are normalised by the athlete&apos;s per-frame body height (BH).
              Background feature tracking compensates for slight camera movement.
            </li>
            <li>
              <b className="text-fg">Find key moments,</b> then <b className="text-fg">measure</b> at those moments and attach a confidence to every value.
            </li>
            <li>
              <b className="text-fg">Coach.</b> A rule-based coach always runs; an optional AI coach (Grok or Claude) receives only the computed numbers and must return
              schema-valid JSON whose numbers match the measurements, with drills from the approved library and no diagnostic language, or it is rejected.
            </li>
          </ol>
        </section>

        <section id="moments" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Key moments</h2>
          <p className="max-w-3xl text-[14px] leading-relaxed text-fg-2">
            The bat and ball aren&apos;t tracked, so the hands carry the swing. The swing is the fastest the two hands move while they&apos;re together on the handle;
            running between the wickets moves them apart. The <b className="text-fg">top of the backlift</b> is the hands&apos; highest point before that, at the turn from
            lifting the bat to bringing it down. <b className="text-fg">Front foot down</b> is when the front foot&apos;s stride lands. <b className="text-fg">Impact</b> is{" "}
            <i>estimated</i>: the hands&apos; lowest point just after their speed peak, where a drive meets the ball. The follow-through runs until the hands slow down.
          </p>
          <p className="text-[13px] text-fg-3">
            At 30 fps an event can be off by a frame (≈33 ms). You can move the top of the backlift, front foot down and impact on the results page; the measurements
            recompute and the automatic value is kept for reference.
          </p>
        </section>

        <section id="measurements" className="scroll-mt-24 space-y-4">
          <h2 className="h-section">Measurements</h2>
          <p className="max-w-3xl text-[14px] leading-relaxed text-fg-2">
            Three readings, all of the X-factor: at the top of the backlift (the headline), its peak as the bat comes down, and how much of it is released by impact. Each one
            lists the camera angles it works with and the research it draws on.
          </p>
          {defs.error ? <ErrorNotice error={defs.error} onRetry={() => void defs.reload()} /> : null}
          {!defs.data && !defs.error ? <Skeleton className="h-64" /> : null}
          <div className="space-y-3">
            {(defs.data ?? []).map((d) => (
              <article key={d.key} id={`def-${d.key}`} className="rounded-2xl border border-line bg-elev p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="text-[16px] font-semibold">{d.label}</h3>
                    <p className="mt-0.5 text-[13px] italic text-fg-2">“{d.coaching_question}”</p>
                  </div>
                  <div className="flex min-w-0 max-w-full flex-wrap gap-1.5">
                    <Chip tone="outline">{d.method_label ?? d.method}</Chip>
                    <Chip>
                      <span className="font-mono">{d.method_version}</span>
                    </Chip>
                  </div>
                </div>
                <p className="mt-3 text-[14px] leading-relaxed text-fg">{d.what_it_means}</p>
                <dl className="mt-3 grid gap-x-6 gap-y-2 text-[13px] sm:grid-cols-2">
                  <div>
                    <dt className="text-fg-3">Measured at</dt>
                    <dd className="text-fg-2">{d.phase_or_window}</dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="mb-1 text-fg-3">Camera angles</dt>
                    <dd>
                      <ViewSupport views={d.views} />
                    </dd>
                  </div>
                  <div>
                    <dt className="text-fg-3">Unit · convention</dt>
                    <dd className="text-fg-2">
                      {d.unit} · {d.convention}
                    </dd>
                  </div>
                </dl>
                <Disclosure summary="How it's measured, limitations & references" className="mt-3">
                  <div className="space-y-3 text-[13px] leading-relaxed text-fg-2">
                    <p>{d.how_measured}</p>
                    <p className="rounded-lg bg-sunken px-3 py-2 font-mono text-[12px]">{d.formula}</p>
                    <p className="text-fg-3">
                      Shown as unavailable below {Math.round(d.confidence_floor * 100)}% confidence; capped at {Math.round(d.confidence_cap * 100)}% because of the method.
                    </p>
                    <ul className="list-disc space-y-1 pl-5">
                      {d.limitations.map((l) => (
                        <li key={l}>{l}</li>
                      ))}
                    </ul>
                    {d.references.length ? (
                      <div>
                        <p className="label-caps text-fg-3">References</p>
                        <ul className="mt-1 space-y-0.5 text-[12px] text-fg-3">
                          {d.references.map((r) => (
                            <li key={r}>{r}</li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                </Disclosure>
              </article>
            ))}
          </div>
        </section>

        <section id="confidence" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Confidence</h2>
          <p className="text-[14px] leading-relaxed text-fg-2">
            Each value&apos;s confidence is the product of independent factors, capped by what the method can achieve from 2D video:
          </p>
          <p className="bg-sunken px-4 py-3 font-mono text-[12px] text-fg-2">confidence = min(cap, visibility × view × frame-rate × event timing × stability × …)</p>
          <ul className="grid gap-2 text-[13px] text-fg-2 sm:grid-cols-2">
            <li><b className="text-fg">Visibility:</b> how clearly the landmarks involved were seen around that moment.</li>
            <li><b className="text-fg">View:</b> for X-factor, down the pitch scores highest, angled lower and square-on not at all. Knee, base and head work from any angle.</li>
            <li><b className="text-fg">3D model check:</b> for X-factor, how closely the pose model&apos;s 3D turn agrees with the turn read from the picture. It lowers confidence; it never withholds.</li>
            <li><b className="text-fg">Turn direction and width calibration:</b> for X-factor, whether the picture shows which way the hips and shoulders turned, and whether the frame where they look widest was found.</li>
            <li><b className="text-fg">Frame rate:</b> fewer frames per second means coarser timing.</li>
            <li><b className="text-fg">Event timing:</b> how certain the key moment itself is.</li>
            <li><b className="text-fg">Stability:</b> jitter plus how fast the value changes near the moment (a value that moves 3° per frame is sensitive to a one-frame timing error).</li>
            <li><b className="text-fg">Depth consistency:</b> for measures that use the model&apos;s depth estimate (not the X-factor), whether that depth agrees with the image.</li>
          </ul>
          <p className="text-[13px] text-fg-3">Values between the floor and floor + 15% are labelled low confidence (shown with ≈). Below the floor they are not shown at all — with the reason.</p>
        </section>

        <section id="validation" className="scroll-mt-24 space-y-3">
          <h2 className="h-section flex items-center gap-2">
            <FlaskConical className="h-5 w-5 text-fg-3" aria-hidden /> Validation status
          </h2>
          <p className="text-[14px] leading-relaxed text-fg-2">
            The analysis is tested against a <b className="text-fg">synthetic batter with known answers</b>: a 3D swing with a set X-factor, filmed by virtual cameras all
            round the pitch for right- and left-handers, at 30–240 fps, with noise, glitches, a hidden front foot, a mirrored depth estimate, slow-motion exports and other
            people in frame. There, X-factor lands within 3° of the truth from behind the bowler or the batter, and square-on
            never reports one.
          </p>
          <p className="text-[14px] leading-relaxed text-fg-2">
            Real match and net clips are used to check robustness: whether the swing is found, the batter is picked out from the umpire and keeper, and uncertain values
            are withheld. The measurements have <b className="text-fg">not yet been validated against motion capture or expert-labelled real footage</b>. On real video the
            pose model&apos;s depth can be well out, which is why the X-factor is read from the picture and the 3D estimate is only a check; treat values as estimates and
            compare your own clips filmed the same way.
          </p>
        </section>

        <section id="drills" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Drill library</h2>
          <p className="text-[14px] text-fg-2">The coach can only recommend drills from this list. Every drill is marked pending expert review until a qualified coach signs it off.</p>
          {drills.error ? <ErrorNotice error={drills.error} compact /> : null}
          <div className="grid gap-3 sm:grid-cols-2">
            {(drills.data ?? []).map((d) => (
              <div key={d.id} className="rounded-2xl border border-line bg-elev p-4">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-[14px] font-semibold">{d.name}</p>
                  {d.review_status === "pending_expert_review" ? <Chip tone="note">Pending review</Chip> : <Chip icon={<BookCheck aria-hidden />}>Reviewed</Chip>}
                </div>
                <p className="mt-1 text-[13px] leading-relaxed text-fg-2">{d.purpose}</p>
                <p className="mt-2 text-[12px] text-fg-3">{d.dosage}</p>
              </div>
            ))}
          </div>
        </section>
        <section id="credits" className="scroll-mt-24 space-y-3">
          <h2 className="h-section">Research &amp; credits</h2>
          <p className="text-[14px] leading-relaxed text-fg-2">
            The idea for a power-hitting coach built on X-factor came from Dr Mian Muhammad Awais (Lahore University of Management Sciences). The measurement methods,
            and any mistakes in them, are BatIQ&apos;s own.
          </p>
          <ul className="space-y-1.5 text-[13px] leading-relaxed text-fg-2">
            <li>
              Peploe C, McErlain-Naylor SA, Harland AR, King MA (2019). Relationships between technique and bat speed, post-impact ball speed, and carry distance during a
              range hitting task in cricket. <i>Human Movement Science</i> 63, 34–44.
            </li>
            <li>
              McErlain-Naylor SA, Peploe C, Grimley J, Deshpande Y, Felton PJ, King MA (2021). Comparing power hitting kinematics between skilled male and female cricket
              batters. <i>Journal of Sports Sciences</i> 39(21), 2393–2400.
            </li>
            <li>Alway P, Felton P, Brooke-Wavell K, Peirce N, King M (2022). Batting kinematics of elite women against fast and spin bowling. ISBS Proceedings Archive 40(1).</li>
          </ul>
          <p className="text-[12px] text-fg-3">The full research notes are in the project&apos;s docs/research/x-factor.md.</p>
        </section>
      </article>
    </div>
  );
}

/** Top-down hips and shoulders: the angle between the two lines is the X-factor. */
function XFactorDiagram() {
  return (
    <figure className="rounded-none border border-line bg-elev p-4">
      <svg viewBox="0 0 320 150" className="mx-auto h-auto w-full max-w-md" role="img" aria-label="Seen from above: the shoulders line stays close to the line of the pitch while the hips line has turned further, opening toward the bowler. The angle between them is the X-factor.">
        <text x="306" y="18" textAnchor="end" className="fill-fg-3 text-[10px]">
          bowler →
        </text>
        <line x1="20" y1="75" x2="300" y2="75" stroke="var(--line-strong)" strokeDasharray="2 4" />
        <text x="22" y="68" className="fill-fg-3 text-[9px]">
          line of the pitch
        </text>
        {/* shoulders: still close to side-on (along the pitch) */}
        <line x1="100" y1="80" x2="220" y2="70" stroke="var(--series-2)" strokeWidth="3" strokeLinecap="round" />
        {/* hips: turned about 30° further, opening toward the bowler */}
        <line x1="108" y1="105" x2="212" y2="45" stroke="var(--series-1)" strokeWidth="3" strokeLinecap="round" />
        <circle cx="160" cy="75" r="3" fill="var(--fg-2)" />
        <path d="M 199.8 71.5 A 40 40 0 0 0 194.6 55" fill="none" stroke="var(--fg)" strokeWidth="1.5" />
        <text x="228" y="62" className="fill-fg text-[11px] font-semibold">
          X-factor
        </text>
        <text x="96" y="94" textAnchor="end" className="fill-fg-2 text-[10px]">
          shoulders
        </text>
        <text x="104" y="118" textAnchor="end" className="fill-fg-2 text-[10px]">
          hips
        </text>
      </svg>
      <figcaption className="mt-2 text-center text-[12px] text-fg-3">From above: the hips have turned toward the bowler ahead of the shoulders.</figcaption>
    </figure>
  );
}
