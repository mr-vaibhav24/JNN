"use client";

import { Chat } from "@/components/chat";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

export default function MessagesPage() {
  const { t } = useText();
  const { me } = useStaff();
  return <><h1 className="text-2xl font-semibold">{t.messages}</h1><Chat role={me.role} /></>;
}
