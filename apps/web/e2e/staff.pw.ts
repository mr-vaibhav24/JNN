import { doWork, expect, file, login, menu, picture, sayYes, smsCode, test } from "./helpers";

const ok = (page: import("@playwright/test").Page, text: string) => expect(page.getByRole("status").filter({ hasText: text })).toBeVisible();

test("Parshad: list, details, photos, phone number and downloads", async ({ page, browser }) => {
  const filed = await file(page, { photo: true });
  const far = await file(page, { ward: 44 });
  await doWork(browser, filed);
  await login(page, "parshad72");
  await expect(page.getByRole("button", { name: filed.code })).toBeVisible();
  await expect(page.getByRole("button", { name: far.code })).toHaveCount(0); // another ward
  await page.getByRole("button", { name: filed.code }).click();
  const box = page.getByRole("dialog");
  await expect(box.locator("img")).toHaveCount(3); // citizen, before, after
  await expect(box.locator("img").first()).toHaveJSProperty("complete", true);
  await expect(box.getByText("6999999999")).toHaveCount(0);
  await box.getByRole("button", { name: "Show citizen's phone" }).click();
  await expect(box.getByText("+916999999999")).toBeVisible();
  await box.getByRole("button", { name: "Close", exact: true }).click();
  for (const [button, start] of [["Excel", "PK"], ["CSV", ""]] as const) {
    const waiting = page.waitForEvent("download");
    await page.getByRole("button", { name: button, exact: true }).click();
    const stream = await (await waiting).createReadStream();
    const parts: Buffer[] = [];
    for await (const part of stream) parts.push(part as Buffer);
    const text = Buffer.concat(parts);
    expect(text.length).toBeGreaterThan(100);
    expect(text.toString("latin1").startsWith(start)).toBe(true);
    expect(text.includes(far.code)).toBe(false);
  }
});

test("Parshad: board drag rules and choosing a worker", async ({ page }) => {
  const filed = await file(page);
  await login(page, "parshad72");
  await page.getByRole("button", { name: "Board" }).click();
  const card = page.getByRole("button", { name: filed.code });
  await card.dragTo(page.getByRole("region", { name: "Closed", exact: true }));
  await ok(page, "Only the citizen can confirm this.");
  await card.dragTo(page.getByRole("region", { name: "Work started", exact: true }));
  await ok(page, "Only the worker can start or finish work.");
  await card.click();
  const box = page.getByRole("dialog");
  await box.getByRole("button", { name: "Choose worker" }).click();
  await box.getByLabel("New worker").selectOption({ index: 1 });
  await box.getByLabel("Why?").fill("TEST reason");
  await box.getByRole("button", { name: "Choose worker" }).click();
  await ok(page, "Worker chosen.");
});

test("a complaint moves to the right ward, and a copy is joined", async ({ page, browser }) => {
  const first = await file(page);
  const copy = await file(page);
  await login(page, "parshad72");
  await page.getByRole("button", { name: copy.code }).click();
  const box = page.getByRole("dialog");
  await box.getByRole("button", { name: "Same as another complaint" }).click();
  await box.getByRole("button", { name: first.code }).click();
  await box.getByRole("button", { name: "Confirm" }).click();
  await ok(page, "Joined.");
  await page.getByRole("button", { name: first.code }).click();
  await box.getByRole("button", { name: "Move to another ward" }).click();
  await box.getByLabel("Correct ward").selectOption({ label: "44 · TEST Ward 44" });
  await box.getByLabel("Why?").fill("TEST reason");
  await box.getByRole("button", { name: "Ask Nagar Nigam" }).click();
  await ok(page, "Request sent");
  const other = await browser.newContext();
  const nigam = await other.newPage();
  await login(nigam, "nigam");
  const item = nigam.getByRole("listitem").filter({ hasText: first.code });
  await item.getByRole("button", { name: "Approve" }).click();
  await ok(nigam, "Moved.");
  await other.close();
});

