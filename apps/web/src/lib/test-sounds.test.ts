import { expect, test } from "vitest";
import { readResults } from "./test-sounds";

test("a results file is read, and odd sets are left out", () => {
  const good = { wer: 0.4, cer: 0.2, mer: 0.35, entity: 0.5, rows: 8 };
  expect(readResults("whisper-small", { clean_hindi: good, places: { wer: "x" } })).toEqual({ model: "whisper-small", sets: { clean_hindi: good } });
  expect(readResults("x", { places: { wer: -1, cer: 0, mer: 0, entity: 0, rows: 1 } })).toBeNull();
  expect(readResults("x", [])).toBeNull();
});
