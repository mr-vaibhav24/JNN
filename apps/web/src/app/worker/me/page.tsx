"use client";

import { Card } from "@/components/polaris/ui";
import { Settings } from "@/components/settings";
import { useText } from "@/lib/browser";
import { useWorker } from "../frame";

export default function WorkerAccountPage() {
  const { t } = useText();
  const { me, leave } = useWorker();
  return (
    <>
      <h1 className="font-display text-3xl text-brand">{t.account}</h1>
      <Card title={me.full_name}><p className="text-sm text-ink-2">{t.role_WORKER}{me.ward_no ? ` · ${t.ward} ${me.ward_no}` : ""}</p></Card>
      <Settings leave={leave} />
    </>
  );
}
