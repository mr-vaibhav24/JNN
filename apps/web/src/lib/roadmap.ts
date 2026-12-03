export const statuses = ["BACKLOG", "IN_PROGRESS", "READY_FOR_QC", "CHANGES_REQUESTED", "DONE", "DROPPED"] as const;
export type Status = (typeof statuses)[number];
export type Ticket = {
  id: string; title: string; owner: string; priority: string; dependsOn: string[]; needs: string;
  status: Status; criteria: string; phase: string; ready: boolean;
};

const plain = (s: string) => s.replace(/[*`]/g, "").trim();
const isStatus = (s: string): s is Status => (statuses as readonly string[]).includes(s);

/** Reads the ticket tables in docs/ROADMAP.md, so there is only one list to maintain. */
export function parseRoadmap(markdown: string): Ticket[] {
  const tickets: Ticket[] = [];
  let phase = "";
  for (const line of markdown.split(/\r?\n/)) {
    if (line.startsWith("## ")) phase = line.slice(3).trim();
    if (!/^\| `JNN-\d{3}` \|/.test(line)) continue;
    const cells = line.split("|").slice(1, -1).map(plain);
    const [id = "", title = "", owner = "", priority = "", needs = "", status = "", ...rest] = cells;
    if (!isStatus(status)) throw new Error(`${id}: unknown status "${status}"`);
    if (tickets.some((t) => t.id === id)) throw new Error(`${id} is listed twice`);
    const dependsOn = needs.match(/JNN-\d{3}/g) ?? [];
    tickets.push({ id, title, owner, priority, dependsOn, needs, status, criteria: rest.join("|"), phase, ready: false });
  }
  const done = new Set(tickets.filter((t) => t.status === "DONE").map((t) => t.id));
  for (const t of tickets) {
    for (const d of t.dependsOn) {
      if (!tickets.some((x) => x.id === d)) throw new Error(`${t.id} needs unknown ${d}`);
    }
    // Text such as "All Phase 1–4" names no ticket, so a person must decide.
    const unclear = t.dependsOn.length === 0 && t.needs !== "None";
    t.ready = t.status === "BACKLOG" && !unclear && t.dependsOn.every((d) => done.has(d));
  }
  return tickets;
}

/** Dropped tickets do not count: nobody has to do them. */
export function percentDone(tickets: Ticket[]): number {
  const wanted = tickets.filter((t) => t.status !== "DROPPED");
  if (wanted.length === 0) return 0;
  return Math.round((wanted.filter((t) => t.status === "DONE").length / wanted.length) * 100);
}

export function agentPrompt(t: Ticket): string {
  return [
    `Work on ${t.id}: ${t.title}`,
    `Owner: ${t.owner}. Needs first: ${t.needs}.`,
    `Done when: ${t.criteria}`,
    "First read docs/MEMORY.md, docs/ROADMAP.md, docs/RULES.md and docs/DATABASE.md.",
    "Use your own branch. Run all checks. Never use real citizen data. Only Claude may push to main.",
  ].join("\n");
}
