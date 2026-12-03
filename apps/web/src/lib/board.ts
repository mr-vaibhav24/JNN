export const columns = ["TODO", "IN_PROGRESS", "PENDING_APPROVAL", "CLOSED"] as const;
export type ColumnName = (typeof columns)[number];

export const isOpen = (status: string) => ["TODO", "IN_PROGRESS", "REOPENED"].includes(status);

export type WorkerTab = "todo" | "wait" | "done";

/** The three groups on a worker's phone. */
export function workerTab(status: string): WorkerTab {
  if (isOpen(status)) return "todo";
  return status === "PENDING_APPROVAL" ? "wait" : "done";
}

/** Joined duplicates are not on the board. */
export function columnOf(status: string): ColumnName | null {
  if (status === "REOPENED") return "TODO";
  if (status === "AUTO_CLOSED") return "CLOSED";
  return columns.find((c) => c === status) ?? null;
}

/**
 * What happens when a card is dropped. Only a worker can start or finish work, and only
 * the citizen can confirm it, so nobody can drag a ticket to Closed.
 */
export function dropResult(status: string, target: ColumnName): "nothing" | "assign" | "onlyWorker" | "onlyCitizen" {
  if (columnOf(status) === target) return "nothing";
  if (target === "CLOSED") return "onlyCitizen";
  if (target === "TODO") return isOpen(status) ? "assign" : "onlyCitizen";
  return status === "PENDING_APPROVAL" ? "onlyCitizen" : "onlyWorker";
}

/** Whole hours until the deadline; below zero after it. */
export function hoursLeft(deadline: string, now: number): number {
  const hours = (new Date(deadline).getTime() - now) / 3_600_000;
  return hours < 0 ? Math.floor(hours) : Math.ceil(hours);
}
