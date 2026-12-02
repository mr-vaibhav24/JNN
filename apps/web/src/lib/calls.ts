/** The lines of a call that contain the searched words. */
export function matches(transcript: string, search: string): string[] {
  const wanted = search.trim().toLowerCase();
  return transcript.split("\n").filter((line) => line.toLowerCase().includes(wanted));
}
