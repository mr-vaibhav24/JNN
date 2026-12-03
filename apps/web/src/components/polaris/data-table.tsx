"use client";
import { useState, type ReactNode } from "react";
import { nextSort, sortRows, type Sort } from "@/lib/table";

export type Column = { key: string; label: string };
export type Row = { id: string; values: Record<string, string | number>; show?: Record<string, ReactNode> };
type Props = { label: string; columns: Column[]; rows: Row[]; actions?: (ids: string[], clear: () => void) => ReactNode };

/** A table with sorting. Give it `actions` to let people tick rows. */
export function DataTable({ label, columns, rows, actions }: Props) {
  const [sort, setSort] = useState<Sort | null>(null);
  const [ticked, setTicked] = useState<string[]>([]);
  const selected = ticked.filter((id) => rows.some((r) => r.id === id));
  const all = rows.length > 0 && selected.length === rows.length;
  const toggle = (id: string) => setTicked(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  return (
    <div className="space-y-2">
      {actions ? (
        <div className="flex min-h-10 flex-wrap items-center gap-3 text-sm">
          <span role="status">{selected.length} selected</span>
          {selected.length > 0 ? actions(selected, () => setTicked([])) : null}
        </div>
      ) : null}
      <div className="overflow-x-auto rounded-2xl border border-line bg-card shadow-soft" tabIndex={0} role="region" aria-label={label}>
        <table className="w-full text-left text-sm">
          <thead className="bg-subdued text-ink-2">
            <tr>
              {actions ? (
                <th scope="col" className="w-10 px-4">
                  <input
                    type="checkbox"
                    aria-label="Select all rows"
                    checked={all}
                    ref={(box) => {
                      if (box) box.indeterminate = selected.length > 0 && !all;
                    }}
                    onChange={() => setTicked(all ? [] : rows.map((r) => r.id))}
                  />
                </th>
              ) : null}
              {columns.map((c) => {
                const on = sort?.column === c.key;
                return (
                  <th key={c.key} scope="col" aria-sort={on ? (sort.down ? "descending" : "ascending") : "none"}>
                    <button type="button" className="min-h-10 whitespace-nowrap px-4 font-medium" onClick={() => setSort(nextSort(sort, c.key))}>
                      {c.label} <span aria-hidden="true">{on ? (sort.down ? "↓" : "↑") : "↕"}</span>
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {sortRows(rows, sort, (r, c) => r.values[c] ?? "").map((r) => (
              <tr key={r.id} className="border-t border-line">
                {actions ? (
                  <td className="px-4">
                    <input type="checkbox" aria-label={`Select ${r.id}`} checked={selected.includes(r.id)} onChange={() => toggle(r.id)} />
                  </td>
                ) : null}
                {columns.map((c) => <td key={c.key} className="whitespace-nowrap px-4 py-3">{r.show?.[c.key] ?? r.values[c.key]}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
