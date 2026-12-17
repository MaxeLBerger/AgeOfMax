import { test, expect, startBattle, snapshot, clickGame, sceneActive } from './game-fixture';
import { installAudioProbe, audioSnapshot } from './audio-probe';

test('Pause ends active combat and score tails; deliberate resume creates audible sound again', async ({ page }) => {
  await installAudioProbe(page);
  await startBattle(page);
  await page.keyboard.press('f');
  await expect.poll(async () => (await audioSnapshot(page, 0.7)).some(bus => bus.rms > 0.00001)).toBe(true);
  await page.keyboard.press('Space');
  await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
  await expect.poll(() => page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine.voices.size)).toBe(0);
  await expect.poll(async () => (await audioSnapshot(page, 0.7)).every(bus => bus.rms < 0.00001)).toBe(true);
  await page.waitForTimeout(550);
  expect(await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine.voices.size)).toBe(0);
  await page.keyboard.press('Space');
  await page.keyboard.press('q');
  await expect.poll(async () => (await audioSnapshot(page, 0.7)).some(bus => bus.rms > 0.00001), { intervals: [20, 30, 50] }).toBe(true);
});

test('Mute schedules no silent voices and menu transitions release every previous battle voice', async ({ page }) => {
  await startBattle(page);
  await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    b.music.setVolume(0); b.soundEffects.setVolume(0);
  });
  await expect.poll(() => page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine.voices.size)).toBe(0);
  await page.keyboard.press('q');
  await page.waitForTimeout(1000);
  expect(await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine.voices.size)).toBe(0);
  await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    b.music.setVolume(0.35); b.soundEffects.setVolume(0.7); b.soundEffects.play('explosion');
    (window as any).__oldAudioBuses = [b.music.bus, b.soundEffects.bus];
    (window as any).__testAudioEngine = b.soundEffects.engine;
  });
  await page.keyboard.press('Space');
  await clickGame(page, 640, 470);
  await sceneActive(page, 'MenuScene');
  expect(await page.evaluate(() => {
    const old = (window as any).__oldAudioBuses;
    return [...(window as any).__testAudioEngine.voices.values()].some((voice: any) => old.includes(voice.bus));
  })).toBe(false);
});

test('A burst has bounded actual Web Audio voices and fully drains on pause', async ({ page }) => {
  await startBattle(page);
  const count = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene'), engine = b.soundEffects.engine;
    for (let index = 0; index < 200; index++) {
      engine.tone(b.soundEffects.bus, 180 + index, 2, 0.001);
      engine.hiss(b.music.bus, 2, 0.001, 800);
    }
    return engine.voices.size;
  });
  expect(count).toBeGreaterThan(40);
  expect(count).toBeLessThanOrEqual(64);
  await page.keyboard.press('Space');
  await expect.poll(() => page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine.voices.size)).toBe(0);
});

test('Rejected browser audio unlock keeps recruitment and pause usable without uncaught promises', async ({ page }) => {
  await page.addInitScript(() => {
    AudioContext.prototype.resume = () => Promise.reject(new DOMException('User gesture required', 'NotAllowedError'));
  });
  await startBattle(page);
  await page.keyboard.press('q');
  await expect.poll(async () => (await snapshot(page)).player.length).toBe(1);
  await page.keyboard.press('Space');
  await expect.poll(async () => (await snapshot(page)).paused).toBe(true);
});


test('Native menu clicks unlock suspended audio without any event reaching the canvas', async ({ page }) => {
  await installAudioProbe(page);
  await page.addInitScript(() => {
    const original = AudioContext.prototype.resume;
    (window as any).__nativeAudioResumes = 0;
    AudioContext.prototype.resume = function () {
      (window as any).__nativeAudioResumes++;
      return original.call(this);
    };
  });
  await page.goto('/');
  await sceneActive(page, 'MenuScene');
  // Exercise a browser-blocked context even when this Chrome profile permits autoplay.
  const suspended = await page.evaluate(async () => {
    const contexts = [...new Set(((window as any).__audioProbe as Array<{ bus: GainNode }>).map(record => record.bus.context))];
    for (const context of contexts) await (context as AudioContext).suspend();
    return contexts.length;
  });
  expect(suspended).toBeGreaterThan(0);
  await page.getByRole('button', { name: 'Neue Schlacht', exact: true }).click();
  await sceneActive(page, 'DifficultyScene');
  await page.getByRole('button', { name: 'Schlacht beginnen', exact: true }).click();
  await sceneActive(page, 'BattleScene');
  expect(await page.evaluate(() => (window as any).__nativeAudioResumes)).toBeGreaterThan(0);
  await expect.poll(async () => (await audioSnapshot(page, 0.35)).some(bus => bus.state === 'running' && bus.rms > 0.00001)).toBe(true);
  const state = await snapshot(page);
  expect(state.paused).toBe(false);
  expect(state.player).toHaveLength(0);
});


test('A later browser audio suspension can recover after a rejected resume on the next gesture', async ({ page }) => {
  await installAudioProbe(page);
  await startBattle(page);
  await page.evaluate(async () => {
    const engine = window.__AGE_OF_MAX__.scene.getScene('BattleScene').soundEffects.engine;
    await engine.getContext().suspend(); // Technical simulation of an OS/browser interruption.
    const original = AudioContext.prototype.resume;
    (window as any).__restoreResume = () => { AudioContext.prototype.resume = original; };
    AudioContext.prototype.resume = () => Promise.reject(new DOMException('Gesture retry required', 'NotAllowedError'));
  });
  await page.keyboard.press('Space');
  expect((await snapshot(page)).paused).toBe(true);
  await page.evaluate(() => (window as any).__restoreResume());
  await page.keyboard.press('Space');
  expect((await snapshot(page)).paused).toBe(false);
  await expect.poll(async () => (await audioSnapshot(page, 0.35)).some(bus => bus.state === 'running' && bus.rms > 0.00001)).toBe(true);
});
