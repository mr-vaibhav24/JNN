"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button, control } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

type Person = { ward_no: number; name: string; mobile: string; colony: string | null; address: string | null; complaints: number };
type Found = { total: number; people: Person[] };
const PAGE = 50;

export default function DirectoryPage() {
  const { t } = useText();
  const { ward } = useStaff();
  const [search, setSearch] = useState({ text: "", offset: 0 });
  const [found, setFound] = useState<Found | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Found>("/staff/directory", { login: true, body: { ward_id: ward, query: search.text, offset: search.offset } }).then(
      (f) => { if (active) { setFound(f); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [ward, search, t]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSearch({ text: String(new FormData(event.currentTarget).get("query") ?? "").trim(), offset: 0 });
  }

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.people}</h1>
      <p className="text-sm text-ink-2">{t.peopleHelp} {t.viewRecorded}</p>
      <form className="flex flex-wrap gap-2" onSubmit={submit}>
        <input aria-label={t.searchPeople} placeholder={t.searchPeople} className={`${control} min-w-64`} name="query" maxLength={100} />
        <Button kind="primary" type="submit">{t.search}</Button>
      </form>
      <ErrorNote text={error} />
      {found ? <p role="status" className="text-sm">{t.peopleFound}: {found.total}</p> : error ? null : <p>{t.wait}</p>}
      {found && found.people.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-card" tabIndex={0} role="region" aria-label={t.people}>
          <table className="w-full text-left text-sm">
            <thead className="bg-subdued text-ink-2">
              <tr>{[t.ward, t.nameShort, t.mobile, t.colony, t.address, t.staffTitle].map((h) => <th key={h} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">{h}</th>)}</tr>
            </thead>
            <tbody>
              {found.people.map((p) => (
                <tr key={`${p.ward_no}-${p.mobile}`} className="border-t border-line">
                  <td className="px-4 py-3">{p.ward_no}</td><td className="px-4 py-3">{p.name}</td>
                  <td className="whitespace-nowrap px-4 py-3"><a className="underline" href={`tel:${p.mobile}`}>{p.mobile}</a></td>
                  <td className="px-4 py-3">{p.colony}</td><td className="px-4 py-3">{p.address}</td><td className="px-4 py-3">{p.complaints}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {found && found.total > PAGE ? (
        <div className="flex gap-2">
          <Button disabled={search.offset === 0} onClick={() => setSearch({ ...search, offset: search.offset - PAGE })}>{t.back}</Button>
          <Button disabled={search.offset + PAGE >= found.total} onClick={() => setSearch({ ...search, offset: search.offset + PAGE })}>{t.next}</Button>
        </div>
      ) : null}
    </>
  );
}
