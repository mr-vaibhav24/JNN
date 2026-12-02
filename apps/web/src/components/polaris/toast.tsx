"use client";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

type Message = { id: number; text: string; undo?: () => void };
type Show = (text: string, undo?: () => void) => void;
const ToastContext = createContext<Show>(() => {});

/** Call this in a page to show a short message: const toast = useToast(); toast("Saved"); */
export const useToast = () => useContext(ToastContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState<Message | null>(null);
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(null), message.undo ? 10_000 : 5_000);
    return () => clearTimeout(timer);
  }, [message]);
  const show: Show = (text, undo) => setMessage((old) => ({ id: (old?.id ?? 0) + 1, text, undo }));
  return (
    <ToastContext.Provider value={show}>
      {children}
      <div role="status" className="pointer-events-none fixed inset-x-0 bottom-6 z-50 flex justify-center px-4">
        {message ? (
          <div className="pointer-events-auto flex items-center gap-4 rounded-lg bg-[#1a1a1a] px-4 py-3 text-sm text-white shadow-lg">
            <span>{message.text}</span>
            {message.undo ? (
              <button
                type="button"
                className="font-semibold underline"
                onClick={() => {
                  message.undo?.();
                  setMessage(null);
                }}
              >
                Undo
              </button>
            ) : null}
            <button type="button" aria-label="Close message" onClick={() => setMessage(null)}>×</button>
          </div>
        ) : null}
      </div>
    </ToastContext.Provider>
  );
}
