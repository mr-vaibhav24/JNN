"use client";

import { Ways } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

export default function NotFound() {
  const { t } = useText();
  return (
    <PublicPage title={t.notFoundTitle} help={t.notFoundText}>
      <Ways items={[["/", "home", t.home], ["/complain", "plus", t.goComplain], ["/track", "search", t.goTrack], ["/help", "help", t.helpTitle]]} />
    </PublicPage>
  );
}
