"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { ArchIcon, Button, control } from "@/components/polaris/ui";
import { WardMap } from "@/components/ward-map";
import { api } from "@/lib/api";
import { getPlace, useText, type Place } from "@/lib/browser";
import { findWards, type Ward } from "@/lib/wards";

type Match = { ward_id: number; ward_no: number; name: string | null; name_hi: string | null };
export type Spot = { ward: Ward; colony: string | null; place: Place | null };
type Props = { wards: Ward[]; spot: Spot | null; onPick: (spot: Spot | null) => void };

/** Finds the ward from the phone's location, from a word or a number, or from the map. */
export function PlaceFinder({ wards, spot, onPick }: Props) {
  const { t, locale } = useText();
  const [search, setSearch] = useState("");
  const [colonies, setColonies] = useState<{ words: string; list: Match[] }>({ words: "", list: [] });
  const [map, setMap] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const words = search.trim();
  const isNumber = /^\d+$/.test(words);

  useEffect(() => {
    if (words.length < 2 || isNumber) return;
    let active = true;
    const keep = (list: Match[]) => { if (active) setColonies({ words, list }); };
    const wait = setTimeout(() => void api<Match[]>("/public/ward", { body: { colony: words } }).then(keep, () => keep([])), 350);
    return () => { active = false; clearTimeout(wait); };
  }, [words, isNumber]);

  async function findMe() {
    setBusy(true);
    setFailed(false);
    try {
      const here = await getPlace();
      const first = (await api<Match[]>("/public/ward", { body: here }))[0];
      const ward = wards.find((w) => w.id === first?.ward_id);
      if (ward) onPick({ ward, colony: null, place: here });
      else setFailed(true);
    } catch {
      setFailed(true);
    }
    setBusy(false);
  }

  function pick(ward: Ward | undefined, colony: string | null = null) {
    if (!ward) return;
    setSearch("");
    setFailed(false);
    onPick({ ward, colony, place: null });
  }

  if (spot) {
    return (
      <div className="rise flex flex-wrap items-center gap-4 rounded-2xl border-2 border-brand bg-subdued p-4">
        <ArchIcon icon="check" />
        <p className="min-w-0 flex-1 text-sm">
          <span className="block text-ink-2">{t.wardOfProblem}</span>
          <strong className="block text-lg leading-tight">{t.ward} {spot.ward.ward_no}</strong>
          <span className="block text-ink-2">{[spot.colony, spot.ward.name].filter(Boolean).join(" · ")}</span>
          {spot.place ? <span role="status" className="block text-ink-2">{t.locationFound}{spot.ward.ward_no}</span> : null}
        </p>
        <Button onClick={() => onPick(null)}>{t.edit}</Button>
      </div>
    );
  }

  const byName = words ? findWards(wards, words).slice(0, 6) : [];
  const ready = isNumber || words.length < 2 || colonies.words === words;
  const byColony = !isNumber && colonies.words === words ? colonies.list.slice(0, 6) : [];
  const row = "lift flex min-h-14 w-full items-center gap-3 rounded-xl border border-line bg-card px-3 py-2 text-left text-sm";
  return (
    <div className="flex flex-col gap-4">
      <button type="button" disabled={busy} aria-busy={busy} onClick={findMe} className="flex min-h-16 items-center justify-center gap-3 rounded-2xl border-2 border-wall bg-wall px-5 font-semibold text-brand hover:border-rose hover:shadow-soft disabled:opacity-60">
        <Icon name="locate" size={24} />{busy ? t.wait : t.useLocation}
      </button>
      <p role="status" className="text-sm text-[var(--progress)] empty:absolute">{failed ? t.locationFailed : ""}</p>
      <p className="flex items-center gap-3 text-sm text-ink-2 before:h-px before:flex-1 before:bg-[var(--line)] after:h-px after:flex-1 after:bg-[var(--line)]">{t.orWord}</p>
      <label className="flex flex-col gap-1.5 text-sm">
        <span className="font-medium">{t.placeSearch}</span>
        <span className="relative">
          <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-rose"><Icon name="search" /></span>
          <input type="search" className={`${control} min-h-13 w-full !pl-11`} value={search} maxLength={100} autoComplete="off" onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") e.preventDefault(); }} />
        </span>
      </label>
      {byName.length + byColony.length > 0 ? (
        <ul aria-label={t.placeSearch} className="grid gap-2 sm:grid-cols-2">
          {byColony.map((m) => (
            <li key={`${m.ward_id}-${m.name}`}>
              <button type="button" className={row} onClick={() => pick(wards.find((w) => w.id === m.ward_id), m.name)}>
                <span className="text-rose"><Icon name="pin" /></span><span><strong className="block font-medium">{(locale === "hi" && m.name_hi) || m.name}</strong><span className="text-ink-2">{t.ward} {m.ward_no}</span></span>
              </button>
            </li>
          ))}
          {byName.map((w) => (
            <li key={w.id}>
              <button type="button" className={row} onClick={() => pick(w)}>
                <span className="text-rose"><Icon name="map" /></span><span><strong className="block font-medium">{t.ward} {w.ward_no}</strong><span className="text-ink-2">{w.name}</span></span>
              </button>
            </li>
          ))}
        </ul>
      ) : null}
      <p role="status" className="text-sm text-ink-2 empty:absolute">{words && ready && byName.length + byColony.length === 0 ? t.placeNone : ""}</p>
      <details className="rounded-2xl border border-line" onToggle={(e) => setMap(e.currentTarget.open)}>
        <summary className="flex min-h-13 items-center gap-3 rounded-2xl px-4 text-sm font-medium hover:bg-subdued"><span className="text-rose"><Icon name="map" /></span><span className="flex-1">{t.chooseMap}</span><span className="turn text-rose"><Icon name="down" /></span></summary>
        {map ? <div className="p-4 pt-1"><WardMap about={(w) => <Button kind="primary" onClick={() => pick(wards.find((x) => x.ward_no === w.ward_no))}>{t.useWard}</Button>} /></div> : null}
      </details>
    </div>
  );
}
