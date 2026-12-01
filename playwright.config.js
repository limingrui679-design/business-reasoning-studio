import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/browser",
  timeout: 40000,
  workers: 2,
  use: {
    baseURL: "http://127.0.0.1:5173",
    launchOptions: process.env.CHROME_FOR_STUDIO
      ? { executablePath: process.env.CHROME_FOR_STUDIO }
      : {},
  },
  webServer: {
    command: "python3 -m http.server 5173 --bind 127.0.0.1 --directory docs",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: false,
  },
});
