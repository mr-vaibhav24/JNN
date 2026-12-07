import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { PUBLIC_PAGES, searchOn, siteUrl } from "@/lib/search";

/** The public pages and every ward's own page. Empty until search engines are switched on. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  await connection();
  if (!searchOn()) return [];
  const site = siteUrl();
  let wards: number[] = [];
  try {
    const answer = await fetch(`${process.env.JNN_API_URL ?? "http://127.0.0.1:8000"}/api/v1/public/catalog`, { cache: "no-store" });
    if (answer.ok) wards = ((await answer.json()) as { wards: { ward_no: number }[] }).wards.map((w) => w.ward_no);
  } catch {
    // Without the main server the list has only the fixed pages.
  }
  return [...PUBLIC_PAGES, ...wards.map((n) => `/ward/${n}`)].map((path) => ({ url: `${site}${path}` }));
}
