"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useText } from "@/lib/browser";
import { Icon } from "../icon";
import { Button } from "./ui";

type Message = { id: number; text: string; undo?: () => void };
type Show = (text: string, undo?: () => void) => void;
const ToastContext = createContext<Show>(() => {});
const AskContext = createContext<(question: string) => Promise<boolean>>(async () => false);

/** Call this in a page to show a short message: const toast = useToast(); toast("Saved"); */
export const useToast = () => useContext(ToastContext);
/** Asks before something that cannot be undone: const ask = useAsk(); if (!(await ask("Delete?"))) return; */
export const useAsk = () => useContext(AskContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const { t } = useText();
  const [message, setMessage] = useState<Message | null>(null);
  const [question, setQuestion] = useState("");
  const box = useRef<HTMLDialogElement>(null);
  const answer = useRef<(yes: boolean) => void>(() => undefined);

  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(null), message.undo ? 10_000 : 5_000);
    return () => clearTimeout(timer);
  }, [message]);

  const show: Show = (text, undo) => setMessage((old) => ({ id: (old?.id ?? 0) + 1, text, undo }));
  const ask = useCallback((text: string) => new Promise<boolean>((resolve) => {
    answer.current(false); // an older question, if there is one
    answer.current = resolve;
    setQuestion(text);
    box.current?.showModal();
  }), []);
  function close(yes: boolean) {
    answer.current(yes);
    box.current?.close();
  }

  return (
    <ToastContext.Provider value={show}>
      <AskContext.Provider value={ask}>
        {children}
        {/* Escape closes the box too, and means no. */}
        <dialog ref={box} aria-labelledby="ask-title" aria-describedby="ask-text" onClose={() => answer.current(false)} className="ask w-[min(26rem,calc(100vw-2rem))] rounded-3xl bg-card p-6 text-ink shadow-lift">
          <span className="grid size-14 place-items-center rounded-full bg-[var(--progress-bg)] text-[var(--progress)]"><Icon name="warning" size={28} /></span>
          <h2 id="ask-title" className="mt-4 font-display text-2xl text-brand">{t.areYouSure}</h2>
          <p id="ask-text" className="mt-2 text-sm text-ink-2">{question}</p>
          <div className="mt-6 grid gap-2 sm:grid-cols-2">
            <Button onClick={() => close(false)}>{t.noStop}</Button>
            <Button kind="primary" onClick={() => close(true)}>{t.yesContinue}</Button>
          </div>
        </dialog>
        <div role="status" className="pointer-events-none fixed inset-x-0 bottom-6 z-50 flex justify-center px-4">
          {message ? (
            <div key={message.id} className="rise pointer-events-auto flex min-h-13 items-center gap-3 rounded-2xl bg-[#380f20] py-2 pl-4 pr-2 text-sm text-[#fbeee6] shadow-lift">
              <span className="text-[#f9cf74]"><Icon name="check" /></span>
              <span>{message.text}</span>
              {message.undo ? (
                <button
                  type="button"
                  className="min-h-11 px-2 font-semibold underline"
                  onClick={() => {
                    message.undo?.();
                    setMessage(null);
                  }}
                >
                  Undo
                </button>
              ) : null}
              <button type="button" aria-label={t.close} className="grid size-11 place-items-center rounded-xl hover:bg-white/10" onClick={() => setMessage(null)}><Icon name="close" size={18} /></button>
            </div>
          ) : null}
        </div>
      </AskContext.Provider>
    </ToastContext.Provider>
  );
}
