import { expect, test } from "vitest";
import { checkHealth } from "./health";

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
