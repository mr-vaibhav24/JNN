import { Badge, Card, Kpi, KpiRow, PageHead, Progress, type Tone } from "@/components/polaris/ui";
import { SampleTable } from "./sample-table";

// Made-up rows. Real data comes with JNN-017 and JNN-018.
const rows: { id: string; problem: string; tone: Tone; status: string; worker: string }[] = [
  { id: "TEST-001", problem: "Street light", tone: "todo", status: "To do", worker: "Needs worker" },
  { id: "TEST-002", problem: "Cleaning", tone: "progress", status: "In progress", worker: "Test worker A" },
  { id: "TEST-003", problem: "Drain", tone: "approval", status: "Waiting for citizen", worker: "Test worker B" },
  { id: "TEST-004", problem: "Road", tone: "delayed", status: "Delayed", worker: "Test worker A" },
  { id: "TEST-005", problem: "Street light", tone: "closed", status: "Closed", worker: "Test worker B" },
];

export default function SampleDashboard() {
  const count = (tone: Tone) => rows.filter((r) => r.tone === tone).length;
  return (
    <div className="space-y-5">
      <PageHead title="Ward dashboard"><Badge tone="progress">Sample only: this is made-up data</Badge></PageHead>
      <KpiRow>
        <Kpi icon="list" label="All complaints" value={rows.length} />
        <Kpi icon="tools" tone="progress" label="In progress" value={count("progress")} />
        <Kpi icon="user" tone="approval" label="Waiting for citizen" value={count("approval")} />
        <Kpi icon="clock" tone="delayed" label="Delayed" value={count("delayed")} />
        <Kpi icon="check" tone="closed" label="Closed" value={count("closed")} />
      </KpiRow>
      <Card title="Closed complaints">
        <Progress value={Math.round((count("closed") / rows.length) * 100)} label="Closed complaints" />
      </Card>
      <SampleTable
        rows={rows.map((r) => ({
          id: r.id,
          values: { id: r.id, problem: r.problem, status: r.status, worker: r.worker },
          show: { status: <Badge tone={r.tone}>{r.status}</Badge> },
        }))}
      />
    </div>
  );
}
