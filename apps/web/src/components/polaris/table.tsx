"use client";

import { Children, Fragment, isValidElement, type ReactElement, type ReactNode } from "react";
import { useNarrow } from "@/lib/browser";

type Part = ReactElement<{ children?: ReactNode }>;
const parts = (children: ReactNode) => Children.toArray(children).filter((x): x is Part => isValidElement(x));

/** The same table look on every page. On a phone or tablet every row becomes a card, so nothing is cut off. Every row needs all its cells. */
export function Table({ label, head, children }: { label: string; head: string[]; children: ReactNode }) {
  const narrow = useNarrow();
  if (narrow) {
    return (
      <div className="@container">
        <ul aria-label={label} className="grid gap-3 @xl:grid-cols-2">
          {parts(children).map((row) => {
            const [first, ...rest] = parts(row.props.children).map((cell) => cell.props.children);
            return (
              <li key={row.key} className="rounded-2xl border border-line bg-card p-4 text-sm shadow-soft">
                <div className="text-base font-semibold">{first}</div>
                <dl className="mt-3 grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] items-center gap-x-4 gap-y-2 border-t border-line pt-3 tabular-nums">
                  {rest.map((cell, n) => {
                    const name = head[n + 1];
                    if (cell === null || cell === undefined || cell === "") return null;
                    return name ? <Fragment key={n}><dt className="text-ink-2">{name}</dt><dd className="min-w-0 break-words">{cell}</dd></Fragment> : <dd key={n} className="col-span-2">{cell}</dd>;
                  })}
                </dl>
              </li>
            );
          })}
        </ul>
      </div>
    );
  }
  return (
    <div className="overflow-x-auto rounded-2xl border border-line bg-card shadow-soft" tabIndex={0} role="region" aria-label={label}>
      <table className="w-full min-w-[42rem] text-left text-sm">
        <thead className="bg-subdued text-ink-2"><tr>{head.map((h, n) => <th key={n} scope="col" className="px-4 py-3 font-medium">{h}</th>)}</tr></thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
