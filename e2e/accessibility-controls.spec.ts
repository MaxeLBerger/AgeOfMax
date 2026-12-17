import { test, expect, startBattle, technicalSetup, snapshot } from './game-fixture';

test('All three building plots, upgrades and sale are reachable through real keyboard commands', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { gold: 5000, holdWaves: true });
  for (const key of ['4', '5', '6']) {
    await page.keyboard.press('a'); await page.keyboard.press(key);
    await expect.poll(async () => (await snapshot(page)).towers[Number(key) - 4].occupied).toBe(true);
  }
  await page.keyboard.press('4');
  const dialog = page.getByRole('dialog'); await expect(dialog).toBeVisible();
  await expect(page.getByRole('button', { name: /Turm verbessern/ })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect.poll(async () => (await snapshot(page)).towers[0].level).toBe(2);
  await expect(dialog).toBeHidden(); await page.keyboard.press('4');
  await expect(page.getByRole('button', { name: /Turm verbessern/ })).toBeFocused();
  await page.keyboard.press('Tab'); await expect(page.getByRole('button', { name: /Turm verkaufen/ })).toBeFocused();
  await page.keyboard.press('Enter'); await expect.poll(async () => (await snapshot(page)).towers[0].occupied).toBe(false);
  await expect(dialog).toBeHidden();
  await page.keyboard.press('5'); await expect(dialog).toBeVisible();
  await page.keyboard.press('Escape'); await expect(dialog).toBeHidden();
  expect((await snapshot(page)).paused).toBe(false);
});

test('Native recruit Space activates once and retains keyboard focus across live gold updates', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { gold: 1000, holdWaves: true });
  await page.keyboard.press('b'); await expect(page.getByRole('tab', { name: 'Truppen', exact: true })).toBeFocused();
  await page.keyboard.press('Tab'); await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeFocused();
  await page.keyboard.press('Tab');
  const recruit = page.getByRole('button', { name: /Keulenkrieger.*50 Gold/ }); await expect(recruit).toBeFocused();
  await page.keyboard.press('Space'); await expect.poll(async () => (await snapshot(page)).player.length).toBe(1);
  expect((await snapshot(page)).paused).toBe(false);
  await page.waitForTimeout(1200); await expect(recruit).toBeFocused();
  await page.keyboard.press('Space'); await expect.poll(async () => (await snapshot(page)).player.length).toBe(2);
  expect((await snapshot(page)).paused).toBe(false);
});

