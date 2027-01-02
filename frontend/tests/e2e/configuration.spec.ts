import { test, expect, type Page } from "@playwright/test";

async function login(page: Page, role: "owner" | "manager" | "kitchen" = "owner") {
  await page.goto("/staff/login");
  await page.getByLabel("Staff email").fill(`${role}@juniper.example`);
  await page.getByLabel("Password", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Your workspace." })).toBeVisible();
}

async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

test("guest menu, category search, local photos, fallback and location", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  const externalImages: string[] = [];
  page.on("request", request => { if (request.resourceType() === "image" && !request.url().startsWith("http://localhost:3001/")) externalImages.push(request.url()); });
  await page.goto("/menu");
  await expect(page.getByRole("heading", { name: "Indian", exact: true })).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(28);
  await page.getByLabel("Search dishes").fill("Thai Green Curry");
  await expect(page.getByText("Temporarily unavailable", { exact: true })).toBeVisible();
  await page.getByLabel("Search dishes").fill("not-a-dish");
  await expect(page.getByText("No dishes match your search.")).toBeVisible();
  await page.getByLabel("Search dishes").fill("");
  await page.getByLabel("Cuisine / category").selectOption({ label: "Italian" });
  await expect(page.getByRole("article")).toHaveCount(5);
  await expect(page.getByText("₹450.00", { exact: true })).toBeVisible();
  const image = page.getByAltText("Illustrative stock photograph for Margherita Pizza");
  await expect(image).toBeVisible();
  expect(await image.evaluate(img => (img as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.screenshot({ path: info.outputPath("menu.png"), fullPage: true });
  await noOverflow(page);
  // Explicit image-outage case; normal photos above are real local assets.
  await page.route("**/menu-assets/pizza.jpg", route => route.abort());
  await page.reload();
  await page.getByLabel("Search dishes").fill("Margherita Pizza");
  await expect(page.getByAltText("Illustrated plate placeholder for Margherita Pizza")).toBeVisible();
  await page.unroute("**/menu-assets/pizza.jpg");
  await page.goto("/locations");
  await expect(page.getByText("Noida, Uttar Pradesh, India", { exact: true })).toBeVisible();
  await expect(page.getByText("+91 XXXXX XXXXX", { exact: false })).toBeVisible();
  await expect(page.getByText("12:00–16:00 / 18:00–23:00")).toHaveCount(7);
  await expect(page.locator('a[href^="tel:"],a[href^="mailto:"]')).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Reserve a table" })).toHaveAttribute("href", "/reserve");
  await page.screenshot({ path: info.outputPath("location.png"), fullPage: true });
  await noOverflow(page);
  expect(externalImages).toEqual([]);
  expect(errors).toEqual([]);
});

test("owner menu create, exact money, public update, lost-response replay and archive restore", async ({ page, browser }, info) => {
  await login(page);
  await page.getByRole("link", { name: "Menu management", exact: true }).click();
  const categoryName = `Demo category ${info.project.name}`;
  const dishName = `Demo dish ${info.project.name}`;
  // Sections are located by headings, preserving semantic form labels.
  const categories = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Categories", exact: true }) });
  await expect(categories).toBeVisible();
  await categories.getByLabel("Category name").fill(categoryName);
  await categories.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Changes saved");
  const dish = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Create dish", exact: true }) });
  await dish.getByLabel("Dish name").fill(dishName);
  await dish.getByLabel("Dish category").selectOption({ label: categoryName });
  await dish.getByLabel("Description", { exact: true }).fill("Synthetic browser test dish.");
  await dish.getByLabel("Price in INR").fill("250.00");
  await dish.getByLabel("vegetarian", { exact: true }).check();
  let dropped = false;
  await page.route("**/api/v1/branches/*/menu/items", async route => {
    if (route.request().method() === "POST" && !dropped) { dropped = true; await route.fetch(); await route.abort(); }
    else await route.continue();
  });
  await dish.getByRole("button", { name: "Save changes" }).click();
  await expect(dish.getByRole("alert")).toBeVisible();
  await dish.getByRole("button", { name: "Save changes" }).click();
  await expect(dish.getByRole("alert")).toHaveCount(0);
  await page.unroute("**/api/v1/branches/*/menu/items");
  await page.getByRole("combobox", { name: "Choose dish to edit", exact: true }).selectOption({ label: dishName });
  const edit = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Edit dish", exact: true }) });
  await edit.getByLabel("Price in INR").fill("275.00");
  await edit.getByLabel("Available", { exact: true }).uncheck();
  const priceUpdated = page.waitForResponse(r => r.url().includes("/menu/items/") && r.request().method() === "PATCH");
  await edit.getByRole("button", { name: "Save changes" }).click();
  expect((await priceUpdated).status()).toBe(200);
  await expect(edit.getByLabel("Price in INR")).toHaveValue("275.00");
  const guest = await browser.newContext();
  const publicPage = await guest.newPage();
  await publicPage.goto("/menu");
  await publicPage.getByLabel("Search dishes").fill(dishName);
  await expect(publicPage.getByRole("article")).toHaveCount(1);
  await expect(publicPage.getByText("₹275.00", { exact: true })).toBeVisible();
  await expect(publicPage.getByText("Temporarily unavailable", { exact: true })).toBeVisible();
  await edit.getByLabel("Archived dish", { exact: true }).check();
  page.once("dialog", dialog => dialog.accept());
  await edit.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("combobox", { name: "Choose dish to edit", exact: true }).locator("option:checked")).toContainText("archived");
  await page.reload();
  await page.getByRole("combobox", { name: "Choose dish to edit", exact: true }).selectOption({ label: `${dishName} (archived)` });
  await expect(page.getByLabel("Archived dish", { exact: true })).toBeChecked();
  await publicPage.reload();
  await publicPage.getByLabel("Search dishes").fill(dishName);
  await expect(publicPage.getByText("No dishes match your search.")).toBeVisible();
  await page.getByLabel("Archived dish", { exact: true }).uncheck();
  const dishRestored = page.waitForResponse(r => r.url().includes("/menu/items/") && r.request().method() === "PATCH");
  await page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Edit dish", exact: true }) }).getByRole("button", { name: "Save changes" }).click();
  expect((await dishRestored).status()).toBe(200);
  await expect(page.getByRole("combobox", { name: "Choose dish to edit", exact: true }).locator("option:checked")).toHaveText(dishName);
  await page.screenshot({ path: info.outputPath("staff-menu.png"), fullPage: true });
  await noOverflow(page);
  await guest.close();
  // Keep fixture data deterministic for other viewports; archive this unique test dish.
  await page.getByLabel("Archived dish", { exact: true }).check();
  page.once("dialog", dialog => dialog.accept());
  await page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Edit dish", exact: true }) }).getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByLabel("Choose dish to edit").locator("option:checked")).toContainText("archived");
});

test("manager settings persistence, dated hours, stale conflict and kitchen denial", async ({ page, browser }, info) => {
  await login(page, "manager");
  await page.getByRole("link", { name: "Restaurant settings", exact: true }).click();
  await expect(page.getByText("Only the Owner can edit profile/contact information.")).toBeVisible();
  const areaName = `Test area ${info.project.name}`;
  const area = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Dining areas", exact: true }) });
  await area.getByLabel("Area name").fill(areaName);
  await area.getByRole("button", { name: "Save changes" }).click();
  await page.getByRole("combobox", { name: "Choose area", exact: true }).selectOption({ label: areaName });
  const context = await browser.newContext();
  const other = await context.newPage();
  await login(other, "manager");
  await other.goto("/staff/settings");
  await other.getByRole("combobox", { name: "Choose area", exact: true }).selectOption({ label: areaName });
  await page.getByLabel("Area display order").fill("45");
  const areaUpdated = page.waitForResponse(r => r.url().includes("/areas/") && r.request().method() === "PATCH");
  await area.getByRole("button", { name: "Save changes" }).click();
  expect((await areaUpdated).status()).toBe(200);
  await expect(page.getByLabel("Area display order")).toHaveValue("45");
  await other.getByLabel("Area display order").fill("55");
  const otherArea = other.locator("section.panel").filter({ has: other.getByRole("heading", { name: "Dining areas", exact: true }) });
  await otherArea.getByRole("button", { name: "Save changes" }).click();
  await expect(otherArea.getByRole("alert")).toContainText("This record changed");
  await expect(other.getByLabel("Area display order")).toHaveValue("55");
  await otherArea.getByRole("button", { name: "Refresh saved record and review" }).click();
  await expect(other.getByLabel("Area display order")).toHaveValue("45");
  await context.close();
  const tables = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Dining tables", exact: true }) });
  await tables.getByLabel("Table label").fill(`X-${info.project.name}`);
  await tables.getByRole("combobox", { name: "Dining area", exact: true }).selectOption({ label: areaName });
  await tables.getByLabel("Guest capacity").fill("3");
  const tableCreated = page.waitForResponse(r => r.url().endsWith("/tables") && r.request().method() === "POST");
  await tables.getByRole("button", { name: "Save changes" }).click();
  expect((await tableCreated).status()).toBe(201);
  await expect(page.getByRole("combobox", { name: "Choose table", exact: true }).locator("option").filter({ hasText: `X-${info.project.name} · 3 seats` })).toHaveCount(1);
  const dates = { desktop: "2027-10-01", tablet: "2027-10-02", mobile: "2027-10-03" };
  const localDate = dates[info.project.name as keyof typeof dates];
  const exception = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Dated closures and replacement hours", exact: true }) });
  await exception.getByLabel("Local service date").fill(localDate);
  await exception.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("combobox", { name: "Choose dated change", exact: true }).locator("option").filter({ hasText: `${localDate} · Closed` })).toHaveCount(1);
  await page.reload();
  await page.getByRole("combobox", { name: "Choose table", exact: true }).selectOption({ label: `X-${info.project.name} · 3 seats` });
  await expect(page.getByLabel("Guest capacity")).toHaveValue("3");
  await page.getByLabel("Choose dated change").selectOption({ label: `${localDate} · Closed` });
  await expect(page.getByLabel("Closed for this date")).toBeChecked();
  await page.getByLabel("Active dated change").uncheck();
  await exception.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByLabel("Choose dated change").locator("option:checked")).toContainText("Inactive");
  await page.screenshot({ path: info.outputPath("staff-settings.png"), fullPage: true });
  await noOverflow(page);
  await page.goto("/staff");
  await page.getByRole("button", { name: "Sign out" }).click();
  await login(page, "kitchen");
  await page.goto("/staff/menu");
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Your role cannot edit");
  await expect(page.getByLabel("Dish name")).toHaveCount(0);
  await noOverflow(page);
});

