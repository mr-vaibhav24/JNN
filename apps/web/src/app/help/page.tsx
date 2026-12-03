"use client";

import Link from "next/link";
import { Icon } from "@/components/icon";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

export default function HelpPage() {
  const { t } = useText();
  const questions = [[t.q1, t.a1], [t.q2, t.a2], [t.q3, t.a3], [t.q4, t.a4], [t.q5, t.a5], [t.q6, t.a6], [t.q7, t.a7], [t.q8, t.a8]] as const;
  const ways = [["/complain", "plus", t.goComplain], ["/track", "search", t.goTrack], ["/talk-to-neha", "mic", t.nehaTitle], ["/call-back", "phone", t.callTitle]] as const;
  return (
    <PublicPage title={t.helpTitle} help={t.helpHelp} wide>
      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <div className="flex flex-col gap-2">
          {questions.map(([q, a]) => (
            <details key={q} className="group rounded-xl border border-line bg-card">
              <summary className="flex min-h-14 cursor-pointer items-center justify-between gap-3 px-4 py-3 font-medium hover:bg-subdued">{q}</summary>
              <p className="px-4 pb-4 text-ink-2">{a}</p>
            </details>
          ))}
        </div>
        <ul className="flex flex-col gap-2 self-start">
          {ways.map(([href, icon, name]) => (
            <li key={href}><Link href={href} className="flex min-h-14 items-center gap-3 rounded-xl border border-line bg-card px-4 font-medium hover:border-[var(--brand-jaipur)] hover:shadow-md"><Icon name={icon} />{name}</Link></li>
          ))}
        </ul>
      </div>
    </PublicPage>
  );
}
