"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Chat } from "@/components/chat";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, ApiError, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

export default function WorkerMessagesPage() {
  const { t } = useText();
  const router = useRouter();
  const [role, setRole] = useState("");
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    api<{ role: string }>("/auth/me", { login: true }).then((me) => {
      if (me.role !== "WORKER") router.replace("/staff/messages");
      else if (active) setRole(me.role);
    }, (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) router.replace("/login");
      else if (active) setError(errorText(e, t));
    });
    return () => { active = false; };
  }, [router, t]);
  return (
    <PublicPage title={t.messages}>
      <Link className="py-2 underline" href="/worker">{t.tasks}</Link>
      <ErrorNote text={error} />
      {role ? <Chat role={role} /> : error ? null : <p>{t.wait}</p>}
    </PublicPage>
  );
}
