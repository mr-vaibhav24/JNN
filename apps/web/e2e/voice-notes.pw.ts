import { clearLimits, expect, login, menu, test } from "./helpers";

test.beforeAll(clearLimits); // the tests before these logged in many times

// A Parshad writes and speaks to a worker in the staff chat; the worker reads and hears it.
// Chrome's made-up microphone plays a tone, so no real voice is needed. Test data only.
test.use({
  launchOptions: { args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] },
  permissions: ["microphone", "geolocation"],
});

test("a voice note in the chat, sent and heard", async ({ page, browser }) => {
  await login(page, "parshad72");
  await menu(page, "Messages");
  await page.getByRole("button", { name: "New message" }).click();
  await page.getByLabel("Send to").selectOption({ label: "TEST Worker 72-1 · Ward 72" });
  await page.getByRole("button", { name: "Open", exact: true }).click();
  await page.getByLabel("Message", { exact: true }).fill("TEST written first");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText("TEST written first")).toBeVisible();

  await page.getByRole("button", { name: "Record a voice note" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Recording 0:02" })).toBeVisible();
  await page.getByRole("button", { name: "Stop and send" }).click();
  await expect(page.getByRole("button", { name: /^Voice note 0:0[2-4]$/ })).toBeVisible();

  const other = await browser.newContext();
  const worker = await other.newPage();
  await login(worker, "worker721");
  await worker.goto("/worker/messages");
  await worker.getByRole("button", { name: /TEST Parshad 72/ }).click();
  await worker.getByRole("button", { name: /^Voice note 0:0[2-4]$/ }).click();
  const sound = worker.locator("audio");
  await expect(sound).toBeVisible();
  await expect.poll(() => sound.evaluate((a: HTMLAudioElement) => a.duration)).toBeGreaterThan(1);
  await other.close();
});
