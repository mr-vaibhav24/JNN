import { expect, test } from "vitest";
import { lampOrder, litWindows, WINDOWS } from "./palace";

test("the palace has one window for each of the 150 wards", () => {
  expect(WINDOWS).toBe(150);
  expect(new Set(Array.from({ length: WINDOWS }, (_, n) => lampOrder(n))).size).toBe(WINDOWS);
});

test("the lit windows show the solved share", () => {
  expect(litWindows(0, 0)).toBe(0);
  expect(litWindows(0, 20)).toBe(0);
  expect(litWindows(100, 120)).toBe(125);
  expect(litWindows(20, 20)).toBe(150);
  expect(litWindows(30, 20)).toBe(150);
});
