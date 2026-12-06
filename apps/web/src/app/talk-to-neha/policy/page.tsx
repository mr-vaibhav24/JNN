"use client";

import Link from "next/link";
import { Icon } from "@/components/icon";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

/** Everything a caller agrees to with the one box on the call page. */
export default function CallPolicyPage() {
  const { t } = useText();
  const points = [
    ["user", t.policy1], ["form", t.policy2], ["lock", t.policy3], ["clock", t.policy4], ["check", t.policy5],
    ["lock", t.policy6], ["check", t.policy7], ["close", t.policy8], ["phone", t.policy9],
  ] as const;
  return (
    <PublicPage title={t.policyTitle} help={t.policyHelp}>
      <ol className="flex flex-col gap-3">
        {points.map(([icon, words]) => (
          <li key={words} className="flex gap-3 rounded-2xl border border-line bg-card p-4 text-sm shadow-soft">
            <span className="text-rose"><Icon name={icon} /></span><span>{words}</span>
          </li>
        ))}
      </ol>
      <p className="flex flex-wrap gap-x-6">
        <Link className="inline-flex min-h-11 items-center font-medium text-rose underline" href="/privacy">{t.goPrivacy}</Link>
        <Link className="inline-flex min-h-11 items-center font-medium text-rose underline" href="/talk-to-neha">{t.nehaTitle}</Link>
      </p>
    </PublicPage>
  );
}
