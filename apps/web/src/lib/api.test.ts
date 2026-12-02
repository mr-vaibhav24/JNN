import { afterEach, expect, test, vi } from "vitest";
import { api, ApiError, errorText, saveLogin } from "./api";
import { getMessages } from "./messages";

const t = getMessages("en");
const reply = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

afterEach(() => vi.unstubAllGlobals());

test("server codes become clear texts", () => {
  expect(errorText(new ApiError("wrong_code", 401), t)).toBe(t.error_code);
  expect(errorText(new ApiError("anything", 422), t)).toBe(t.error_fields);
  expect(errorText(new ApiError("anything", 500), t)).toBe(t.error_server);
  expect(errorText(new Error("secret detail"), t)).toBe(t.error_server);
});

test("no connection gives the network text", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
  await expect(api("/public/catalog")).rejects.toMatchObject({ code: "network" });
});

test("an old login is refreshed once, then the request is sent again", async () => {
  saveLogin({ access_token: "old" });
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn((url: string, init: RequestInit) => {
    const login = new Headers(init.headers).get("authorization");
    calls.push(`${url} ${login ?? "-"}`);
    if (url.endsWith("/refresh")) return Promise.resolve(reply(200, { access_token: "new" }));
    return Promise.resolve(login === "Bearer new" ? reply(200, { ok: 1 }) : reply(401, { detail: "login_needed" }));
  }));
  // Two requests at the same time share one refresh.
  expect(await Promise.all([api("/a", { login: true }), api("/b", { login: true })])).toEqual([{ ok: 1 }, { ok: 1 }]);
  expect(calls.filter((c) => c.includes("/refresh"))).toHaveLength(1);
});

test("public requests never send the login", async () => {
  saveLogin({ access_token: "private" });
  const get = vi.fn<typeof fetch>(() => Promise.resolve(reply(200, {})));
  vi.stubGlobal("fetch", get);
  await api("/public/catalog");
  expect(JSON.stringify(get.mock.calls[0]?.[1])).not.toContain("private");
});
