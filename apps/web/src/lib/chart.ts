export type Day = { day: string; filed: number; closed: number };

/** A round number above the highest value. It can always be halved. */
export function chartTop(values: number[]): number {
  const most = Math.max(0, ...values);
  let step = 2;
  for (;;) {
    for (const times of [1, 2, 5]) if (step * times >= most) return step * times;
    step *= 10;
  }
}

/** Points for a line in a box of 100 by 100. */
export function linePoints(values: number[], top: number): string {
  const last = Math.max(1, values.length - 1);
  return values.map((v, i) => `${((i / last) * 100).toFixed(2)},${(100 - (v / top) * 100).toFixed(2)}`).join(" ");
}

export function percent(part: number, whole: number): number {
  return whole === 0 ? 0 : Math.round((part / whole) * 100);
}
