import { expect, test } from "vitest";
import { checkHealth, checkModels } from "./health";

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
  expect(await checkModels("http://test", answer(body))).toEqual({ hearing: "whisper-turbo", voice: "kokoro", device: "cpu" });
  expect(await checkModels("http://test", answer('{"status":"ok"}'))).toBeNull();
  expect(await checkModels("http://test", answer(body, 500))).toBeNull();
});
