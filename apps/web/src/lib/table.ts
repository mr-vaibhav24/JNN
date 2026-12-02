export type Sort = { column: string; down: boolean };

/** Sorts a copy. "TEST-2" comes before "TEST-10". Equal rows keep their order. */
export function sortRows<T>(rows: T[], sort: Sort | null, read: (row: T, column: string) => string | number): T[] {
  if (!sort) return rows;
  const compare = (a: string | number, b: string | number) =>
    typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b), "en", { numeric: true });
  return [...rows].sort((a, b) => compare(read(a, sort.column), read(b, sort.column)) * (sort.down ? -1 : 1));
}

/** First click: up. Second click: down. Third click: original order. */
export function nextSort(now: Sort | null, column: string): Sort | null {
  if (now?.column !== column) return { column, down: false };
  return now.down ? null : { column, down: true };
}
