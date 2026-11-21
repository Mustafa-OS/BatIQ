/**
 * Top-down camera placement for a batting clip. Behind the bowler, on the line of the pitch, is
 * the view that measures X-factor; square-on measures the base, knee and head but not the turn.
 */
export function CameraDiagram() {
  const batter = { x: 86, y: 79 };
  const spots = [
    { x: 338, y: 79, label: "Behind the bowler", note: "X-factor + all", best: true, anchor: "end" as const, dy: -12 },
    { x: 300, y: 136, label: "Angled", note: "lower confidence", best: false, anchor: "middle" as const, dy: 20 },
    { x: batter.x, y: 152, label: "Square-on", note: "no X-factor", best: false, anchor: "middle" as const, dy: 20 },
    { x: 18, y: 79, label: "Behind", note: "", best: false, anchor: "start" as const, dy: -12 },
  ];
  return (
    <svg
      // from just above the highest note (y≈49) to just below the square-on note (y≈187)
      viewBox="0 38 356 156"
      className="h-auto w-full"
      role="img"
      aria-label="Top-down view of the pitch. The best camera spot is behind the bowler's end on the line of the pitch, which measures X-factor. Angled works at lower confidence; square-on measures the base, knee and head but not X-factor."
    >
      {/* pitch: striker's end on the left, bowler's end on the right */}
      <rect x="52" y="62" width="252" height="34" rx="2" fill="var(--bg-elev-2)" stroke="var(--line-strong)" />
      <line x1="74" y1="62" x2="74" y2="96" stroke="var(--fg-3)" />
      <line x1="282" y1="62" x2="282" y2="96" stroke="var(--fg-3)" />
      {[64, 292].map((x) => (
        <g key={x}>
          <circle cx={x} cy="75" r="1.5" fill="var(--fg-2)" />
          <circle cx={x} cy="79" r="1.5" fill="var(--fg-2)" />
          <circle cx={x} cy="83" r="1.5" fill="var(--fg-2)" />
        </g>
      ))}
      {/* the line of the pitch, which the best camera sits on */}
      <line x1="304" y1="79" x2="330" y2="79" stroke="var(--accent-fg)" strokeWidth="1" strokeDasharray="1 3" />
      {/* the batter */}
      <circle cx={batter.x} cy={batter.y} r="5.5" fill="var(--fg)" />
      <text x={batter.x + 2} y={batter.y - 12} textAnchor="middle" className="fill-fg-3 text-[9px]">
        batter
      </text>
      {spots.map((s) => (
        <g key={s.label}>
          <line x1={s.x} y1={s.y} x2={batter.x} y2={batter.y} stroke={s.best ? "var(--accent-fg)" : "var(--line-strong)"} strokeWidth="1.2" strokeDasharray="3 3" />
          <rect x={s.x - 9} y={s.y - 6} width="18" height="12" rx="1.5" fill={s.best ? "var(--accent)" : "var(--fg)"} />
          <circle cx={s.x} cy={s.y} r="3" fill="var(--bg)" />
          <text
            x={s.anchor === "end" ? s.x + 10 : s.anchor === "start" ? s.x - 10 : s.x}
            y={s.y + s.dy}
            textAnchor={s.anchor}
            className={s.best ? "fill-fg text-[10px] font-semibold" : "fill-fg-2 text-[10px]"}
          >
            {s.label}
          </text>
          {s.note ? (
            <text
              x={s.anchor === "end" ? s.x + 10 : s.anchor === "start" ? s.x - 10 : s.x}
              y={s.y + s.dy + (s.dy < 0 ? -11 : 12)}
              textAnchor={s.anchor}
              className={s.best ? "fill-accent-fg text-[9px] font-medium" : "fill-fg-3 text-[9px]"}
            >
              {s.note}
            </text>
          ) : null}
        </g>
      ))}
    </svg>
  );
}
