"use client";

import Link from "next/link";
import { Card, PageHead } from "@/components/polaris/ui";
import { Settings } from "@/components/settings";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

export default function AccountPage() {
  const { t } = useText();
  const { me, leave } = useStaff();
  const role = (t as Record<string, string>)[`role_${me.role}`] ?? me.role;
  return (
    <>
      <PageHead title={t.account} help={t.accountHelp} />
      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <span aria-hidden="true" className="grid h-18 w-16 place-items-center rounded-t-full rounded-b-xl bg-wall pt-1 text-2xl font-semibold text-brand">{me.full_name.replace("TEST ", "").charAt(0)}</span>
          <span className="flex-1"><strong className="block text-lg">{me.full_name}</strong><span className="text-sm text-ink-2">{role}{me.ward_no ? ` · ${t.ward} ${me.ward_no}` : ""}</span></span>
          {me.role === "PARSHAD" && me.ward_no ? (
            <span className="flex flex-wrap gap-4 text-sm"><Link className="py-3 font-medium text-rose underline" href="/staff/events">{t.aboutMe}</Link><Link className="py-3 font-medium text-rose underline" href={`/ward/${me.ward_no}`}>{t.publicPage}</Link></span>
          ) : null}
        </div>
      </Card>
      <Settings leave={leave} />
    </>
  );
}
