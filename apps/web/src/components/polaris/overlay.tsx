"use client";
import { useRef, type ReactNode } from "react";
import { Button } from "./ui";

type Props = { kind: "modal" | "drawer"; openLabel: string; title: string; children: ReactNode };

/** A pop-up (modal) or side panel (drawer). The browser handles Escape and keyboard focus. */
export function Overlay({ kind, openLabel, title, children }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const shape = kind === "modal" ? "w-full max-w-md rounded-3xl" : "!my-0 !mr-0 h-dvh !max-h-none w-full max-w-md sm:rounded-l-3xl";
  return (
    <>
      <Button onClick={() => ref.current?.showModal()}>{openLabel}</Button>
      <dialog ref={ref} aria-label={title} className={`bg-card p-6 text-ink ${shape}`}>
        <h2 className="mb-3 text-lg font-semibold">{title}</h2>
        <div className="mb-5">{children}</div>
        <Button onClick={() => ref.current?.close()}>Close</Button>
      </dialog>
    </>
  );
}
