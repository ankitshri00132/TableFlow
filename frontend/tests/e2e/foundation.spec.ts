import { test, expect, type Page } from "@playwright/test";

async function login(page: Page, role: "owner" | "kitchen") {
  await page.goto("/staff/login");
  await page.getByLabel("Staff email").fill(`${role}@juniper.example`);
  await page.getByLabel("Password", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Your workspace." })).toBeVisible();
  await expect(page.getByText(`${role}@juniper.example`, { exact: true })).toBeVisible();
}

async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

test("public API, keyboard login, protected owner check and logout", async ({ page }, testInfo) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Good food.");
  await expect(page.getByRole("status")).toContainText("service connected · Asia/Kolkata");
  await noOverflow(page);
  await page.screenshot({ path: testInfo.outputPath("public.png"), fullPage: true });
  await page.goto("/staff");
  await expect(page).toHaveURL(/\/staff\/login$/);
  await page.getByLabel("Staff email").fill("owner@juniper.example");
  await page.getByLabel("Staff email").press("Tab");
  await expect(page.getByLabel("Password", { exact: true })).toBeFocused();
  await page.getByLabel("Password", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByLabel("Password", { exact: true }).press("Enter");
  await expect(page.getByText("owner@juniper.example", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Check owner access" }).click();
  await expect(page.getByRole("status")).toContainText("Owner and branch access verified");
  await page.screenshot({ path: testInfo.outputPath("staff.png"), fullPage: true });
  await noOverflow(page);
  await page.reload();
  await expect(page.getByText("owner@juniper.example", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/staff\/login$/);
  await page.goto("/staff");
  await expect(page).toHaveURL(/\/staff\/login$/);
  await noOverflow(page);
  expect(errors).toEqual([]);
});

test("kitchen role is denied by the backend", async ({ page }) => {
  await login(page, "kitchen");
  await page.getByRole("button", { name: "Check owner access" }).click();
  await expect(page.getByRole("status")).toContainText("requires the owner role");
  await noOverflow(page);
});

test("invalid sign-in and API outage have recoverable error states", async ({ page }) => {
  await page.goto("/staff/login");
  await page.getByLabel("Staff email").fill("owner@juniper.example");
  await page.getByLabel("Password", { exact: true }).fill("synthetic-incorrect-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Email or password is incorrect");
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeEnabled();
  await noOverflow(page);
  await page.route("**/api/v1/public/info", (route) => route.fulfill({
    status: 503, contentType: "application/json", body: JSON.stringify({ message: "Service unavailable. Please try again." }),
  }));
  await page.goto("/");
  await expect(page.getByRole("status")).toContainText("Service unavailable");
  await page.unroute("**/api/v1/public/info");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("status")).toContainText("service connected");
});
