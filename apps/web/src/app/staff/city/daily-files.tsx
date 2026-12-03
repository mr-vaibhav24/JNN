"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { Button, Card } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, errorText, saveFile } from "@/lib/api";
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
      await saveFile(`/staff/exports/${day}/${kind}`, `jnn-${kind}-${day}.xlsx`);
    } catch (e) {
      setError(errorText(e, t));
    }
  }

  const days = [...new Set(files?.map((f) => f.day))];
  const names = { tickets: t.complaints, workers: t.dailyWorkers, calls: t.dailyCalls };
  return (
    <Card icon="calendar" title={t.dailyFiles}>
      <div className="flex flex-col gap-2 text-sm">
        <p className="text-ink-2">{t.dailyHelp}</p>
        <ErrorNote text={error} />
        {files?.length === 0 ? <p>{t.noFiles}</p> : null}
        {days.length > 0 ? (
          <ul tabIndex={0} aria-label={t.dailyFiles} className="flex max-h-96 flex-col gap-2 overflow-y-auto pr-1">
            {days.map((day) => (
              <li key={day} className="flex flex-wrap items-center gap-2 rounded-2xl border border-line p-3">
                <span className="flex min-w-36 items-center gap-2 font-medium"><span className="text-rose"><Icon name="calendar" size={18} /></span>{day}</span>
                {files?.filter((f) => f.day === day).map((f) => (
                  <Button key={f.kind} aria-label={`${f.day} · ${f.rows} ${names[f.kind]}`} onClick={() => save(f)}><span className="flex items-center gap-2"><Icon name="download" size={18} />{names[f.kind]}<span className="text-ink-2 tabular-nums">{f.rows}</span></span></Button>
                ))}
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </Card>
  );
}
