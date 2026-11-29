import { expect, test } from "@playwright/test";

test.skip(true, "Run against a local preview stack: backend DEV_PREVIEW=true and frontend pnpm dev.");

test("signup path reaches learn", async ({ page }) => {
  await page.goto("http://localhost:5173/login");
  await page.getByRole("button", { name: /preview the course/i }).click();
  await expect(page).toHaveURL(/learn|onboarding/);
});
