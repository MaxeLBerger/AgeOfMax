import { test, expect, openMenu, sceneActive, snapshot } from './game-fixture';

test('Native menus expose help and difficulty semantics without replaying Enter across scenes', async ({ page }) => {
  await openMenu(page);
  await expect(page.getByRole('button', { name: 'Neue Schlacht', exact: true })).toBeVisible();
  await page.keyboard.press('Tab'); await page.keyboard.press('Tab');
  await expect(page.getByRole('button', { name: 'So wird gespielt', exact: true })).toBeFocused();
  await page.keyboard.press('Enter');
  const help = page.getByRole('dialog', { name: 'Feldhandbuch' }); await expect(help).toBeVisible();
  await expect(help).toContainText('Zerstöre die gegnerische Basis rechts. Beschütze deine Basis links.');
  await expect(help.getByRole('button', { name: 'Verstanden', exact: true })).toBeFocused();
  await expect(page.getByRole('button', { name: 'Neue Schlacht', exact: true })).toHaveCount(0);
  await page.keyboard.press('Escape'); await expect(help).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'So wird gespielt', exact: true })).toBeFocused();
  await page.keyboard.press('Shift+Tab'); await page.keyboard.press('Enter');
  await sceneActive(page, 'DifficultyScene');
  const easy = page.getByRole('button', { name: 'Entdecker · LEICHT', exact: true });
  const normal = page.getByRole('button', { name: 'Feldherr · NORMAL', exact: true });
  await expect(normal).toHaveAttribute('aria-pressed', 'true');
  await expect(easy).toHaveAttribute('aria-description', /Großzügiger Startvorrat/);
  await page.keyboard.press('Tab'); await expect(easy).toBeFocused();
  await page.keyboard.press('Space'); await expect(easy).toHaveAttribute('aria-pressed', 'true');
  await expect(normal).toHaveAttribute('aria-pressed', 'false');
  await page.getByRole('button', { name: 'Schlacht beginnen', exact: true }).focus();
  await page.keyboard.press('Enter'); await sceneActive(page, 'BattleScene');
  expect(await page.locator('[data-menu-access]').count()).toBe(0);
  const state = await snapshot(page); expect(state.difficulty).toBe('easy'); expect(state.paused).toBe(false); expect(state.player).toHaveLength(0);
});

test('Named native ranges keep the original button order and persist real keyboard volume changes once', async ({ page }) => {
  await openMenu(page); await page.getByRole('button', { name: 'Einstellungen', exact: true }).click();
  await sceneActive(page, 'SettingsScene');
  for (const name of ['Musik leiser', 'Musik lauter', 'Effekte leiser', 'Effekte lauter', 'Bewegung reduzieren', 'Zurück']) {
    await page.keyboard.press('Tab'); await expect(page.getByRole('button', { name, exact: true })).toBeFocused();
  }
  await page.keyboard.press('Tab'); const music = page.getByRole('slider', { name: 'Musiklautstärke', exact: true });
  await expect(music).toBeFocused(); await expect(music).toHaveValue('35');
  await page.keyboard.press('ArrowRight'); await expect(music).toHaveValue('36');
  await expect(music).toHaveAttribute('aria-valuetext', '36 Prozent');
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem('ageOfMax.settings.v1')!).musicVolume)).toBe(0.36);
  await page.keyboard.press('End'); await expect(music).toHaveValue('100');
  await page.keyboard.press('Home'); await expect(music).toHaveValue('0');
  await page.keyboard.press('Tab'); const effects = page.getByRole('slider', { name: 'Effektlautstärke', exact: true });
  await expect(effects).toBeFocused(); await page.keyboard.press('ArrowLeft'); await expect(effects).toHaveValue('69');
  const motion = page.getByRole('button', { name: 'Bewegung reduzieren', exact: true }); await motion.focus();
  await page.keyboard.press('Space'); await expect(motion).toHaveAttribute('aria-pressed', 'true');
  await page.keyboard.press('Space'); await expect(motion).toHaveAttribute('aria-pressed', 'false');
  await page.keyboard.press('Escape'); await sceneActive(page, 'MenuScene');
  expect(await page.locator('[data-menu-access]').count()).toBe(1); await expect(music).toHaveCount(0);
  await page.reload(); await sceneActive(page, 'MenuScene'); await page.getByRole('button', { name: 'Einstellungen', exact: true }).click();
  await sceneActive(page, 'SettingsScene'); await expect(music).toHaveValue('0'); await expect(effects).toHaveValue('69');
  await page.setViewportSize({ width: 320, height: 568 }); await expect(page.locator('[data-menu-access]')).toBeHidden();
  await page.keyboard.press('Escape'); await page.keyboard.press('Enter'); await page.keyboard.press('Space');
  await sceneActive(page, 'SettingsScene');
  await page.setViewportSize({ width: 900, height: 680 }); await expect(page.locator('[data-menu-access]')).toBeVisible();
  await page.keyboard.press('Escape'); await sceneActive(page, 'MenuScene');
});


test.describe('Compact menu touch view', () => {
  test.use({ hasTouch: true });
  test('A 44-pixel menu route reaches settings and a named difficulty on a small landscape phone', async ({ page }) => {
    await page.setViewportSize({ width: 568, height: 320 }); await openMenu(page);
    const toggle = page.getByRole('button', { name: 'Menü bedienen', exact: true }); await expect(toggle).toBeVisible();
    expect((await toggle.boundingBox())!.height).toBeGreaterThanOrEqual(44); await toggle.tap();
    const menu = page.locator('[data-menu-access]');
    for (const button of await menu.getByRole('button').all()) expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    await page.getByRole('button', { name: 'Einstellungen', exact: true }).tap(); await sceneActive(page, 'SettingsScene');
    await toggle.tap(); const music = page.getByRole('slider', { name: 'Musiklautstärke', exact: true });
    await music.scrollIntoViewIfNeeded(); await expect(music).toBeVisible(); expect((await music.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    await music.fill('60'); await expect(music).toHaveValue('60');
    await expect.poll(() => page.evaluate(() => window.__AGE_OF_MAX__.registry.get('settings').musicVolume)).toBe(0.6);
    await page.screenshot({ path: test.info().outputPath('landscape-568-native-settings.png') });
    await page.getByRole('button', { name: 'Zurück', exact: true }).tap(); await sceneActive(page, 'MenuScene');
    await toggle.tap(); await page.getByRole('button', { name: 'Neue Schlacht', exact: true }).tap(); await sceneActive(page, 'DifficultyScene');
    await toggle.tap(); await page.getByRole('button', { name: 'Entdecker · LEICHT', exact: true }).tap();
    await page.getByRole('button', { name: 'Schlacht beginnen', exact: true }).tap(); await sceneActive(page, 'BattleScene');
    const state = await snapshot(page); expect(state.difficulty).toBe('easy'); expect(state.player).toHaveLength(0); expect(state.paused).toBe(false);
    await expect(menu).toHaveCount(0); await expect(page.locator('#battle-access-panel')).toBeVisible();
  });
});
