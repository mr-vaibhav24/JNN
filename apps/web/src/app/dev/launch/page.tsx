"use client";

import { useEffect, useState } from "react";
import { Badge, Card, Empty, Loading, PageHead } from "@/components/polaris/ui";
import { api, ApiError } from "@/lib/api";

type Item = { name: string; done: boolean; detail: string; guide: string };

/** Only the owner knows these; the server cannot check them. */
const owner = [
  "Written permission from the Nagar Nigam, asked for after the demo (docs/DEMO.md; letter in docs/OWNER.md, section 5)",
  "The consent wording is approved (docs/OWNER.md, section 4)",
  "A test by an outside security person, on this server",
  "A restore practised once on an empty server (docs/LIVE.md, step 6)",
  "One real SMS, WhatsApp message and telephone call to your own phone",
];

export default function LaunchPage() {
  const [items, setItems] = useState<Item[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    api<Item[]>("/dev/launch", { login: true }).then(
      (found) => { if (active) setItems(found); },
      (e: unknown) => {
        const known = e instanceof ApiError && [401, 403].includes(e.status);
        if (active) setProblem(known ? "Log in as a developer admin to see this list." : "The server did not answer.");
      });
    return () => { active = false; };
  }, []);

  const left = items?.filter((i) => !i.done).length ?? 0;
  return (
    <div className="space-y-5">
      <PageHead title="Ready to launch" help="What this server still needs before citizens use it. Refresh the page to check again." />
      {problem ? (
        <div role="alert"><Empty icon="lock" text={problem} /></div>
      ) : !items ? (
        <Loading text="Please wait…" />
      ) : (
        <Card title={left ? `${left} of ${items.length} not ready` : "Everything the server can check is ready"} icon="check">
          <ul className="divide-y divide-line">
            {items.map((i) => (
              <li key={i.name} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div className="min-w-0">
                  <p className="font-medium">{i.name}</p>
                  <p className="text-sm text-ink-2">{i.detail} <span className="whitespace-nowrap">Guide: {i.guide}</span></p>
                </div>
                <Badge tone={i.done ? "closed" : "delayed"}>{i.done ? "Ready" : "Not ready"}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card title="Checked by you" icon="user">
        <ul className="list-disc space-y-1 pl-5 text-sm">
          {owner.map((o) => <li key={o}>{o}</li>)}
        </ul>
      </Card>
    </div>
  );
}
