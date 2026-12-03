"use client";

import type { InputHTMLAttributes } from "react";
import { control } from "@/components/polaris/ui";
import { useText } from "@/lib/browser";
import { MOBILE } from "@/lib/mobile";

/** A mobile-number box that says what is wrong at once, before photos are sent over a slow network. */
export function MobileInput(props: InputHTMLAttributes<HTMLInputElement>) {
  const { t } = useText();
  return <input className={`${control} min-h-12 w-full`} type="tel" inputMode="tel" autoComplete="tel-national" required maxLength={20}
    pattern={MOBILE} title={t.error_mobile} {...props}
    onInvalid={(e) => { const box = e.currentTarget; box.setCustomValidity(box.value ? t.error_mobile : ""); }}
    onInput={(e) => e.currentTarget.setCustomValidity("")} />;
}
