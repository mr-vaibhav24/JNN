"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, control, Loading, PageHead } from "@/components/polaris/ui";
import { Table } from "@/components/polaris/table";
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
      <PageHead title={t.people} help={`${t.peopleHelp} ${t.viewRecorded}`} />
      <form className="flex flex-wrap gap-3 rounded-2xl border border-line bg-card p-3 shadow-soft" onSubmit={submit}>
        <input type="search" aria-label={t.searchPeople} placeholder={t.searchPeople} className={`${control} w-full min-w-0 flex-1 sm:min-w-64`} name="query" maxLength={100} />
        <Button kind="primary" type="submit">{t.search}</Button>
      </form>
      <ErrorNote text={error} />
      {found ? <p role="status" className="text-sm">{t.peopleFound}: {found.total}</p> : error ? null : <Loading text={t.wait} />}
      {found && found.people.length > 0 ? (
        <Table label={t.people} head={[t.nameShort, t.mobile, t.ward, t.colony, t.address, t.staffTitle]}>
              {found.people.map((p) => (
                <tr key={`${p.ward_no}-${p.mobile}`} className="border-t border-line hover:bg-subdued">
                  <td className="px-4 py-3 font-medium">{p.name}</td>
                  <td className="whitespace-nowrap px-4 py-3"><a className="inline-flex min-h-11 items-center gap-2 text-rose underline" href={`tel:${p.mobile}`}><Icon name="phone" size={16} />{p.mobile}</a></td>
                  <td className="px-4 py-3">{p.ward_no}</td><td className="px-4 py-3">{p.colony}</td><td className="px-4 py-3">{p.address}</td><td className="px-4 py-3">{p.complaints}</td>
                </tr>
              ))}
        </Table>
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
