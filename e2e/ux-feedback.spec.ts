import { test, expect, snapshot, startBattle, technicalSetup, sceneActive, clickGame, captureEvidence } from './game-fixture';

for (const overflow of [0, 137]) {
  test(`Technical setup: epoch XP animation ends at the actually unspent ${overflow} XP`, async ({ page }) => {
    await startBattle(page);
    await technicalSetup(page, { xp: 2200 + overflow, holdWaves: true });
    await page.keyboard.press('u');
    await expect.poll(async () => (await snapshot(page)).epoch).toBe(1);
    await page.waitForTimeout(720);
    const progress = await page.evaluate(() => {
      const ui = window.__AGE_OF_MAX__.scene.getScene('UIScene');
      return { width: ui.xpFill.width, label: ui.xpText.text, tween: !!ui.xpTween };
    });
    expect(progress.width).toBeCloseTo(174 * overflow / 4400, 4);
    expect(progress.label).toBe(`${overflow} / 4400 EP`);
    expect(progress.tween).toBe(false);
  });
}

test('Technical setup: fresh XP, pause, result and restart retire epoch presentation', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { xp: 2200, holdWaves: true });
  await page.keyboard.press('u');
  await expect.poll(async () => (await snapshot(page)).epoch).toBe(1);
  await technicalSetup(page, { xp: 211 });
  await page.waitForTimeout(650);
  expect(await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('UIScene').xpFill.width)).toBeCloseTo(174 * 211 / 4400, 4);
  await technicalSetup(page, { xp: 4400 + 19 });
  await page.keyboard.press('u');
  await page.keyboard.press('Space');
  await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
  const clean = () => page.evaluate(() => {
    const ui = window.__AGE_OF_MAX__.scene.getScene('UIScene');
    return { banner: !!ui.epochBanner, tween: !!ui.xpTween, timers: ui.epochTimers.length, width: ui.xpFill.width };
  });
  expect(await clean()).toEqual({ banner: false, tween: false, timers: 0, width: 174 * 19 / 7800 });
  await page.keyboard.press('Space');
  await technicalSetup(page, { xp: 7800 + 31 });
  await page.keyboard.press('u');
  await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    battle.damageBase('player', battle.playerBase.hp);
  });
  await expect.poll(async () => (await snapshot(page)).gameOver).toBe(true);
  expect(await clean()).toEqual({ banner: false, tween: false, timers: 0, width: 174 * 31 / 13000 });
  await page.keyboard.press('Enter');
  await expect.poll(async () => (await snapshot(page)).gameOver).toBe(false);
  expect(await clean()).toEqual({ banner: false, tween: false, timers: 0, width: 0 });
  await page.waitForTimeout(1800);
  expect((await snapshot(page)).epoch).toBe(0);
  expect((await snapshot(page)).subscriptions).toEqual({ spawn: 1, evolve: 1, gold: 1 });
});

for (const alreadyPaused of [false, true]) {
  test(`Portrait protects ${alreadyPaused ? 'a deliberately paused' : 'a running'} battle and requires explicit continuation`, async ({ page }) => {
    await startBattle(page);
    await page.keyboard.press('q');
    if (alreadyPaused) await page.keyboard.press('Space');
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.locator('#rotate-hint')).toBeVisible();
    await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
    const frozen = await snapshot(page);
    for (const key of ['Space', 'Escape', 'Enter', 'q', 'w', 'f', 'u', '3']) await page.keyboard.press(key);
    await page.waitForTimeout(550);
    expect(await snapshot(page)).toEqual(frozen);
    await captureEvidence(page, 'art/qa/ux-v2/portrait-paused.png');
    await page.setViewportSize({ width: 1280, height: 720 });
    await expect(page.locator('#rotate-hint')).toBeHidden();
    await page.waitForTimeout(350);
    expect(await snapshot(page)).toEqual(frozen);
    await page.keyboard.press('Space');
    await expect.poll(async () => (await snapshot(page)).simulationTime).toBeGreaterThan(frozen.simulationTime + 100);
  });
}

test('Portrait protection is removed with a scene and reapplied to the next real battle', async ({ page }) => {
  await startBattle(page);
  await page.keyboard.press('Space');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await sceneActive(page, 'MenuScene');
  await clickGame(page, 250, 370);
  await sceneActive(page, 'DifficultyScene');
  await clickGame(page, 640, 370);
  await clickGame(page, 1050, 610);
  await sceneActive(page, 'BattleScene');
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
  const frozen = await snapshot(page);
  await page.waitForTimeout(350);
  expect(await snapshot(page)).toEqual(frozen);
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.keyboard.press('Space');
  await expect.poll(async () => (await snapshot(page)).simulationTime).toBeGreaterThan(frozen.simulationTime);
  expect((await snapshot(page)).subscriptions).toEqual({ spawn: 1, evolve: 1, gold: 1 });
});

test('Technical setup: opening guidance survives time and rejection, then ends on a paid recruitment', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { gold: 0, holdWaves: true });
  await page.keyboard.press('r');
  expect((await snapshot(page)).player).toHaveLength(0);
  await page.waitForTimeout(16000);
  const hint = () => page.evaluate(() => {
    const ui = window.__AGE_OF_MAX__.scene.getScene('UIScene');
    return { pending: ui.openingHintPending, visible: ui.feedback.visible, text: ui.feedbackText.text };
  });
  expect(await hint()).toEqual({ pending: true, visible: true, text: 'Rekrutiere deine erste Truppe: Karte anklicken oder Q W E R drücken.' });
  await page.keyboard.press('q');
  await expect.poll(async () => (await snapshot(page)).player.length).toBe(1);
  expect((await hint()).pending).toBe(false);
  expect((await hint()).visible).toBe(false);
  await page.waitForTimeout(3800);
  expect((await hint()).visible).toBe(false);
});

test('Technical setup: blocked recruitment and saved resources produce matching defeat advice', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { gold: 11100, holdWaves: true });
  await page.keyboard.press('q');
  await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    // Explicit late-game result fixture; the advice uses these actual BattleScene counters.
    battle.recruitedUnits = 271;
    battle.recruitBlocks = [battle.simulationTime - 5000, battle.simulationTime - 3000, battle.simulationTime - 1000];
    battle.enemyBase.hp = battle.enemyBase.maxHp * 0.2;
    battle.damageBase('player', battle.playerBase.hp);
  });
  await expect.poll(async () => (await snapshot(page)).gameOver).toBe(true);
  expect((await snapshot(page)).overlayTexts.join(' ')).toContain('Bei blockiertem Ausgang');
  expect((await snapshot(page)).overlayTexts.join(' ')).not.toContain('Sammle Gold');
  await captureEvidence(page, 'art/qa/ux-v2/defeat-congested-front.png');
});
