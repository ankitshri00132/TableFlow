import { expect, test, type Page } from "@playwright/test";

test.use({ screenshot: "off" });

async function login(page: Page, role: "owner" | "manager" | "kitchen") {
  await page.goto("/staff/login");
  await page.getByLabel("Staff email").fill(`${role}@juniper.example`);
  await page.getByLabel("Password", { exact: true }).fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Your workspace." })).toBeVisible();
}

async function contact(page: Page) {
  const name = page.getByLabel("Fictional guest name");
  const phone = page.getByLabel("Fictional phone");
  const field = page.locator(".booking-phone");
  const prefix = field.getByText("+91", { exact: true });
  await expect(prefix).toBeVisible();
  await expect(field.getByRole("textbox")).toHaveCount(1);
  await expect(field).toHaveCSS("border-left-width", "1px");
  await expect(phone).toHaveCSS("border-left-width", "0px");
  const fieldBox = (await field.boundingBox())!;
  const prefixBox = (await prefix.boundingBox())!;
  const phoneBox = (await phone.boundingBox())!;
  const nameBox = (await name.boundingBox())!;
  expect(prefixBox.x).toBeGreaterThan(fieldBox.x);
  expect(prefixBox.x + prefixBox.width).toBeLessThanOrEqual(phoneBox.x);
  expect(phoneBox.x + phoneBox.width).toBeLessThan(fieldBox.x + fieldBox.width);
  expect(fieldBox.height).toBe(nameBox.height);
  await phone.focus();
  await expect(field).toHaveCSS("outline-style", "solid");
  await name.fill("Example Diner");
  for (const invalid of ["000000000", "00000000000", "000000000a", "00000-0000", "00000 0000", "+910000000000", "００００００００００"]) {
    await phone.fill(invalid);
    expect(await phone.evaluate((field: HTMLInputElement) => field.checkValidity())).toBe(false);
    expect(await phone.evaluate((field: HTMLInputElement) => field.validationMessage))
      .toBe("Enter exactly 10 digits (0–9) after +91.");
  }
  await phone.fill("0000000000");
  expect(await phone.evaluate((field: HTMLInputElement) => field.checkValidity())).toBe(true);
  await page.getByLabel("I have reviewed the booking terms.").check();
}

async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

test("owner publishes and guest confirms and recovers while manager books and cancels", async ({ page, browser }, info) => {
  const offset = ["desktop", "tablet", "mobile"].indexOf(info.project.name) + 2;
  const day = new Intl.DateTimeFormat("en-CA", { dateStyle: "short", timeZone: "Asia/Kolkata" })
    .format(new Date(Date.now() + offset * 86400000));
  const diner = await browser.newContext({ viewport: page.viewportSize(), isMobile: info.project.name === "mobile",
    hasTouch: info.project.name === "mobile" });
  const guest = await diner.newPage();
  const deskContext = await browser.newContext({ viewport: page.viewportSize() });
  const desk = await deskContext.newPage();
  try {
    await login(page, "owner");
    await page.getByRole("link", { name: "Restaurant settings" }).click();
    await page.getByLabel("Publish these terms for future reservations.").check();
    await page.getByRole("button", { name: "Publish booking policy" }).click();
    await expect(page.getByText("Booking policy published.")).toBeVisible();

    await guest.goto("/reserve");
    await expect(guest.getByText("No payment is collected.", { exact: false })).toBeVisible();
    await guest.getByLabel("Date in Noida").fill(day);
    await guest.getByLabel("Guests").fill("7");
    await guest.getByRole("button", { name: "Search times" }).click();
    await expect(guest.getByText("fictional, nonfunctional contact placeholder", { exact: false })).toBeVisible();
    await guest.getByLabel("Guests").fill("6");
    await guest.getByRole("button", { name: "Search times" }).click();
    await guest.getByRole("button", { name: "12:00", exact: true }).click();
    await expect(guest.getByRole("heading", { name: "Review your hold" })).toBeVisible();
    await guest.reload();
    await expect(guest.getByRole("heading", { name: "Review your hold" })).toBeVisible();
    await guest.getByRole("button", { name: "Choose another time" }).click();
    await expect(guest.getByText("This booking is no longer active.")).toBeVisible();
    await guest.getByRole("button", { name: "Search again" }).click();
    await guest.getByLabel("Date in Noida").fill(day);
    await guest.getByLabel("Guests").fill("6");
    await guest.getByRole("button", { name: "Search times" }).click();
    await guest.getByRole("button", { name: "12:00", exact: true }).click();
    await contact(guest);
    await guest.getByRole("button", { name: "Confirm demo reservation" }).click();
    await expect(guest.getByRole("heading", { name: "Reservation confirmed" })).toBeVisible();
    await guest.reload();
    await expect(guest.getByRole("heading", { name: "Reservation confirmed" })).toBeVisible();
    await expect(guest.getByText("Example Diner")).toHaveCount(0);
    await noOverflow(guest);
    await guest.screenshot({ path: info.outputPath("confirmation.png"), fullPage: true });

    await login(desk, "manager");
    await desk.getByRole("link", { name: "Reservations", exact: true }).click();
    await desk.getByLabel("Service date (Asia/Kolkata)").fill(day);
    await expect(desk.getByRole("button", { name: /6 guests · T12 · CONFIRMED/ })).toBeVisible();
    await desk.getByLabel("Date in Noida").fill(day);
    await desk.getByRole("button", { name: "Search times" }).click();
    await desk.getByRole("button", { name: "12:30", exact: true }).click();
    await contact(desk);
    await desk.getByRole("button", { name: "Confirm phone reservation" }).click();
    await expect(desk.getByText("Phone reservation confirmed.", { exact: false })).toBeVisible();
    await desk.getByRole("button", { name: /2 guests · T01 · CONFIRMED/ }).click();
    await expect(desk.getByText("Example Diner")).toBeVisible();
    await expect(desk.getByText("+910000000000", { exact: true })).toBeVisible();
    await desk.getByLabel("Cancellation reason").selectOption("GUEST_REQUEST");
    await desk.getByRole("button", { name: "Cancel reservation" }).click();
    await expect(desk.getByRole("button", { name: /2 guests · T01 · CANCELLED/ })).toBeVisible();
    await noOverflow(desk);
    await desk.screenshot({ path: info.outputPath("desk.png"), fullPage: true });
  } finally {
    await diner.close();
    await deskContext.close();
  }
});

test("kitchen is denied reservation desk", async ({ page }) => {
  await login(page, "kitchen");
  await page.goto("/staff/reservations");
  await expect(page.getByRole("main").getByRole("alert")).toHaveText("Your role cannot access reservations.");
});

