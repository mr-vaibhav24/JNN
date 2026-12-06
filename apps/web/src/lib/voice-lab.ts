/** The check list for unsure calls (JNN-055). Neha writes a word she was unsure of as [?word],
 * a line "SECOND: ..." after a caller line the second listener heard differently, and a last
 * line "REVIEW: ..." when she had to ask again or the two listeners disagreed. */

export type Piece = { text: string; unsure: boolean };

const MARK = /\[\?([^\]\s]+)\]/g;

/** One line of the transcript in pieces, so unsure words can be shown marked. */
export function pieces(line: string): Piece[] {
  const out: Piece[] = [];
  let at = 0;
  for (const found of line.matchAll(MARK)) {
    const start = found.index ?? 0;
    if (start > at) out.push({ text: line.slice(at, start), unsure: false });
    out.push({ text: found[1] ?? "", unsure: true });
    at = start + found[0].length;
  }
  if (at < line.length) out.push({ text: line.slice(at), unsure: false });
  return out;
}

const NOTES = ["REVIEW:", "SECOND:"];

/** What the second listener heard, if this line says it. */
export function secondWords(line: string): string | null {
  return line.startsWith("SECOND:") ? line.slice("SECOND:".length).trim() : null;
}

/** Where a correction starts: no marks, no REVIEW line, no second listener's words. */
export function plainWords(transcript: string): string {
  return transcript
    .split("\n")
    .filter((line) => !NOTES.some((note) => line.startsWith(note)))
    .join("\n")
    .replace(MARK, "$1");
}

/** Neha's note on why she was unsure, if there is one. */
export function reviewNote(transcript: string): string | null {
  return transcript.split("\n").find((line) => line.startsWith("REVIEW:")) ?? null;
}

export function unsureCount(transcript: string): number {
  return [...transcript.matchAll(MARK)].length;
}
