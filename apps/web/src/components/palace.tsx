import { FLOORS, lampOrder } from "@/lib/palace";

const W = 46, H = 54, BASE = 420;
/** A pointed Jaipur arch, `w` wide and `h` high, standing on (x, y). */
const arch = (x: number, y: number, w: number, h: number) =>
  `M${x} ${y}v${-h * 0.58}c0-${h * 0.16} ${w * 0.22}-${h * 0.2} ${w * 0.5}-${h * 0.42}c${w * 0.28} ${h * 0.22} ${w * 0.5} ${h * 0.26} ${w * 0.5} ${h * 0.42}v${h * 0.58}z`;

/** A drawing of a palace in the style of the Pink City. `lit` of its 150 windows have a lamp. */
export function Palace({ lit, className = "" }: { lit: number; className?: string }) {
  let window = 0;
  return (
    <svg aria-hidden="true" viewBox={`0 0 ${FLOORS.length * W + 20} ${BASE}`} className={className}>
      {FLOORS.map((floors, c) => {
        const x = 10 + c * W, top = BASE - floors * H - 16, bay = c % 2 === 0;
        const wall = bay ? "#d98b7a" : "#cb7768";
        return (
          <g key={c}>
            <path d={`M${x + W / 2} ${top - 40}v12`} stroke="#f9cf74" strokeWidth="2" strokeLinecap="round" />
            <circle cx={x + W / 2} cy={top - 27} r="3.2" fill="#f9cf74" />
            <path d={`M${x + 1} ${top}c2-18 14-20 ${W / 2 - 1}-26c8 6 20 8 ${W / 2 - 1} 26z`} fill={bay ? "#e39d8a" : "#d58573"} />
            <path d={`M${x + 6} ${top - 3}c4-12 10-13 ${W / 2 - 6}-18c7 5 13 6 ${W / 2 - 6} 18`} fill="none" stroke="#fbeee6" strokeOpacity="0.55" />
            <rect x={x} y={top} width={W} height={floors * H + 16} fill={wall} />
            {Array.from({ length: floors }, (_, f) => {
              const y = top + (f + 1) * H;
              return (
                <g key={f}>
                  <rect x={x - 2} y={y - H - 2} width={W + 4} height="5" rx="1.5" fill="#f0b9a6" />
                  <path d={`M${x + 4} ${y - H + 7}h${W - 8}`} stroke="#fbeee6" strokeOpacity="0.5" strokeDasharray="2 3" />
                  {[0, 1, 2].map((n) => {
                    const on = lampOrder(window++) < lit;
                    const w = n === 1 ? 14 : 9, h = n === 1 ? 34 : 24, left = x + [4.5, 16, 32.5][n]!;
                    return <path key={n} d={arch(left, y - 7, w, h)} className={on ? "lit" : undefined} fill={on ? undefined : "#5f1c34"} stroke="#fbeee6" strokeOpacity="0.6" strokeWidth="0.8" style={on ? { animationDelay: `${300 + (window * 53) % 1400}ms` } : undefined} />;
                  })}
                  <path d={`M${x + 5} ${y - 5}h${W - 10}`} stroke="#8f4350" strokeWidth="2.5" strokeLinecap="round" />
                </g>
              );
            })}
          </g>
        );
      })}
      <rect y={BASE - 16} width={FLOORS.length * W + 20} height="16" fill="#8f4350" />
      <path d={`M0 ${BASE - 16}h${FLOORS.length * W + 20}`} stroke="#f0b9a6" strokeWidth="3" />
    </svg>
  );
}

/** The evening sky: a moon, and kites as on Makar Sankranti. */
export function Kites() {
  return (
    <svg aria-hidden="true" viewBox="0 0 600 260" className="pointer-events-none absolute inset-x-0 top-0 hidden w-full lg:block">
      <circle cx="476" cy="92" r="46" fill="#f9cf74" opacity="0.16" />
      <circle cx="476" cy="92" r="30" fill="#fbe3ac" opacity="0.9" />
      {[[118, 96, 1, "#f9cf74", "#e0806f"], [250, 60, 0.72, "#e0806f", "#f9cf74"], [356, 128, 0.56, "#f3d3c6", "#c65f57"]].map(([x, y, size, one, two], n) => (
        <g key={n} transform={`translate(${x} ${y}) scale(${size}) rotate(18)`}>
          <g className="kite" style={{ animationDelay: `${n * -2.3}s` }}>
            <path d="M0 24c8 26-14 44-2 78" fill="none" stroke="#f3d3c6" strokeOpacity="0.45" />
            <path d="M0-30L24 0 0 24-24 0z" fill={String(one)} />
            <path d="M0-30L24 0H-24z" fill={String(two)} />
            <path d="M-6 24h12l-6 12z" fill={String(two)} />
          </g>
        </g>
      ))}
    </svg>
  );
}
