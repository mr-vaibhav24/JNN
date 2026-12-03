const paths = {
  plus: "M12 5v14M5 12h14",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zm5 12 4 4",
  mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3",
  micOff: "M4 4l16 16M9 9v3a3 3 0 0 0 5 2M15 11V6a3 3 0 0 0-6-1M5 11a7 7 0 0 0 11 5.7M12 18v3",
  phoneOff: "M3 15c5-5 13-5 18 0l-2 3-4-2v-3a12 12 0 0 0-6 0v3l-4 2z",
  send: "M4 12l16-8-6 16-3-7z",
  check: "M5 12l5 5L20 7",
  clock: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zm0 4v4l3 2",
  bell: "M6 17V11a6 6 0 0 1 12 0v6l2 1H4zM10 21h4",
  user: "M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 21a8 8 0 0 1 16 0",
  pin: "M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11zm0-13a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",
  warning: "M12 4l9 16H3zM12 10v4M12 17v.5",
  home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  list: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01",
  users: "M9 5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7zM2.5 20a6.5 6.5 0 0 1 13 0M16 5.5a3.5 3.5 0 0 1 0 6.5M18 14.5a6.5 6.5 0 0 1 3.5 5.5",
  chart: "M4 20V4M4 20h16M8 16v-5M13 16V7M18 16v-8",
  book: "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11",
  phone: "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A15 15 0 0 1 3 6a2 2 0 0 1 2-2z",
  news: "M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M8 9h5M8 13h5",
  chat: "M4 5h16v11H9l-5 4z",
  form: "M6 3h12v18H6zM9 8h6M9 12h6M9 16h3",
  map: "M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14",
  badge: "M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z",
  lock: "M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3",
  history: "M4 12a8 8 0 1 0 2.5-5.8L4 8.5M4 4v4.5h4.5M12 8v4l3 2",
  menu: "M4 6h16M4 12h16M4 18h16",
  close: "M6 6l12 12M18 6L6 18",
  moon: "M20 14a8 8 0 1 1-9-10 6.5 6.5 0 0 0 9 10z",
  sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5",
  download: "M12 4v11M7 11l5 5 5-5M4 20h16",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  star: "M12 4l2.5 5 5.5.8-4 3.9 1 5.5-5-2.7-5 2.7 1-5.5-4-3.9 5.5-.8z",
  help: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 17v.01",
  out: "M10 4H5v16h5M14 8l4 4-4 4M18 12H9",
  language: "M4 6h9M8.5 4v2M11 6c-1 4-3.5 6-7 8M6 9c1 2 3 4 5 5M13 20l4-10 4 10M14.5 17h5",
  arrow: "M5 12h14M13 6l6 6-6 6",
  lamp: "M6 21V8a5 5 0 0 1 5-5h3M14 3l5 5h-8zM13 11v2M16 11l1 2M10 11l-1 2M4 21h4",
  bin: "M5 8h14l-1.5 13h-11zM3.5 8h17M9 8V5h6v3M10 12v5M14 12v5",
  drop: "M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11zM9.5 15a3 3 0 0 0 2.5 2.5",
  road: "M8 3L4 21M16 3l4 18M12 4v3M12 11v3M12 18v3",
  drain: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM7 8v8M10.3 6.5v11M13.7 6.5v11M17 8v8",
  tree: "M12 21v-7M12 17l-3-2M12 3a5 5 0 0 0-4.5 7.2A4 4 0 0 0 9 17h6a4 4 0 0 0 1.5-6.8A5 5 0 0 0 12 3z",
  paw: "M12 12c-3 0-5.5 3-5.5 5.5A2.5 2.5 0 0 0 9 20c1.2 0 2-.6 3-.6s1.8.6 3 .6a2.5 2.5 0 0 0 2.5-2.5C17.5 15 15 12 12 12zM6 9.5v1M18 9.5v1M9.5 5v1.5M14.5 5v1.5",
  toilet: "M7 3v8M4.5 11h5l-1 10M7 3.5a1 1 0 1 0 0 .1M17 3.5a1 1 0 1 0 0 .1M14.5 7h5l1.5 8h-8zM16 15v6M18 15v6",
  bench: "M4 12h16M4 8h16M6 12v6M18 12v6M5 5v7M19 5v7",
  wall: "M4 6h16v13H4zM4 10.5h16M4 15h16M9 6v4.5M15 6v4.5M12 10.5V15M9 15v4M15 15v4",
  bug: "M12 8a4 4 0 0 1 4 4v3a4 4 0 0 1-8 0v-3a4 4 0 0 1 4-4zM12 8v11M10 5l1.5 3M14 5l-1.5 3M8 12H4M8 16l-4 2M16 12h4M16 16l4 2",
  dots: "M6 12h.01M12 12h.01M18 12h.01",
  camera: "M4 8h3.5L9 5h6l1.5 3H20v11H4zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z",
  locate: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v4M12 18v4M2 12h4M18 12h4",
  down: "M6 9l6 6 6-6",
  edit: "M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4",
  copy: "M9 9h11v11H9zM5 15H4V4h11v1",
  city: "M3 21h18M5 21V11l3-3 3 3v10M13 21V7l3-4 3 4v14M8 13v2M16 10v2M16 15v2",
  tools: "M14 6a4 4 0 0 1 5-3l-2.5 2.5.5 2 2 .5L21 5.5a4 4 0 0 1-5.5 4.5L7 18.5 4.5 16z",
} as const;

export type IconName = keyof typeof paths;

/** A small drawing. It is hidden from screen readers, so always write words next to it. */
export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">
      <path d={paths[name]} />
    </svg>
  );
}
