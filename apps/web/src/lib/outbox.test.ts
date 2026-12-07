import { describe, expect, it } from "vitest";
import { ApiError } from "./api";
import { applyWaiting, noSignal, type Step } from "./outbox";

const task = (status: string) => ({ id: "a", status, has_after_photo: false });
const photo = (photoKind: "BEFORE" | "AFTER"): Step => ({ ticket: "a", kind: "photo", photoKind, lat: 26.9, lon: 75.8, photo: new Blob() });

describe("steps kept without signal", () => {
  it("shows a kept start as started", () => {
    expect(applyWaiting([task("TODO")], [{ ticket: "a", kind: "start" }])[0]?.status).toBe("IN_PROGRESS");
  });
  it("lets Finish go after a kept after photo, and shows the finish as waiting", () => {
    const after = applyWaiting([task("IN_PROGRESS")], [photo("BEFORE"), photo("AFTER")])[0];
    expect(after).toBeDefined();
    expect(after?.has_after_photo).toBe(true);
    expect(applyWaiting([task("IN_PROGRESS")], [photo("AFTER"), { ticket: "a", kind: "finish" }])[0]?.status).toBe("PENDING_APPROVAL");
  });
  it("leaves other complaints alone", () => {
    expect(applyWaiting([task("TODO")], [{ ticket: "b", kind: "start" }])[0]?.status).toBe("TODO");
  });
  it("keeps a step only when there is no signal, never when the server said no", () => {
    expect(noSignal(new ApiError("network", 0))).toBe(true);
    expect(noSignal(new ApiError("forbidden", 403))).toBe(false);
  });
});
