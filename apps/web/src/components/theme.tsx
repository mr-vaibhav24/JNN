"use client";

import { useEffect, type ReactNode } from "react";
import { LookContext, useText, useTheme } from "@/lib/browser";
import type { Look } from "@/lib/look";

/** Puts the chosen look and language on the whole page, so that the scrollbar, the edges and a screen reader's voice match too. */
function WholePage() {
  const theme = useTheme();
  const { locale } = useText();
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.lang = locale;
  }, [theme, locale]);
  return null;
}

export function LookProvider({ look, children }: { look: Look; children: ReactNode }) {
  return <LookContext.Provider value={look}><WholePage />{children}</LookContext.Provider>;
}
