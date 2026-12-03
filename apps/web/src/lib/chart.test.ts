import { expect, test } from "vitest";
import { chartTop, linePoints, percent } from "./chart";

test("the top of a chart is round and never below a value", () => {
  expect([0, 1, 3, 9, 11, 50, 101].map((n) => chartTop([n]))).toEqual([2, 2, 4, 10, 20, 100, 200]);
  expect(chartTop([])).toBe(2);
});

test("lines go from left to right, and higher values are higher", () => {
  expect(linePoints([0, 5, 10], 10)).toBe("0.00,100.00 50.00,50.00 100.00,0.00");
  expect(linePoints([1], 2)).toBe("0.00,50.00");
});

test("percent of nothing is zero", () => {
  expect(percent(3, 0)).toBe(0);
  expect(percent(1, 3)).toBe(33);
});
