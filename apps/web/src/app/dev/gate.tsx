"use client";

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { api } from "@/lib/api";

/** Shows the developer pages only to a logged-in DEV_ADMIN. */
export function DevGate({ open, children }: { open: boolean; children: ReactNode }) {
  const [state, setState] = useState<"wait" | "yes" | "no">(open ? "yes" : "wait");
  useEffect(() => {
    let active = true;
    if (open) return;
    api<{ role: string }>("/auth/me", { login: true }).then(
      (me) => { if (active) setState(me.role === "DEV_ADMIN" ? "yes" : "no"); },
      () => { if (active) setState("no"); });
    return () => { active = false; };
  }, [open]);
  if (state === "yes") return children;
  if (state === "wait") return <p>Please wait…</p>;
  return <p>Only a developer admin can open this page. <Link className="underline" href="/login">Log in</Link></p>;
}
