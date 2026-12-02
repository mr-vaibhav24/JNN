"use client";

import { useEffect, useState } from "react";
import { Button, Card } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";

type File = { day: string; kind: "tickets" | "workers" | "calls"; rows: number };

/** The Excel files the server makes every night. */
export function DailyFiles() {
  const { t } = useText();
  const [files, setFiles] = useState<File[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<File[]>("/staff/exports", { login: true }).then(
      (f) => { if (active) setFiles(f); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t]);

  async function save({ day, kind }: File) {
    setError(null);
    try {
      const url = URL.createObjectURL(await loadFile(`/staff/exports/${day}/${kind}`));
      const link = document.createElement("a");
      link.href = url;
      link.download = `jnn-${kind}-${day}.xlsx`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch (e) {
      setError(errorText(e, t));
    }
  }

  const names = { tickets: t.complaints, workers: t.dailyWorkers, calls: t.dailyCalls };
  return (
    <Card title={t.dailyFiles}>
      <div className="flex flex-col gap-2 text-sm">
        <p className="text-ink-2">{t.dailyHelp}</p>
        <ErrorNote text={error} />
        {files?.length === 0 ? <p>{t.noFiles}</p> : null}
        <span className="flex flex-wrap gap-2">
          {files?.map((f) => <Button key={f.day + f.kind} onClick={() => save(f)}>{f.day} · {f.rows} {names[f.kind]}</Button>)}
        </span>
      </div>
    </Card>
  );
}
