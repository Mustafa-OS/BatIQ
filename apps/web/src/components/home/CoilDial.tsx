import { cx } from "@/lib/format";

/**
 * The coil seen from above, as an instrument: a protractor ring around the batter, the line of
 * the pitch running up to the bowler, the shoulders line (ultramarine), the hips line (vermilion)
 * and the wedge between them, which is the X-factor. It is a diagram: it explains the idea. The
 * one exception is the home hero, which draws the gap at its clip's measured X-factor and says so. Angles are degrees from the line of the pitch, clockwise
 * (0 = side-on, 90 = square to the bowler).
 */
export type CoilPose = { shoulders: number; hips: number };

export const COIL_POSES = {
  /** side-on, hips and shoulders lined up along the pitch */
  stance: { shoulders: 4, hips: 6 },
  /** top of the backlift: the hips have opened toward the bowler, the shoulders stay closed */
  top: { shoulders: -7, hips: 27 },
  /** coming down to impact: the hips lead, the shoulders follow, the gap closes */
  release: { shoulders: 52, hips: 66 },
} satisfies Record<string, CoilPose>;

const C = 100;
const rad = (d: number) => (d * Math.PI) / 180;
/** a point at angle a (degrees from straight up, clockwise) and radius r */
/** rounded, so the server and the browser print identical coordinates */
const at = (a: number, r: number) => [Math.round((C + r * Math.sin(rad(a))) * 100) / 100, Math.round((C - r * Math.cos(rad(a))) * 100) / 100] as const;

function wedge(a: number, b: number, r: number) {
  const [lo, hi] = a < b ? [a, b] : [b, a];
  if (hi - lo < 1.5) return "";
  const [x1, y1] = at(lo, r);
  const [x2, y2] = at(hi, r);
  return `M${C} ${C} L${x1.toFixed(2)} ${y1.toFixed(2)} A${r} ${r} 0 0 1 ${x2.toFixed(2)} ${y2.toFixed(2)} Z`;
}

const TICKS = Array.from({ length: 72 }, (_, i) => i * 5);

export function CoilDial({
  pose,
  labels = true,
  className,
  tone = "page",
}: {
  pose: CoilPose;
  labels?: boolean;
  className?: string;
  /** "page" draws in the theme's ink; "stage" in light lines for a dark band */
  tone?: "page" | "stage";
}) {
  const ink = tone === "stage" ? "var(--stage-fg)" : "var(--fg)";
  const hips = tone === "stage" ? "var(--coil-bright)" : "var(--hips)";
  const shoulders = tone === "stage" ? "var(--trace)" : "var(--shoulders)";
  const { shoulders: s, hips: h } = pose;
  return (
    <svg
      viewBox="0 0 200 200"
      className={cx("h-auto w-full overflow-visible", className)}
      role="img"
      aria-label="Diagram, seen from above: the shoulders line and the hips line through the batter, with the line of the pitch running up to the bowler. The angle between the hips and the shoulders is the X-factor."
    >
      {/* protractor ring */}
      <circle cx={C} cy={C} r="92" fill="none" stroke={ink} strokeOpacity="0.16" />
      {TICKS.map((a) => {
        const long = a % 90 === 0 ? 9 : a % 15 === 0 ? 6 : 3;
        const [x1, y1] = at(a, 92);
        const [x2, y2] = at(a, 92 - long);
        return <line key={a} x1={x1} y1={y1} x2={x2} y2={y2} stroke={ink} strokeOpacity={a % 90 === 0 ? 0.55 : 0.28} strokeWidth={a % 15 === 0 ? 1 : 0.7} />;
      })}
      {/* the line of the pitch, up to the bowler */}
      <line x1={C} y1="16" x2={C} y2="184" stroke={ink} strokeOpacity="0.3" strokeDasharray="2 3" />
      {labels ? (
        // above the ring, so the shoulders line never runs through it
        <text x={C} y="4" textAnchor="middle" className="text-[8px]" fill={ink} fillOpacity="0.6">
          bowler
        </text>
      ) : null}
      {/* the X-factor: the wedge between the hips and the shoulders */}
      <path d={wedge(s, h, 46)} fill={hips} fillOpacity="0.22" />
      <path d={wedge(s, h, 46)} fill="none" stroke={hips} strokeOpacity="0.7" strokeWidth="0.8" />
      {/* shoulders (wider) and hips (narrower), drawn upright then turned */}
      <g style={{ transform: `rotate(${s}deg)`, transformOrigin: "100px 100px" }}>
        <line x1={C} y1={C - 70} x2={C} y2={C + 70} stroke={shoulders} strokeWidth="5" />
        <circle cx={C} cy={C - 70} r="4.5" fill={shoulders} />
        <circle cx={C} cy={C + 70} r="4.5" fill={shoulders} />
      </g>
      <g style={{ transform: `rotate(${h}deg)`, transformOrigin: "100px 100px" }}>
        <line x1={C} y1={C - 52} x2={C} y2={C + 52} stroke={hips} strokeWidth="5" />
        <circle cx={C} cy={C - 52} r="4" fill={hips} />
        <circle cx={C} cy={C + 52} r="4" fill={hips} />
      </g>
      {/* the head, from above */}
      <circle cx={C} cy={C} r="9" fill={tone === "stage" ? "var(--stage)" : "var(--bg-elev)"} stroke={ink} strokeWidth="1.5" />
    </svg>
  );
}

/** Linear blend between two poses. */
export function mixPose(a: CoilPose, b: CoilPose, t: number): CoilPose {
  return { shoulders: a.shoulders + (b.shoulders - a.shoulders) * t, hips: a.hips + (b.hips - a.hips) * t };
}

/** The key under a dial: which line is which, and what the wedge is. */
export function CoilLegend({ className, tone = "page" }: { className?: string; tone?: "page" | "stage" }) {
  return (
    <ul className={cx("flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px]", tone === "stage" ? "text-stage-fg/75" : "text-fg-2", className)}>
      <li className="flex items-center gap-1.5">
        <span aria-hidden className={cx("h-[3px] w-4", tone === "stage" ? "bg-trace" : "bg-shoulders")} /> Shoulders
      </li>
      <li className="flex items-center gap-1.5">
        <span aria-hidden className={cx("h-[3px] w-4", tone === "stage" ? "bg-coil-bright" : "bg-hips")} /> Hips
      </li>
      <li className="flex items-center gap-1.5">
        <span aria-hidden className={cx("h-3 w-3 [clip-path:polygon(0_100%,100%_100%,0_0)]", tone === "stage" ? "bg-coil-bright/40" : "bg-hips/30")} />
        <span>
          <i className="font-display text-[13px]">X-factor</i>, the gap
        </span>
      </li>
    </ul>
  );
}
