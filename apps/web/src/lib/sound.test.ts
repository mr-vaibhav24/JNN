import { expect, test } from "vitest";
import { loudness, toNumbers, toWav } from "./sound";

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

test("recorded pieces become one WAV file of 16 000 numbers a second", async () => {
  const bytes = new DataView(await toWav([new Int16Array([1, 2]), new Int16Array([3])]).arrayBuffer());
  expect(bytes.byteLength).toBe(44 + 6);
  expect(String.fromCharCode(...new Uint8Array(bytes.buffer, 0, 4))).toBe("RIFF");
  expect(bytes.getUint32(24, true)).toBe(16_000);
  expect(bytes.getUint32(40, true)).toBe(6);
  expect(bytes.getInt16(48, true)).toBe(3);
});
