"use client";

import Link from "next/link";
import { ArchIcon, Card } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

export default function AboutPage() {
  const { t } = useText();
  const people = [["user", t.aboutCitizen, t.aboutCitizenText], ["tools", t.role_WORKER, t.aboutWorkerText], ["badge", t.parshadWord, t.aboutParshadText], ["map", t.aboutNigam, t.aboutNigamText]] as const;
  return (
    <PublicPage title={t.aboutTitle} help={t.aboutText} wide>
      <h2 className="font-display text-2xl text-brand">{t.aboutWho}</h2>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {people.map(([icon, name, text]) => (
          <li key={name} className="flex flex-col gap-3 rounded-2xl border border-line bg-card p-5 shadow-soft">
            <ArchIcon icon={icon} size={56} />
            <strong className="text-lg">{name}</strong><span className="text-sm text-ink-2">{text}</span>
          </li>
        ))}
      </ul>
      <div className="grid gap-4 md:grid-cols-2">
        <Card icon="users" title={t.aboutAccess}><p className="text-sm">{t.aboutAccessText}</p></Card>
        <Card icon="lock" title={t.aboutPrivacy}><p className="text-sm">{t.aboutPrivacyText}</p><Link href="/privacy" className="inline-block py-3 text-sm underline">{t.goPrivacy}</Link></Card>
      </div>
    </PublicPage>
  );
}
