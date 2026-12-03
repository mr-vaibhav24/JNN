"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { getPlace, shrinkPhoto, useText, type Place } from "@/lib/browser";

type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };
type Ward = { id: number; ward_no: number; name: string };
type Match = { ward_id: number; ward_no: number; name: string | null; name_hi: string | null };
type Catalog = { categories: Category[]; wards: Ward[] };

const wide = `${control} w-full`;

export default function ComplainPage() {
  const { t, locale } = useText();
  const [catalog, setCatalog] = useState<Catalog>({ categories: [], wards: [] });
  const [chosen, setChosen] = useState<number[]>([]); // category, sub-category, sub-sub-category
  const [ward, setWard] = useState("");
  const [colony, setColony] = useState("");
  const [matches, setMatches] = useState<Match[]>([]);
  const [place, setPlace] = useState<Place | null>(null);
  const [info, setInfo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"" | "place" | "colony" | "send">("");
  const [receipt, setReceipt] = useState("");
  const [pictures, setPictures] = useState<string[]>([]);
  const [copied, setCopied] = useState(false);
  const key = useRef(""); // same key on every retry, so two presses make one complaint

  useEffect(() => {
    let active = true;
    api<Catalog>("/public/catalog").then(
      (c) => {
        if (!active) return;
        setCatalog(c);
        // The address may name the kind of problem: /complain#type-3
        const asked = Number(/^#type-(\d+)$/.exec(window.location.hash)?.[1]);
        if (c.categories.some((x) => x.id === asked && x.parent_id === null)) setChosen((old) => (old.length ? old : [asked]));
      },
      (e: unknown) => { if (active) setError(errorText(e, t)); },
    );
    return () => { active = false; };
  }, [t]);

  useEffect(() => () => pictures.forEach((url) => URL.revokeObjectURL(url)), [pictures]);

  const nameOf = (c: Category) => (locale === "hi" ? c.name_hi : c.name_en);
  const levels = [null, ...chosen].slice(0, 3)
    .map((parent) => catalog.categories.filter((c) => c.parent_id === parent))
    .filter((options) => options.length > 0);

  async function findByPlace() {
    setBusy("place");
    setInfo("");
    try {
      const here = await getPlace();
      const found = await api<Match[]>("/public/ward", { body: here });
      const first = found[0];
      if (!first) throw new Error("no ward");
      setPlace(here);
      setWard(String(first.ward_id));
      setInfo(t.locationFound + first.ward_no);
    } catch {
      setPlace(null);
      setInfo(t.locationFailed);
    }
    setBusy("");
  }

  async function findByColony() {
    setBusy("colony");
    setInfo("");
    try {
      const found = await api<Match[]>("/public/ward", { body: { colony } });
      setMatches(found);
      if (found.length === 0) setInfo(t.noColony);
    } catch (e) {
      setInfo(errorText(e, t));
    }
    setBusy("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "").trim();
    setBusy("send");
    setError(null);
    key.current ||= crypto.randomUUID();
    try {
      const body = new FormData();
      body.set("data", JSON.stringify({
        key: key.current,
        name: value("name"), mobile: value("mobile"), ward_id: Number(ward),
        category_id: chosen[0], subcategory1_id: chosen[1] ?? null, subcategory2_id: chosen[2] ?? null,
        description: value("description"), colony: colony.trim() || null, address: value("address"),
        landmark: value("landmark") || null, lat: place?.lat ?? null, lon: place?.lon ?? null,
        consent: form.get("consent") === "on", directory: form.get("directory") === "on", language: locale,
      }));
      const photos = form.getAll("photos").filter((p): p is File => p instanceof File && p.size > 0);
      if (photos.length > 3) throw new Error("photos");
      for (const photo of photos) {
        const small = await shrinkPhoto(photo).catch(() => null);
        if (!small) throw new Error("photos");
        body.append("photos", small, "photo.jpg");
      }
      const answer = await api<{ ticket_code: string }>("/public/complaints", { form: body });
      setReceipt(answer.ticket_code);
    } catch (e) {
      setError(e instanceof Error && e.message === "photos" ? t.error_photo : errorText(e, t));
    }
    setBusy("");
  }

  if (receipt) {
    return (
      <PublicPage title={t.receiptTitle}>
        <Card>
          <div className="rise flex flex-col items-center gap-4 py-4 text-center">
            <span className="grid size-16 place-items-center rounded-full bg-[var(--closed-bg)] text-[var(--closed)]"><Icon name="check" size={32} /></span>
            <p>{t.receiptText}</p>
            <p className="font-mono text-3xl font-semibold">{receipt}</p>
            <Button onClick={() => void navigator.clipboard?.writeText(receipt).then(() => setCopied(true), () => undefined)}>{copied ? t.copied : t.copy}</Button>
            <Link className="underline" href="/track">{t.goTrack}</Link>
          </div>
        </Card>
      </PublicPage>
    );
  }

  return (
    <PublicPage title={t.complainTitle}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Card title={t.problem}>
          <div className="flex flex-col gap-3">
            {levels.map((options, level) => (
              <Field key={level} label={level === 0 ? t.category : t.subcategory}>
                <select
                  className={wide}
                  required={level === 0}
                  value={chosen[level] ?? ""}
                  onChange={(e) => setChosen([...chosen.slice(0, level), ...(e.target.value ? [Number(e.target.value)] : [])])}
                >
                  <option value="">{t.choose}</option>
                  {options.map((c) => <option key={c.id} value={c.id}>{nameOf(c)}</option>)}
                </select>
              </Field>
            ))}
            <Field label={t.description}>
              <textarea className={`${wide} py-2`} name="description" rows={3} required minLength={5} maxLength={2000} />
            </Field>
            <Field label={t.photos}>
              <input className={`${wide} py-2`} name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={(e) => setPictures([...(e.target.files ?? [])].slice(0, 3).map((f) => URL.createObjectURL(f)))} />
            </Field>
            {pictures.length ? (
              <ul aria-label={t.pickedPhotos} className="grid grid-cols-3 gap-2">
                {/* Photos on this phone, not from a server. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                {pictures.map((url, n) => <li key={url}><img src={url} alt={`${t.pickedPhotos} ${n + 1}`} className="aspect-square w-full rounded-lg object-cover" /></li>)}
              </ul>
            ) : null}
          </div>
        </Card>

        <Card title={t.where}>
          <div className="flex flex-col gap-3">
            <Button loading={busy === "place"} loadingLabel={t.wait} onClick={findByPlace}>{t.useLocation}</Button>
            <Field label={t.colony}>
              <input className={wide} value={colony} maxLength={100} onChange={(e) => { setColony(e.target.value); setMatches([]); }} />
            </Field>
            <Button loading={busy === "colony"} loadingLabel={t.wait} disabled={colony.trim().length < 2} onClick={findByColony}>
              {t.searchColony}
            </Button>
            {matches.length > 0 ? (
              <ul className="flex flex-col gap-1">
                {matches.map((m) => (
                  <li key={`${m.ward_id}-${m.name}`}>
                    <Button
                      className="w-full text-left"
                      onClick={() => {
                        setWard(String(m.ward_id));
                        setColony(m.name ?? colony);
                        setPlace(null);
                        setMatches([]);
                      }}
                    >
                      {(locale === "hi" && m.name_hi) || m.name} · {t.ward} {m.ward_no}
                    </Button>
                  </li>
                ))}
              </ul>
            ) : null}
            <p aria-live="polite" className="text-sm text-ink-2">{info}</p>
            <Field label={t.ward}>
              <select className={wide} required value={ward} onChange={(e) => { setWard(e.target.value); setPlace(null); setInfo(""); }}>
                <option value="">{t.choose}</option>
                {catalog.wards.map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
              </select>
            </Field>
            <Field label={t.address}><input className={wide} name="address" required minLength={3} maxLength={300} /></Field>
            <Field label={t.landmark}><input className={wide} name="landmark" maxLength={200} /></Field>
          </div>
        </Card>

        <Card title={t.you}>
          <div className="flex flex-col gap-3">
            <Field label={t.name}><input className={wide} name="name" autoComplete="name" required minLength={2} maxLength={100} /></Field>
            <Field label={t.mobile} help={t.mobileHelp}>
              <input className={wide} name="mobile" type="tel" inputMode="numeric" autoComplete="tel-national" required maxLength={16} />
            </Field>
            <p className="text-sm">{t.privacyWhat} <Link className="underline" href="/privacy" target="_blank">{t.goPrivacy}</Link></p>
            <label className="flex gap-2 text-sm"><input type="checkbox" name="consent" required /> {t.consent}</label>
            <label className="flex gap-2 text-sm"><input type="checkbox" name="directory" /> {t.directory}</label>
          </div>
        </Card>
        <ErrorNote text={error} />
        <Button kind="primary" type="submit" loading={busy === "send"} loadingLabel={t.wait}>{t.submit}</Button>
      </form>
    </PublicPage>
  );
}
