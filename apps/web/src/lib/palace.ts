/** Floors of each column of the palace: 50 rooms with 3 windows each, so one window for each of the 150 wards. */
export const FLOORS = [3, 3, 3, 4, 4, 5, 6, 5, 4, 4, 3, 3, 3];
export const WINDOWS = FLOORS.reduce((n, f) => n + f * 3, 0);

/** How many windows are lit: the share of complaints that are solved. */
export function litWindows(closed: number, total: number): number {
  return total > 0 ? Math.round((Math.min(closed, total) / total) * WINDOWS) : 0;
}

/** Lamps come on here and there, not from left to right, and always in the same order. */
export function lampOrder(n: number): number {
  return (n * 67) % WINDOWS; // 67 shares no factor with 150, so every place is used once
}
