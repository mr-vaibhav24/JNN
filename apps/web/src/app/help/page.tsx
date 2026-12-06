"use client";

import { Icon } from "@/components/icon";
import { Fold, Ways } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";
import { onlyOn, useSwitches } from "@/lib/switches";

export default function HelpPage() {
  const { t } = useText();
  const switches = useSwitches();
  const questions = [[t.q1, t.a1], [t.q2, t.a2], [t.q3, t.a3], [t.q4, t.a4], [t.q5, t.a5], [t.q6, t.a6], [t.q7, t.a7], [t.q8, t.a8]] as const;
  return (
    <PublicPage title={t.helpTitle} help={t.helpHelp} wide>
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="flex flex-col gap-3">
          {questions.map(([q, a]) => <Fold key={q} title={q}><p>{a}</p></Fold>)}
        </div>
        <section aria-labelledby="more-help" className="flex flex-col gap-3 lg:sticky lg:top-24">
          <h2 id="more-help" className="font-display text-xl text-brand">{t.moreHelp}</h2>
          <Ways items={onlyOn([["/complain", "plus", t.goComplain], ["/track", "search", t.goTrack], ["/talk-to-neha", "mic", t.nehaTitle], ["/call-back", "phone", t.callTitle]] as const, switches, (x) => x[0])} />
          <p className="flex items-center gap-2 rounded-2xl bg-[var(--delayed-bg)] p-4 text-sm font-medium text-[var(--delayed)]"><Icon name="warning" />{t.nehaEmergency}</p>
        </section>
      </div>
    </PublicPage>
  );
}
