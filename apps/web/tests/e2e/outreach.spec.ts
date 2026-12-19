import { syntheticShop } from "./synthetic";
import { expect, test } from "@playwright/test";

test("a route unlocks review, editing clears approval and revocation hides copy", async ({
  page,
  request,
}) => {
  test.setTimeout(90000);
  const { path, verify, write, source, proof, ready } =
    await syntheticShop(request);
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto(path);
  await click("Run review");
  const panel = page.getByRole("region", { name: "Initial outreach" });
  await expect(panel).toContainText("Internal preview");
  await panel.getByLabel("Tone").selectOption("direct");
  await click("Create preview");
  await expect(panel.getByRole("listitem")).toHaveCount(3);
  await expect(panel).not.toContainText("50%");
  await expect(panel.getByRole("button", { name: /Approve/ })).toHaveCount(0);
  await verify("route", "QA supplier portal", {
    buyer_role: "QA",
    function: "QA",
  });
  await page.reload();
  await click("Review again");
  await click("Create draft");
  await expect(panel).toContainText("Needs human review");
  await panel.getByRole("link", { name: "Seller passage" }).click();
  await expect(page.locator("article:target")).toContainText(proof);
  await panel.getByRole("link", { name: "Opening source" }).click();
  await expect(page.locator("article:target")).toContainText(
    "Online checkout expanded",
  );
  await panel.getByRole("checkbox").check();
  await click("Approve revision");
  await expect(panel).toContainText("Approved revision 2");
  await page.reload();
  await expect(panel).toContainText("Approved revision 2");
  await click("Revise wording");
  await expect(panel).toContainText("Needs human review");
  await expect(panel.getByRole("checkbox")).not.toBeChecked();
  await expect(panel.getByRole("button", { name: /send/i })).toHaveCount(0);
  await panel.screenshot({ path: "/tmp/outreach-review.png" });
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await write(
    "/portfolio/" + source.id + "/decision",
    { action: "revoke", reason: "Withdraw" },
    ready.version,
  );
  await page.reload();
  await expect(panel).toContainText("Historical revision");
  await expect(panel.getByRole("button")).toHaveCount(0);
  await expect(panel.getByRole("listitem")).toHaveCount(0);
});
