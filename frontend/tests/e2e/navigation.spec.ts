import { test, expect } from '@playwright/test';

// These tests verify sidebar navigation wiring. The backend won't be running in
// CI so we test only the UI structure — hash routing and active-state toggling.

test.describe('Sidebar navigation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('page loads and sidebar is visible', async ({ page }) => {
    await expect(page.getByText('Navigation')).toBeVisible();
    await expect(page.getByText('Meeting AI Control Panel')).toBeVisible();
  });

  test('all sidebar nav items are visible', async ({ page }) => {
    const expectedLabels = [
      'Dashboard',
      '1) Start/Stop Recording',
      '2) Audio Devices',
      '3) Language Selection',
      '4) Run Scripts',
      '5) Run Tests',
      'Events (Live SSE)',
    ];

    for (const label of expectedLabels) {
      await expect(page.getByText(label)).toBeVisible();
    }
  });

  test('clicking "1) Start/Stop Recording" sets hash to #/recording', async ({ page }) => {
    await page.getByText('1) Start/Stop Recording').click();
    await expect(page).toHaveURL(/#\/recording/);
  });

  test('clicking "2) Audio Devices" sets hash to #/audio', async ({ page }) => {
    await page.getByText('2) Audio Devices').click();
    await expect(page).toHaveURL(/#\/audio/);
  });

  test('clicking "3) Language Selection" sets hash to #/language', async ({ page }) => {
    await page.getByText('3) Language Selection').click();
    await expect(page).toHaveURL(/#\/language/);
  });

  test('clicking "4) Run Scripts" sets hash to #/scripts', async ({ page }) => {
    await page.getByText('4) Run Scripts').click();
    await expect(page).toHaveURL(/#\/scripts/);
  });

  test('clicking "5) Run Tests" sets hash to #/tests', async ({ page }) => {
    await page.getByText('5) Run Tests').click();
    await expect(page).toHaveURL(/#\/tests/);
  });

  test('clicking "Events (Live SSE)" sets hash to #/events', async ({ page }) => {
    await page.getByText('Events (Live SSE)').click();
    await expect(page).toHaveURL(/#\/events/);
  });

  test('clicking "Dashboard" navigates back to dashboard', async ({ page }) => {
    await page.getByText('1) Start/Stop Recording').click();
    await page.getByText('Dashboard').click();
    await expect(page).toHaveURL(/#\/dashboard/);
  });

  test('hide sidebar button hides the sidebar', async ({ page }) => {
    await page.getByText('Hide').click();
    // The sidebar <aside> should be gone; the <h2>Navigation</h2> inside it too
    await expect(page.getByRole('heading', { name: 'Navigation' })).not.toBeVisible();
  });

  test('"Show navigation" button restores the sidebar after hiding', async ({ page }) => {
    await page.getByText('Hide').click();
    await page.getByRole('button', { name: /Show navigation/i }).click();
    await expect(page.getByText('Navigation')).toBeVisible();
  });
});


