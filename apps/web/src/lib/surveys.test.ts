import { describe, expect, it } from "vitest";
import { answersFrom, fromForm, share, type Question } from "./surveys";

const q = (changes: Partial<Question>): Question => ({ id: "q1", kind: "CHOICE", text_en: "a", text_hi: "b", choices: ["A", "B"], required: true, ...changes });
const form = (values: Record<string, string>) => {
  const f = new FormData();
  Object.entries(values).forEach(([k, v]) => f.set(k, v));
  return f;
};

describe("surveys", () => {
  it("makes questions from the form", () => {
    const made = fromForm(form({ title: " T ", opens: "2026-12-01", closes: "2026-12-02", en0: "Water?", hi0: "पानी?", choices0: "Good\n\n Bad \nGood", required0: "on", en1: "Rate", hi1: "अंक" }), ["CHOICE", "RATING"]);
    expect(made.title).toBe("T");
    expect(Date.parse(made.closes_at) - Date.parse(made.opens_at)).toBe(2 * 86_400_000 - 1000);
    expect(made.questions[0]).toMatchObject({ id: "q1", choices: ["Good", "Bad"], required: true });
    expect(made.questions[1]).toMatchObject({ id: "q2", choices: [], required: false });
  });

  it("counts every choice, also with no answers", () => {
    expect(share(q({}), { A: 1 })).toEqual([{ name: "A", count: 1, percent: 100 }, { name: "B", count: 0, percent: 0 }]);
    expect(share(q({ kind: "RATING" }), {}).map((x) => x.percent)).toEqual([0, 0, 0, 0, 0]);
    expect(share(q({ kind: "TEXT" }), {})).toEqual([]);
  });

  it("leaves empty answers out", () => {
    const questions = [q({}), q({ id: "q2", kind: "RATING" }), q({ id: "q3", kind: "TEXT" })];
    expect(answersFrom(form({ q1: "A", q2: "4", q3: "  " }), questions)).toEqual({ q1: "A", q2: 4 });
  });
});
