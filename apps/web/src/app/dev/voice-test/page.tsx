import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { connection } from "next/server";
import { Card, PageHead } from "@/components/polaris/ui";
import { checkModels } from "@/lib/health";
import { readResults, type Results } from "@/lib/test-sounds";
import { VoiceTry } from "./try";

const SPEECH = `${process.env.JNN_SPEECH_URL ?? "http://127.0.0.1:8002"}/health`;
// The gate writes its results here: python -m speech.gate run <model> testsets/results/<model>.json
const RESULTS = path.join(process.cwd(), "..", "speech", "testsets", "results");
const SETS = [["clean_hindi", "Clear Hindi"], ["telephone", "Telephone sound"], ["mixed", "Hindi and English mixed"], ["places", "Place names"]] as const;
const MEASURES = [["wer", "Words wrong"], ["entity", "Places and numbers wrong"]] as const;

async function allResults(): Promise<Results[]> {
  try {
    const files = (await readdir(RESULTS)).filter((f) => /^[a-z0-9-]{2,40}\.json$/.test(f)).sort();
    const read = await Promise.all(files.map(async (f) => readResults(f.slice(0, -5), JSON.parse(await readFile(path.join(RESULTS, f), "utf8")))));
    return read.filter((r): r is Results => r !== null);
  } catch {
    return [];
  }
}

const percent = (n: number) => `${Math.round(n * 100)}%`;

export default async function VoiceTestPage() {
  await connection();
  const [models, results] = await Promise.all([checkModels(SPEECH), allResults()]);
  return (
    <div className="space-y-5">
      <PageHead title="Voice test" help="Hear Neha's voice, test her hearing with your own voice, and see how each hearing model did on the fixed test sounds (JNN-056)." />
      <VoiceTry running={models !== null} hearing={models?.hearing ?? null} />
      <Card title="Test sounds: how often the hearing is wrong" icon="chart">
        {results.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[36rem] text-sm">
              <caption className="mb-3 text-left text-ink-2">Lower is better. A wrong place or number counts three times. A new model may be used only if it is not worse on any set.</caption>
              <thead>
                <tr className="border-b border-line text-left text-ink-2">
                  <th scope="col" className="py-2 pr-3 font-medium">Test set</th>
                  {results.map((r) => MEASURES.map(([key, name]) => <th key={r.model + key} scope="col" className="py-2 pr-3 text-right font-medium">{r.model}<br /><span className="font-normal">{name}</span></th>))}
                </tr>
              </thead>
              <tbody>
                {SETS.map(([key, name]) => (
                  <tr key={key} className="border-b border-line last:border-0">
                    <th scope="row" className="py-2 pr-3 text-left font-medium">{name} <span className="font-normal text-ink-2">({results[0]?.sets[key]?.rows ?? 0} sentences)</span></th>
                    {results.map((r) => MEASURES.map(([m]) => <td key={r.model + m} className="py-2 pr-3 text-right tabular-nums">{r.sets[key] ? percent(r.sets[key][m]) : "–"}</td>))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-ink-2">No results yet. Run the test sounds on the speech server&apos;s computer: <code>python -m speech.gate run whisper-small testsets/results/whisper-small.json</code></p>
        )}
        <p className="mt-4 text-sm text-ink-2">The test sentences are made by the computer voice, so real callers will be harder. Real voices are added only with the speaker&apos;s consent, and never used for training.</p>
      </Card>
    </div>
  );
}
