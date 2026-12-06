/** The scores of one hearing model on one test set. Each is a share from 0 to 1, lower is better. */
export type Scores = { wer: number; cer: number; mer: number; entity: number; rows: number };
export type Results = { model: string; sets: Record<string, Scores> };

const KEYS = ["wer", "cer", "mer", "entity", "rows"] as const;

/** Reads a results file of `python -m speech.gate run`. Anything odd is left out. */
export function readResults(model: string, body: unknown): Results | null {
  if (typeof body !== "object" || body === null || Array.isArray(body)) return null;
  const sets: Record<string, Scores> = {};
  for (const [name, value] of Object.entries(body)) {
    if (typeof value !== "object" || value === null) continue;
    const v = value as Record<string, unknown>;
    if (KEYS.every((k) => typeof v[k] === "number" && Number.isFinite(v[k]) && (v[k] as number) >= 0)) sets[name] = v as Scores;
  }
  return Object.keys(sets).length ? { model, sets } : null;
}
