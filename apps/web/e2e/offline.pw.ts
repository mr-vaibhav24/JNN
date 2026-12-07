import { clearLimits, expect, file, login, phone, picture, test } from "./helpers";

test.beforeAll(clearLimits); // the tests before these logged in many times

// A worker on a phone loses signal in the middle of the work. Start, both photos and Finish are kept
// on the phone, and are sent by themselves, in order, when the signal comes back. Test data only.
test("a worker finishes the work without signal", async ({ page, browser }) => {
  const filed = await file(page);
  const context = await browser.newContext(phone);
  const worker = await context.newPage();
  await login(worker, filed.worker);
  await expect(worker).toHaveURL(/\/worker$/);
  const card = worker.locator("section").filter({ hasText: filed.code });
  await expect(card).toBeVisible();

  await context.setOffline(true);
  await card.getByRole("button", { name: "Start work" }).click();
  await expect(worker.getByText("No signal. Saved on this phone; it will be sent when there is signal.")).toBeVisible();
  await expect(worker.getByRole("status").filter({ hasText: "1 waiting for signal" })).toBeVisible();
  await expect(card.locator("input[type=file]").first()).toBeEnabled();
  await card.locator("input[type=file]").first().setInputFiles(picture);
  await expect(worker.getByRole("status").filter({ hasText: "2 waiting for signal" })).toBeVisible();
  await expect(card.locator("input[type=file]").nth(1)).toBeEnabled();
  await card.locator("input[type=file]").nth(1).setInputFiles(picture);
  await expect(worker.getByRole("status").filter({ hasText: "3 waiting for signal" })).toBeVisible();
  await card.getByRole("button", { name: "Finish work" }).click();
  await expect(worker.getByRole("status").filter({ hasText: "4 waiting for signal" })).toBeVisible();
  await expect(card).toBeHidden(); // on the phone the work is done, so it left the To do list

  await context.setOffline(false);
  await expect(worker.getByRole("status").filter({ hasText: "waiting for signal" })).toBeHidden({ timeout: 30_000 });
  await expect(worker.getByRole("alert").filter({ hasText: /\S/ })).toHaveCount(0);
  await worker.reload(); // what the server now says, not what the phone kept
  await worker.getByRole("button", { name: /^Waiting · \d+$/ }).click();
  await expect(worker.locator("section").filter({ hasText: filed.code })).toBeVisible();
  await context.close();
});
