import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("URL alone stays unverified after a reload and a duplicate opens the same review", async ({
  page,
}) => {
  const host = randomUUID() + ".example";
  const response = await page.goto("/prospects");
  expect(response?.status()).toBe(200);
  await expect(page.getByText("Generation disabled")).toBeVisible();
  const add = async (website: string) => {
    await page.getByLabel("Company website").fill(website);
    await page.getByRole("button", { name: "Add prospect" }).click();
    await expect(page.getByRole("heading", { name: host })).toBeVisible();
  };
  await add("https://WWW." + host + ":443/path?q=test");
  await page.reload();
  await expect(page.getByRole("heading", { name: host })).toBeVisible();
  const url = page.url();
  await page.getByRole("button", { name: "Run review" }).click();
  await expect(page.getByText("0/4", { exact: true })).toBeVisible();
  await page.reload();
  for (const name of ["Market", "Trigger", "Proof", "Route"]) {
    const gap = page.getByRole("listitem").filter({ hasText: name });
    await expect(gap).toContainText("Missing");
  }
  await expect(page.getByText("Park", { exact: true })).toBeVisible();
  await expect(page.getByText(/No model call/)).toBeVisible();
  await expect(page.getByText(/No draft/)).toBeVisible();
  await page.getByRole("link", { name: "All prospects" }).click();
  await expect(
    page.getByRole("link", { name: new RegExp(host) }),
  ).toContainText("0/4");
  await add(host);
  await expect(page).toHaveURL(url);
  await expect(page.getByText("0/4", { exact: true })).toBeVisible();
});

test("a representative can save a target and correct an invalid host", async ({
  page,
}) => {
  await page.goto("/prospects");
  await page.getByRole("button", { name: /target profile/i }).click();
  for (const [label, value] of Object.entries({
    Region: "GB",
    Industry: "Retail",
    Service: "E-commerce testing",
    "Buyer role": "QA lead",
  }))
    await page.getByLabel(label, { exact: true }).fill(value);
  await page.getByRole("button", { name: "Save target" }).click();
  await expect(page.getByText("Target saved")).toBeVisible();
  await page.reload();
  await expect(page.getByText(/E-commerce testing/).first()).toBeVisible();
  await page.getByLabel("Company website").fill("not a host");
  await page.getByRole("button", { name: "Add prospect" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("website");
  const host = randomUUID() + ".example";
  await page.getByLabel("Company website").fill(host);
  await page.getByRole("button", { name: "Add prospect" }).click();
  await expect(page.getByRole("heading", { name: host })).toBeVisible();
});

test("a long website and review fit a phone without horizontal scrolling", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/prospects");
  const host = "long-company-name-" + randomUUID() + ".example";
  await page.getByLabel("Company website").fill(host);
  await page.getByRole("button", { name: "Add prospect" }).click();
  await page.getByRole("button", { name: "Run review" }).click();
  await expect(page.getByText("0/4", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.getByRole("link", { name: "All prospects" }).click();
  await expect(page).toHaveURL(/\/prospects$/);
  await expect(page.getByRole("link", { name: new RegExp(host) })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});
