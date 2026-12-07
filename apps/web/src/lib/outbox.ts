// A worker's steps that wait for signal: start, a photo, finish. Kept on the phone (IndexedDB)
// in the order they were done, and sent when there is signal again. Nothing about the citizen
// is kept here: only the complaint's id, the step, and the worker's own photo and place.

export type Step =
  | { ticket: string; kind: "start" | "finish" }
  | { ticket: string; kind: "photo"; photoKind: "BEFORE" | "AFTER"; lat: number; lon: number; photo: Blob };
export type Saved = Step & { id: number };

const NAME = "jnn-outbox";
const STORE = "steps";

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(NAME, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: "id", autoIncrement: true });
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("outbox"));
  });
}

async function run<T>(mode: IDBTransactionMode, work: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open();
  try {
    return await new Promise<T>((resolve, reject) => {
      const request = work(db.transaction(STORE, mode).objectStore(STORE));
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error ?? new Error("outbox"));
    });
  } finally {
    db.close();
  }
}

export const keep = (step: Step) => run("readwrite", (s) => s.add(step)).then(() => undefined);
export const waiting = () => run<Saved[]>("readonly", (s) => s.getAll() as IDBRequest<Saved[]>);
export const remove = (id: number) => run("readwrite", (s) => s.delete(id)).then(() => undefined);
export const clearAll = () => run("readwrite", (s) => s.clear()).then(() => undefined);

/** True when a request failed because there is no signal, not because the server said no. */
export function noSignal(error: unknown): boolean {
  return (typeof navigator !== "undefined" && navigator.onLine === false) || (error instanceof Error && "code" in error && error.code === "network");
}

/** What the card shows before the server knows: the step is already done on the phone. */
export function applyWaiting<T extends { id: string; status: string; has_after_photo: boolean }>(tasks: T[], steps: Step[]): T[] {
  return tasks.map((task) => steps.filter((s) => s.ticket === task.id).reduce((t, s) =>
    s.kind === "start" ? { ...t, status: "IN_PROGRESS" }
      : s.kind === "finish" ? { ...t, status: "PENDING_APPROVAL" }
        : s.kind === "photo" && s.photoKind === "AFTER" ? { ...t, has_after_photo: true } : t, task));
}
