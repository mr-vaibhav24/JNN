import { isDeveloper, toSpeech } from "@/lib/dev-speech";

const MOST = 2_000_000; // about a minute of sound

/** Neha's hearing writes down what a developer said. Nothing is kept. */
export async function POST(request: Request) {
  if (!(await isDeveloper(request))) return Response.json({ detail: "not_allowed" }, { status: 403 });
  const form = await request.formData().catch(() => null);
  const file = form?.get("file");
  const language = form?.get("language");
  if (!(file instanceof Blob) || file.size === 0 || file.size > MOST || (language !== "hi" && language !== "en")) {
    return Response.json({ detail: "bad_fields" }, { status: 422 });
  }
  const out = new FormData();
  out.set("file", file, "sound.wav");
  out.set("language", language);
  out.set("response_format", "verbose_json");
  return toSpeech("/v1/audio/transcriptions", { method: "POST", body: out });
}
