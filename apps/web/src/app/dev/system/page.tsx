import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Badge, Card } from "@/components/polaris/ui";
import { checkHealth } from "@/lib/health";

// Fixed local addresses, so nobody can point this page at another server.
const services = [
  { name: "Main server", url: "http://127.0.0.1:8000/health" },
  { name: "Neha voice service", url: "http://127.0.0.1:8100/health" },
];

export default async function SystemPage() {
  if (process.env.NODE_ENV === "production") notFound();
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
            <p className="mt-2 text-sm text-ink-2">{s.url}</p>
          </Card>
        ))}
      </div>
      <p className="text-sm text-ink-2">Not checked yet: database, job queue and Neha costs. These come with later tickets.</p>
    </div>
  );
}
