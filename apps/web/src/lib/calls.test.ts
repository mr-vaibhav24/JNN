import { expect, test } from "vitest";
import { matches } from "./calls";

test("finds lines of a call", () => {
  const call = "NEHA: नमस्ते\nCALLER: Light band hai\nNEHA: ward?";
  expect(matches(call, " light ")).toEqual(["CALLER: Light band hai"]);
  expect(matches(call, "")).toHaveLength(3);
  expect(matches(call, "नमस्ते")).toHaveLength(1);
});
