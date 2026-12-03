import { test, expect } from "@playwright/test";

test("instructor can compare common mixes by keyboard", async ({ page }) => {
  await page.goto("./guide.html");
  const slider = page.getByRole("slider", {
    name: "Share departing from Charlotte",
  });
  await slider.focus();
  await slider.press("Home");
  await expect(
    page.getByText("0% Charlotte and 100% Orlando. Adjusted gap +2.83 pp.", {
      exact: true,
    }),
  ).toBeVisible();
  await slider.press("End");
  await expect(
    page.getByText("100% Charlotte and 0% Orlando. Adjusted gap +6.67 pp.", {
      exact: true,
    }),
  ).toBeVisible();
});
