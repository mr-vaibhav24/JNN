import en from "../locales/en.json";
import hi from "../locales/hi.json";

export type Locale = "en" | "hi";
export type Messages = typeof en;

const all: Record<Locale, Messages> = { en, hi };

export function getMessages(locale: Locale): Messages {
  return all[locale];
}
