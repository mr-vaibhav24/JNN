"use client";

import Link from "next/link";
import { Icon } from "@/components/icon";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

export default function NotFound() {
  const { t } = useText();
  const ways = [["/", "home", t.home], ["/complain", "plus", t.goComplain], ["/track", "search", t.goTrack], ["/help", "help", t.helpTitle]] as const;
  return (
    <PublicPage title={t.notFoundTitle} help={t.notFoundText}>
      <ul className="flex flex-col gap-2">
        {ways.map(([href, icon, name]) => (
          <li key={href}><Link href={href} className="flex min-h-14 items-center gap-3 rounded-xl border border-line bg-card px-4 font-medium hover:border-[var(--brand-jaipur)] hover:shadow-md"><Icon name={icon} />{name}</Link></li>
        ))}
      </ul>
    </PublicPage>
  );
}
