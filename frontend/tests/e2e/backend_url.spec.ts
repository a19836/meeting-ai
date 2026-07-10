import { test, expect } from '@playwright/test';

// Tests that the Backend API URL input in the TopBar is visible, shows the
// correct default, and accepts user input — without requiring a live backend.

test.describe('Backend URL input (TopBar)', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('Backend API URL input is visible', async ({ page }) => {
    await expect(page.getByLabel(/Backend API URL/i)).toBeVisible();
  });

  test('Backend API URL input shows the default value', async ({ page }) => {
    const input = page.getByLabel(/Backend API URL/i);
    const value = await input.inputValue();
    // Default is VITE_API_BASE_URL from env or the hardcoded fallback
    expect(value).toMatch(/^http/);
    expect(value.length).toBeGreaterThan(0);
  });

  test('user can clear and type a new URL', async ({ page }) => {
    const input = page.getByLabel(/Backend API URL/i);
    await input.fill('http://192.168.1.10:8000');
    await expect(input).toHaveValue('http://192.168.1.10:8000');
  });

  test('Refresh button is visible and enabled', async ({ page }) => {
    const btn = page.getByRole('button', { name: /Refresh/i });
    await expect(btn).toBeVisible();
    await expect(btn).toBeEnabled();
  });

  test('clicking Refresh does not throw a JS error', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.getByRole('button', { name: /Refresh/i }).click();
    // Give any async handlers time to settle
    await page.waitForTimeout(500);
    expect(errors).toHaveLength(0);
  });

  test('TopBar shows the app title', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Meeting AI Control Panel/i })).toBeVisible();
  });

  test('TopBar shows the health label', async ({ page }) => {
    await expect(page.getByText(/Health:/)).toBeVisible();
  });

  test('changing the URL updates subsequent fetch targets', async ({ page }) => {
    // We verify the URL input truly controls state — when the user types in
    // a new URL the old request pattern should change. We track outgoing
    // network requests: after editing, any refresh should target the new host.
    const requests: string[] = [];
    page.on('request', (req) => {
      if (req.url().includes('192.168.99.99')) {
        requests.push(req.url());
      }
    });

    const input = page.getByLabel(/Backend API URL/i);
    await input.fill('http://192.168.99.99:8000');

    await page.getByRole('button', { name: /Refresh/i }).click();
    await page.waitForTimeout(800);

    expect(requests.length).toBeGreaterThan(0);
    expect(requests[0]).toContain('192.168.99.99');
  });
});

