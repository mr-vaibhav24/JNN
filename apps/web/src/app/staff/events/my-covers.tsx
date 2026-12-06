"use client";

import Link from "next/link";
import { useState, type ChangeEvent } from "react";
import { useAsk } from "@/components/polaris/toast";
import { Button, Card, FilePick } from "@/components/polaris/ui";
import { api } from "@/lib/api";
import { shrinkPhoto, useText } from "@/lib/browser";

const MOST = 4;
type Props = { ward: number; covers: string[]; run: (work: () => Promise<unknown>) => Promise<boolean>; busy: boolean };

/** The pictures at the top of the ward's own page (/W144). Everyone sees them. */
export function MyCovers({ ward, covers, run, busy }: Props) {
  const { t } = useText();
  const ask = useAsk();
  const [shown, setShown] = useState(covers);
  const reload = async () => setShown((await api<{ covers: string[] }>("/staff/profile", { login: true })).covers);

  async function add(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    await run(async () => {
      const form = new FormData();
      form.append("photo", await shrinkPhoto(file), "photo.jpg");
      await api("/staff/profile/covers", { login: true, form });
      await reload();
    });
    input.value = "";
  }

  return (
    <Card icon="camera" title={t.myCovers}>
      <div className="flex flex-col gap-4 text-sm">
        <p className="text-ink-2">{t.myCoversHelp} <Link className="font-medium text-rose underline" href={`/W${ward}`} target="_blank">{t.seeWardPage}</Link></p>
        {shown.length > 0 ? (
          <ul className="grid grid-cols-2 gap-3 md:grid-cols-4">
            {shown.map((c, n) => (
              <li key={c} className="flex flex-col gap-2">
                {/* eslint-disable-next-line @next/next/no-img-element -- photos come from our own server */}
                <img src={`/api/v1/public/wards/${ward}/covers/${c}`} alt={`${t.myCovers} ${n + 1}`} className="aspect-video w-full rounded-xl object-cover" />
                <Button kind="danger" disabled={busy} onClick={async () => { if (await ask(t.deleteCoverAsk)) void run(async () => { await api(`/staff/profile/covers/${c}/delete`, { login: true, method: "POST" }); await reload(); }); }}>{t.deletePhoto}</Button>
              </li>
            ))}
          </ul>
        ) : null}
        {shown.length < MOST ? <div><FilePick text={t.addCover} disabled={busy} onChange={(e) => void add(e)} /></div> : null}
      </div>
    </Card>
  );
}
