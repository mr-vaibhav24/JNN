import { expect, test } from "vitest";
import { columnOf, columns, dropResult, workerTab } from "./board";

const all = ["TODO", "IN_PROGRESS", "REOPENED", "PENDING_APPROVAL", "CLOSED", "AUTO_CLOSED"];

test("every status has the right column", () => {
  expect(all.map(columnOf)).toEqual(["TODO", "IN_PROGRESS", "TODO", "PENDING_APPROVAL", "CLOSED", "CLOSED"]);
  expect(columnOf("DUPLICATE")).toBeNull();
});

test("nobody can drag a ticket to Closed", () => {
  for (const status of all.slice(0, 4)) expect(dropResult(status, "CLOSED")).toBe("onlyCitizen");
});

test("the only drag that works asks for a worker", () => {
  for (const status of all) {
    for (const column of columns) {
      if (dropResult(status, column) === "assign") expect([status, column]).toEqual(["IN_PROGRESS", "TODO"]);
    }
  }
  expect(dropResult("IN_PROGRESS", "TODO")).toBe("assign");
  expect(dropResult("TODO", "IN_PROGRESS")).toBe("onlyWorker");
  expect(dropResult("CLOSED", "TODO")).toBe("onlyCitizen");
});

test("a worker's tasks are in three groups", () => {
  expect(["TODO", "REOPENED", "IN_PROGRESS"].map(workerTab)).toEqual(["todo", "todo", "todo"]);
  expect(["PENDING_APPROVAL", "CLOSED", "DUPLICATE"].map(workerTab)).toEqual(["wait", "done", "done"]);
});
