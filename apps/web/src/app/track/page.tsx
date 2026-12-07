"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { MobileInput } from "@/components/mobile-input";
import { ArchIcon, Button, Card, control, Field, StepRow, Timeline } from "@/components/polaris/ui";
import { ErrorNote, label, PublicPage, showTime, StatusBadge } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { eventIcon, kindIcon } from "@/lib/kinds";

type Tracking = {
  status: string; ward_no: number; category_en: string; category_hi: string; worker: string | null;
  created_at: string; events: { kind: string; at: string }[];
};
type Mine = { ticket_code: string; status: string };
const wide = `${control} w-full`;

/** Where a complaint stands: how many steps are finished, and which one is now. */
const reached: Record<string, [done: number, at: number]> = { TODO: [1, 0], REOPENED: [1, 0], IN_PROGRESS: [1, 1], PENDING_APPROVAL: [2, 2], CLOSED: [4, 4], AUTO_CLOSED: [4, 4] };

/** Four steps from filing to the end. A joined complaint follows its main complaint, so it has none. */
function Steps({ status }: { status: string }) {
  const { t } = useText();
  const now = reached[status];
  return now ? <StepRow label={t.stepsName} names={[t.stepFiled, t.stepWork, t.stepYou, t.stepDone]} done={now[0]} at={now[1]} /> : null;
}

export default function TrackPage() {
  const { t, locale } = useText();
  const [code, setCode] = useState("");
  const [found, setFound] = useState<Tracking | null>(null);
  const [shown, setShown] = useState(""); // the number of the complaint on the page, not of the one being typed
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
    const answer = await api<Tracking>("/public/track", { body: { ticket_code: full } });
    setShown(full);
    setFound(answer);
  });

  // The first page and the receipt open this page as /track#JNN-0012130.
  useEffect(() => {
    const asked = /^#(?:JNN-?)?(\d{1,7})$/i.exec(window.location.hash)?.[1];
    if (!asked) return;
    const full = `JNN-${asked.padStart(7, "0")}`;
    let active = true;
    api<Tracking>("/public/track", { body: { ticket_code: full } }).then(
      (answer) => { if (active) { setCode(full); setShown(full); setFound(answer); } },
      (e: unknown) => { if (active) { setCode(full); setError(errorText(e, t)); } });
    return () => { active = false; };
  }, [t]);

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
    <PublicPage title={t.trackTitle} help={t.trackHelp} wide>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="flex min-w-0 flex-col gap-5">
          <Card>
            <form className="flex flex-col gap-3 sm:flex-row sm:items-end" onSubmit={(e) => { e.preventDefault(); void look(code); }}>
              <div className="flex-1">
                <Field label={t.ticketCode}>
                  <input className={`${wide} min-h-13 font-mono !text-lg`} value={code} placeholder="JNN-0012130" required maxLength={20} autoComplete="off" onChange={(e) => setCode(e.target.value)} />
                </Field>
              </div>
              <Button kind="primary" type="submit" className="min-h-13" loading={busy} loadingLabel={t.wait}>{t.track}</Button>
            </form>
          </Card>
          <ErrorNote text={error} />
          {found ? (
            <section aria-label={shown} className="rise overflow-hidden rounded-3xl border border-line bg-card shadow-soft">
              <div className="jaali flex flex-wrap items-center gap-4 bg-wall p-5 text-brand sm:p-6">
                <ArchIcon icon={kindIcon(found.category_en)} size={56} />
                <div className="min-w-0 flex-1">
                  <h2 className="font-mono text-2xl font-semibold">{shown}</h2>
                  <p className="text-sm text-ink-2">{locale === "hi" ? found.category_hi : found.category_en} · {t.ward} {found.ward_no}</p>
                </div>
                <StatusBadge status={found.status} />
              </div>
              <div className="flex flex-col gap-6 p-5 text-sm sm:p-6">
                <Steps status={found.status} />
                <dl className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl bg-subdued p-3"><dt className="flex items-center gap-3 text-ink-2"><span className="text-rose" aria-hidden="true"><Icon name="calendar" /></span>{t.filedOn}</dt><dd className="pl-9 font-medium">{showTime(found.created_at, locale)}</dd></div>
                  {found.worker ? <div className="rounded-xl bg-subdued p-3"><dt className="flex items-center gap-3 text-ink-2"><span className="text-rose" aria-hidden="true"><Icon name="user" /></span>{t.workerName}</dt><dd className="pl-9 font-medium">{found.worker}</dd></div> : null}
                </dl>
                <div>
                  <h3 className="mb-3 text-base font-semibold">{t.timeline}</h3>
                  <Timeline items={found.events.map((e) => ({ icon: eventIcon(e.kind), title: label(t, "event", e.kind), text: showTime(e.at, locale) }))} />
                </div>
              </div>
            </section>
          ) : null}
        </div>
        <Card icon="phone" title={t.forgot}>
          <form className="flex flex-col gap-3" onSubmit={submitOtp}>
            <p className="text-sm text-ink-2">{t.forgotHelp}</p>
            <Field label={t.mobile}>
              <MobileInput value={mobile}
                onChange={(e) => { setMobile(e.target.value); setSent(false); setMine(null); }} />
            </Field>
            {sent ? (
              <>
                <p role="status" className="text-sm text-ink-2">{t.codeSent}</p>
                <Field label={t.code}><input className={`${wide} min-h-12 !text-lg tracking-[0.3em]`} name="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
              </>
            ) : null}
            <Button type="submit" loading={busy} loadingLabel={t.wait}>{sent ? t.showMine : t.sendCode}</Button>
          </form>
          {mine?.length === 0 ? <p className="mt-3 text-sm">{t.noTickets}</p> : null}
          <ul className="mt-3 flex flex-col gap-2">
            {mine?.map((m) => (
              <li key={m.ticket_code}>
                <button type="button" className="lift flex min-h-14 w-full items-center justify-between gap-3 rounded-xl border border-line px-4 text-sm" onClick={() => look(m.ticket_code)}><strong className="font-mono">{m.ticket_code}</strong><StatusBadge status={m.status} /></button>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </PublicPage>
  );
}
