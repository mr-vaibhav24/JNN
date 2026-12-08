import type { ReactNode } from "react";
import { Shell } from "@/components/polaris/shell";
import { ToastProvider } from "@/components/polaris/toast";
import { DevGate } from "./gate";

const nav = [
  { href: "/dev/roadmap", label: "Roadmap", icon: "list" },
  { href: "/dev/style-guide", label: "Style guide", icon: "book" },
  { href: "/dev/dashboard", label: "Sample dashboard", icon: "chart" },
  { href: "/dev/system", label: "Server health", icon: "history" },
  { href: "/dev/launch", label: "Ready to launch", icon: "check" },
  { href: "/dev/voice-lab", label: "Voice lab", icon: "mic" },
  { href: "/dev/voice-test", label: "Voice test", icon: "chat" },
  { href: "/dev/switches", label: "Switches", icon: "tools" },
  { href: "/dev/companies", label: "Outside companies", icon: "lock" },
] as const;

// In production only a DEV_ADMIN sees these pages. On a developer's own computer no login is needed.
// Nothing here is secret (the project is public); the health numbers are protected by the server.
export default function DevLayout({ children }: { children: ReactNode }) {
  return (
    <ToastProvider>
      <Shell name="JNN Dev" nav={[...nav]}><DevGate open={process.env.NODE_ENV !== "production"}>{children}</DevGate></Shell>
    </ToastProvider>
  );
}
