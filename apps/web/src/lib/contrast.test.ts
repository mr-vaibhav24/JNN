import { readFileSync } from "node:fs";
import { expect, test } from "vitest";

const css = readFileSync("src/app/globals.css", "utf8");

function colours(block: RegExp): Map<string, string> {
  return new Map([...(css.match(block)?.[1] ?? "").matchAll(/--([\w-]+): (#[0-9a-f]{6})/g)].map((m) => [m[1] ?? "", m[2] ?? ""]));
}

const light = colours(/:root \{([\s\S]*?)\n\}/);
const dark = new Map([...light, ...colours(/\[data-theme="dark"\] \{([\s\S]*?)\n\}/)]);

function brightness(colour: string): number {
  const part = (i: number) => {
    const v = parseInt(colour.slice(i, i + 2), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * part(1) + 0.7152 * part(3) + 0.0722 * part(5);
}

/** From 1 (the same) to 21 (black on white). A missing colour gives NaN, which fails every check. */
function contrast(all: Map<string, string>, a: string, b: string): number {
  const x = brightness(all.get(a) ?? "");
  const y = brightness(all.get(b) ?? "");
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

const words: [string, string][] = [
  ["ink", "canvas"], ["ink", "card"], ["ink", "wall"], ["ink-2", "canvas"], ["ink-2", "card"], ["ink-2", "subdued"], ["ink-2", "wall"],
  ["brand", "canvas"], ["brand", "card"], ["brand", "wall"], ["on-brand", "brand"], ["on-brand", "brand-2"],
  ["brand-jaipur", "canvas"], ["brand-jaipur", "card"], ["brand-jaipur", "wall"],
  ["on-dark", "sidebar"], ["sidebar-ink-2", "sidebar"], ["sidebar-ink-2", "sidebar-hover"],
  ...["todo", "progress", "approval", "closed", "delayed", "neutral"].map((x): [string, string] => [x, `${x}-bg`]),
];

for (const [look, all] of [["light", light], ["dark", dark]] as const) {
  test(`words are easy to read (${look})`, () => {
    expect(words.filter(([a, b]) => !(contrast(all, a, b) >= 4.5))).toEqual([]);
  });
  test(`the edge of a field is easy to see (${look})`, () => {
    expect(contrast(all, "line-strong", "card")).toBeGreaterThanOrEqual(3);
  });
}
