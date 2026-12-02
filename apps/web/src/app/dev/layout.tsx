import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { Shell } from "@/components/polaris/shell";

const nav = [
  { href: "/dev/roadmap", label: "Roadmap" },
  { href: "/dev/style-guide", label: "Style guide" },
  { href: "/dev/dashboard", label: "Sample dashboard" },
];

// Local only. DEV_ADMIN login comes with JNN-009; until then production answers "not found".
export default function DevLayout({ children }: { children: ReactNode }) {
  if (process.env.NODE_ENV === "production") notFound();
  return <Shell name="JNN Dev" nav={nav}>{children}</Shell>;
}
