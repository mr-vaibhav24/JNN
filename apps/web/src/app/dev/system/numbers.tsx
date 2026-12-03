"use client";

import { useEffect, useState } from "react";
import { Badge, Card, Empty, Kpi, KpiRow, Loading } from "@/components/polaris/ui";
import { api, ApiError } from "@/lib/api";

type Health = {
  database: string; database_version: string; photo_storage: string;
  alerts_waiting: number; alerts_late: number; alerts_failed: number;
  privacy_requests: number; privacy_oldest_days: number; files_to_delete: number;
  jobs_waiting: number; jobs_failed: number; last_job_at: string | null;
  calls_now: number; calls_today: number; calls_month: number; filed_month: number;
  broken_month: number; minutes_month: number; cost_month: number | null;
};

/** Numbers from the server. The server gives them only to a DEV_ADMIN. */
export function ServerNumbers() {
  const [health, setHealth] = useState<Health | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    api<Health>("/dev/health", { login: true }).then(
      (h) => { if (active) setHealth(h); },
      (e: unknown) => {
        const known = e instanceof ApiError && [401, 403].includes(e.status);
        if (active) setProblem(known ? "Log in as a developer admin to see the numbers." : "The server did not answer.");
      });
    return () => { active = false; };
  }, []);

  if (problem) return <div role="alert"><Empty icon="lock" text={problem} /></div>;
  if (!health) return <Loading text="Please wait…" />;
  const show = (value: string) => <Badge tone={value === "up" ? "closed" : "delayed"}>{value === "up" ? "Running" : "Not running"}</Badge>;
  return (
    <>
      <div className="grid gap-3 md:grid-cols-2">
        <Card title={`Database (PostgreSQL ${health.database_version})`}>{show(health.database)}</Card>
        <Card title="Photo storage">{show(health.photo_storage)}</Card>
      </div>
      <KpiRow>
        <Kpi icon="bell" label="Alerts waiting" value={health.alerts_waiting} />
        <Kpi icon="clock" tone="progress" label="Alerts late" value={health.alerts_late} />
        <Kpi icon="warning" tone="delayed" label="Alerts failed" value={health.alerts_failed} />
        <Kpi icon="list" label="Jobs waiting" value={health.jobs_waiting} />
        <Kpi icon="warning" tone="delayed" label="Jobs failed" value={health.jobs_failed} />
        <Kpi icon="camera" label="Photos waiting to be deleted" value={health.files_to_delete} />
        <Kpi icon="lock" label="Deletion requests" value={health.privacy_requests} />
        <Kpi icon="calendar" label="Oldest deletion request (days)" value={health.privacy_oldest_days} />
        <Kpi icon="history" label="Last finished job" value={health.last_job_at ? new Date(health.last_job_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short" }) : "None"} />
      </KpiRow>
      <h2 className="font-display text-2xl text-brand">Neha</h2>
      <KpiRow>
        <Kpi icon="phone" tone="progress" label="Calls now" value={health.calls_now} />
        <Kpi icon="phone" label="Calls today" value={health.calls_today} />
        <Kpi icon="calendar" label="Calls in 30 days" value={health.calls_month} />
        <Kpi icon="form" tone="closed" label="Complaints filed by Neha in 30 days" value={health.filed_month} />
        <Kpi icon="phoneOff" tone="delayed" label="Broken calls in 30 days" value={health.broken_month} />
        <Kpi icon="clock" label="Minutes in 30 days" value={health.minutes_month} />
        <Kpi icon="chart" label="Cost in 30 days" value={health.cost_month === null ? "Not set" : `₹${health.cost_month.toLocaleString("en-IN")}`} />
      </KpiRow>
    </>
  );
}
