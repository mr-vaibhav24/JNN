import { connection } from "next/server";
import { Card, PageHead } from "@/components/polaris/ui";
import { checkModels } from "@/lib/health";
import { NehaSwitch } from "./neha-switch";

// The address comes from the server's own settings, so nobody can point this page at another server.
const SPEECH = `${process.env.JNN_SPEECH_URL ?? "http://127.0.0.1:8002"}/health`;

const names: Record<string, string> = {
  "whisper-turbo": "Faster-Whisper large-v3 turbo",
  "whisper-small": "Faster-Whisper small",
  kokoro: "Kokoro",
};

export default async function SwitchesPage() {
  await connection();
  const models = await checkModels(SPEECH);
  const rows = models
    ? [["Hearing (speech to text)", names[models.hearing] ?? models.hearing], ["Voice (text to speech)", names[models.voice] ?? models.voice], ["Runs on", models.device === "cuda" ? "Graphics card (GPU)" : "Processor (CPU)"]]
    : [];
  return (
    <div className="space-y-5">
      <PageHead title="Switches" help="Turn parts of the website on or off. Every change is written in the activity list." />
      <NehaSwitch />
      <Card title="Speech models in use" icon="mic">
        {models ? (
          <dl className="grid gap-3 text-sm sm:grid-cols-3">
            {rows.map(([name, value]) => (
              <div key={name} className="rounded-xl bg-wall p-3"><dt className="text-ink-2">{name}</dt><dd className="mt-1 font-semibold">{value}</dd></div>
            ))}
          </dl>
        ) : (
          <p className="text-sm text-ink-2">The speech server is not running, so Neha can only chat by typing.</p>
        )}
        <p className="mt-4 text-sm text-ink-2">To change a model, set it in the speech server&apos;s settings and restart it. A new model must first pass the test sounds (JNN-056).</p>
      </Card>
    </div>
  );
}
