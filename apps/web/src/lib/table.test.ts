import { expect, test } from "vitest";
import { nextSort, sortRows } from "./table";

const read = (row: { id: string }) => row.id;

test("numbers inside text sort correctly, and the original list is not changed", () => {
  const rows = [{ id: "T-10" }, { id: "T-2" }];
  expect(sortRows(rows, { column: "id", down: false }, read).map(read)).toEqual(["T-2", "T-10"]);
  expect(sortRows(rows, { column: "id", down: true }, read).map(read)).toEqual(["T-10", "T-2"]);
  expect(rows.map(read)).toEqual(["T-10", "T-2"]);
});

test("clicking a heading goes up, down, then off", () => {
  const up = nextSort(null, "id");
  expect(up).toEqual({ column: "id", down: false });
  const down = nextSort(up, "id");
  expect(down).toEqual({ column: "id", down: true });
  expect(nextSort(down, "id")).toBeNull();
  expect(nextSort(down, "name")).toEqual({ column: "name", down: false });
});
