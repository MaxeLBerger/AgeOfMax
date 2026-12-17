import { test, expect, startBattle, technicalSetup, snapshot, towerMenuPoint, clickGame } from './game-fixture';

test('Tower pointer targets follow the real canvas after resizing and leave the pause dialog usable', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { gold: 2000, holdWaves: true });
  await page.keyboard.press('a'); await page.keyboard.press('5'); await page.keyboard.press('5');
  const upgrade = page.getByRole('button', { name: /Turm verbessern/ }); await expect(upgrade).toBeFocused();
  const matchesVisibleControl = async () => {
    const point = await towerMenuPoint(page, 'upgrade'), canvas = await page.locator('canvas').boundingBox(), button = await upgrade.boundingBox();
    if (!point || !canvas || !button) return false;
    return Math.abs(button.x + button.width / 2 - (canvas.x + point.x * canvas.width / 1280)) <= 1
      && Math.abs(button.y + button.height / 2 - (canvas.y + point.y * canvas.height / 720)) <= 1;
  };
  await expect.poll(matchesVisibleControl).toBe(true);
  await page.screenshot({ path: test.info().outputPath('desktop-tower-pointer.png') });
  await page.setViewportSize({ width: 900, height: 680 });
  await expect.poll(matchesVisibleControl).toBe(true); await expect(upgrade).toBeFocused();
  await page.screenshot({ path: test.info().outputPath('resized-tower-pointer.png') });
  const point = (await towerMenuPoint(page, 'upgrade'))!; await clickGame(page, point.x, point.y);
  await expect.poll(async () => (await snapshot(page)).towers[1].level).toBe(2);
  await expect(page.getByRole('dialog')).toBeHidden();
  await page.keyboard.press('5'); await expect(upgrade).toBeFocused(); await page.keyboard.press('Escape');
  await page.keyboard.press('Space');
  const resume = page.getByRole('button', { name: 'Weiterspielen', exact: true }); await expect(resume).toBeFocused();
  expect((await resume.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await resume.click(); await expect.poll(async () => (await snapshot(page)).paused).toBe(false);
});
