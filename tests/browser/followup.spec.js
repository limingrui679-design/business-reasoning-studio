import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import {
  createAttempt,
  submitDiagnostic,
  advanceClock,
  submitTransfer,
  key,
} from "../../docs/engine.js";

const originalCases = JSON.parse(
  readFileSync(new URL("../../docs/cases.json", import.meta.url), "utf8"),
);
const closedAt = "2026-01-03T12:00:00.000Z";
const hour = 3600000;
const relativeTime = (base, offset) => new Date(Date.parse(base) + offset);

function completedFixture() {
  let s = createAttempt([0, 0, 0, 0], {
    timed: true,
    now: "2026-01-03T11:55:00.000Z",
    id: "qa-clock-boundary",
  });
  s = submitDiagnostic(
    s,
    { choice: "insufficient", reason: "Check departments." },
    "2026-01-03T11:56:00.000Z",
  );
  s = advanceClock(s, 60000);
  for (const id of s.order) {
    const item = originalCases.transfer.find((c) => c.id === id);
    const t = id === s.order[0] ? "2026-01-03T11:58:00.000Z" : closedAt;
    s = submitTransfer(
      s,
      item,
      { ...key(item), reason: "Check schedule composition." },
      t,
    );
  }
  return s;
}

async function upload(page, content) {
  const file = page.locator("#file");
  await expect(file).toBeEnabled();
  await file.setInputFiles({
    name: "lesson.json",
    mimeType: "application/json",
    buffer: Buffer.from(
      typeof content === "string" ? content : JSON.stringify(content),
    ),
  });
}

async function saveResponse(page, buttonName, path) {
  const onDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: buttonName }).click();
  const result = await onDownload;
  await result.saveAs(path);
  return JSON.parse(readFileSync(path, "utf8"));
}

async function fillFollowup(page) {
  await page
    .getByRole("group", { name: "Which contact type had" })
    .getByLabel("Cellular", { exact: true })
    .check();
  await page
    .getByRole("group", { name: "Which contact type has" })
    .getByLabel("Cellular", { exact: true })
    .check();
  await page.getByLabel("Cellular subscription rate").fill("14.7");
  await page.getByLabel("Telephone subscription rate").fill("8.7");
  await page
    .getByLabel("What would you tell the planner")
    .fill(
      "The telephone records included fewer previously contacted clients. A common mix shrinks the gap. The channel was not randomly assigned.",
    );
  await page
    .getByLabel("How did you work on this case?")
    .selectOption("independent");
  await page.getByRole("button", { name: "Record my answer" }).click();
  await expect(
    page.getByRole("heading", { name: "Your answer is ready" }),
  ).toBeVisible();
}

test("invalid and early uploads recover, with no case disclosure before 48 hours", async ({
  page,
}) => {
  const paths = [];
  page.on("request", (req) => paths.push(new URL(req.url()).pathname));
  await page.clock.setFixedTime(relativeTime(closedAt, 48 * hour - 1));
  await page.goto("followup.html");
  await upload(page, "this is not JSON");
  await expect(page.getByRole("status")).toContainText(/could not be read/i);
  await expect(page.locator("#exercise")).toBeHidden();
  await upload(page, { ...completedFixture(), stage: "transfer" });
  await expect(page.getByRole("status")).toContainText(/complet/i);
  await upload(page, completedFixture());
  await expect(page.getByRole("status")).toContainText(/opens/i);
  await expect(
    page.getByRole("heading", { name: "Planning the next deposit campaign" }),
  ).toHaveCount(0);
  expect(paths.some((p) => p.endsWith("followup-case.json"))).toBe(false);
  await page.clock.setFixedTime(relativeTime(closedAt, 48 * hour));
  await upload(page, { ...completedFixture(), activeMs: 0 });
  await expect(page.getByRole("status")).toContainText(/complet/i);
  expect(paths.some((p) => p.endsWith("followup-case.json"))).toBe(false);
  // A temporary failure fetching the public task must allow the same file to retry.
  await page.route(
    "**/followup-case.json",
    (route) => route.fulfill({ status: 503, body: "Unavailable" }),
    { times: 1 },
  );
  await upload(page, completedFixture());
  await expect(page.getByRole("status")).toContainText(/retry/i);
  await expect(page.locator("#exercise")).toBeHidden();
  await upload(page, completedFixture());
  await expect(
    page.getByRole("heading", { name: "Planning the next deposit campaign" }),
  ).toBeVisible();
  await expect(page.getByRole("status")).not.toContainText(/later return/i);
});

