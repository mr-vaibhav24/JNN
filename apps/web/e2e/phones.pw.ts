import { devices, type Page } from "@playwright/test";
import { clearLimits, approvalLink, doWork, expect, file, login, test, track } from "./helpers";

test.beforeAll(clearLimits); // the tests before these logged in many times

// The checks in docs/OWNER.md, section 3 (JNN-051), on an Android phone in Chrome and an iPhone in
// Safari (WebKit). A person still tries real phones; this finds most problems first. Test data only.

const device = () => (test.info().project.name === "iphone" ? devices["iPhone 14"] : devices["Pixel 7"]);
/** A test mobile number of its own for each phone. */
const mobile = (n: number) => `69222200${test.info().project.name === "iphone" ? 10 + n : 20 + n}`;

/** Nothing is wider than the screen, so the page never scrolls sideways. */
async function fits(page: Page): Promise<void> {
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(extra, `${page.url()} is wider than the screen`).toBeLessThanOrEqual(1);
}

/** Every button, link and field in the page is big enough for a finger (WCAG 2.5.8: 24 px). Links inside a sentence are allowed. */
async function pressable(page: Page): Promise<void> {
  const small = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>("main button, main a, main input, main select, main textarea")]
      .filter((e) => {
        const box = e.getBoundingClientRect();
        if (box.width === 0 || box.height === 0) return false; // hidden
        if (e.tagName === "A" && getComputedStyle(e).display === "inline") return false; // a link in a sentence
        const label = e.closest("label")?.getBoundingClientRect();
        if (e.matches("input[type=file]") || (label && label.height >= 24 && label.width >= 24)) return false; // the label is pressed
        return box.width < 24 || box.height < 24;
      })
      .map((e) => `${e.tagName} ${e.getAttribute("aria-label") ?? e.textContent?.trim().slice(0, 40) ?? ""}`),
  );
  expect(small, `${page.url()} has small buttons`).toEqual([]);
}

test("complaint: four steps, a number, and the status", async ({ page }) => {
  await page.goto("/complain");
  await fits(page);
  await pressable(page);
  const filed = await file(page, { photo: true, mobile: mobile(1) });
  await expect(page.getByRole("heading", { name: filed.code })).toBeVisible(); // /track shows it
  await fits(page);
  await pressable(page);
});

test("worker: map button, after photo and finish; the citizen approves with stars, then refuses another", async ({ page, browser }) => {
  const filed = await file(page, { mobile: mobile(2) });
  const context = await browser.newContext(device());
  const worker = await context.newPage();
  await login(worker, filed.worker);
  const card = worker.locator("section").filter({ hasText: filed.code });
  const map = card.getByRole("link", { name: "Open map" });
  await expect(map).toHaveAttribute("href", test.info().project.name === "iphone" ? /^maps:\/\/\?daddr=/ : /^geo:/);
  await fits(worker);
  await pressable(worker);
  await context.close();
  await doWork(browser, filed, device());
  await page.goto(approvalLink(filed.code));
  await fits(page);
  await page.getByRole("button", { name: "Yes, it is fixed" }).click();
  await page.getByRole("radio", { name: "5" }).check();
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("The complaint is closed.", { exact: false })).toBeVisible();

  const other = await file(page, { mobile: mobile(3) });
  await doWork(browser, other, device());
  await page.goto(approvalLink(other.code));
  await page.getByRole("button", { name: "No, it is not fixed" }).click();
  await page.getByLabel("What is still wrong?").fill("TEST still off");
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("The complaint is open again.", { exact: false })).toBeVisible();
  await track(page, other.code);
  await expect(page.getByText("Opened again").first()).toBeVisible();
});

test("talk to Neha by typing", async ({ page }) => {
  await page.goto("/talk-to-neha");
  await fits(page);
  await pressable(page);
  await page.locator("[name=consent]").check();
  await page.getByRole("button", { name: "Start the call" }).click();
  await expect(page.getByText("I am Neha", { exact: false })).toBeVisible();
  await page.getByLabel("Type here").fill("gali ki light band hai");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("listitem").filter({ hasText: "Which ward" }).last()).toBeVisible();
  await fits(page);
  await page.getByRole("button", { name: "End the call" }).click();
  await expect(page.getByText("The call has ended.", { exact: false })).toBeVisible();
});

test("any page: Hindi, dark, a drop-down, sideways and bigger letters", async ({ page }) => {
  await page.goto("/call-back");
  await page.getByRole("button", { name: "हिन्दी" }).click();
  await expect(page.locator("html[lang=hi]")).toBeVisible();
  await page.getByRole("button", { name: "मेनू खोलें" }).click(); // on a phone it is in the menu
  await page.getByRole("button", { name: "गहरा रंग" }).click();
  await expect(page.locator("[data-theme=dark]")).toBeVisible();
  await page.locator("select[name=ward]").selectOption("72");
  await expect(page.locator("select[name=ward]")).toHaveValue("72");
  const size = page.viewportSize()!;
  for (const [width, height, letters] of [[size.height, size.width, "100%"], [size.width, size.height, "150%"]] as const) {
    await page.setViewportSize({ width, height }); // sideways, then upright with bigger letters
    for (const address of ["/", "/complain", "/track", "/call-back", "/talk-to-neha", "/wards"]) {
      await page.goto(address);
      await page.waitForLoadState("networkidle"); // Safari reports loads stopped by leaving a page as errors
      await page.evaluate((s) => { document.documentElement.style.fontSize = s; }, letters);
      await fits(page);
    }
  }
});
