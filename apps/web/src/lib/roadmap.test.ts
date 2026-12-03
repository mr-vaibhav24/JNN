import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { agentPrompt, parseRoadmap, percentDone } from "./roadmap";

const row = (id: string, needs: string, status: string) =>
  `| \`${id}\` | T | **Claude** | P0 | ${needs} | \`${status}\` | works |`;

test("the real roadmap can be read", () => {
  const tickets = parseRoadmap(readFileSync("../../docs/ROADMAP.md", "utf8"));
  expect(tickets.length).toBeGreaterThanOrEqual(45);
  expect(tickets.find((t) => t.id === "JNN-038")?.status).toBe("DONE");
});

test("a ticket is ready only when everything it needs is done", () => {
  const t = parseRoadmap([
    row("JNN-001", "None", "DONE"),
    row("JNN-002", "`JNN-001`", "BACKLOG"),
    row("JNN-003", "`JNN-002`", "BACKLOG"),
    row("JNN-004", "All Phase 1", "BACKLOG"),
  ].join("\n"));
  expect(t.map((x) => x.ready)).toEqual([false, true, false, false]);
  expect(percentDone(t)).toBe(25);
});

test("a dropped ticket is not ready and does not count", () => {
  const t = parseRoadmap([row("JNN-001", "None", "DONE"), row("JNN-002", "None", "DROPPED")].join("\n"));
  expect(t.map((x) => x.ready)).toEqual([false, false]);
  expect(percentDone(t)).toBe(100);
  expect(percentDone(t.slice(1))).toBe(0);
});

test("mistakes in the roadmap are reported", () => {
  expect(() => parseRoadmap(row("JNN-001", "None", "FINISHED"))).toThrow("unknown status");
  expect(() => parseRoadmap(row("JNN-001", "`JNN-999`", "BACKLOG"))).toThrow("unknown JNN-999");
  const same = row("JNN-001", "None", "DONE");
  expect(() => parseRoadmap(`${same}\n${same}`)).toThrow("twice");
});

test("the AI prompt says when the work is done", () => {
  const [t] = parseRoadmap(row("JNN-001", "None", "BACKLOG"));
  expect(t && agentPrompt(t)).toContain("Done when: works");
});
