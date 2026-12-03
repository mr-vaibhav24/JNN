import { expect, test } from "vitest";
import { kindIcon } from "./kinds";

test("every kind of problem has a picture, also one that is added later", () => {
  expect(kindIcon("Street light")).toBe("lamp");
  expect(kindIcon("Drain and sewer")).toBe("drain");
  expect(kindIcon("Water")).toBe("drop");
  expect(kindIcon("Dead animal")).toBe("warning");
  expect(kindIcon("Something new")).toBe("dots");
});
