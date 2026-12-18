import { defineConfig } from "@playwright/test";
import { randomBytes } from "node:crypto";
process.env.ANGEL_TEST_SESSION ??= randomBytes(32).toString("hex");
export default defineConfig({
  testDir: "./tests/browser",
  workers: 1,
  timeout: 50000,
  webServer: {
    command: ".venv\\Scripts\\python.exe launch.py --ui-test --no-browser",
    port: 8473,
    reuseExistingServer: false,
    timeout: 90000,
  },
  use: {
    channel: "chrome",
    viewport: { width: 1440, height: 900 },
    headless: true,
    trace: "off",
  },
});
