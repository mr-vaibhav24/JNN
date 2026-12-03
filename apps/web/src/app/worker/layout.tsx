import type { ReactNode } from "react";
import { WorkerFrame } from "./frame";

export default function WorkerLayout({ children }: { children: ReactNode }) {
  return <WorkerFrame>{children}</WorkerFrame>;
}