test("the contact list stays in the ward", async ({ page, browser }) => {
  await file(page, { mobile: "6922223333", name: "TEST Asha Contact", directory: true });
  await login(page, "parshad72");
  await menu(page, "Contact list");
  await page.getByPlaceholder("Name, colony or full mobile number").fill("6922223333");
  await page.getByRole("button", { name: "Search" }).click();
  await expect(page.getByText("People found: 1", { exact: true })).toBeVisible();
  await expect(page.getByText("TEST Asha Contact")).toBeVisible();
  const other = await browser.newContext();
  const page44 = await other.newPage();
  await login(page44, "parshad44");
  await menu(page44, "Contact list");
  await page44.getByPlaceholder("Name, colony or full mobile number").fill("Asha Contact");
  await page44.getByRole("button", { name: "Search" }).click();
  await expect(page44.getByText("People found: 0", { exact: true })).toBeVisible();
  await other.close();
});

test("a worker is added, changed and removed", async ({ page, browser }) => {
  await login(page, "parshad72");
  await menu(page, "Workers");
  await page.getByRole("button", { name: "Add worker" }).click();
  await page.locator("[name=name]").fill("TEST Newcomer");
  await page.locator("[name=mobile]").fill("6744445555");
  await page.getByRole("button", { name: "Save" }).click();
  const card = page.getByRole("listitem").filter({ hasText: "TEST Newcomer" });
  await expect(card).toBeVisible();
  const other = await browser.newContext();
  const worker = await other.newPage();
  await codeLogin(worker, "6744445555");
  await expect(worker.getByText("You have no tasks.")).toBeVisible();
  await card.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("Can log in").uncheck();
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("dialog", { name: "Are you sure?" }).getByRole("button", { name: "No, go back" }).click();
  await expect(card.getByText("Removed")).toHaveCount(0); // "no" changes nothing
  await page.getByRole("button", { name: "Save" }).click();
  await sayYes(page);
  await expect(card.getByText("Removed")).toBeVisible();
  await worker.reload();
  await expect(worker).toHaveURL(/\/login$/); // out at once
  await other.close();
});

test("Nagar Nigam: city page, goal, opening a ward, changing a Parshad", async ({ page, browser }) => {
  await login(page, "nigam");
  await menu(page, "City");
  await page.getByLabel("Ward number, name or Parshad").fill("5");
  const row = page.getByRole("row").filter({ hasText: /TEST Ward 5(?!\d)/ });
  await row.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("Complaints to close this month").fill("12");
  await page.getByRole("button", { name: "Save goal" }).click();
  await expect(row.getByText("0/12")).toBeVisible();
  await row.getByRole("button", { name: "Change" }).click();
  await page.locator("[name=name]").fill("TEST New Parshad");
  await page.locator("[name=mobile]").fill("6755556666");
  await page.getByRole("button", { name: "Save Parshad" }).click();
  await expect(row.getByText("TEST New Parshad")).toBeVisible();
  const other = await browser.newContext();
  const parshad = await other.newPage();
  await codeLogin(parshad, "6755556666");
  await expect(parshad.getByText("TEST New Parshad · Ward 5")).toBeVisible();
  await expect(parshad.getByRole("link", { name: "City" })).toHaveCount(0);
  await other.close();
  await row.getByRole("button", { name: "Open a ward" }).click();
  await expect(page.getByText("You are viewing ward 5.", { exact: false })).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: "Complaints" })).toBeVisible();
});

