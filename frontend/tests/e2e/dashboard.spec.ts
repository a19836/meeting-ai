import { test, expect } from '@playwright/test';

// Dashboard tests verify the static structure and status tiles render correctly.
// Backend is not running so all counters show zero/default and status is unreachable.

test.describe('Dashboard page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/#/dashboard');
  });

  test('dashboard is the default page when no hash is set', async ({ page }) => {
    await page.goto('/');
    // The dashboard tiles should be visible without a hash
    await expect(page.getByText('Recorder')).toBeVisible();
  });

  test('renders the Recorder status tile', async ({ page }) => {
    await expect(page.getByText('Recorder')).toBeVisible();
  });

  test('renders the Current Session tile', async ({ page }) => {
    await expect(page.getByText('Current Session')).toBeVisible();
  });

  test('renders the Transcriber File Queue tile', async ({ page }) => {
    await expect(page.getByText(/Transcriber File Queue/)).toBeVisible();
  });

  test('renders the Saved Recording Sessions tile', async ({ page }) => {
    await expect(page.getByText('Saved Recording Sessions')).toBeVisible();
  });

  test('renders the Transcript Folders tile', async ({ page }) => {
    // The tile label is a <div class="muted"> — use the exact text within the grid section
    await expect(page.locator('.status-tile').filter({ hasText: 'Transcript Folders' })).toBeVisible();
  });

  test('renders the Language Mode tile', async ({ page }) => {
    await expect(page.getByText('Language Mode')).toBeVisible();
  });

  test('shows "Idle" as the initial recorder state', async ({ page }) => {
    // Before the backend responds the status is null → Idle — check the Recorder tile specifically
    await expect(
      page.locator('.status-tile').filter({ hasText: 'Recorder' }).getByText('Idle')
    ).toBeVisible();
  });

  test('renders the BackendBanner', async ({ page }) => {
    await expect(page.getByText('Backend:')).toBeVisible();
    await expect(page.getByText('SSE:')).toBeVisible();
  });

  test('BackendBanner shows "unreachable" when backend is down', async ({ page }) => {
    await expect(page.getByText(/unreachable/)).toBeVisible({ timeout: 8000 });
  });

  test('renders the Audio Devices section heading', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Audio Devices \(CLI option 2\)/ })).toBeVisible();
  });

  test('renders the Sessions & Transcript Folders section heading', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Sessions.*Transcript Folders/ })).toBeVisible();
  });
});




