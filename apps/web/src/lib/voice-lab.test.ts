import { describe, expect, it } from "vitest";
import { pieces, plainWords, reviewNote, secondWords, unsureCount } from "./voice-lab";

const CALL = "CALLER: वार्ड [?बासठ] में लाइट\nSECOND: वार्ड बावन में लाइट\nNEHA: ठीक है\nREVIEW: unsure hearing, 2 turns, lowest 0.30";

describe("the check list for unsure calls", () => {
  it("splits a line so unsure words can be marked", () => {
    expect(pieces("CALLER: वार्ड [?बासठ] में")).toEqual([
      { text: "CALLER: वार्ड ", unsure: false },
      { text: "बासठ", unsure: true },
      { text: " में", unsure: false },
    ]);
    expect(pieces("no marks")).toEqual([{ text: "no marks", unsure: false }]);
  });

  it("starts a correction from the words without marks or Neha's note", () => {
    expect(plainWords(CALL)).toBe("CALLER: वार्ड बासठ में लाइट\nNEHA: ठीक है");
  });

  it("finds Neha's note and counts unsure words", () => {
    expect(reviewNote(CALL)).toBe("REVIEW: unsure hearing, 2 turns, lowest 0.30");
    expect(reviewNote("CALLER: hi")).toBeNull();
    expect(unsureCount(CALL)).toBe(1);
  });

  it("finds what the second listener heard", () => {
    expect(secondWords("SECOND: वार्ड बावन में लाइट")).toBe("वार्ड बावन में लाइट");
    expect(secondWords("CALLER: वार्ड बासठ")).toBeNull();
  });
});
