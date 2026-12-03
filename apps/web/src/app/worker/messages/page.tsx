"use client";

import { Chat } from "@/components/chat";
import { useText } from "@/lib/browser";
import { useWorker } from "../frame";

export default function WorkerMessagesPage() {
  const { t } = useText();
  const { me } = useWorker();
  return <><h1 className="text-2xl font-semibold">{t.messages}</h1><Chat role={me.role} /></>;
}
