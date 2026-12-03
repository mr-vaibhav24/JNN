"use client";

import { Button, Ways } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

/** Shown when a page breaks. Nothing about the error itself is shown to the person. */
export default function Broken({ reset }: { reset: () => void }) {
  const { t } = useText();
  return (
    <PublicPage title={t.brokenTitle} help={t.brokenText}>
      <div><Button kind="primary" className="min-h-13" onClick={reset}>{t.tryAgain}</Button></div>
      <Ways items={[["/", "home", t.home], ["/track", "search", t.goTrack], ["/help", "help", t.helpTitle]]} />
    </PublicPage>
  );
}
