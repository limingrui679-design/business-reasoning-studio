import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
import { key } from "../../docs/engine.js";
const fixture = JSON.parse(
  readFileSync(new URL("../../docs/cases.json", import.meta.url)),
);
async function clean(page) {
  const report = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(
    report.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
  ).toEqual([]);
}
async function choose(page, mode) {
  await page.goto("./");
  await page
    .getByRole("button", {
      name:
        mode === "timed"
          ? "Begin with one-minute feedback"
          : "Practise without a timer",
    })
    .click();
  await page.getByLabel("I would need the department breakdown").check();
  await page
    .getByLabel("What would you check first")
    .fill("I would compare groups at the same departments.");
  await page.getByRole("button", { name: "Record my judgement" }).click();
}
test("timed exposure, pause, independent transfer and reload", async ({
  page,
}) => {
  await page.clock.install();
  await choose(page, "timed");
  await clean(page);
  await page.getByRole("button", { name: "Pause feedback" }).click();
  await page.clock.fastForward(80000);
  await expect(page.getByText("2 of 4 · Feedback")).toBeVisible();
  await expect(page.getByRole("slider")).toBeHidden();
  await page.getByRole("button", { name: "Resume feedback" }).click();
  await page.clock.fastForward(61000);
  await expect(
    page.getByText("3 of 4 · Independent case 1 of 2"),
  ).toBeVisible();
  await expect(page.getByRole("slider")).toHaveCount(0);
  await expect(
    page.getByRole("link", { name: "Data & teaching guide" }),
  ).toHaveCount(0);
  await expect(page.getByText("quantitative points")).toHaveCount(0);
  await page.reload();
  await expect(
    page.getByText("3 of 4 · Independent case 1 of 2"),
  ).toBeVisible();
});
test("complete on mobile, withhold both keys, score and export first responses", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await choose(page, "untimed");
  await page
    .getByRole("button", { name: "Start independent exercises" })
    .click();
  await clean(page);
  const state = await page.evaluate(() =>
    JSON.parse(sessionStorage.getItem("reasoning-studio-attempt-v1")),
  );
  await expect(
    page.getByRole("link", { name: "Data & teaching guide" }),
  ).toHaveCount(0);
  const observedRequests = [];
  page.on("request", (req) => observedRequests.push([req.method(), req.url()]));
  for (const [i, id] of state.order.entries()) {
    const item = fixture.transfer.find((c) => c.id === id),
      correct = key(item);
    await page
      .getByRole("group", { name: "Which airline had" })
      .getByLabel(correct.raw, { exact: true })
      .check();
    await page
      .getByRole("group", { name: "Which airline has" })
      .getByLabel(correct.adjusted, { exact: true })
      .check();
    for (const [j, group] of item.groups.entries())
      await page
        .getByLabel(group + " (%)", { exact: true })
        .fill(correct.percentages[j].toFixed(1));
    await page
      .getByLabel("Explain your recommendation")
      .fill(
        "Different origin shares weight observed rates differently. I would check route mix and cancellations.",
      );
    await page.getByRole("button", { name: "Record case " + (i + 1) }).click();
    if (i === 0) {
      await expect(page.getByText("quantitative points")).toHaveCount(0);
      await page.reload();
    }
  }
  await expect(page.getByText("8 / 8")).toBeVisible();
  await clean(page);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const dl = page.waitForEvent("download");
  await page.getByRole("button", { name: "Save a copy of my answers" }).click();
  const data = JSON.parse(readFileSync(await (await dl).path(), "utf8"));
  expect(data.responses).toHaveLength(2);
  expect(data.timed).toBe(false);
  expect(
    observedRequests.every(
      ([m, u]) => m === "GET" && u.startsWith("http://127.0.0.1:5173/"),
    ),
  ).toBe(true);
});
test("keyboard entry, reset confirmation and accessibility of home and teaching guide", async ({
  page,
}) => {
  await page.goto("./");
  await clean(page);
  await page.keyboard.press("Tab");
  await expect(page.getByText("Skip to exercise")).toBeFocused();
  await page.getByRole("link", { name: "Data & teaching guide" }).click();
  await clean(page);
  await page.getByRole("link", { name: "Open the exercise" }).click();
  await page.getByRole("button", { name: "Practise without a timer" }).click();
  await clean(page);
  await page.getByRole("button", { name: "Start over" }).click();
  await page.getByRole("button", { name: "Keep this attempt" }).click();
  await expect(
    page.getByRole("heading", { name: "What can these rates tell you?" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Start over" }).click();
  await page.getByRole("button", { name: "Clear this attempt" }).click();
  await expect(
    page.getByRole("heading", { name: "How much does the mix matter?" }),
  ).toBeVisible();
});

test("keep an unreadable session until the learner saves or clears it", async ({
  page,
}) => {
  for (const raw of [
    '{"version":',
    JSON.stringify({ version: 1, stage: "transfer" }),
  ]) {
    await page.goto("./");
    await page.evaluate(
      (text) => sessionStorage.setItem("reasoning-studio-attempt-v1", text),
      raw,
    );
    await page.reload();
    await expect(
      page.getByRole("heading", {
        name: "This saved attempt could not be reopened",
      }),
    ).toBeVisible();
    const downloading = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download saved copy" }).click();
    expect(readFileSync(await (await downloading).path(), "utf8")).toBe(raw);
    expect(
      await page.evaluate(() =>
        sessionStorage.getItem("reasoning-studio-attempt-v1"),
      ),
    ).toBe(raw);
    await page
      .getByRole("button", { name: "Clear saved copy and start over" })
      .click();
    await expect(
      page.getByRole("heading", { name: "How much does the mix matter?" }),
    ).toBeVisible();
    expect(
      await page.evaluate(() =>
        sessionStorage.getItem("reasoning-studio-attempt-v1"),
      ),
    ).toBeNull();
  }
});