for (const [label, extraMs] of [
  ["exactly seven days", 0],
  ["one millisecond after seven days", 1],
]) {
  test(label + " uses the published upper boundary", async ({ page }) => {
    await page.clock.setFixedTime(relativeTime(closedAt, 168 * hour + extraMs));
    await page.goto("followup.html");
    await upload(page, completedFixture());
    await expect(page.locator("#exercise")).toBeVisible();
    if (extraMs)
      await expect(page.getByRole("status")).toContainText(/later return/i);
    else
      await expect(page.getByRole("status")).not.toContainText(/later return/i);
  });
}

test("real lesson and mobile follow-up exports score as one registered, independent return", async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const args = [];
  for (const folder of ["assignments", "lessons", "followups"]) {
    const path = info.outputPath(folder);
    mkdirSync(path, { recursive: true });
    args.push("--" + folder, path);
  }
  const onlyEntry = (folder) => join(info.outputPath(folder), "qa.json");

  await page.clock.install({ time: new Date("2026-01-03T11:55:00Z") });
  await page.goto("./");
  await page
    .getByRole("button", { name: "Begin with one-minute feedback" })
    .click();
  const roster = await saveResponse(
    page,
    "Save a copy of my answers",
    onlyEntry("assignments"),
  );
  await page.getByLabel("I would need the department breakdown").check();
  await page
    .getByLabel("What would you check first")
    .fill("Check the applicant distribution.");
  await page.getByRole("button", { name: "Record my judgement" }).click();
  await page.clock.fastForward(61000);
  for (const [i, id] of roster.order.entries()) {
    const item = originalCases.transfer.find((c) => c.id === id);
    for (const prefix of ["Which airline had", "Which airline has"])
      await page
        .getByRole("group", { name: prefix })
        .getByRole("radio")
        .first()
        .check();
    for (const g of item.groups)
      await page.getByLabel(g + " (%)", { exact: true }).fill("50.0");
    await page
      .getByLabel("Explain your recommendation")
      .fill("Compare the airport mix.");
    await page.getByRole("button", { name: "Record case " + (i + 1) }).click();
  }
  const completed = await saveResponse(
    page,
    "Save a copy of my answers",
    onlyEntry("lessons"),
  );
  expect(completed.id).toEqual(roster.id);
  await page.clock.setFixedTime(relativeTime(completed.finished, 96 * hour));
  const requests = [];
  page.on("request", (req) => requests.push([req.method(), req.url()]));
  await page.getByRole("link", { name: "return for a new decision" }).click();
  await expect(page.locator("#file")).toBeEnabled();
  await page.locator("#file").setInputFiles(onlyEntry("lessons"));
  await expect(
    page.getByRole("heading", { name: "Planning the next deposit campaign" }),
  ).toBeFocused();
  await expect(page.locator("#cells tr")).toHaveCount(2);
  await expect(page.getByRole("link", { name: /key|guide/i })).toHaveCount(0);
  const axe = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(
    axe.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
  ).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await fillFollowup(page);
  const recorded = await saveResponse(
    page,
    "Download my follow-up answer",
    onlyEntry("followups"),
  );
  expect(recorded).toMatchObject({
    attemptId: roster.id,
    lessonFinished: completed.finished,
    percentages: [14.7, 8.7],
  });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Your answer is ready" }),
  ).toBeVisible();
  await expect(page.locator("#exercise")).toBeHidden();
  const second = await saveResponse(
    page,
    "Download my follow-up answer",
    join(info.outputPath("followups"), "saved-again.json"),
  );
  expect(second).toEqual(recorded);
  const result = JSON.parse(
    execFileSync(
      process.env.PYTHON || "python3",
      ["-m", "tools.followup", ...args],
      { encoding: "utf8" },
    ),
  );
  expect(result.groups[roster.arm]).toMatchObject({
    registered: 1,
    returned: 1,
    eligible_independent_returns: 1,
    eligible_mean_out_of_4: 4,
    all_registered_mean_bounds: [4, 4],
  });
  const assets = new Set([
    "/followup.html",
    "/followup.js",
    "/style.css",
    "/followup-case.json",
    "/engine.js",
  ]);
  expect(
    requests.every(([method, address]) => {
      const url = new URL(address);
      return (
        method === "GET" &&
        url.origin === "http://127.0.0.1:5173" &&
        assets.has(url.pathname) &&
        !url.search
      );
    }),
  ).toBe(true);
  expect(
    requests.filter(([, u]) =>
      new URL(u).pathname.endsWith("followup-case.json"),
    ),
  ).toHaveLength(1);
});
