"use client";

import { createContext, useContext, useSyncExternalStore } from "react";
import { LANGUAGE, readLook, THEME, type Look, type Theme } from "./look";
import { getMessages, type Locale, type Messages } from "./messages";

const listeners = new Set<() => void>();
let look: Look | null = null; // read once; keep() below changes it

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function current(): Look {
  if (!look) {
    const all = document.cookie.split("; ").map((x) => x.split("="));
    look = readLook((name) => all.find((x) => x[0] === name)?.[1]);
  }
  return look;
}

function keep(name: string, value: string, change: Partial<Look>): void {
  // The browser may refuse cookies. The choice then lasts until the page is loaded again.
  document.cookie = `${name}=${value}; path=/; max-age=31536000; samesite=lax${window.location.protocol === "https:" ? "; secure" : ""}`;
  look = { ...current(), ...change };
  listeners.forEach((listener) => listener());
}

export function setLocale(locale: Locale): void {
  keep(LANGUAGE, locale, { locale });
}

export function setTheme(theme: Theme): void {
  keep(THEME, theme, { theme });
}

/** What the server used for this page. */
export const LookContext = createContext<Look>({ locale: "en", theme: "light" });

export function useText(): { t: Messages; locale: Locale } {
  const first = useContext(LookContext).locale;
  const locale = useSyncExternalStore(subscribe, () => current().locale, () => first);
  return { t: getMessages(locale), locale };
}

export function useTheme(): Theme {
  const first = useContext(LookContext).theme;
  return useSyncExternalStore(subscribe, () => current().theme, () => first);
}

const NARROW = "(max-width: 63.99rem)";
function watchWidth(listener: () => void): () => void {
  const query = window.matchMedia(NARROW);
  query.addEventListener("change", listener);
  return () => query.removeEventListener("change", listener);
}

/** True on a phone or a tablet. Use it only when CSS alone cannot do the job. */
export function useNarrow(): boolean {
  return useSyncExternalStore(watchWidth, () => window.matchMedia(NARROW).matches, () => false);
}

export type Place = { lat: number; lon: number };

export function getPlace(): Promise<Place> {
  return new Promise((resolve, reject) => {
    if (!("geolocation" in navigator)) return reject(new Error("no location"));
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ lat: p.coords.latitude, lon: p.coords.longitude }),
      reject,
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 },
    );
  });
}

/** Makes the photo smaller before sending. This also removes its hidden data. */
export async function shrinkPhoto(file: File): Promise<Blob> {
  const image = await createImageBitmap(file);
  const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")?.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("bad photo"))), "image/jpeg", 0.85),
  );
}
