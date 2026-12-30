import { test, expect } from "@playwright/test";

test("complete resume analysis workflow", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/Real Scores\. Honest Feedback\./i)).toBeVisible();

  await page.getByRole("link", { name: /Start Free Analysis/i }).click();
  await expect(page.getByRole("heading", { name: /Analyze Your Resume/i })).toBeVisible();

  // Try synthetic sample button
  const sampleBtn = page.getByRole("button", { name: /Fresher vs Backend/i });
  await expect(sampleBtn).toBeVisible();
  await sampleBtn.click();

  await page.getByRole("button", { name: /Run ATS Analysis/i }).click();
  await expect(page.getByText(/Category Score Breakdown/i)).toBeVisible();
  await expect(page.getByText(/Deduction Audit Trail/i)).toBeVisible();

  // Switch to No Sugarcoat Mode
  await page.getByRole("button", { name: /No Sugarcoat/i }).click();
  await expect(page.getByText(/Direct Recruiter View/i)).toBeVisible();

  // Navigate to compare page
  await page.getByRole("link", { name: /Compare Improved/i }).click();
  await expect(page.getByRole("heading", { name: /Compare Original vs Improved/i })).toBeVisible();
});
