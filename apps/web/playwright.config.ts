import { defineConfig, devices } from "@playwright/test";

// Run with scripts/page-tests.sh, which starts the real servers first. Test data only.
export default defineConfig({
  testDir: "e2e",
  testMatch: "*.pw.ts",
  workers: 1,
  retries: 0, // a page that works only sometimes must fail here
  timeout: 60_000,
  expect: { timeout: 15_000 },
  forbidOnly: true,
  reporter: [["list"], ["github"]],
  use: {
    ...devices["Desktop Chrome"],
    baseURL: "http://localhost:3000",
    permissions: ["geolocation"],
    geolocation: { latitude: 26.89, longitude: 75.93 }, // inside made-up ward 72
    actionTimeout: 15_000,
  },
});
