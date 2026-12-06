import { expect, test } from "vitest";
import { loadSwitches, onlyOn, readSwitches } from "./switches";

test("only true or false counts", () => {
  expect(readSwitches({ neha: false, other: "no", x: 1 })).toEqual({ neha: false });
  expect(readSwitches(null)).toEqual({});
  expect(readSwitches([true])).toEqual({});
});

test("a link to Neha goes away only when Neha is off", () => {
  const links = [["/complain", "a"], ["/talk-to-neha", "b"]] as const;
  expect(onlyOn(links, { neha: false }, (x) => x[0])).toEqual([["/complain", "a"]]);
  expect(onlyOn(links, { neha: true }, (x) => x[0])).toHaveLength(2);
  expect(onlyOn(links, {}, (x) => x[0])).toHaveLength(2);
});

test("a server that does not answer switches nothing off", async () => {
  const broken: typeof fetch = async () => {
    throw new Error("no connection");
  };
  expect(await loadSwitches(broken, 1)).toEqual({});
  const off: typeof fetch = async () => new Response('{"neha":false}');
  expect(await loadSwitches(off, 1_000_000)).toEqual({ neha: false });
});
