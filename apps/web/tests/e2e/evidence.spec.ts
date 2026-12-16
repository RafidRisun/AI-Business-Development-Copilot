import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("reviewed synthetic evidence persists and revocation hides old proof", async ({
  page,
}) => {
  const host = randomUUID() + ".example";
  const tag = "checkout_" + randomUUID().slice(0, 8);
  const proof = "Synthetic seller offers checkout tests for " + tag + ".";
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const fill = (name: string, value: string) =>
    page.getByLabel(name, { exact: true }).fill(value);
  await page.goto("/portfolio");
  await expect(
    page.getByRole("heading", { name: "Portfolio", exact: true }),
  ).toBeVisible();
  await fill("Title", tag);
  await fill("Seller", "Synthetic seller");
  await page.getByLabel("Source file").setInputFiles({
    name: tag + ".md",
    mimeType: "text/markdown",
    buffer: Buffer.from("# Checkout\n\n" + proof + "\n\nPrivate scope."),
  });
  await click("Upload for review");
  const item = page.getByRole("article").filter({ hasText: tag });
  await item.getByRole("checkbox", { name: new RegExp(proof) }).check();
  await item.getByLabel("Use cases").fill(tag);
  await item.getByRole("button", { name: "Approve selected passages" }).click();
  await expect(item).toContainText("ready", { timeout: 25000 });
  await page.goto("/prospects");
  await page.getByRole("button", { name: /target profile/i }).click();
  await fill("Region", "GB");
  await page.getByText("Optional filters").click();
  await fill("Use cases", tag);
  await fill("Required technologies", "");
  await click("Save target");
  await expect(page.getByText("Target saved")).toBeVisible();
  await fill("Company website", host);
  await click("Add prospect");
  await fill("Public source URL", "https://" + host + "/requirements");
  await fill("Publisher", "Synthetic retailer");
  await fill("Exact passage", "Our team needs checkout testing.");
  await fill("Use cases", tag);
  await click("Save passage");
  await expect(page.getByText("pending", { exact: true })).toBeVisible();
  await fill("Review reason", "Confirmed buyer and requirement");
  await click("Verify");
  await expect(page.getByText("verified", { exact: true })).toBeVisible();
  await click("Run review");
  await expect(page.getByText(proof, { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText(proof, { exact: true })).toBeVisible();
  await expect(page.getByText("Private scope.")).toHaveCount(0);
  const account = page.url();
  await expect(page.getByText("1/4", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Seller proof", exact: true }).click();
  await expect(page.locator("article:target")).toContainText(proof);
  await page.goto(account);
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.getByRole("link", { name: "Portfolio", exact: true }).click();
  await item.getByLabel("Revocation reason").fill("Permission withdrawn");
  await item.getByRole("button", { name: "Revoke" }).click();
  await expect(item).toContainText("revoked");
  await page.goto(account);
  await expect(page.getByText(/Historical review/)).toBeVisible();
  await expect(page.getByText(proof, { exact: true })).toHaveCount(0);
  await click("Review again");
  await expect(
    page.getByText(/No matching approved seller proof/),
  ).toBeVisible();
});

test("the shortlist filters verified markets and opens the cited profile", async ({
  page,
}) => {
  const host = randomUUID() + ".example";
  const fill = (name: string, value: string) =>
    page.getByLabel(name, { exact: true }).fill(value);
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/prospects");
  await page.getByRole("button", { name: /target profile/i }).click();
  await fill("Region", "GB");
  await fill("Industry", "Retail");
  await fill("Buyer role", "QA");
  await click("Save target");
  await expect(page.getByText("Target saved")).toBeVisible();
  await fill("Company website", host);
  await click("Add prospect");
  for (const kind of ["profile", "route"]) {
    await fill("Public source URL", "https://" + host + "/" + kind);
    await fill("Publisher", "Synthetic shop");
    await page.getByLabel("Fact type").selectOption(kind);
    await fill(
      "Exact passage",
      kind === "profile" ? "UK retail stores" : "QA supplier portal",
    );
    const details = page
      .locator("details")
      .filter({ hasText: "Profile industry" });
    if ((await details.getAttribute("open")) === null)
      await details.locator("summary").click();
    if (kind === "profile") {
      await fill("Profile region", "GB");
      await fill("Profile industry", "Retail");
    } else {
      await fill("Route buyer role", "QA");
      await fill("Route function", "Testing");
    }
    await click("Save passage");
    const row = page.getByRole("article").filter({ hasText: "pending" });
    await row.getByLabel("Review reason").fill("Synthetic source");
    await row.getByRole("button", { name: "Verify" }).click();
    await expect(row).toHaveCount(0);
  }
  await click("Run review");
  await expect(page.getByText("2/4", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "All prospects" }).click();
  await fill("Market filter", "US");
  await click("Apply filters");
  await expect(
    page.getByText("No prospects match these filters."),
  ).toBeVisible();
  await fill("Market filter", "GB");
  await fill("Industry filter", "Retail");
  await click("Apply filters");
  await page.locator("a.account").filter({ hasText: host }).click();
  await page.getByRole("link", { name: "Market source" }).click();
  await expect(page.locator("article:target")).toContainText(
    "UK retail stores",
  );
});
