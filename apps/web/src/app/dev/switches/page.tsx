import { connection } from "next/server";
import { Badge, Card, PageHead } from "@/components/polaris/ui";
import { checkModels, checkTrial } from "@/lib/health";
import { SwitchCard } from "./switch-card";

// The addresses come from the server's own settings, so nobody can point this page at another server.
const SPEECH = `${process.env.JNN_SPEECH_URL ?? "http://127.0.0.1:8002"}/health`;
const VOICE = `${process.env.JNN_VOICE_URL ?? "http://127.0.0.1:8001"}/health`;

const names: Record<string, string> = {
  "whisper-turbo": "Faster-Whisper large-v3 turbo",
  "whisper-small": "Faster-Whisper small",
  kokoro: "Kokoro",
};

export default async function SwitchesPage() {
  await connection();
  const [models, trial] = await Promise.all([checkModels(SPEECH), checkTrial(VOICE)]);
  const rows = models
    ? [["Hearing (speech to text)", names[models.hearing] ?? models.hearing], ["Voice (text to speech)", names[models.voice] ?? models.voice], ["Runs on", models.device === "cuda" ? "Graphics card (GPU)" : "Processor (CPU)"]]
    : [];
  const counts = trial
    ? [["Calls it heard for real", trial.live_calls], ["Calls it heard in the shadow", trial.shadow_calls], ["Pieces compared", trial.compared], ["Words that differ", `${Math.round(trial.differ * 100)}%`], ["Times it failed", trial.failed]] as const
    : [];
  return (
    <div className="space-y-5">
      <PageHead title="Switches" help="Turn parts of the website on or off. Every change is written in the activity list." />
      <SwitchCard name="neha" title="Neha, the voice assistant" label="Neha" onText="Neha is on" offText="Neha is off"
        text="When off, the website hides every link to Neha and new calls are refused. Calls already going on are not cut." />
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
      <SwitchCard name="hearing_trial" title="Try a new hearing model on real calls" label="Hearing trial" onText="The hearing trial is on" offText="The hearing trial is off"
        text="When on, the trial model hears 5 of 100 calls for real and quietly hears the others only to compare. Turn it off to go back at once. If the two models suddenly differ a lot, Neha stops the real calls by herself." />
      <Card title="Hearing trial" icon="chart">
        <p className="mb-4 text-sm">
          Model on trial: <strong>{models?.trial ? names[models.trial] ?? models.trial : "none"}</strong>
          {models && !models.trial ? <span className="text-ink-2"> (set JNN_SPEECH_TRIAL on the speech server and restart it)</span> : null}
        </p>
        {trial ? (
          <>
            {trial.alert ? <p role="alert" className="mb-4 rounded-xl bg-[var(--delayed-bg)] p-3 text-sm font-medium text-[var(--delayed)]">Alert: the trial model differs from the usual one in {Math.round(trial.differ * 100)}% of words. It hears no more real calls until Neha is restarted.</p> : null}
            <dl className="grid gap-3 text-sm sm:grid-cols-5">
              {counts.map(([name, value]) => (
                <div key={name} className="rounded-xl bg-wall p-3"><dt className="text-ink-2">{name}</dt><dd className="mt-1 font-semibold tabular-nums">{value}</dd></div>
              ))}
            </dl>
            <p className="mt-3 text-sm"><Badge tone={trial.stopped ? "delayed" : "closed"}>{trial.stopped ? "Stopped after an alert" : "Allowed"}</Badge></p>
          </>
        ) : (
          <p className="text-sm text-ink-2">Neha&apos;s service is not running, so there are no counts.</p>
        )}
        <p className="mt-4 text-sm text-ink-2">Only counts are kept here, never what callers said. The counts start again when Neha is restarted.</p>
      </Card>
    </div>
  );
}
