import { clearLimits, expect, file, login, menu, sayYes, test } from "./helpers";

test.beforeAll(clearLimits); // the tests before these logged in many times

test.use({ permissions: ["geolocation", "microphone"], launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] } });

test("staff chat: news arrives without reloading the page", async ({ page, browser }) => {
  const filed = await file(page);
  const context = await browser.newContext();
  const worker = await context.newPage();
  await login(worker, filed.worker);
  const card = worker.locator("section").filter({ hasText: filed.code });
  await card.getByRole("button", { name: "Message about this complaint" }).click();
  await worker.getByLabel("Message", { exact: true }).fill("TEST from worker");
  await worker.getByRole("button", { name: "Send" }).click();
  await expect(worker.getByText("TEST from worker")).toBeVisible();
  await login(page, "parshad72");
  await menu(page, "Messages");
  await page.getByRole("button", { name: filed.code }).click();
  await expect(page.getByText("TEST from worker")).toBeVisible();
  await page.waitForTimeout(3_000); // the live line connects
  await worker.getByLabel("Message", { exact: true }).fill("TEST second");
  await worker.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("TEST second")).toBeVisible({ timeout: 8_000 }); // the slow check is every 30 seconds
  await context.close();
});

test("a survey is made, answered and closed", async ({ page, browser }) => {
  await login(page, "parshad44");
  await menu(page, "Surveys");
  await page.getByRole("button", { name: "New survey" }).click();
  await page.getByLabel("Survey name").fill("TEST Water survey");
  const day = new Date(Date.now() + 5.5 * 3_600_000).toISOString().slice(0, 10);
  await page.getByLabel("First day").fill(day);
  await page.getByLabel("Last day").fill(day);
  await page.getByRole("button", { name: "+ Choices" }).click();
  await page.getByRole("button", { name: "+ Rating 1 to 5" }).click();
  await page.locator("[name=en0]").fill("TEST Is the water clean?");
  await page.locator("[name=hi0]").fill("TEST पानी साफ़ है?");
  await page.locator("[name=choices0]").fill("Clean\nDirty");
  await page.locator("[name=en1]").fill("TEST Rate it");
  await page.locator("[name=hi1]").fill("TEST अंक दें");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  const link = page.getByRole("link", { name: /^\/survey\// });
  await expect(link).toBeVisible();
  const address = await link.getAttribute("href");
  const context = await browser.newContext();
  const citizen = await context.newPage();
  await citizen.goto(address ?? "");
  await citizen.getByRole("radio", { name: "Dirty" }).check();
  await citizen.getByRole("radio", { name: "2", exact: true }).check();
  await citizen.getByRole("button", { name: "Send" }).click();
  await expect(citizen.getByText("Thank you.", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Results" }).click();
  await expect(page.getByText("Dirty: 1 (100%)")).toBeVisible();
  await page.getByRole("button", { name: "Close survey" }).click();
  await sayYes(page);
  await expect(page.getByText("Closed", { exact: true })).toBeVisible();
  await citizen.reload();
  await expect(citizen.getByText("This survey is closed or does not exist.")).toBeVisible();
  await context.close();
});

test("Neha files a complaint, and the Parshad reads the call", async ({ page }) => {
  await page.goto("/talk-to-neha");
  await page.locator("[name=consent]").check();
  await page.getByRole("button", { name: "Start the call" }).click();
  const say = async (words: string, next: string) => {
    await page.getByLabel("Type here").fill(words);
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByRole("listitem").filter({ hasText: next }).last()).toBeVisible();
  };
  await expect(page.getByText("I am Neha", { exact: false })).toBeVisible();
  await say("gali ki light band hai", "Which ward");
  await say("ward bahetar", "full address");
  await say("TEST street 1", "your name");
  await say("TEST Caller", "mobile number");
  await say("nau aath saat chhe paanch char teen do ek zero", "Is this correct");
  await say("haan", "complaint is filed");
  const code = await page.getByText(/^JNN-\d{7}$/).innerText();
  await page.getByRole("button", { name: "End the call" }).click();
  await expect(page.getByText("The call has ended.", { exact: false })).toBeVisible();
  await login(page, "parshad72");
  await page.getByRole("button", { name: code }).click();
  const box = page.getByRole("dialog");
  await box.getByRole("button", { name: "Show calls with Neha" }).click();
  await expect(box.getByText("CALLER: ward bahetar")).toBeVisible();
});

test("the microphone's sound reaches Neha, and mute stops it", async ({ page }) => {
  let pieces = 0;
  let sound = 0;
  // A stand-in for the voice service with speech, which does not exist yet.
  await page.routeWebSocket(/\/voice\/call/, (line) => {
    line.onMessage((message) => {
      if (typeof message !== "string") {
        pieces += 1;
        sound = message.length;
        return;
      }
      if ((JSON.parse(message) as { type: string }).type === "start") {
        line.send(JSON.stringify({ type: "ready", sound: true }));
        line.send(JSON.stringify({ type: "say", words: "TEST hello" }));
        line.send(Buffer.alloc(3200));
      } else void line.close({ code: 1000 });
    });
  });
  await page.goto("/talk-to-neha");
  await page.locator("[name=consent]").check();
  await page.getByRole("button", { name: "Start the call" }).click();
  await expect(page.getByText("TEST hello")).toBeVisible();
  await expect.poll(() => pieces).toBeGreaterThan(20);
  expect(sound).toBe(1280); // 40 ms
  await page.getByRole("button", { name: "Mute microphone" }).click();
  await page.waitForTimeout(500);
  const before = pieces;
  await page.waitForTimeout(1_000);
  expect(pieces).toBe(before);
  await page.getByRole("button", { name: "End the call" }).click();
  await expect(page.getByText("The call has ended.", { exact: false })).toBeVisible();
});
