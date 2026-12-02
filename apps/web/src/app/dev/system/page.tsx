import { connection } from "next/server";
import { Badge, Card } from "@/components/polaris/ui";
import { checkHealth } from "@/lib/health";
import { ServerNumbers } from "./numbers";

// Addresses come from the server's own settings, so nobody can point this page at another server.
const services = [
  { name: "Main server", url: `${process.env.JNN_API_URL ?? "http://127.0.0.1:8000"}/health` },
  { name: "Neha voice service", url: `${process.env.JNN_VOICE_URL ?? "http://127.0.0.1:8100"}/health` },
];

export default async function SystemPage() {
  await connection();
  const results = await Promise.all(services.map(async (s) => ({ ...s, health: await checkHealth(s.url) })));
  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Server health</h1>
      <p className="text-ink-2">Refresh the page to check again.</p>
      <div className="grid gap-3 md:grid-cols-2">
        {results.map((s) => (
          <Card key={s.name} title={s.name}>
            <Badge tone={s.health === "up" ? "closed" : "delayed"}>{s.health === "up" ? "Running" : "Not running"}</Badge>
          </Card>
        ))}
      </div>
      <ServerNumbers />
      <p className="text-sm text-ink-2">Not checked yet: Neha costs. These come with later tickets.</p>
    </div>
  );
}
