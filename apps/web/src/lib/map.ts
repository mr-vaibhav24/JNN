export type Point = [number, number];
export type MapWard = { ward_no: number; zone_id: number; name: string; name_hi: string | null; rings: Point[][] };
export type CityMap = { official: boolean; wards: MapWard[] };
export type Shape = { ward: MapWard; path: string; x: number; y: number; size: number };
export type View = { x: number; y: number; width: number; height: number };

const WIDTH = 1000;
export const MOST_ZOOM = 8;

/** Changes places on earth to points on a flat drawing that is 1000 wide. */
export function draw(wards: MapWard[]): { shapes: Shape[]; view: View } {
  const points = wards.flatMap((w) => w.rings.flat());
  if (points.length === 0) return { shapes: [], view: { x: 0, y: 0, width: WIDTH, height: WIDTH } };
  let [left, right, low, high] = [Infinity, -Infinity, Infinity, -Infinity];
  for (const [lon, lat] of points) {
    left = Math.min(left, lon);
    right = Math.max(right, lon);
    low = Math.min(low, lat);
    high = Math.max(high, lat);
  }
  const narrow = Math.cos((((low + high) / 2) * Math.PI) / 180); // one degree east is shorter than one degree north
  const scale = WIDTH / Math.max((right - left) * narrow, (high - low) / 1.2, 1e-9);
  const place = ([lon, lat]: Point): Point => [round((lon - left) * narrow * scale), round((high - lat) * scale)];
  const shapes = wards.map((ward) => {
    const rings = ward.rings.map((ring) => ring.map(place));
    const main = rings.reduce((a, b) => (box(b).area > box(a).area ? b : a), rings[0] ?? []);
    const { x, y, size } = box(main);
    return { ward, path: rings.map((r) => `M${r.map((p) => p.join(" ")).join("L")}Z`).join(""), x, y, size };
  });
  const view = { x: 0, y: 0, width: round((right - left) * narrow * scale) || 1, height: round((high - low) * scale) || 1 };
  return { shapes, view };
}

const round = (n: number) => Math.round(n * 10) / 10;

function box(ring: Point[]): { x: number; y: number; size: number; area: number } {
  const xs = ring.map((p) => p[0]), ys = ring.map((p) => p[1]);
  const [x1, x2, y1, y2] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  return { x: round((x1 + x2) / 2), y: round((y1 + y2) / 2), size: round(Math.min(x2 - x1, y2 - y1)), area: (x2 - x1) * (y2 - y1) };
}

/** The part of the drawing that is shown. It never leaves the city. */
export function part(whole: View, zoom: number, x: number, y: number): View {
  const width = whole.width / zoom, height = whole.height / zoom;
  return {
    x: Math.min(Math.max(x - width / 2, 0), whole.width - width),
    y: Math.min(Math.max(y - height / 2, 0), whole.height - height),
    width, height,
  };
}
