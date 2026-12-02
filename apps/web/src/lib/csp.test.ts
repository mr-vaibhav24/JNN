import { expect, test } from "vitest";
import { pageRules } from "./csp";

test("in production only scripts with the one-time code may run", () => {
  const script = pageRules("abc", false).split("; ").find((r) => r.startsWith("script-src"));
  expect(script).toBe("script-src 'self' 'nonce-abc' 'strict-dynamic'");
  expect(pageRules("abc", false)).not.toContain("unsafe-eval");
});
