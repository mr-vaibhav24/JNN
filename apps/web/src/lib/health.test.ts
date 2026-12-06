import { expect, test } from "vitest";
import { checkHealth, checkModels, checkTrial } from "./health";

const answer = (body: string, status = 200): typeof fetch => async () => new Response(body, { status });

test("a correct answer means up", async () => {
  expect(await checkHealth("http://test", answer('{"status":"ok"}'))).toBe("up");
});

test("anything else means down", async () => {
  expect(await checkHealth("http://test", answer('{"status":"ok"}', 500))).toBe("down");
  expect(await checkHealth("http://test", answer('{"status":"bad"}'))).toBe("down");
  expect(await checkHealth("http://test", answer("not json"))).toBe("down");
  const broken: typeof fetch = async () => {
    throw new Error("no connection");
  };
  expect(await checkHealth("http://test", broken)).toBe("down");
});

test("the speech server names its models", async () => {
  const body = '{"status":"ok","hearing":"whisper-turbo","voice":"kokoro","device":"cpu"}';
  expect(await checkModels("http://test", answer(body))).toEqual({ hearing: "whisper-turbo", voice: "kokoro", device: "cpu", trial: null });
  const withTrial = body.replace("}", ',"trial":"whisper-small"}');
  expect((await checkModels("http://test", answer(withTrial)))?.trial).toBe("whisper-small");
  expect(await checkModels("http://test", answer('{"status":"ok"}'))).toBeNull();
  expect(await checkModels("http://test", answer(body, 500))).toBeNull();
});

test("Neha's service gives only counts about a trial", async () => {
  const trial = { live_calls: 1, shadow_calls: 20, compared: 30, differ: 0.12, alert: false, stopped: false, failed: 0 };
  expect(await checkTrial("http://test", answer(JSON.stringify({ status: "ok", trial })))).toEqual(trial);
  expect(await checkTrial("http://test", answer('{"status":"ok"}'))).toBeNull();
  expect(await checkTrial("http://test", answer(JSON.stringify({ status: "ok", trial: { ...trial, alert: "no" } })))).toBeNull();
});
