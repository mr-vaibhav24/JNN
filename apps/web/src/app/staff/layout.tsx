import type { ReactNode } from "react";
import { StaffArea } from "./context";

export default function StaffLayout({ children }: { children: ReactNode }) {
  return <StaffArea>{children}</StaffArea>;
}
