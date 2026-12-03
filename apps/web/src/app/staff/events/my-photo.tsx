"use client";

import { useState, type ChangeEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, Card } from "@/components/polaris/ui";
import { api } from "@/lib/api";
import { shrinkPhoto, useText } from "@/lib/browser";

type Props = { ward: number; photo: string | null; run: (work: () => Promise<unknown>) => Promise<boolean>; busy: boolean };

/** The Parshad's own photo. Citizens see it on the ward page. */
export function MyPhoto({ ward, photo, run, busy }: Props) {
  const { t } = useText();
  const [shown, setShown] = useState(photo);

  async function add(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    await run(async () => {
      const form = new FormData();
      form.append("photo", await shrinkPhoto(file), "photo.jpg");
      await api("/staff/profile/photo", { login: true, form });
      setShown((await api<{ photo: string | null }>("/staff/profile", { login: true })).photo);
    });
    input.value = "";
  }

  return (
    <Card title={t.myPhoto}>
      <div className="flex flex-wrap items-center gap-4">
        <Face ward={ward} photo={shown} name={t.myPhoto} big />
        <div className="flex min-w-0 flex-1 basis-60 flex-col gap-3 text-sm">
          <p className="text-ink-2">{t.myPhotoHelp}</p>
          <label className="flex flex-col gap-1"><span className="font-medium">{shown ? t.changePhoto : t.addPhoto}</span>
            <input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={(e) => void add(e)} />
          </label>
          {shown ? (
            <div><Button kind="danger" disabled={busy} onClick={() => { if (window.confirm(t.deletePhotoAsk)) void run(async () => { await api("/staff/profile/photo/delete", { login: true, method: "POST" }); setShown(null); }); }}>{t.deletePhoto}</Button></div>
          ) : null}
        </div>
      </div>
    </Card>
  );
}

/** A round photo, or a drawing of a person when there is none. */
export function Face({ ward, photo, name, big = false }: { ward: number; photo: string | null; name: string; big?: boolean }) {
  const size = big ? "size-24" : "size-16";
  if (!photo) return <span aria-hidden="true" className={`grid ${size} shrink-0 place-items-center rounded-full bg-[var(--todo-bg)] text-[var(--todo)]`}><Icon name="user" size={big ? 44 : 30} /></span>;
  // eslint-disable-next-line @next/next/no-img-element -- photos come from our own server
  return <img src={`/api/v1/public/wards/${ward}/photo/${photo}`} alt={name} className={`${size} shrink-0 rounded-full object-cover`} />;
}
