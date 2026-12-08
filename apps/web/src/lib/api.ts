import type { Messages } from "./messages";

const API = "/api/v1";

export class ApiError extends Error {
  constructor(readonly code: string, readonly status: number) {
    super(code);
  }
}

const errorTexts: Record<string, keyof Messages> = {
  network: "error_network",
  bad_fields: "error_fields",
  bad_ward: "error_fields",
  bad_category: "error_fields",
  key_used: "error_fields",
  too_many_photos: "error_photo",
  bad_mobile: "error_mobile",
  too_many_tries: "error_tries",
  bad_photo: "error_photo",
  photo_too_big: "error_photo",
  too_big: "error_photo",
  photos_not_available: "error_photos",
  bad_voice: "error_voice",
  voice_too_big: "error_voice",
  voice_not_available: "error_voiceStore",
  not_found: "error_notfound",
  wrong_login: "error_login",
  login_needed: "error_login",
  wrong_code: "error_code",
  sms_not_available: "error_sms",
  not_allowed: "error_allowed",
  wrong_status: "error_status",
  already_requested: "error_move",
  cannot_merge: "error_merge",
  reason_needed: "error_fields",
  link_used: "alreadyDecided",
  after_photo_needed: "error_after",
  phone_used: "error_phone",
  bad_worker: "error_worker",
  bad_answers: "error_fields",
  bad_time: "error_time",
  bad_day: "error_day",
};

export function errorText(error: unknown, t: Messages): string {
  if (!(error instanceof ApiError)) return t.error_server;
  return t[errorTexts[error.code] ?? (error.status === 422 ? "error_fields" : "error_server")];
}

// The access token stays in memory only. Reloading the page uses the HttpOnly cookie.
let token: string | null = null;

/** `sound`: a recording sent as it is (for example a WAV file). */
type Options = { body?: unknown; form?: FormData; sound?: Blob; login?: boolean; method?: "GET" | "POST"; file?: boolean };

async function send<T>(path: string, { body, form, sound, login, method, file }: Options): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (sound) headers["Content-Type"] = sound.type || "application/octet-stream";
  if (login && token) headers.Authorization = `Bearer ${token}`;
  let response: Response;
  try {
    response = await fetch(API + path, {
      method: method ?? (body !== undefined || form || sound ? "POST" : "GET"),
      headers,
      body: form ?? sound ?? (body === undefined ? undefined : JSON.stringify(body)),
      // Public lists (wards, map, categories) may be kept for a while, when the server says so in Cache-Control.
      cache: !login && !form && !sound && body === undefined && path.startsWith("/public/") ? "default" : "no-store",
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError("network", 0);
  }
  if (response.status === 204) return undefined as T;
  if (response.ok && file) return (await response.blob()) as T;
  const answer: unknown = await response.json().catch(() => null);
  if (response.ok) return answer as T;
  const detail = typeof answer === "object" && answer !== null && "detail" in answer ? answer.detail : null;
  const code =
    typeof detail === "string" ? detail
    : typeof detail === "object" && detail !== null && "error" in detail ? String(detail.error)
    : "unknown";
  throw new ApiError(code, response.status);
}

let refreshing: Promise<void> | null = null;

export function refreshLogin(): Promise<void> {
  refreshing ??= send<{ access_token: string }>("/auth/refresh", { method: "POST" })
    .then((answer) => { token = answer.access_token; })
    .finally(() => { refreshing = null; });
  return refreshing;
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  if (!options.login) return send<T>(path, options);
  if (!token) await refreshLogin();
  try {
    return await send<T>(path, options);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    await refreshLogin(); // the short token is too old: get a new one, then try once more
    return send<T>(path, options);
  }
}

export function saveLogin(answer: { access_token: string }): void {
  token = answer.access_token;
}

export async function logout(): Promise<void> {
  token = null;
  await send<void>("/auth/logout", { method: "POST" });
}

/** The token for the live line. A fresh one, so the line stays open as long as possible. */
export async function liveToken(): Promise<string> {
  await refreshLogin();
  return token ?? "";
}

/** A private photo or download. */
export function loadFile(path: string): Promise<Blob> {
  return api<Blob>(path, { login: true, file: true });
}

/** Saves a private file on the person's device. */
export async function saveFile(path: string, name: string): Promise<void> {
  const url = URL.createObjectURL(await loadFile(path));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
