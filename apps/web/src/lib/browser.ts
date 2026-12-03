"use client";

import { useSyncExternalStore } from "react";
import { getMessages, type Locale, type Messages } from "./messages";

const KEY = "jnn-language";
const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function current(): Locale {
  try {
    return localStorage.getItem(KEY) === "hi" ? "hi" : "en";
  } catch {
    return "en";
  }
}

export function setLocale(locale: Locale): void {
  try {
    localStorage.setItem(KEY, locale);
  } catch {
    // Private browsing may block this. The page still works in English.
  }
  listeners.forEach((listener) => listener());
}

export function useText(): { t: Messages; locale: Locale } {
  const locale = useSyncExternalStore(subscribe, current, () => "en" as const);
  return { t: getMessages(locale), locale };
}

const THEME = "jnn-theme";
export type Theme = "light" | "dark";

function currentTheme(): Theme {
  try {
    return localStorage.getItem(THEME) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

export function setTheme(theme: Theme): void {
  try {
    localStorage.setItem(THEME, theme);
  } catch {
    // Private browsing may block this. The page stays light.
  }
  listeners.forEach((listener) => listener());
}

export function useTheme(): Theme {
  return useSyncExternalStore(subscribe, currentTheme, () => "light" as const);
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
