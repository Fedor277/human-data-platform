import { expect, test } from "@playwright/test";
test("login screen renders", async ({ page }) => { await page.goto("/login"); await expect(page.getByText("Build reliable human data at production scale.")).toBeVisible(); await expect(page.getByRole("button", { name: "Sign in to workspace" })).toBeVisible(); });
