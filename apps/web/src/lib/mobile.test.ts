import { expect, test } from "vitest";
import { MOBILE } from "./mobile";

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
