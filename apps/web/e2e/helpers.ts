import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { devices, expect, test as base, type Browser, type Page } from "@playwright/test";

const api = path.resolve(process.cwd(), "..", "api");
export const phone = devices["Pixel 7"];

/** A test also fails if a page has a script error or breaks the security rules. */
export const test = base.extend<{ noErrors: void }>({
  noErrors: [async ({ context }, use) => {
    const problems: string[] = [];
    // Safari reports a load of our own site stopped by leaving the page as "access control checks".
    // Our own address cannot really fail those checks; another site's address still counts.
    const stopped = (m: string) => /^\/localhost:3000\/\S* due to access control checks\.$/.test(m);
    context.on("weberror", (e) => { if (!stopped(e.error().message)) problems.push(e.error().message); });
    context.on("console", (m) => { if (m.text().includes("Content Security Policy")) problems.push(m.text()); });
    await use();
    expect(problems).toEqual([]);
  }, { auto: true }],
});
export { expect };

const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64");
export const picture = { name: "a.png", mimeType: "image/png", buffer: png };

export async function login(page: Page, name: string): Promise<void> {
  const password = process.env.JNN_DEMO_PASSWORD;
  if (!password) throw new Error("JNN_DEMO_PASSWORD is not set");
  await page.goto("/login");
  await page.getByLabel("Mobile or email").fill(`${name}@example.com`);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  // On a phone the staff menu is closed, so its button is looked for instead.
  await page.getByRole("button", { name: /^(Log out|Open menu)$/ }).first().waitFor();
  await page.getByText(/^TEST /).first().waitFor(); // the page knows who this is
  if (page.url().endsWith("/staff/overview")) await menu(page, "Complaints");
}

/** Opens a staff page through the menu, as a person would. */
export async function menu(page: Page, name: string): Promise<void> {
  const open = page.getByRole("button", { name: "Open menu" });
  if (await open.isVisible()) await open.click();
  await page.getByRole("navigation", { name: "Menu" }).getByRole("link", { name, exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name, exact: true })).toBeVisible();
}

/** Says yes in the question box. */
export async function sayYes(page: Page): Promise<void> {
  const box = page.getByRole("dialog", { name: "Are you sure?" });
  await box.getByRole("button", { name: "Yes, continue" }).click();
  await expect(box).toBeHidden();
}

export type Filed = { code: string; worker: string };

/** Files a complaint on the real page and returns its number and the chosen worker's login name. */
export async function file(page: Page, changes: { mobile?: string; name?: string; directory?: boolean; photo?: boolean; ward?: number } = {}): Promise<Filed> {
  await page.goto("/complain");
  const next = page.getByRole("button", { name: "Next", exact: true });
  await page.getByRole("radio", { name: "Street light (JMC)", exact: true }).check();
  await page.locator("[name=description]").fill("TEST light is off");
  if (changes.photo) {
    await page.locator("[name=photos]").setInputFiles(picture);
    await expect(page.getByRole("button", { name: "Remove photo 1" })).toBeVisible();
  }
  await next.click();
  if (changes.ward) {
    await page.getByRole("searchbox", { name: "Colony, ward name or ward number" }).fill(String(changes.ward));
    await page.getByRole("button", { name: new RegExp(`^Ward ${changes.ward}(?!\\d)`) }).click();
  } else {
    await page.getByRole("button", { name: "Use my location" }).click();
    await expect(page.getByText("Ward found from your location: 72")).toBeVisible();
  }
  await page.locator("[name=address]").fill("TEST street 1");
  await next.click();
  await page.locator("[name=name]").fill(changes.name ?? "TEST Citizen");
  await page.locator("[name=mobile]").fill(changes.mobile ?? "6999999999");
  await page.locator("[name=consent]").check();
  if (changes.directory) await page.locator("[name=directory]").check();
  await next.click();
  await page.getByRole("button", { name: "Send complaint" }).click();
  await expect(page.getByRole("heading", { name: "Complaint received" })).toBeVisible();
  const code = await page.getByText(/^JNN-\d{7}$/).innerText();
  await track(page, code);
  return { code, worker: helper(code, "worker") };
}

export async function track(page: Page, code: string): Promise<void> {
  await page.goto("/track");
  await page.getByLabel("Complaint number").fill(code);
  await page.getByRole("button", { name: "Check status" }).click();
  await expect(page.getByRole("heading", { name: code })).toBeVisible();
}

/** The worker does the work on a phone. */
export async function doWork(browser: Browser, filed: Filed, device: object = phone): Promise<void> {
  const context = await browser.newContext(device);
  const page = await context.newPage();
  await login(page, filed.worker);
  await expect(page).toHaveURL(/\/worker$/);
  const card = page.locator("section").filter({ hasText: filed.code });
  await card.getByRole("button", { name: "Start work" }).click();
  await card.getByText("Add before photo").waitFor();
  await card.locator("input[type=file]").first().setInputFiles(picture);
  await expect(page.getByText("Before photo is saved.")).toBeVisible();
  // The page reloads the list after each photo; the buttons work again only then.
  await expect(card.locator("input[type=file]").nth(1)).toBeEnabled();
  await card.locator("input[type=file]").nth(1).setInputFiles(picture);
  await expect(card.getByText("After photo is saved.")).toBeVisible();
  await card.getByRole("button", { name: "Finish work" }).click();
  await expect(card.getByRole("button", { name: "Finish work" })).toBeHidden();
  await context.close();
}

/** The secret link that the citizen would get by SMS. */
export function approvalLink(code: string): string {
  return helper(code, "link");
}

const python = path.join(api, process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");

/** Citizens never see the worker's login or the secret link, so a small script reads them. */
function helper(code: string, wanted: "link" | "worker"): string {
  return execFileSync(python, ["../../scripts/approval_link.py", code, wanted], { cwd: api, env: { ...process.env, PYTHONPATH: "." } }).toString().trim();
}

/** Page tests log in more often than one person may in 15 minutes. Used between groups of tests. */
export function clearLimits(): void {
  execFileSync(python, ["../../scripts/clear_limits.py"], { cwd: api, env: { ...process.env, PYTHONPATH: "." } });
}

/** The newest code "sent" to a number. In development the server writes it to its log. */
export async function smsCode(mobile: string): Promise<string> {
  let code = "";
  await expect(() => {
    const log = readFileSync(path.join(api, "server.txt"), "utf8");
    code = [...log.matchAll(new RegExp(`ending ${mobile.slice(-4)} is (\\d{6})`, "g"))].at(-1)?.[1] ?? "";
    expect(code).toMatch(/^\d{6}$/);
  }).toPass({ timeout: 10_000 });
  return code;
}
