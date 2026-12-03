/** A window of the Pink City with a lamp in it. */
export function Logo({ size = 36 }: { size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 40 40" className="shrink-0">
      <rect width="40" height="40" rx="11" fill="#7a1f3d" />
      <path d="M9 34V18c0-3 2-4 4-5.5s3-3.5 7-6.5c4 3 5 5 7 6.5s4 2.5 4 5.5v16z" fill="#f3b7a2" />
      <path d="M14 34V20.5c0-2 1.5-2.600 2.600-3.600S18.5 15 20 13.5c1.5 1.5 2.300 2.400 3.400 3.400s2.600 1.600 2.600 3.600V34z" fill="#f9cf74" />
      <path d="M8 34h24" stroke="#fff8f3" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
