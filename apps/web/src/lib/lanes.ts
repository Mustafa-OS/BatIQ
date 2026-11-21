/**
 * Stack centred labels into rows so neighbours don't overlap. Key moments often
 * sit within a few tens of milliseconds of each other (top of the backlift, front
 * foot down and impact), so two rows aren't always enough.
 *
 * Each label goes in the first row whose last label ends before this one starts;
 * when none is free it takes the row with the most room.
 */
export interface LaneItem {
  key: string;
  /** centre of the label, px */
  x: number;
  /** label width, px */
  w: number;
}

const GAP = 4;

export function laneRows(items: LaneItem[], maxRows = 3): { rows: Map<string, number>; count: number } {
  const ends: number[] = [];
  const rows = new Map<string, number>();
  for (const it of [...items].sort((a, b) => a.x - b.x)) {
    const start = it.x - it.w / 2;
    let row = ends.findIndex((end) => start >= end + GAP);
    if (row === -1) {
      if (ends.length < maxRows) row = ends.length;
      else row = ends.indexOf(Math.min(...ends));
    }
    ends[row] = it.x + it.w / 2;
    rows.set(it.key, row);
  }
  return { rows, count: Math.max(1, ends.length) };
}

/** Rough width of an uppercase 10 px mono label, with its padding. */
export function monoLabelWidth(text: string, padding = 8) {
  return text.length * 6.1 + padding;
}
