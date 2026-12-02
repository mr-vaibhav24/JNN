import { Badge, Card, IndexTable, Kpi, Progress, type Tone } from "@/components/polaris/ui";

// Made-up rows. Real data comes with JNN-017 and JNN-018.
const rows: [string, string, Tone, string, string][] = [
  ["TEST-001", "Street light", "todo", "To do", "Needs worker"],
  ["TEST-002", "Cleaning", "progress", "In progress", "Test worker A"],
  ["TEST-003", "Drain", "approval", "Waiting for citizen", "Test worker B"],
  ["TEST-004", "Road", "delayed", "Delayed", "Test worker A"],
  ["TEST-005", "Street light", "closed", "Closed", "Test worker B"],
];

export default function SampleDashboard() {
  const count = (tone: Tone) => rows.filter((r) => r[2] === tone).length;
  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Ward dashboard</h1>
      <p><Badge tone="progress">Sample only: this is made-up data</Badge></p>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Kpi label="All complaints" value={rows.length} />
        <Kpi label="In progress" value={count("progress")} />
        <Kpi label="Waiting for citizen" value={count("approval")} />
        <Kpi label="Delayed" value={count("delayed")} />
        <Kpi label="Closed" value={count("closed")} />
      </div>
      <Card title="Closed complaints">
        <Progress value={Math.round((count("closed") / rows.length) * 100)} label="Closed complaints" />
      </Card>
      <IndexTable
        label="Sample complaints"
        head={["Ticket", "Problem", "Status", "Worker"]}
        rows={rows.map(([id, problem, tone, label, worker]) => ({
          key: id,
          cells: [<span key="i" className="font-mono">{id}</span>, problem, <Badge key="b" tone={tone}>{label}</Badge>, worker],
        }))}
      />
    </div>
  );
}
