import { expect, test } from "vitest";
import { draw, part, type MapWard } from "./map";

const square = (ward_no: number, lon: number, lat: number): MapWard => ({
  ward_no, zone_id: 1, name: `TEST ${ward_no}`, name_hi: null,
  rings: [[[lon, lat], [lon + 0.01, lat], [lon + 0.01, lat + 0.01], [lon, lat + 0.01], [lon, lat]]],
});

test("north is up, east is right, and every ward is inside the drawing", () => {
  const { shapes, view } = draw([square(1, 75.7, 26.9), square(2, 75.71, 26.9), square(3, 75.7, 26.91)]);
  const [one, east, north] = shapes;
  expect(east!.x).toBeGreaterThan(one!.x);
  expect(north!.y).toBeLessThan(one!.y);
  for (const s of shapes) {
    expect(s.x > 0 && s.x < view.width && s.y > 0 && s.y < view.height).toBe(true);
    expect(s.path).toMatch(/^M[\d. L]+Z$/);
  }
  expect(view.width).toBeLessThan(view.height); // a degree east is shorter than a degree north
});

test("a ward with two parts and a hole is drawn as one shape; its number goes on the bigger part", () => {
  const small = square(1, 75.9, 26.8), big = square(1, 75.7, 26.9);
  big.rings[0] = big.rings[0]!.map(([x, y]) => [75.7 + (x - 75.7) * 5, 26.9 + (y - 26.9) * 5]);
  const { shapes } = draw([{ ...small, rings: [...small.rings, ...big.rings] }]);
  expect(shapes[0]!.path.match(/M/g)).toHaveLength(2);
  expect(shapes[0]!.x).toBeLessThan(400);
});

test("no wards and one point do not break the drawing", () => {
  expect(draw([]).shapes).toEqual([]);
  const { view } = draw([{ ...square(1, 75, 26), rings: [[[75, 26]]] }]);
  expect(Number.isFinite(view.width) && view.width > 0 && view.height > 0).toBe(true);
});

test("the shown part never leaves the city", () => {
  const whole = { x: 0, y: 0, width: 1000, height: 800 };
  expect(part(whole, 1, 900, 0)).toEqual(whole);
  expect(part(whole, 2, 0, 0)).toEqual({ x: 0, y: 0, width: 500, height: 400 });
  expect(part(whole, 4, 9999, 9999)).toEqual({ x: 750, y: 600, width: 250, height: 200 });
});
