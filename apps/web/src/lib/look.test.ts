import { expect, test } from "vitest";
import { LANGUAGE, readLook, THEME } from "./look";

test("English and light are used when nothing is chosen or the value is unknown", () => {
  expect(readLook(() => undefined)).toEqual({ locale: "en", theme: "light" });
  expect(readLook(() => "<script>")).toEqual({ locale: "en", theme: "light" });
});

test("the chosen language and look are used", () => {
  const kept: Record<string, string> = { [LANGUAGE]: "hi", [THEME]: "dark" };
  expect(readLook((name) => kept[name])).toEqual({ locale: "hi", theme: "dark" });
});
