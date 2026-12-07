import { describe, expect, it } from "vitest";
import { isPrivate, robotsHeader } from "./search";

describe("search engines", () => {
  it("see nothing until the launch switch is on", () => {
    expect(robotsHeader("/", false)).toBe("noindex, nofollow");
    expect(robotsHeader("/wards", false)).toBe("noindex, nofollow");
  });
  it("then see the public pages only", () => {
    expect(robotsHeader("/", true)).toBeNull();
    expect(robotsHeader("/ward/72", true)).toBeNull();
    for (const path of ["/staff", "/staff/overview", "/dev/system", "/worker", "/approve/abc", "/login", "/track", "/survey/x"]) {
      expect(robotsHeader(path, true)).toBe("noindex, nofollow");
    }
  });
  it("do not mistake a page that only starts with the same letters", () => {
    expect(isPrivate("/staffing")).toBe(false);
    expect(isPrivate("/workers-day")).toBe(false);
  });
});
