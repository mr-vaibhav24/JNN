import { expect, test } from "vitest";
import { loudness, toNumbers } from "./sound";

test("loudness goes from 0 to 1", () => {
  expect(loudness(new Int16Array())).toBe(0);
  expect(loudness(new Int16Array([0, 0]))).toBe(0);
  expect(loudness(new Int16Array([4000, -4000]))).toBe(0.5);
  expect(loudness(new Int16Array([32767, -32768]))).toBe(1);
});

test("a broken last byte is ignored", () => {
  expect([...toNumbers(new Int16Array([0, 16384, -32768]).buffer)]).toEqual([0, 0.5, -1]);
  expect(toNumbers(new ArrayBuffer(3)).length).toBe(1);
});
