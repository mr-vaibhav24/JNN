import { isDeveloper, toSpeech } from "@/lib/dev-speech";

const VOICES = new Set(["hf_alpha", "hf_beta", "af_heart"]);

/** Neha's voice says a sentence a developer typed. */
export async function POST(request: Request) {
  if (!(await isDeveloper(request))) return Response.json({ detail: "not_allowed" }, { status: 403 });
  const body: unknown = await request.json().catch(() => null);
  const { input, voice, speed } = (body ?? {}) as Record<string, unknown>;
  if (typeof input !== "string" || !input.trim() || input.length > 400 || typeof voice !== "string" || !VOICES.has(voice)
    || typeof speed !== "number" || speed < 0.6 || speed > 1.4) {
    return Response.json({ detail: "bad_fields" }, { status: 422 });
  }
  return toSpeech("/v1/audio/speech", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ input: input.trim(), voice, speed }) });
}
