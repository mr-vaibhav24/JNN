import { describe, expect, it, test } from "vitest";
import { CallSound, loudness, soundEngine, toNumbers, toWav } from "./sound";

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

describe("a browser without a sound engine", () => {
  it("finds the engine by either name, or none", () => {
    class Engine {}
    expect(soundEngine({ AudioContext: Engine })).toBe(Engine);
    expect(soundEngine({ webkitAudioContext: Engine })).toBe(Engine); // older iPhones
    expect(soundEngine({})).toBeNull();
  });

  it("still lets the caller type: no sound plays, the microphone says it is off", async () => {
    const sound = new CallSound(null);
    expect(sound.works).toBe(false);
    const speaking: boolean[] = [];
    sound.play(new Int16Array([1, 2, 3]).buffer, (now) => speaking.push(now));
    expect(speaking).toEqual([]);
    await expect(sound.start(() => {})).rejects.toThrow("no sound engine");
    sound.quiet();
    sound.close();
  });
});
