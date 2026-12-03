import type { Metadata } from "next";
import type { ReactNode } from "react";
import { connection } from "next/server";
import { getMessages } from "@/lib/messages";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-devanagari";
import "./globals.css";

const t = getMessages("en");

export const metadata: Metadata = {
  title: t.title,
  robots: { index: false, follow: false }, // hidden from search until launch is approved
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  await connection(); // every page is made fresh, so that it carries its own one-time script code
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
