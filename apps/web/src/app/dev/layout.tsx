import type { ReactNode } from "react";
import { Shell } from "@/components/polaris/shell";
import { ToastProvider } from "@/components/polaris/toast";
import { DevGate } from "./gate";

const nav = [
  { href: "/dev/roadmap", label: "Roadmap" },
  { href: "/dev/style-guide", label: "Style guide" },
  { href: "/dev/dashboard", label: "Sample dashboard" },
  { href: "/dev/system", label: "Server health" },
  { href: "/dev/voice-lab", label: "Voice lab" },
];

// In production only a DEV_ADMIN sees these pages. On a developer's own computer no login is needed.
// Nothing here is secret (the project is public); the health numbers are protected by the server.
export default function DevLayout({ children }: { children: ReactNode }) {
  return (
    <ToastProvider>
      <Shell name="JNN Dev" nav={nav}><DevGate open={process.env.NODE_ENV !== "production"}>{children}</DevGate></Shell>
    </ToastProvider>
  );
}
