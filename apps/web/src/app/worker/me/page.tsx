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
      <h1 className="text-2xl font-semibold">{t.account}</h1>
      <Card title={me.full_name}><p className="text-sm text-ink-2">{t.role_WORKER}{me.ward_no ? ` · ${t.ward} ${me.ward_no}` : ""}</p></Card>
      <Settings look={false} leave={leave} />
    </>
  );
}
