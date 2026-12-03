import type { Locale } from "./messages";

export type Theme = "light" | "dark";
export type Look = { locale: Locale; theme: Theme };
export const LANGUAGE = "jnn-language";
export const THEME = "jnn-theme";

/** The two choices of a person. They are kept in two small cookies, so that the server already sends the right page. */
export function readLook(get: (name: string) => string | undefined): Look {
  return { locale: get(LANGUAGE) === "hi" ? "hi" : "en", theme: get(THEME) === "dark" ? "dark" : "light" };
}
