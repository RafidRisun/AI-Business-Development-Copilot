import { expect, test } from "@playwright/test";
import { syntheticShop } from "./synthetic";
import { readFile } from "node:fs/promises";

test("pipeline is available and has explicit stage and task filters", async ({
  page,
}) => {
  const res = await page.goto("/pipeline");
  expect(res?.status()).toBe(200);
  await expect(
    page.getByRole("combobox", { name: "Stage", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("combobox", { name: "Due date", exact: true }),
  ).toBeVisible();
});

test("G02 from research through discovery, filtered CSV and G10 suppression", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  page.setDefaultTimeout(12000);
  const { path, host, verify, read } = await syntheticShop(request);
  await verify("route", "QA supplier portal", {
    buyer_role: "QA",
    function: "QA",
  });
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const label = (name: string) => page.getByLabel(name, { exact: true });
  await page.goto(path);
  await click("Run review");
  await expect(page.getByText("4/4", { exact: true })).toBeVisible();
  await page.getByText("Track in pipeline", { exact: true }).click();
  await label("Owner").fill("East " + host.slice(0, 5));
  await label("Next action").fill("Prepare discovery agenda");
  await label("Due date").fill("2026-01-01");
  await page.getByLabel("I confirm creation").check();
  await click("Create opportunity");
  await page.waitForURL(/pipeline\/[a-f0-9-]+/);
  const url = page.url();
  async function transition(stage: string) {
    await page
      .getByRole("combobox", { name: "Move to", exact: true })
      .selectOption(stage);
    await label("Reason").fill("Checked supporting records");
    await page.getByLabel("I confirm this stage").check();
    await click("Confirm change");
    await expect(page.getByTestId("current-stage")).toHaveText(stage);
  }
  await transition("qualified");
  await page.goto(path);
  await click("Create draft");
  await page.getByLabel(/I checked this revision/).check();
  await click("Approve revision");
  await expect(page.getByText(/Approved revision 1/)).toBeVisible();
  await page.goto(url);
  async function log(outcome: string, note: string) {
    await page
      .getByRole("combobox", { name: "Outcome", exact: true })
      .selectOption(outcome);
    await page
      .getByRole("combobox", { name: "Direction", exact: true })
      .selectOption(outcome === "contact" ? "outbound" : "inbound");
    await click("Use current time");
    await label("Verified note").fill(note);
    await page.getByLabel("I verified this interaction").check();
    await click("Save interaction");
    await expect(page.getByText(note, { exact: true })).toBeVisible();
  }
  await log("contact", "Synthetic external email recorded");
  await transition("contacted");
  await log("agreed", "Synthetic buyer agreed to a discussion");
  await click("Create follow-up");
  await expect(page.getByText("Suggested stage · Discovery")).toBeVisible();
  await expect(page.getByTestId("current-stage")).toHaveText("contacted");
  await expect(
    page.getByRole("link", { name: "Seller evidence" }),
  ).toHaveAttribute("href", /prospects\/.*#/);
  await page.getByLabel("I reviewed the follow-up").check();
  await click("Approve follow-up");
  await expect(page.getByText("Follow-up approved")).toBeVisible();
  await transition("discovery");
  await page.reload();
  await expect(page.getByTestId("current-stage")).toHaveText("discovery");
  await page.goto("/pipeline");
  await page
    .getByRole("combobox", { name: "Owner", exact: true })
    .selectOption({ label: "East " + host.slice(0, 5) });
  await page
    .getByRole("combobox", { name: "Stage", exact: true })
    .selectOption("discovery");
  await page
    .getByRole("combobox", { name: "Due date", exact: true })
    .selectOption("overdue");
  await click("Apply filters");
  await page.waitForURL(/due=overdue/);
  await expect(page.getByText(host, { exact: true })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Export CSV" }).click();
  const file = await download;
  const csv = await readFile(await file.path(), "utf8");
  expect(csv.trim().split("\n")).toHaveLength(2);
  expect(csv).toContain(host);
  expect(csv).not.toContain("Synthetic buyer");
  await page.screenshot({ path: "/tmp/pipeline.png", fullPage: true });
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.goto(url);
  await log("opt_out", "Synthetic withdrawal");
  await expect(page.getByText(/Do not contact/).first()).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Create follow-up" }),
  ).toHaveCount(0);
  expect((await read(path)).review.total).toBe(4);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.screenshot({ path: "/tmp/pipeline-mobile.png", fullPage: true });
});
