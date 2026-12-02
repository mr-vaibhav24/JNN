export type Kind = "CHOICE" | "RATING" | "TEXT";
export type Question = { id: string; kind: Kind; text_en: string; text_hi: string; choices: string[]; required: boolean };

const text = (form: FormData, name: string) => String(form.get(name) ?? "").trim();

/** Turns the "new survey" form into what the server wants. Days are days in India. */
export function fromForm(form: FormData, kinds: Kind[]) {
  return {
    title: text(form, "title"),
    opens_at: `${text(form, "opens")}T00:00:00+05:30`,
    closes_at: `${text(form, "closes")}T23:59:59+05:30`,
    questions: kinds.map((kind, n): Question => ({
      id: `q${n + 1}`,
      kind,
      text_en: text(form, `en${n}`),
      text_hi: text(form, `hi${n}`),
      choices: kind === "CHOICE" ? [...new Set(text(form, `choices${n}`).split("\n").map((c) => c.trim()).filter(Boolean))] : [],
      required: form.get(`required${n}`) === "on",
    })),
  };
}

/** Every choice, also those nobody picked, with its share of the answers. */
export function share(question: Question, counts: Record<string, number>): { name: string; count: number; percent: number }[] {
  const names = question.kind === "CHOICE" ? question.choices : question.kind === "RATING" ? ["5", "4", "3", "2", "1"] : [];
  const total = names.reduce((sum, n) => sum + (counts[n] ?? 0), 0);
  return names.map((name) => ({ name, count: counts[name] ?? 0, percent: total ? Math.round((100 * (counts[name] ?? 0)) / total) : 0 }));
}

/** The answers of the public form. Empty ones are left out. */
export function answersFrom(form: FormData, questions: Question[]): Record<string, string | number> {
  const found: Record<string, string | number> = {};
  for (const q of questions) {
    const value = text(form, q.id);
    if (value) found[q.id] = q.kind === "RATING" ? Number(value) : value;
  }
  return found;
}
