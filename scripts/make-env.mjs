// Makes .env with new random passwords. Never changes an existing .env.
import { randomBytes } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const secrets = new Map();
const text = readFileSync(new URL(".env.example", root), "utf8").replace(/CHANGE_ME_([A-Z0-9]+)/g, (_, name) => {
  if (!secrets.has(name)) secrets.set(name, randomBytes(24).toString("hex"));
  return secrets.get(name);
});
try {
  writeFileSync(new URL(".env", root), text, { flag: "wx", mode: 0o600 });
  console.log("Made .env");
} catch (error) {
  if (error.code !== "EEXIST") throw error;
  console.error(".env already exists. Nothing was changed.");
  process.exit(1);
}
