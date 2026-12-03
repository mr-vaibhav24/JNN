"use client";

import { useEffect, useState } from "react";
import { Button, Card, Empty, Loading, PageHead } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

type CallBack = { id: string; ward_no: number; name: string; language: "en" | "hi"; tries: number; created_at: string };

export default function CallBacksPage() {
  const { t, locale } = useText();
  const { query } = useStaff();
  const [items, setItems] = useState<CallBack[] | null>(null);
  const [numbers, setNumbers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [again, setAgain] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<CallBack[]>(`/staff/callbacks?${query}`, { login: true }).then(
      (x) => { if (active) setItems(x); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [query, again, t]);

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }
  const show = (id: string) => run(async () => {
    const { mobile } = await api<{ mobile: string }>(`/staff/callbacks/${id}/number`, { login: true, method: "POST" });
    setNumbers((old) => ({ ...old, [id]: mobile }));
  });
  const finish = (id: string, reached: boolean) => run(async () => {
    await api(`/staff/callbacks/${id}/result`, { login: true, body: { reached } });
    setAgain((n) => n + 1);
  });

  return (
    <>
      <PageHead title={t.callbacks} help={`${t.callbacksHelp} ${t.viewRecorded}`} />
      <ErrorNote text={error} />
      {items === null ? error ? null : <Loading text={t.wait} /> : items.length === 0 ? <Empty icon="phone" text={t.noCallbacks} /> : null}
      <ul className="grid gap-3 md:grid-cols-2">
        {items?.map((x) => (
          <li key={x.id}>
            <Card title={x.name}>
              <div className="flex flex-col gap-3 text-sm">
                <p className="text-ink-2">{t.ward} {x.ward_no} · {x.language === "hi" ? "हिन्दी" : "English"} · {showTime(x.created_at, locale)} · {t.triesWord}: {x.tries}/3</p>
                {numbers[x.id] ? (
                  <>
                    <a className="inline-flex min-h-11 items-center text-lg font-semibold underline" href={`tel:${numbers[x.id]}`}>{numbers[x.id]}</a>
                    <span className="flex gap-2">
                      <Button kind="primary" disabled={busy} onClick={() => finish(x.id, true)}>{t.reached}</Button>
                      <Button disabled={busy} onClick={() => finish(x.id, false)}>{t.noAnswer}</Button>
                    </span>
                  </>
                ) : <div><Button disabled={busy} onClick={() => show(x.id)}>{t.showNumber}</Button></div>}
              </div>
            </Card>
          </li>
        ))}
      </ul>
    </>
  );
}
