"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Icon } from "@/components/icon";
import { MobileInput } from "@/components/mobile-input";
import { ArchIcon, Button, Check, control, Field, StepRow, Ways } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { shrinkPhoto, useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";
import { onlyOn, useSwitches } from "@/lib/switches";
import type { Ward } from "@/lib/wards";
import { PhotoPicker, type Photo } from "./photos";
import { PlaceFinder, type Spot } from "./place";

type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };
type Catalog = { categories: Category[]; wards: Ward[] };

const wide = `${control} min-h-12 w-full`;
const LAST = 3;
const empty = { description: "", address: "", landmark: "", name: "", mobile: "", consent: false, directory: false };

export default function ComplainPage() {
  const [round, setRound] = useState(0);
  function again() {
    window.history.replaceState(null, "", window.location.pathname);
    window.scrollTo(0, 0);
    setRound(round + 1); // a new form, with nothing in it
  }
  return <ComplainForm key={round} again={again} />;
}

/** Four short steps. All of them stay on the page, so nothing that was typed is lost. */
function ComplainForm({ again }: { again: () => void }) {
  const { t, locale } = useText();
  const switches = useSwitches();
  const [catalog, setCatalog] = useState<Catalog>({ categories: [], wards: [] });
  const [step, setStep] = useState(0);
  const [checked, setChecked] = useState(false); // the last step was reached once
  const [chosen, setChosen] = useState<number[]>([]); // kind, finer kind, finest kind
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [spot, setSpot] = useState<Spot | null>(null);
  const [text, setText] = useState(empty);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState("");
  const [copied, setCopied] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const moved = useRef(false);
  const key = useRef(""); // same key on every retry, so two presses make one complaint

  useEffect(() => {
    let active = true;
    api<Catalog>("/public/catalog").then(
      (c) => {
        if (!active) return;
        setCatalog(c);
        // The address may name the kind of problem, and the exact one: /complain#type-3 or #type-3-17
        const [, kind, exact] = /^#type-(\d+)(?:-(\d+))?$/.exec(window.location.hash) ?? [];
        const asked = Number(kind), finer = Number(exact);
        if (c.categories.some((x) => x.id === asked && x.parent_id === null)) {
          const path = c.categories.some((x) => x.id === finer && x.parent_id === asked) ? [asked, finer] : [asked];
          setChosen((old) => (old.length ? old : path));
        }
        // A ward's own page sends its number: /complain?ward=144. The ward is then already chosen.
        const ward = c.wards.find((w) => w.ward_no === Number(new URLSearchParams(window.location.search).get("ward")));
        if (ward) setSpot((old) => old ?? { ward, colony: null, place: null });
      },
      (e: unknown) => { if (active) setError(errorText(e, t)); },
    );
    return () => { active = false; };
  }, [t]);

  // The phone's back button goes one step back, not away from the form.
  useEffect(() => {
    const numberInAddress = () => Number(/^#step-([2-4])$/.exec(window.location.hash)?.[1] ?? 1) - 1;
    if (numberInAddress() > 0) window.history.replaceState(window.history.state, "", window.location.pathname); // a reload starts again
    const back = () => setStep(numberInAddress());
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, []);

  // A screen reader hears the name of the new step, and the top of it is shown.
  useEffect(() => {
    if (moved.current) form.current?.querySelector<HTMLElement>(`[data-step="${step}"] h2`)?.focus();
    moved.current = true;
  }, [step]);

  const nameOf = (c: Category) => (locale === "hi" ? c.name_hi : c.name_en);
  const kinds = catalog.categories.filter((c) => c.parent_id === null);
  const finer = chosen.slice(0, 2).map((parent) => catalog.categories.filter((c) => c.parent_id === parent)).filter((list) => list.length > 0);
  const picked = chosen.map((id) => catalog.categories.find((c) => c.id === id)).filter((c) => c !== undefined);
  const put = (change: Partial<typeof empty>) => setText((old) => ({ ...old, ...change }));

  function go(to: number) {
    setError(null);
    if (to === LAST) setChecked(true);
    window.history.pushState(null, "", to ? `#step-${to + 1}` : window.location.pathname);
    setStep(to);
  }

  /** The first problem in a step is shown next to its box. */
  function isReady(n: number): boolean {
    if (n === 1 && !spot) {
      setError(t.wardFirst);
      return false;
    }
    const boxes = form.current?.querySelectorAll<HTMLInputElement>(`[data-step="${n}"] :is(input, textarea)`) ?? [];
    return [...boxes].every((box) => box.reportValidity());
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (step < LAST) {
      if (isReady(step)) go(checked ? LAST : step + 1);
      return;
    }
    if (busy) return;
    const missing = [0, 1, 2].find((n) => !isReady(n)); // a box may have been emptied after it was checked
    if (missing !== undefined) return go(missing);
    if (!spot) return;
    setBusy(true);
    key.current ||= crypto.randomUUID();
    try {
      const body = new FormData();
      body.set("data", JSON.stringify({
        key: key.current,
        name: text.name.trim(), mobile: text.mobile.trim(), ward_id: spot.ward.id,
        category_id: chosen[0], subcategory1_id: chosen[1] ?? null, subcategory2_id: chosen[2] ?? null,
        description: text.description.trim(), colony: spot.colony, address: text.address.trim(),
        landmark: text.landmark.trim() || null, lat: spot.place?.lat ?? null, lon: spot.place?.lon ?? null,
        consent: text.consent, directory: text.directory, language: locale,
      }));
      for (const { file } of photos) {
        const small = await shrinkPhoto(file).catch(() => null);
        if (!small) throw new Error("photos");
        body.append("photos", small, "photo.jpg");
      }
      const answer = await api<{ ticket_code: string }>("/public/complaints", { form: body });
      setReceipt(answer.ticket_code);
    } catch (e) {
      setError(e instanceof Error && e.message === "photos" ? t.error_photo : errorText(e, t));
    }
    setBusy(false);
  }

  if (receipt) {
    return (
      <PublicPage title={t.receiptTitle} quiet>
        <section className="rise jaali flex flex-col items-center gap-4 overflow-hidden rounded-3xl border border-line bg-card p-6 text-center shadow-lift sm:p-10">
          <span className="grid size-20 place-items-center rounded-full bg-[var(--closed-bg)] text-[var(--closed)]"><Icon name="check" size={40} /></span>
          <p className="text-ink-2">{t.receiptText}</p>
          <p className="rounded-2xl bg-wall px-6 py-3 font-mono text-3xl font-semibold text-brand sm:text-4xl">{receipt}</p>
          <div className="flex flex-wrap justify-center gap-3">
            <Button onClick={() => void navigator.clipboard?.writeText(receipt).then(() => setCopied(true), () => undefined)}><span className="flex items-center gap-2"><Icon name={copied ? "check" : "copy"} size={18} />{copied ? t.copied : t.copy}</span></Button>
            <Link href={`/track#${receipt}`} className="flex min-h-11 items-center gap-2 rounded-xl bg-brand px-5 text-sm font-medium text-on-brand hover:bg-[var(--brand-2)]">{t.followIt}<Icon name="arrow" size={18} /></Link>
          </div>
        </section>
        <section aria-labelledby="after" className="flex flex-col gap-3 pt-2">
          <h2 id="after" className="font-display text-2xl text-brand">{t.afterTitle}</h2>
          <ol className="grid gap-3 sm:grid-cols-3">
            {([["tools", t.after1], ["search", t.after2], ["check", t.after3]] as const).map(([icon, words]) => <li key={icon} className="flex items-center gap-3 rounded-2xl border border-line bg-card p-4 text-sm sm:flex-col sm:items-start"><ArchIcon icon={icon} size={40} />{words}</li>)}
          </ol>
        </section>
        <div className="self-center"><Button onClick={again}>{t.another}</Button></div>
      </PublicPage>
    );
  }

  const names = [t.step1, t.step2, t.step3, t.step4];
  return (
    <PublicPage title={t.complainTitle} wide quiet>
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <form ref={form} onSubmit={submit} noValidate className="flex min-w-0 flex-col gap-5 rounded-3xl border border-line bg-card p-4 shadow-soft sm:p-8">
          <StepRow label={t.stepsName} names={names} done={step} at={step} onPick={go} />

          <Part n={0} at={step} title={t.step1Title}>
            <fieldset>
              <legend className="sr-only">{t.category}</legend>
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-4 sm:gap-3">
                {kinds.map((c) => (
                  <label key={c.id} className="lift relative flex min-h-28 flex-col items-center justify-center gap-2 rounded-2xl border-2 border-line bg-card p-2 text-center text-xs font-medium has-[:checked]:border-brand has-[:checked]:bg-wall has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand sm:text-sm">
                    <input type="radio" name="kind" required className="absolute inset-0 !m-0 !size-full cursor-pointer opacity-0" checked={chosen[0] === c.id} onChange={() => setChosen([c.id])} />
                    <ArchIcon icon={kindIcon(c.name_en)} size={48} />{nameOf(c)}
                  </label>
                ))}
              </div>
            </fieldset>
            {finer.map((list, level) => (
              <fieldset key={level} className="rise text-sm">
                <legend className="mb-2 font-medium">{t.closest}</legend>
                <div className="flex flex-wrap gap-2">
                  {[...list.map((c) => ({ id: c.id, name: nameOf(c) })), { id: 0, name: t.notSure }].map((c) => (
                    <label key={c.id} className="flex min-h-11 items-center gap-2 rounded-full border border-line bg-card py-1 pl-3 pr-4 hover:border-rose has-[:checked]:border-brand has-[:checked]:bg-wall has-[:checked]:font-medium">
                      <input type="radio" className="!mt-0" name={`finer${level}`} checked={(chosen[level + 1] ?? 0) === c.id} onChange={() => setChosen([...chosen.slice(0, level + 1), ...(c.id ? [c.id] : [])])} />{c.name}
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}
            <Field label={t.description} help={t.descriptionHelp}>
              <textarea className={`${wide} py-3`} name="description" rows={4} required minLength={5} maxLength={2000} value={text.description} onChange={(e) => put({ description: e.target.value })} />
            </Field>
            <PhotoPicker photos={photos} onChange={setPhotos} />
          </Part>

          <Part n={1} at={step} title={t.step2Title}>
            <PlaceFinder wards={catalog.wards} spot={spot} onPick={(next) => { setSpot(next); setError(null); }} />
            <Field label={t.address} help={t.addressHelp}><input className={wide} name="address" required minLength={3} maxLength={300} value={text.address} onChange={(e) => put({ address: e.target.value })} /></Field>
            <Field label={t.landmark} help={t.landmarkHelp}><input className={wide} name="landmark" maxLength={200} value={text.landmark} onChange={(e) => put({ landmark: e.target.value })} /></Field>
          </Part>

          <Part n={2} at={step} title={t.step3Title}>
            <Field label={t.name}><input className={wide} name="name" autoComplete="name" required minLength={2} maxLength={100} value={text.name} onChange={(e) => put({ name: e.target.value })} /></Field>
            <Field label={t.mobile} help={t.mobileHelp}><MobileInput name="mobile" value={text.mobile} onChange={(e) => put({ mobile: e.target.value })} /></Field>
            <p className="flex gap-3 rounded-xl bg-subdued p-4 text-sm text-ink-2"><span className="text-rose"><Icon name="lock" /></span><span>{t.privacyWhat} <Link className="underline" href="/privacy" target="_blank">{t.goPrivacy}</Link></span></p>
            <Check name="consent" required checked={text.consent} onChange={(e) => put({ consent: e.target.checked })}>{t.consent}</Check>
            <Check name="directory" checked={text.directory} onChange={(e) => put({ directory: e.target.checked })}>{t.directory}</Check>
          </Part>

          <Part n={LAST} at={step} title={t.step4Title} help={t.step4Help}>
            <Told title={t.step1} change={t.edit} onChange={() => go(0)}>
              <p className="flex items-center gap-3">{picked[0] ? <ArchIcon icon={kindIcon(picked[0].name_en)} size={40} /> : null}<strong>{picked.map(nameOf).join(" · ")}</strong></p>
              <p className="whitespace-pre-wrap break-words">{text.description}</p>
              {photos.length ? (
                <ul className="flex gap-2">
                  {/* eslint-disable-next-line @next/next/no-img-element -- photos on this phone, not from a server */}
                  {photos.map((p, n) => <li key={p.url}><img src={p.url} alt={`${t.pickedPhotos} ${n + 1}`} className="size-16 rounded-xl object-cover" /></li>)}
                </ul>
              ) : <p className="text-ink-2">{t.noPhotos}</p>}
            </Told>
            <Told title={t.step2} change={t.edit} onChange={() => go(1)}>
              {spot ? <p><strong>{t.ward} {spot.ward.ward_no}</strong> · {[spot.colony, spot.ward.name].filter(Boolean).join(" · ")}</p> : null}
              <p className="break-words">{text.address}{text.landmark ? <span className="block text-ink-2">{text.landmark}</span> : null}</p>
            </Told>
            <Told title={t.step3} change={t.edit} onChange={() => go(2)}>
              <p><strong>{text.name}</strong> · <span className="tabular-nums">{text.mobile}</span></p>
              {text.directory ? <p className="text-ink-2">{t.directory}</p> : null}
            </Told>
          </Part>

          <ErrorNote text={error} />
          <div className="sticky bottom-0 -mx-4 -mb-4 flex gap-3 rounded-b-3xl border-t border-line bg-card p-4 sm:-mx-8 sm:-mb-8 sm:px-8 sm:py-5">
            {step > 0 ? <Button className="min-h-13" onClick={() => go(step - 1)}>{t.back}</Button> : null}
            <Button kind="primary" type="submit" className="min-h-13 flex-1 text-base" loading={busy} loadingLabel={t.wait}>{step === LAST ? t.submit : checked ? t.backToCheck : t.next}</Button>
          </div>
        </form>
        <aside className="hidden flex-col gap-4 lg:sticky lg:top-24 lg:flex">
          <h2 className="font-display text-xl text-brand">{t.callInstead}</h2>
          <Ways items={onlyOn([["/talk-to-neha", "mic", t.nehaTitle], ["/call-back", "phone", t.callTitle]] as const, switches, (x) => x[0])} />
          <ul className="jaali flex flex-col gap-4 overflow-hidden rounded-2xl bg-wall p-5 text-sm">
            {([["camera", t.trust1, t.trust1Text], ["bell", t.trust2, t.trust2Text], ["lock", t.trust3, t.trust3Text]] as const).map(([icon, name, words]) => (
              <li key={name} className="flex gap-3"><span className="text-rose"><Icon name={icon} /></span><span><strong className="block">{name}</strong><span className="text-ink-2">{words}</span></span></li>
            ))}
          </ul>
        </aside>
      </div>
    </PublicPage>
  );
}

function Part({ n, at, title, help, children }: { n: number; at: number; title: string; help?: string; children: ReactNode }) {
  return (
    <div data-step={n} hidden={n !== at} className="flex flex-col gap-5 [&[hidden]]:hidden">
      <div>
        <h2 tabIndex={-1} className="scroll-mt-24 font-display text-2xl text-brand outline-none sm:text-3xl">{title}</h2>
        {help ? <p className="mt-1 text-sm text-ink-2">{help}</p> : null}
      </div>
      {children}
    </div>
  );
}

function Told({ title, change, onChange, children }: { title: string; change: string; onChange: () => void; children: ReactNode }) {
  return (
    <section className="rounded-2xl border border-line p-4 text-sm">
      <div className="mb-1 flex items-center justify-between gap-3">
        <h3 className="text-ink-2">{title}</h3>
        <button type="button" aria-label={`${change}: ${title}`} onClick={onChange} className="flex min-h-11 items-center gap-2 rounded-xl px-3 font-medium text-rose hover:bg-subdued"><Icon name="edit" size={16} />{change}</button>
      </div>
      <div className="flex flex-col gap-2">{children}</div>
    </section>
  );
}
