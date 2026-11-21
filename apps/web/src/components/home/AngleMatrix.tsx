import { cx } from "@/lib/format";
import { Reveal } from "@/components/ui/Reveal";

/**
 * What each camera position gives, straight from the analysis code
 * (services/analysis/batiq_analysis/metrics/batting.py): the hips and shoulders turn towards the
 * bowler, so a camera square of the batter sees them edge-on and the X-factor is withheld; filmed
 * down the pitch or at an angle it's read from how wide the hips and shoulders look in the picture
 * (decision D23), most precisely down the pitch, with the pose model's 3D turn kept as a check.
 */
type Mark = "yes" | "rough" | "none";

const ROWS: { view: string; where: string; mark: Mark; note: string }[] = [
  { view: "Down the pitch", where: "Behind the bowler", mark: "yes", note: "Most reliable" },
  { view: "Angled", where: "Between the two", mark: "rough", note: "Less sure, withheld more often" },
  { view: "Square-on", where: "Level with the batter", mark: "none", note: "Can't see the turn" },
];

const MARK_LABEL: Record<Mark, string> = {
  yes: "X-factor measured",
  rough: "Measured with less confidence",
  none: "Not measured",
};

function MarkGlyph({ m, delay }: { m: Mark; delay?: number }) {
  return (
    <span className="matrix-mark inline-flex" style={delay != null ? ({ "--d": `${delay}ms` } as React.CSSProperties) : undefined}>
      {m === "yes" ? (
        <span className="h-3 w-3 bg-accent-fg" />
      ) : m === "rough" ? (
        <span className="h-3 w-3 border-[1.5px] border-accent-fg" />
      ) : (
        <span className="h-[1.5px] w-3 bg-fg-3" />
      )}
      <span className="sr-only">{MARK_LABEL[m]}</span>
    </span>
  );
}

export function AngleMatrix() {
  return (
    <section aria-labelledby="angles-h" className="grid grid-cols-[minmax(0,1fr)] gap-10 pt-24 md:pt-32 lg:grid-cols-12 lg:gap-12">
      <Reveal className="lg:col-span-5">
        <h2 id="angles-h" className="h-page">
          Film from behind the bowler. Any other angle is labelled.
        </h2>
        <p className="mt-4 max-w-md text-[15px] text-fg-2">
          The hips and shoulders turn towards the bowler, so a camera square of the batter sees them edge-on and can&apos;t read the angle between them. BatIQ holds the X-factor back rather than guess.
        </p>
      </Reveal>
      <Reveal className="matrix lg:col-span-7" delay={80}>
        <table className="w-full border-collapse text-left text-[14px]">
          <caption className="sr-only">Where the X-factor can be measured from</caption>
          <thead>
            <tr className="border-b border-line-strong text-[12px] text-fg-3">
              <th scope="col" className="py-3 pr-4 font-medium">
                Camera
              </th>
              <th scope="col" className="w-[22%] px-2 py-3 text-center font-medium">
                X-factor
              </th>
              <th scope="col" className="py-3 pl-2 font-medium max-sm:sr-only">
                <span className="sr-only">Note</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {ROWS.map((r, i) => (
              <tr key={r.view} className="border-b border-line">
                <th scope="row" className="py-3.5 pr-4 font-normal">
                  <span className={cx("block font-semibold", r.mark === "none" ? "text-fg-2" : "text-fg")}>{r.view}</span>
                  <span className="block text-[12px] text-fg-3">
                    {r.where}
                    <span className="sm:hidden"> · {r.note}</span>
                  </span>
                </th>
                <td className="px-2 py-3.5 text-center">
                  <MarkGlyph m={r.mark} delay={120 + i * 90} />
                </td>
                <td className="py-3.5 pl-2 text-[13px] text-fg-2 max-sm:hidden">{r.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Reveal>
    </section>
  );
}