test("a ward event with a photo becomes public, and can be deleted", async ({ page }) => {
  await login(page, "parshad72");
  await menu(page, "Events and work");
  const about = page.getByLabel("About me (public)");
  await about.fill("TEST about me");
  await about.locator("xpath=..").getByRole("button", { name: "Save" }).click();
  await ok(page, "Saved.");
  // The photo is public at once, and gone at once.
  const mine = page.locator("section").filter({ has: page.getByRole("heading", { name: "My photo (public)" }) });
  await mine.getByLabel("Add photo").setInputFiles(picture);
  const face = mine.getByRole("img");
  await expect.poll(() => face.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0);
  const citizen = await page.context().newPage();
  await citizen.goto("/ward/72");
  const shown = citizen.getByRole("img", { name: "TEST Parshad 72" });
  await expect.poll(() => shown.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0);
  await mine.getByLabel("Change photo").setInputFiles(picture);
  await ok(page, "Saved.");
  await mine.getByRole("button", { name: "Delete photo" }).click();
  await sayYes(page);
  await expect(face).toHaveCount(0);
  await citizen.reload();
  await expect(citizen.getByText("TEST Parshad 72")).toBeVisible();
  await expect(shown).toHaveCount(0);
  await citizen.close();
  await page.getByRole("button", { name: "Add event" }).click();
  await page.getByLabel("Title").fill("TEST Park cleaned");
  await page.getByLabel("What was done?").fill("TEST words");
  await page.getByLabel("Date").fill("2026-12-01");
  await page.locator("form").filter({ hasText: "Title" }).getByRole("button", { name: "Save" }).click();
  const card = page.locator("section").filter({ hasText: "TEST Park cleaned" });
  await expect(card.getByText("Not public")).toBeVisible();
  await card.locator("input[type=file]").setInputFiles(picture);
  await expect(card.locator("img")).toHaveCount(1);
  const visitor = await page.context().newPage();
  await visitor.goto("/ward/72");
  await expect(visitor.getByText("TEST about me")).toBeVisible();
  await expect(visitor.getByText("TEST Park cleaned")).toHaveCount(0); // not public yet
  await card.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("Show to everyone").check();
  await page.locator("form").filter({ hasText: "Title" }).getByRole("button", { name: "Save" }).click();
  await expect(card.getByText("Public", { exact: true })).toBeVisible();
  await visitor.reload();
  const photo = visitor.getByRole("img", { name: "TEST Park cleaned 1" }).first(); // the event and the gallery
  await photo.scrollIntoViewIfNeeded();
  await expect.poll(() => photo.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0);
  await card.getByRole("button", { name: "Delete", exact: true }).click();
  await sayYes(page);
  await expect(card).toHaveCount(0);
  await visitor.reload();
  await expect(visitor.getByText("Nothing here yet.")).toBeVisible();
});

test("Parshad: first page, reports, dark mode and account", async ({ page }) => {
  const filed = await file(page, { ward: 44 });
  await login(page, "parshad44"); // one account may log in only 10 times in 15 minutes
  await menu(page, "Overview");
  await expect(page.getByRole("heading", { name: "Needs you now" })).toBeVisible();
  await expect(page.getByText(filed.code).first()).toBeVisible();
  await menu(page, "Reports");
  await page.getByRole("button", { name: "7 days" }).click();
  await expect(page.getByRole("button", { name: "7 days" })).toHaveAttribute("aria-pressed", "true");
  await page.getByText("Show the numbers as a table").click();
  await expect(page.getByRole("region", { name: "Show the numbers as a table" }).getByRole("row")).toHaveCount(8);
  const waiting = page.waitForEvent("download");
  await page.getByRole("button", { name: "Workers · CSV" }).click();
  expect((await waiting).suggestedFilename()).toBe("jnn-workers.csv");
  await expect(page.getByRole("link", { name: "Activity" })).toHaveCount(0);
  await page.goto("/staff/activity"); // not in the menu, and refused
  await expect(page.getByText("You are not allowed to do this.")).toBeVisible();
  await menu(page, "Overview");
  await page.getByRole("link", { name: "My account" }).click();
  await expect(page.getByText("Parshad · Ward 44")).toBeVisible();
  await page.getByRole("group", { name: "Look" }).getByRole("button", { name: "Dark mode" }).click();
  await expect(page.locator("[data-theme=dark]")).toBeVisible();
  await page.reload();
  await expect(page.locator("[data-theme=dark]")).toBeVisible();
});