test('Keyboard inspection reaches both teams, discards recycled identities and clears on pause', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { gold: 1000, holdWaves: true }); await page.keyboard.press('q');
  await page.evaluate(() => { const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene'); battle.spawnUnitByData('enemy', battle.unitsDatabase[0]); });
  const inspection = () => page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('UIScene').inspection);
  await page.keyboard.press('ArrowRight'); await expect.poll(inspection).toMatchObject({ side: 'player', id: 'clubman' });
  await page.keyboard.press('ArrowRight'); await expect.poll(inspection).toMatchObject({ side: 'enemy', id: 'clubman' });
  const old = await inspection();
  await page.evaluate(() => { const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene'); const unit = battle.enemyUnits.getChildren().find((unit: any) => unit.active); battle.recycleUnit(unit); battle.spawnUnitByData('enemy', battle.unitsDatabase[1]); });
  await expect.poll(inspection).toBeNull();
  await page.keyboard.press('ArrowLeft'); await expect.poll(inspection).toMatchObject({ side: 'enemy', id: 'spearman' });
  expect((await inspection()).uid).not.toBe(old.uid);
  await page.keyboard.press('Space'); await expect.poll(inspection).toBeNull();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('ArrowRight'); await expect.poll(inspection).toBeNull();
  await page.keyboard.press('Escape'); expect((await snapshot(page)).paused).toBe(false);
});

test.describe('Small landscape touch controls', () => {
  test.use({ hasTouch: true });
  test('Native touch targets build, inspect and survive portrait pause without hidden actions', async ({ page }) => {
    await page.setViewportSize({ width: 568, height: 320 }); await startBattle(page);
    await technicalSetup(page, { gold: 2000, holdWaves: true });
    const panel = page.locator('#battle-access-panel'); await expect(panel).toBeVisible();
    for (const button of await panel.getByRole('button').all()) { const bounds = await button.boundingBox(); if (bounds) expect(bounds.height).toBeGreaterThanOrEqual(44); }
    await page.getByRole('button', { name: /Keulenkrieger.*50 Gold/ }).tap();
    await expect.poll(async () => (await snapshot(page)).player.length).toBe(1);
    await page.getByRole('tab', { name: 'Bauen', exact: true }).tap();
    await page.getByRole('button', { name: /^Steinwerfer.*130 Gold/ }).tap();
    await page.getByRole('button', { name: /^Bauplatz 2/ }).tap();
    await expect.poll(async () => (await snapshot(page)).towers[1].occupied).toBe(true);
    await page.getByRole('button', { name: /^Bauplatz 2/ }).tap();
    await page.getByRole('button', { name: /Turm verbessern/ }).tap();
    await expect.poll(async () => (await snapshot(page)).towers[1].level).toBe(2);
    await expect(page.getByRole('dialog')).toBeHidden();
    await expect(page.getByRole('button', { name: /^Bauplatz 2/ })).toBeFocused();
    await page.getByRole('tab', { name: 'Einheiten', exact: true }).tap();
    await page.getByRole('button', { name: 'Nächste Einheit', exact: true }).tap();
    await expect(panel).toContainText('Deine Einheit: Keulenkrieger');
    await expect.poll(async () => {
      const canvas = (await page.locator('canvas').boundingBox())!, controls = (await panel.boundingBox())!;
      return Math.abs(canvas.y + 82 * canvas.height / 720) <= 1 && canvas.y + 552 * canvas.height / 720 <= controls.y + 1;
    }, { message: 'The native controls must not cover the actual battlefield or marching feet' }).toBe(true);
    await page.screenshot({ path: test.info().outputPath('landscape-568-touch-inspection.png') });
    await page.getByRole('button', { name: 'Pause', exact: true }).tap();
    await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
    await page.setViewportSize({ width: 320, height: 568 }); await page.waitForTimeout(150);
    await expect(page.locator('#battle-access')).toBeHidden();
    const before = await snapshot(page); await page.keyboard.press('Escape'); await page.keyboard.press('Space'); await page.keyboard.type('q4');
    const after = await snapshot(page); expect(after.paused).toBe(true); expect(after.gold).toBe(before.gold); expect(after.player).toEqual(before.player); expect(after.towers).toEqual(before.towers);
    await page.setViewportSize({ width: 568, height: 320 }); await expect(page.getByRole('dialog')).toBeVisible();
    expect((await snapshot(page)).paused).toBe(true);
    await expect(page.getByRole('button', { name: 'Weiterspielen', exact: true })).toBeFocused();
    await page.getByRole('button', { name: 'Weiterspielen', exact: true }).tap();
    await expect.poll(async () => (await snapshot(page)).paused).toBe(false);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });
});


test('Native cooldown labels follow real recovery without replacing the focused ability control', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { holdWaves: true });
  await page.keyboard.press('b'); await page.getByRole('tab', { name: 'Befehle', exact: true }).click();
  const meteor = page.locator('[data-action="commands-ability-0"]');
  await expect(meteor).toHaveText('Meteorregen · BEREIT'); await meteor.click();
  await expect(meteor).toHaveText(/Meteorregen · \d+ s/); await expect(meteor).toBeFocused();
  const usedAt = (await snapshot(page)).meteorAt; await meteor.click(); expect((await snapshot(page)).meteorAt).toBe(usedAt);
  // Shorten only the remaining wait; the running battle still performs the real cooldown update.
  await page.evaluate(() => { const game = window.__AGE_OF_MAX__, battle = game.scene.getScene('BattleScene'), ui = game.scene.getScene('UIScene'); battle.rainingRocksLastUsed -= ui.cooldowns[0] - 700; });
  await expect(meteor).toHaveText('Meteorregen · 1 s'); await expect(meteor).toBeFocused();
  await expect(meteor).toHaveText('Meteorregen · BEREIT'); await expect(meteor).toBeFocused();
  expect((await snapshot(page)).paused).toBe(false);
});
