"use client";

import { Chat } from "@/components/chat";
import { PageHead } from "@/components/polaris/ui";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

export default function MessagesPage() {
  const { t } = useText();
  const { me } = useStaff();
  return <><PageHead title={t.messages} /><Chat role={me.role} /></>;
}
