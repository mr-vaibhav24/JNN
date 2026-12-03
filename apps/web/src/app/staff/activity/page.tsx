"use client";

import { useEffect, useState } from "react";
import { Button, control, Empty, Loading, PageHead } from "@/components/polaris/ui";
import { Table } from "@/components/polaris/table";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import type { Messages } from "@/lib/messages";
import { useStaff } from "../context";

type Row = { id: number; actor: string | null; role: string | null; action: string; target: string | null; at: string };
const PAGE = 50;

/** Words for a saved code, such as LOGIN. A new code is shown as it is. */
const wordsFor = (t: Messages, kind: "action" | "role", code: string) => (t as Record<string, string>)[`${kind}_${code}`] ?? code;

export default function ActivityPage() {
  const { t, locale } = useText();
  const { admin } = useStaff();
  const [ask, setAsk] = useState<{ action: string; before: number | null }>({ action: "", before: null });
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const actions = Object.keys(t).filter((k) => k.startsWith("action_")).map((k) => k.slice(7));

  useEffect(() => {
    let active = true;
    if (!admin) return;
    const filter = new URLSearchParams();
    if (ask.action) filter.set("action", ask.action);
    if (ask.before) filter.set("before", String(ask.before));
    api<Row[]>(`/staff/activity?${filter}`, { login: true }).then(
      (r) => { if (active) { setRows(r); setError(null); } }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [admin, ask, t]);

  if (!admin) return <ErrorNote text={t.error_allowed} />;
  const last = rows?.at(-1);
  return (
    <>
      <PageHead title={t.activity} help={t.activityHelp}>
        <select aria-label={t.whatWord} className={`${control} w-full sm:w-72`} value={ask.action} onChange={(e) => setAsk({ action: e.target.value, before: null })}>
          <option value="">{t.everyAction}</option>
          {actions.map((a) => <option key={a} value={a}>{wordsFor(t, "action", a)}</option>)}
        </select>
      </PageHead>
      <ErrorNote text={error} />
      {!rows ? (error ? null : <Loading text={t.wait} />) : rows.length === 0 ? <Empty icon="history" text={t.nothingYet} /> : (
        <Table label={t.activity} head={[t.whenWord, t.whoWord, t.whatWord, t.aboutWord]}>
          {rows.map((r) => (
            <tr key={r.id} className="border-t border-line hover:bg-subdued">
              <td className="whitespace-nowrap px-4 py-3 text-ink-2">{showTime(r.at, locale)}</td>
              <td className="px-4 py-3">{r.actor ?? t.system}{r.role ? <span className="block text-xs text-ink-2">{wordsFor(t, "role", r.role)}</span> : null}</td>
              <td className="px-4 py-3">{wordsFor(t, "action", r.action)}</td>
              <td className="px-4 py-3">{r.target?.replace(/^W(?=\d+$)/, `${t.ward} `) ?? ""}</td>
            </tr>
          ))}
        </Table>
      )}
      {rows && (ask.before !== null || rows.length === PAGE) ? (
        <div className="flex gap-2">
          <Button disabled={ask.before === null} onClick={() => setAsk({ ...ask, before: null })}>{t.newest}</Button>
          <Button disabled={rows.length < PAGE || !last} onClick={() => setAsk({ ...ask, before: last?.id ?? null })}>{t.older}</Button>
        </div>
      ) : null}
    </>
  );
}