test("Nagar Nigam: Parshads, time limits, holidays, data keeping and activity", async ({ page }) => {
  await login(page, "nigam");
  await menu(page, "Parshads");
  await page.getByLabel("Ward number, name or Parshad").fill("72");
  await expect(page.getByRole("listitem").filter({ hasText: "TEST Parshad 72" })).toBeVisible();
  await menu(page, "Time limits");
  const row = page.getByRole("row").filter({ hasText: /^Garden and park/ });
  await row.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("Sent up to Parshad (hours)").fill("1"); // shorter than the reminders
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("Each time must be longer", { exact: false })).toBeVisible();
  await page.getByLabel("Sent up to Parshad (hours)").fill("30");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(row.getByRole("cell", { name: "30", exact: true })).toBeVisible();
  await page.getByLabel("Day", { exact: true }).fill(new Date(Date.now() + 30 * 86_400_000).toISOString().slice(0, 10));
  await page.getByLabel("Name of the holiday").fill("TEST Holiday");
  await page.getByRole("button", { name: "Add holiday" }).click();
  const holiday = page.getByRole("listitem").filter({ hasText: "TEST Holiday" });
  await holiday.getByRole("button", { name: "Remove" }).click();
  await expect(holiday).toHaveCount(0);
  await menu(page, "Data keeping");
  const card = page.locator("section").filter({ hasText: "Sent messages" });
  await expect(card.getByText("365", { exact: true })).toBeVisible(); // saved by the setup
  await card.getByRole("spinbutton").fill("400");
  await card.getByRole("button", { name: "Save" }).click();
  await sayYes(page);
  await expect(card.getByText("400", { exact: true })).toBeVisible();
  await menu(page, "Activity");
  await expect(page.getByRole("cell", { name: "Set a data-keeping time" }).first()).toBeVisible();
  await page.getByLabel("What").selectOption({ label: "Added a holiday" });
  await expect(page.getByRole("cell", { name: "Set a data-keeping time" })).toHaveCount(0);
  await expect(page.getByRole("cell", { name: "Added a holiday" }).first()).toBeVisible();
});

test("developer pages are for developers only", async ({ page, browser }) => {
  await page.goto("/dev/system");
  await expect(page.getByText("Only a developer admin can open this page.")).toBeVisible();
  await login(page, "nigam");
  await page.goto("/dev/system");
  await expect(page.getByText("Only a developer admin can open this page.")).toBeVisible();
  const other = await browser.newContext();
  const dev = await other.newPage();
  await login(dev, "dev");
  await dev.goto("/dev/system");
  await expect(dev.getByText(/Database \(PostgreSQL 18/)).toBeVisible();
  await expect(dev.getByText("Alerts failed")).toBeVisible();
  await dev.getByRole("link", { name: "Ready to launch" }).click();
  await expect(dev.getByText("150 test wards: never on the live server.", { exact: false })).toBeVisible();
  await expect(dev.getByText("Written permission from the Nagar Nigam", { exact: false })).toBeVisible();
  await dev.getByRole("link", { name: "Roadmap" }).click();
  await expect(dev.getByText("JNN-017").first()).toBeVisible();
  await other.close();
});

test("a wrong password is refused, and logging out works", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Mobile or email").fill("nigam@example.com");
  await page.getByLabel("Password", { exact: true }).fill("wrong-password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("The login details are wrong.")).toBeVisible();
  await login(page, "nigam");
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/staff");
  await expect(page).toHaveURL(/\/login$/);
});

async function codeLogin(page: import("@playwright/test").Page, mobile: string): Promise<void> {
  await page.goto("/login");
  await page.getByRole("button", { name: "Use code" }).click();
  await page.getByLabel("Mobile number").fill(mobile);
  await page.getByRole("button", { name: "Send code" }).click();
  await page.getByLabel("6-digit code").fill(await smsCode(mobile));
  await page.getByRole("button", { name: "Log in" }).click();
  await page.getByRole("button", { name: "Log out" }).waitFor();
}

test("the complaint list prints as a list, or saves as a PDF", async ({ page }) => {
  await login(page, "nigam");
  await page.getByRole("button", { name: "Board" }).click();
  await page.evaluate(() => { window.print = () => { document.body.dataset.printed = "yes"; }; });
  await page.getByRole("button", { name: "Print or PDF" }).click();
  await expect(page.locator("body[data-printed=yes]")).toBeAttached();
  await expect(page.getByRole("region", { name: "Complaints", exact: true }).getByRole("table")).toBeVisible(); // the list, not the board
  await page.emulateMedia({ media: "print" });
  await expect(page.getByText(/^Printed on .* complaints$/)).toBeVisible();
  await expect(page.getByRole("searchbox")).toBeHidden();
  await expect(page.getByRole("button", { name: "Print or PDF" })).toBeHidden();
});
