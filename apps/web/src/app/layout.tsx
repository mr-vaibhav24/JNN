import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { cookies } from "next/headers";
import { readLook, type Look } from "@/lib/look";
import { getMessages } from "@/lib/messages";
import { searchOn } from "@/lib/search";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-devanagari";
import "@fontsource/rozha-one";
import { LookProvider } from "@/components/theme";
import "./globals.css";

async function chosen(): Promise<Look> {
  const jar = await cookies();
  return readLook((name) => jar.get(name)?.value);
}

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: getMessages((await chosen()).locale).title,
    robots: searchOn() ? { index: true, follow: true } : { index: false, follow: false }, // after launch only; staff pages never (src/proxy.ts)
    icons: { icon: "/icon.svg" },
  };
}
export const viewport: Viewport = { themeColor: "#380f20" };

/** Reading the cookies also means that every page is made fresh, so that it carries its own one-time script code. */
export default async function RootLayout({ children }: { children: ReactNode }) {
  const look = await chosen();
  return (
    <html lang={look.locale} data-theme={look.theme} suppressHydrationWarning>
      <head>
        {/* eslint-disable-next-line @next/next/no-css-tags -- the builder cannot read this file */}
        <link rel="stylesheet" href="/list.css" />
      </head>
      <body><LookProvider look={look}>{children}</LookProvider></body>
    </html>
  );
}
