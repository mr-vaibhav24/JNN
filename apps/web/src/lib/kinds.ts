import type { IconName } from "@/components/icon";

const pictures: [RegExp, IconName][] = [
  [/light|electric|lamp/i, "lamp"], [/garbage|waste|clean|sweep/i, "bin"], [/drain|sewer/i, "drain"], [/dead/i, "warning"],
  [/animal|dog|cattle|monkey/i, "paw"], [/toilet/i, "toilet"], [/park|garden/i, "bench"], [/tree/i, "tree"],
  [/mosquito|insect|malaria|health/i, "bug"], [/fire/i, "warning"], [/handpump|boring/i, "drop"], [/hoarding/i, "wall"],
  [/tax|certificate|planning|lease|licen|revenue|staff|nulm/i, "form"], [/road|pothole|footpath/i, "road"], [/water/i, "drop"], [/encroach|building|construction|wall/i, "wall"],
];

/** The picture of a kind of problem, found from its English name. New kinds get the last one. */
export function kindIcon(name: string): IconName {
  return pictures.find(([words]) => words.test(name))?.[1] ?? "dots";
}

const steps: Record<string, IconName> = {
  CREATED: "form", ASSIGNED: "user", REASSIGNED: "user", NO_WORKER: "user", STARTED: "tools", FINISHED: "camera", APPROVED: "check", AUTO_CLOSED: "check",
  ADMIN_CLOSED: "check", CITIZEN_WITHDREW: "close", REOPENED: "history", TRANSFERRED: "map", MERGED: "copy", ESCALATED_PARSHAD: "bell", SLA_BREACHED: "bell",
};

/** The picture of one step in a complaint's life. Reminders get the last one. */
export function eventIcon(kind: string): IconName {
  return steps[kind] ?? "clock";
}
