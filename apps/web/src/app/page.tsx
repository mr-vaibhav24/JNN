"use client";

import Link from "next/link";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

export default function Home() {
  const { t } = useText();
  const links = [["/complain", t.goComplain], ["/track", t.goTrack], ["/privacy", t.goPrivacy], ["/worker", t.goWorker]] as const;
  return (
    <PublicPage title={t.title}>
      {links.map(([href, text]) => (
        <Link key={href} href={href} className="rounded-xl border border-line bg-card p-5 font-medium">{text}</Link>
      ))}
    </PublicPage>
  );
}
