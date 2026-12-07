import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { PRIVATE, searchOn, siteUrl } from "@/lib/search";

export default async function robots(): Promise<MetadataRoute.Robots> {
  await connection(); // read the setting when asked, not when built
  if (!searchOn()) return { rules: { userAgent: "*", disallow: "/" } };
  return { rules: { userAgent: "*", allow: "/", disallow: PRIVATE }, sitemap: `${siteUrl()}/sitemap.xml` };
}
