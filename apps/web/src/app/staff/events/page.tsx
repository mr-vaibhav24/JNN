"use client";

import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { Badge, Button, Card, Check, Empty, Fact, Field, FilePick, FormEnd, Loading, PageHead, Tip, control } from "@/components/polaris/ui";
import { useAsk, useToast } from "@/components/polaris/toast";
import { ErrorNote, showDay } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { shrinkPhoto, useText } from "@/lib/browser";
import { useStaff } from "../context";
import { MyCovers } from "./my-covers";
import { MyPhoto } from "./my-photo";

type Event = { id: string; title: string; description: string; event_date: string; photos: string[]; ward_no: number; is_published: boolean };
type Profile = { about: string; photo: string | null; covers?: string[] };
const wide = `${control} w-full`;
const MOST_PHOTOS = 6;

export default function EventsPage() {
  const { t, locale } = useText();
  const { me, admin, query, ward } = useStaff();
  const toast = useToast();
  const ask = useAsk();
  const [list, setList] = useState<Event[] | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [editing, setEditing] = useState<Event | "new" | null>(null);
  const [again, setAgain] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const parshad = me.role === "PARSHAD";

  useEffect(() => {
    let active = true;
    Promise.all([
      api<Event[]>(`/staff/events?${query}`, { login: true }),
      parshad ? api<Profile>("/staff/profile", { login: true }) : null,
    ]).then(
      ([events, mine]) => { if (active) { setList(events); setProfile(mine); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [query, parshad, again, t]);

  /** Returns true when everything was saved. */
  async function run(work: () => Promise<unknown>): Promise<boolean> {
    setBusy(true);
    setError(null);
    let ok = true;
    try {
      await work();
      toast(t.saved);
    } catch (e) {
      setError(errorText(e, t));
      ok = false;
    }
    setAgain((n) => n + 1);
    setBusy(false);
    return ok;
  }

  const old = editing && editing !== "new" ? editing : null;
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = {
      title: String(form.get("title")).trim(), description: String(form.get("description")).trim(),
      event_date: String(form.get("event_date")), is_published: form.get("is_published") === "on",
    };
    if (await run(() => api(old ? `/staff/events/${old.id}` : "/staff/events", { login: true, body: old ? body : { ...body, ward_id: ward } }))) setEditing(null);
  }

  async function addPhoto(id: string, event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    await run(async () => {
      const form = new FormData();
      form.append("photo", await shrinkPhoto(file), "photo.jpg");
      await api(`/staff/events/${id}/photos`, { login: true, form });
    });
    input.value = "";
  }

  return (
    <>
      <PageHead title={t.events}>
        {!editing && !(admin && !ward) ? <Button kind="primary" onClick={() => setEditing("new")}>{t.addEvent}</Button> : null}
      </PageHead>
      <ErrorNote text={error} />
      {profile && me.ward_no ? <MyPhoto ward={me.ward_no} photo={profile.photo} run={run} busy={busy} /> : null}
      {profile && me.ward_no ? <MyCovers ward={me.ward_no} covers={profile.covers ?? []} run={run} busy={busy} /> : null}
      {profile ? (
        <Card icon="user" title={t.aboutMe}>
          <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); const text = String(new FormData(e.currentTarget).get("about")); void run(() => api("/staff/profile", { login: true, body: { about: text } })); }}>
            <textarea aria-label={t.aboutMe} className={`${wide} py-2.5`} name="about" rows={4} maxLength={1000} defaultValue={profile.about} />
            <p className="text-sm text-ink-2">{t.publicWarning}</p>
            <div><Button type="submit" disabled={busy}>{t.save}</Button></div>
          </form>
        </Card>
      ) : null}
      {editing ? (
        <Card icon="news" title={old ? old.title : t.addEvent}>
          <form key={old?.id ?? "new"} className="flex flex-col gap-4" onSubmit={save}>
            <Field label={t.eventTitle}><input className={wide} name="title" required minLength={3} maxLength={150} defaultValue={old?.title} /></Field>
            <Field label={t.eventText}><textarea className={`${wide} py-2.5`} name="description" rows={4} required minLength={3} maxLength={3000} defaultValue={old?.description} /></Field>
            <Field label={t.eventDate}><input className={wide} name="event_date" type="date" required defaultValue={old?.event_date} /></Field>
            <Check name="is_published" defaultChecked={old?.is_published}>{t.publish}</Check>
            <p className="text-sm text-ink-2">{t.publicWarning}</p>
            <FormEnd>
              <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.save}</Button>
              <Button onClick={() => setEditing(null)}>{t.back}</Button>
            </FormEnd>
          </form>
        </Card>
      ) : admin && !ward ? <Tip>{t.openWardForEvent}</Tip> : null}
      {list === null ? (error ? null : <Loading text={t.wait} />) : list.length === 0 ? <Empty icon="news" text={t.noEvents} /> : null}
      {list?.map((e) => (
        <Card key={e.id} icon="news" title={e.title}>
          <div className="flex flex-col gap-4 text-sm">
            <span className="flex flex-wrap items-center gap-x-4 gap-y-2 text-ink-2">
              <Fact icon="map">{t.ward} {e.ward_no}</Fact><Fact icon="calendar">{showDay(e.event_date, locale)}</Fact><Badge tone={e.is_published ? "closed" : "neutral"}>{e.is_published ? t.published : t.draft}</Badge>
            </span>
            <p className="whitespace-pre-wrap">{e.description}</p>
            {e.photos.length > 0 ? (
              <ul className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                {e.photos.map((p, n) => (
                  <li key={p} className="flex flex-col gap-2">
                    <Picture path={`/staff/events/${e.id}/photos/${p}`} alt={`${e.title} ${n + 1}`} />
                    <Button disabled={busy} onClick={async () => { if (await ask(t.deletePhotoAsk)) void run(() => api(`/staff/events/${e.id}/photos/${p}/delete`, { login: true, method: "POST" })); }}>{t.deletePhoto}</Button>
                  </li>
                ))}
              </ul>
            ) : null}
            {e.photos.length < MOST_PHOTOS ? (
              <FilePick text={t.addPhoto} disabled={busy} onChange={(x) => void addPhoto(e.id, x)} />
            ) : null}
            <FormEnd>
              <Button disabled={busy} onClick={() => { setEditing(e); window.scrollTo(0, 0); }}>{t.edit}</Button>
              <Button kind="danger" disabled={busy} onClick={async () => { if (await ask(t.deleteEventAsk)) void run(() => api(`/staff/events/${e.id}/delete`, { login: true, method: "POST" })); }}>{t.deleteEvent}</Button>
            </FormEnd>
          </div>
        </Card>
      ))}
    </>
  );
}

/** Drafts are private, so their photos need the login. */
function Picture({ path, alt }: { path: string; alt: string }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let made: string | null = null;
    let active = true;
    loadFile(path).then((blob) => {
      if (!active) return;
      made = URL.createObjectURL(blob);
      setUrl(made);
    }, () => undefined);
    return () => { active = false; if (made) URL.revokeObjectURL(made); };
  }, [path]);
  // eslint-disable-next-line @next/next/no-img-element -- a private file from our own server
  return url ? <img src={url} alt={alt} className="aspect-square w-full rounded-xl object-cover" /> : <span className="aspect-square rounded-xl bg-subdued" />;
}
