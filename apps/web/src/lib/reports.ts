import type { Day } from "./chart";

export type Overview = {
  days: Day[];
  kinds: { id: number; name_en: string; name_hi: string; total: number; open: number; late: number }[];
  steps: { ticket_code: string; ward_no: number; kind: string; at: string }[];
  on_time: number; closed: number; rating: number | null; ratings: number; avg_hours: number | null;
};
