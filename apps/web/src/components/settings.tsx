"use client";

import { Button, Card, Segment } from "@/components/polaris/ui";
import { setLocale, setTheme, useText, useTheme } from "@/lib/browser";

/** Settings kept on this device. The same box is used for workers and for other staff. */
export function Settings({ leave }: { leave: () => Promise<void> }) {
  const { t, locale } = useText();
  const theme = useTheme();
  const group = "flex flex-wrap items-center justify-between gap-3 border-t border-line py-4 text-sm first:border-0 first:pt-0 last:pb-0";
  return (
    <Card>
      <div className={group}>
        <span className="font-medium">{t.languageWord}</span>
        <Segment label={t.languageWord} value={locale} onChange={setLocale} options={[["en", <span key="en" lang="en">English</span>], ["hi", <span key="hi" lang="hi" className="phone-font">हिन्दी</span>]]} />
      </div>
      <div className={group}>
        <span className="font-medium">{t.look}</span>
        <Segment label={t.look} value={theme} onChange={setTheme} options={[["light", t.lightMode], ["dark", t.darkMode]]} />
      </div>
      <div className={group}>
        <span className="text-ink-2">{t.logoutHelp}</span>
        <Button kind="danger" onClick={() => void leave()}>{t.logout}</Button>
      </div>
    </Card>
  );
}
