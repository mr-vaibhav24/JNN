import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { clearLimits, expect, file, login, test } from "./helpers";

// Every page must work with a screen reader, a keyboard and low eyesight (WCAG 2.2 AA, as the
// Government of India's GIGW asks). axe-core checks labels, names, headings, contrast and more.

test.afterAll(clearLimits); // these tests log in 8 times

const look = [
  { name: "light, English", cookies: [] },
  { name: "dark, Hindi", cookies: [{ name: "jnn-theme", value: "dark" }, { name: "jnn-language", value: "hi" }] },
] as const;

const PUBLIC = ["/", "/complain", "/track", "/call-back", "/talk-to-neha", "/talk-to-neha/policy", "/wards", "/ward/72", "/events", "/services", "/about", "/help", "/privacy", "/login"];
const STAFF: Record<string, string[]> = {
  nigam: ["/staff/overview", "/staff", "/staff/city", "/staff/parshads", "/staff/directory", "/staff/messages", "/staff/reports", "/staff/surveys", "/staff/callbacks", "/staff/activity", "/staff/keeping", "/staff/limits", "/staff/account"],
  parshad72: ["/staff/overview", "/staff", "/staff/workers", "/staff/events", "/staff/directory", "/staff/messages"],
  worker721: ["/worker", "/worker/me", "/worker/messages"],
  dev: ["/dev/roadmap", "/dev/style-guide", "/dev/system", "/dev/launch", "/dev/voice-lab", "/dev/voice-test", "/dev/switches", "/dev/companies"],
};

/** The problems on the page now, one line each, so a failure says what to fix. */
async function problems(page: Page): Promise<string[]> {
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("status").filter({ hasText: /^(Please wait…|कृपया रुकें…)$/ })).toHaveCount(0, { timeout: 60_000 }); // a server check may take long
  const found = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  return found.violations.flatMap((v) => v.nodes.map((n) => `${page.url()} ${v.id}: ${n.target.join(" ")} (${n.failureSummary?.split("\n")[1]?.trim() ?? v.help})`));
}

for (const { name, cookies } of look) {
  test(`public pages are accessible (${name})`, async ({ page, context }) => {
    await context.addCookies(cookies.map((c) => ({ ...c, url: "http://localhost:3000" })));
    const all: string[] = [];
    for (const address of PUBLIC) {
      await page.goto(address);
      all.push(...(await problems(page)));
    }
    expect(all).toEqual([]);
  });

  for (const [who, pages] of Object.entries(STAFF)) {
    test(`${who} pages are accessible (${name})`, async ({ page, context }) => {
      await login(page, who);
      await context.addCookies(cookies.map((c) => ({ ...c, url: "http://localhost:3000" })));
      const all: string[] = [];
      for (const address of pages) {
        await page.goto(address);
        all.push(...(await problems(page)));
      }
      expect(all).toEqual([]);
    });
  }
}

test("a filed complaint's status page is accessible", async ({ page }) => {
  const filed = await file(page, { mobile: "6922200091" });
  await expect(page.getByRole("heading", { name: filed.code })).toBeVisible();
  expect(await problems(page)).toEqual([]);
});
