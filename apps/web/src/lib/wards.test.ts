import { expect, test } from "vitest";
import { byZone, findWards, goalPercent, heat, type CityRow } from "./wards";

const wards = [1, 10, 72].map((n) => ({ id: n, ward_no: n, name: n === 72 ? "TEST Vidhyadhar" : `TEST ${n}` }));
const numbers = (search: string) => findWards(wards, search).map((w) => w.ward_no);

test("wards are found by number or by name", () => {
  expect(numbers("1")).toEqual([1, 10]);
  expect(numbers("072")).toEqual([72]);
  expect(numbers(" vidhya ")).toEqual([72]);
  expect(numbers("")).toEqual([1, 10, 72]);
  expect(numbers("xyz")).toEqual([]);
});

test("zones add up, and the latest zone comes first", () => {
  const row = (zone: string, open: number, late: number) => ({ zone, open, late, sent_up: 1 }) as CityRow;
  expect(byZone([row("A", 2, 0), row("B", 5, 2), row("A", 1, 1)])).toEqual([
    { zone: "B", wards: 1, open: 5, late: 2, sentUp: 1 },
    { zone: "A", wards: 2, open: 3, late: 1, sentUp: 2 },
  ]);
  expect([heat(0, 0), heat(10, 1), heat(4, 1)]).toEqual(["closed", "progress", "delayed"]);
});

test("goals never go above 100 percent", () => {
  expect([goalPercent(5, 10), goalPercent(30, 10), goalPercent(3, 0), goalPercent(3, null)]).toEqual([50, 100, null, null]);
});
