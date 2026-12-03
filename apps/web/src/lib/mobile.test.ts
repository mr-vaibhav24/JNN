import { expect, test } from "vitest";
import { MOBILE, mapLink } from "./mobile";

// A browser reads the pattern of an input exactly like this.
const ok = (text: string) => new RegExp(`^(?:${MOBILE})$`, "v").test(text);

test("every way people write an Indian mobile number is accepted", () => {
  for (const good of ["6911112222", "09876543210", "919876543210", "+919876543210", "+91 98765 43210", "98765-43210", " 98765 43210 "])
    expect(ok(good), good).toBe(true);
});

test("wrong numbers are refused before the form is sent", () => {
  for (const bad of ["", "12345", "1234567890", "98765432101", "987654321", "abcdefghij", "+1 9876543210", "९८७६५४३२१०"])
    expect(ok(bad), bad).toBe(false);
});

test("the map button opens the map app of the phone", () => {
  expect(mapLink(26.9, 75.8, "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)")).toBe("maps://?daddr=26.9,75.8");
  expect(mapLink(26.9, 75.8, "Mozilla/5.0 (Linux; Android 15)")).toBe("geo:26.9,75.8?q=26.9,75.8");
});
