import type { Metadata } from "next";
import type { ReactNode } from "react";
import { getMessages } from "@/lib/messages";
import "./globals.css";

const t = getMessages("en");

export const metadata: Metadata = {
  title: t.title,
  robots: { index: false, follow: false }, // hidden from search until launch is approved
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
