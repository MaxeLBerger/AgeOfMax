import { test, expect, startBattle, technicalSetup, snapshot } from './game-fixture';

test('Native pinned intelligence keeps battle orders, construction-first Escape and explicit close available', async ({ page }) => {
  await startBattle(page);
  const xp = await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').epochs[0].xpToNext);
  await technicalSetup(page, { gold: 2000, xp, holdWaves: true });
  await page.keyboard.press('b'); await page.getByRole('tab', { name: 'Befehle', exact: true }).click();
  await page.getByRole('button', { name: 'Wellenaufklärung', exact: true }).click();
  const close = page.getByRole('button', { name: 'Aufklärung schließen', exact: true });
  await expect(close).toBeFocused(); await expect(close).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(page.locator('#battle-group-commands')).toContainText('Aufklärung · Welle 1:');
  const pinned = () => page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('UIScene').scoutPinned);
  await page.keyboard.press('q'); await expect.poll(async () => (await snapshot(page)).player.length).toBe(1);
  await page.keyboard.press('a'); await expect.poll(async () => (await snapshot(page)).selectedTower).toBe(0);
  await page.keyboard.press('Escape'); await expect.poll(async () => (await snapshot(page)).selectedTower).toBe(-1);
  expect(await pinned()).toBe(true); expect((await snapshot(page)).paused).toBe(false);
  await page.keyboard.press('u'); await expect.poll(async () => (await snapshot(page)).epoch).toBe(1);
  expect(await pinned()).toBe(true); await expect(close).toBeFocused();
  await close.click(); expect(await pinned()).toBe(false);
  await page.getByRole('button', { name: 'Wellenaufklärung', exact: true }).click();
  await page.keyboard.press('Escape'); expect(await pinned()).toBe(false); expect((await snapshot(page)).paused).toBe(false);
});
