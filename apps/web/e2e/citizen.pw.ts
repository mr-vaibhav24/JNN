import { approvalLink, doWork, expect, file, login, menu, phone, smsCode, test, track } from "./helpers";

test.use({ ...phone });

test("home: numbers, ward search, ward page and Hindi", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("region", { name: "City numbers" })).toBeVisible();
  await page.getByLabel("Ward number or name").fill("72");
  await page.getByRole("link", { name: /Ward 72/ }).click();
  await expect(page.getByRole("heading", { name: "Ward 72" })).toBeVisible();
  await expect(page.getByText("TEST Parshad 72")).toBeVisible();
  await page.getByRole("button", { name: "हिन्दी" }).click();
  await expect(page.getByRole("heading", { name: "वार्ड 72" })).toBeVisible();
  await page.goto("/ward/9999");
  await expect(page.getByText("नहीं मिला", { exact: false })).toBeVisible();
});

test("public pages: services, wards, news, help and a wrong address", async ({ page }) => {
  await page.goto("/services");
  await page.getByRole("link", { name: "Report this: Tree" }).click();
  await expect(page.getByLabel("Type of problem").locator("option:checked")).toHaveText("Tree");
  await page.goto("/wards");
  await page.getByLabel("Ward number or name").fill("44");
  await expect(page.getByText("Wards: 1", { exact: true })).toBeVisible();
  const map = page.getByRole("region", { name: "Map of all wards" });
  await expect(map.getByText("these squares are not the real ward borders", { exact: false })).toBeVisible();
  await expect(map.locator("[data-ward]")).toHaveCount(150);
  await map.locator("[data-ward='72']").click();
  await map.getByRole("button", { name: "Zoom in" }).click();
  await expect(map.getByRole("button", { name: "Whole city" })).toBeVisible();
  await expect(map.getByRole("status")).toContainText("Ward 72");
  await page.getByRole("link", { name: /Ward 44/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Ward 44" })).toBeVisible();
  await page.goto("/wards");
  await page.locator("[data-ward='72']").click();
  await page.getByRole("link", { name: "Open this ward" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Ward 72" })).toBeVisible();
  await page.goto("/events");
  await expect(page.getByRole("heading", { level: 1, name: "News from the wards" })).toBeVisible();
  await page.getByLabel("Open menu").click();
  await page.getByRole("navigation", { name: "Menu" }).getByRole("link", { name: "Help" }).click();
  await page.getByText("Do I need an account?").click();
  await expect(page.getByText("Your complaint number is enough", { exact: false })).toBeVisible();
  await page.goto("/about");
  await expect(page.getByRole("heading", { name: "Who does what" })).toBeVisible();
  await page.goto("/no-such-page");
  await expect(page.getByRole("heading", { name: "This page does not exist" })).toBeVisible();
});

test("a complaint is filed, worked on, and closed by the citizen", async ({ page, browser }) => {
  const filed = await file(page, { photo: true });
  await expect(page.getByText("Worker chosen")).toBeVisible();
  await doWork(browser, filed);
  const link = approvalLink(filed.code);
  await page.goto(link);
  await page.getByRole("button", { name: "Yes, it is fixed" }).click();
  await page.getByRole("radio", { name: "5" }).check();
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("The complaint is closed.", { exact: false })).toBeVisible();
  await track(page, filed.code);
  await expect(page.getByText("Closed", { exact: true })).toBeVisible();
  await page.goto(link); // a second use is refused
  await expect(page.getByText("This link was already used.")).toBeVisible();
});

test("bad work is opened again", async ({ page, browser }) => {
  const filed = await file(page);
  await doWork(browser, filed);
  await page.goto(approvalLink(filed.code));
  await page.getByRole("button", { name: "No, it is not fixed" }).click();
  await page.getByLabel("What is still wrong?").fill("TEST still off");
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("The complaint is open again.", { exact: false })).toBeVisible();
  await track(page, filed.code);
  await expect(page.getByText("Opened again").first()).toBeVisible();
});

test("a citizen finds their complaints with a code", async ({ page }) => {
  const { code } = await file(page, { mobile: "6911112222" });
  await page.getByLabel("Mobile number").fill("6911112222");
  await page.getByRole("button", { name: "Send code" }).click();
  await page.getByLabel("6-digit code").fill(await smsCode("6911112222"));
  await page.getByRole("button", { name: "Show my complaints" }).click();
  await expect(page.getByRole("button", { name: code })).toBeVisible();
});

test("a citizen's details are deleted", async ({ page }) => {
  const { code } = await file(page, { mobile: "6911113333" });
  await page.goto("/privacy");
  await page.getByRole("radio", { name: /Delete my details now/ }).check();
  await page.getByRole("checkbox").check();
  await page.getByLabel("Mobile number").fill("6911113333");
  await page.getByRole("button", { name: "Send code" }).click();
  await page.getByLabel("6-digit code").fill(await smsCode("6911113333"));
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("Request saved.", { exact: false })).toBeVisible();
  // The real job worker does the rest, about once a minute.
  test.setTimeout(240_000);
  await expect(async () => {
    await track(page, code);
    await expect(page.getByText("Closed", { exact: true })).toBeVisible({ timeout: 2_000 });
  }).toPass({ timeout: 150_000, intervals: [10_000] });
});

test("a citizen asks for a call, and the Parshad calls", async ({ page }) => {
  await page.goto("/call-back");
  await page.locator("[name=name]").fill("TEST Call Me");
  await page.locator("[name=mobile]").fill("6977778888");
  await page.locator("[name=ward]").selectOption({ label: "72 · TEST Ward 72" });
  await page.locator("[name=consent]").check();
  await page.getByRole("button", { name: "Ask for a call" }).click();
  await expect(page.getByText("Saved. We will try to call you.")).toBeVisible();
  await login(page, "parshad72");
  await menu(page, "Call-backs");
  const card = page.getByRole("listitem").filter({ hasText: "TEST Call Me" });
  await card.getByRole("button", { name: "Show number" }).click();
  await expect(card.getByText("+916977778888")).toBeVisible();
  await card.getByRole("button", { name: "Reached" }).click();
  await expect(card).toHaveCount(0);
});