test("menu API outage is distinct from empty menu and retry recovers", async ({ page }) => {
  await page.route("**/api/v1/public/branches/juniper-table/menu", route => route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ message: "Menu service unavailable." }) }));
  await page.goto("/menu");
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Menu service unavailable");
  await page.unroute("**/api/v1/public/branches/juniper-table/menu");
  await page.getByRole("button", { name: "Retry restaurant information" }).click();
  await expect(page.getByRole("heading", { name: "Indian", exact: true })).toBeVisible();
});

test("owner profile and weekly schedule persist through public reads", async ({ page, browser }, info) => {
  await login(page);
  await page.goto("/staff/settings");
  const profile = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Restaurant profile", exact: true }) });
  const original = await profile.getByLabel("Restaurant introduction").inputValue();
  const changed = `${original} Browser verification ${info.project.name}.`;
  await profile.getByLabel("Restaurant introduction").fill(changed);
  await profile.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Configuration saved");
  const weekly = page.locator("section.panel").filter({ has: page.getByRole("heading", { name: "Weekly opening hours", exact: true }) });
  await weekly.getByLabel("Monday closing 1", { exact: true }).fill("15:30");
  const response = page.waitForResponse(r => r.url().endsWith("/hours") && r.request().method() === "PATCH");
  await weekly.getByRole("button", { name: "Save changes" }).click();
  expect((await response).status()).toBe(200);
  const guest = await browser.newContext();
  const publicPage = await guest.newPage();
  await publicPage.goto("/locations");
  await expect(publicPage.getByText(changed, { exact: true })).toBeVisible();
  await expect(publicPage.getByText("12:00–15:30 / 18:00–23:00", { exact: true })).toBeVisible();
  await publicPage.screenshot({ path: info.outputPath("updated-hours.png"), fullPage: true });
  await guest.close();
  // Restore through real UI mutations, preserving the fixture for the next viewport.
  await profile.getByLabel("Restaurant introduction").fill(original);
  const restoreProfile = page.waitForResponse(r => r.url().endsWith("/settings") && r.request().method() === "PATCH");
  await profile.getByRole("button", { name: "Save changes" }).click();
  expect((await restoreProfile).status()).toBe(200);
  await weekly.getByLabel("Monday closing 1", { exact: true }).fill("16:00");
  const restoreHours = page.waitForResponse(r => r.url().endsWith("/hours") && r.request().method() === "PATCH");
  await weekly.getByRole("button", { name: "Save changes" }).click();
  expect((await restoreHours).status()).toBe(200);
});
