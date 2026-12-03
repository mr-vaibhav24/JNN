"use client";

import { Button, Card } from "@/components/polaris/ui";
import { setLocale, setTheme, useText, useTheme } from "@/lib/browser";

/** Settings kept on this device. The same box is used for workers and for other staff. */
export function Settings({ look = true, leave }: { look?: boolean; leave: () => Promise<void> }) {
  const { t, locale } = useText();
  const theme = useTheme();
  const group = "flex flex-wrap items-center justify-between gap-3 border-t border-line py-3 text-sm first:border-0";
  return (
    <Card>
      <div className={group}>
        <span className="font-medium">{t.languageWord}</span>
        <span role="group" aria-label={t.languageWord} className="flex gap-2">
          {(["en", "hi"] as const).map((x) => <Button key={x} lang={x} aria-pressed={locale === x} kind={locale === x ? "primary" : "secondary"} onClick={() => setLocale(x)}>{x === "en" ? "English" : "हिन्दी"}</Button>)}
        </span>
      </div>
      {look ? (
        <div className={group}>
          <span className="font-medium">{t.look}</span>
          <span role="group" aria-label={t.look} className="flex gap-2">
            {(["light", "dark"] as const).map((x) => <Button key={x} aria-pressed={theme === x} kind={theme === x ? "primary" : "secondary"} onClick={() => setTheme(x)}>{x === "light" ? t.lightMode : t.darkMode}</Button>)}
          </span>
        </div>
      ) : null}
      <div className={group}>
        <span className="text-ink-2">{t.logoutHelp}</span>
        <Button kind="danger" onClick={() => void leave()}>{t.logout}</Button>
      </div>
    </Card>
  );
}
