import { expect, test } from "vitest";
import { getMessages } from "./messages";

test("English and Hindi have the same texts", () => {
  expect(Object.keys(getMessages("hi")).sort()).toEqual(Object.keys(getMessages("en")).sort());
});

test("no text is empty", () => {
  for (const locale of ["en", "hi"] as const) {
    for (const text of Object.values(getMessages(locale))) expect(text.trim()).not.toBe("");
  }
});
