"use client";

import { useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, label, PublicPage, showTime, StatusBadge } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

type Tracking = {
  status: string; ward_no: number; category_en: string; category_hi: string; worker: string | null;
  created_at: string; events: { kind: string; at: string }[];
};
type Mine = { ticket_code: string; status: string };
const wide = `${control} w-full`;

const reached: Record<string, number> = { TODO: 0, REOPENED: 0, IN_PROGRESS: 1, PENDING_APPROVAL: 2, CLOSED: 4, AUTO_CLOSED: 4 };

/** Four steps from filing to the end. A joined complaint follows its main complaint, so it has none. */
function Steps({ status }: { status: string }) {
  const { t } = useText();
  const at = reached[status];
  if (at === undefined) return null;
  return (
    <ol aria-label={t.stepsName} className="my-2 grid grid-cols-4 text-center text-xs">
      {[t.stepFiled, t.stepWork, t.stepYou, t.stepDone].map((name, n) => {
        const done = n < at || n === 0;
        return (
          <li key={name} aria-current={n === at || (at === 0 && n === 0) ? "step" : undefined} className="relative flex flex-col items-center gap-1">
            {n ? <span aria-hidden="true" className="absolute right-1/2 top-3.5 h-1 w-full" style={{ background: n <= at ? "var(--brand)" : "var(--line)" }} /> : null}
            <span aria-hidden="true" className={`relative z-10 grid size-8 place-items-center rounded-full border-2 ${done ? "border-brand bg-brand text-on-brand" : n === at ? "border-brand bg-card text-brand" : "border-line bg-card"}`}>
              {done ? <Icon name="check" size={16} /> : n + 1}
            </span>
            {name}
          </li>
        );
      })}
    </ol>
  );
}

export default function TrackPage() {
  const { t, locale } = useText();
  const [code, setCode] = useState("");
  const [found, setFound] = useState<Tracking | null>(null);
  const [mobile, setMobile] = useState("");
  const [sent, setSent] = useState(false);
  const [mine, setMine] = useState<Mine[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

  const look = (value: string) => run(async () => {
    setFound(null);
    // "12130" also works
    const digits = value.trim().toUpperCase().replace(/^JNN-?/, "");
    const full = `JNN-${digits.padStart(7, "0")}`;
    setCode(full);
    setFound(await api<Tracking>("/public/track", { body: { ticket_code: full } }));
  });

  function submitOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const otp = String(new FormData(event.currentTarget).get("otp") ?? "");
    void run(async () => {
      if (!sent) {
        await api("/auth/code", { body: { mobile, purpose: "TRACK" } });
        setSent(true);
      } else {
        setMine(await api<Mine[]>("/auth/code/tickets", { body: { mobile, code: otp } }));
      }
    });
  }

  return (
    <PublicPage title={t.trackTitle}>
      <Card>
        <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); void look(code); }}>
          <Field label={t.ticketCode}>
            <input className={wide} value={code} placeholder="JNN-0012130" required maxLength={20} onChange={(e) => setCode(e.target.value)} />
          </Field>
          <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.track}</Button>
        </form>
      </Card>
      <ErrorNote text={error} />
      {found ? (
        <Card title={code}>
          <div className="flex flex-col gap-2 text-sm">
            <p><StatusBadge status={found.status} /></p>
            <Steps status={found.status} />
            <p>{locale === "hi" ? found.category_hi : found.category_en} · {t.ward} {found.ward_no}</p>
            <p>{t.filedOn}: {showTime(found.created_at, locale)}</p>
            {found.worker ? <p>{t.workerName}: {found.worker}</p> : null}
            <h3 className="mt-2 font-semibold">{t.timeline}</h3>
            <ol className="flex flex-col gap-2 border-l-2 border-line pl-4">
              {found.events.map((e, i) => (
                <li key={i}>{label(t, "event", e.kind)}<br /><span className="text-ink-2">{showTime(e.at, locale)}</span></li>
              ))}
            </ol>
          </div>
        </Card>
      ) : null}
      <Card title={t.forgot}>
        <form className="flex flex-col gap-3" onSubmit={submitOtp}>
          <Field label={t.mobile}>
            <input className={wide} type="tel" inputMode="numeric" value={mobile} required maxLength={16}
              onChange={(e) => { setMobile(e.target.value); setSent(false); setMine(null); }} />
          </Field>
          {sent ? (
            <>
              <p className="text-sm text-ink-2">{t.codeSent}</p>
              <Field label={t.code}><input className={wide} name="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
            </>
          ) : null}
          <Button type="submit" loading={busy} loadingLabel={t.wait}>{sent ? t.showMine : t.sendCode}</Button>
        </form>
        {mine?.length === 0 ? <p className="mt-3 text-sm">{t.noTickets}</p> : null}
        <ul className="mt-3 flex flex-col gap-2">
          {mine?.map((m) => (
            <li key={m.ticket_code}>
              <Button className="w-full" onClick={() => look(m.ticket_code)}>{m.ticket_code} <StatusBadge status={m.status} /></Button>
            </li>
          ))}
        </ul>
      </Card>
    </PublicPage>
  );
}
