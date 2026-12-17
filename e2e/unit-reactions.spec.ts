import { test, expect, startBattle, technicalSetup, sceneActive } from './game-fixture';

test('Every unit and faction loads all twelve authored reaction frames', async ({ page }) => {
  await startBattle(page);
  const textures = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    return b.unitsDatabase.flatMap((u: any) => ['player', 'enemy'].map(side => {
      const key = 'reaction-' + u.id + (side === 'enemy' ? '-enemy' : '');
      const t = b.textures.get(key), source = t.getSourceImage();
      return { key, width: source.width, height: source.height,
        frames: Array.from({ length: 12 }, (_, i) => t.has(String(i))),
        metadata: !!b.registry.get('unit-reactions')?.units[u.id]?.[side] };
    }));
  });
  expect(textures).toHaveLength(40);
  for (const texture of textures) {
    expect(texture.width, texture.key).toBe(3072);
    expect(texture.height, texture.key).toBe(256);
    expect(texture.frames.every(Boolean), texture.key).toBe(true);
    expect(texture.metadata, texture.key).toBe(true);
  }
});

for (const side of ['player', 'enemy']) test('A nonlethal ' + side + ' hit uses its authored poses and restores walking', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true, gold: 2000 });
  const result = await page.evaluate(side => new Promise<any>(resolve => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const group = side === 'player' ? b.playerUnits : b.enemyUnits;
    b.spawnUnitByData(side, b.unitsDatabase.find((u: any) => u.id === 'clubman'));
    const u = group.getChildren().find((u: any) => u.active);
    const hp = u.getData('hp'), before = b.simulationTime, frames: Array<{ frame: number; elapsed: number }> = [];
    const expected = 'reaction-clubman' + (side === 'enemy' ? '-enemy' : '');
    const observe = () => {
      if (u.texture.key === expected) frames.push({ frame: Number(u.frame.name), elapsed: b.simulationTime - before });
      if (b.simulationTime - before >= 450) {
        b.events.off('postupdate', observe);
        resolve({ frames, hp: u.getData('hp'), expectedHp: hp - 7,
          texture: u.texture.key, frame: Number(u.frame.name), active: u.active });
      }
    };
    b.events.on('postupdate', observe);
    // Deliberate isolated damage through the real game handler, with ordinary movement still running.
    b.damageUnit(u, 7, side === 'player' ? 'enemy' : 'player');
  }), side);
  expect(result.frames.length).toBeGreaterThan(0);
  for (const sample of result.frames) {
    expect(sample.elapsed).toBeGreaterThanOrEqual(0); expect(sample.elapsed).toBeLessThan(160);
    expect(sample.frame).toBe(Math.floor(sample.elapsed / 40));
  }
  expect(result.hp).toBe(result.expectedHp);
  expect(result.texture).toBe('clubman' + (side === 'enemy' ? '-enemy' : ''));
  expect(result.frame).toBeLessThan(8);
  expect(result.active).toBe(true);
});

test('A falling enemy survives pool reuse visually, awards one kill, freezes on pause and expires', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  const setup = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    b.spawnUnitByData('enemy', b.unitsDatabase.find((u: any) => u.id === 'clubman'));
    const old = b.enemyUnits.getChildren().find((u: any) => u.active);
    old.body.reset(650, 500);
    const uid = old.getData('uid'), kills = b.kills;
    b.damageUnit(old, 10000, 'player');
    const corpse = b.reactions.corpses[0].sprite;
    b.damageUnit(old, 10000, 'player');
    b.spawnUnitByData('enemy', b.unitsDatabase.find((u: any) => u.id === 'spearman'));
    const reused = b.enemyUnits.getChildren().find((u: any) => u.active);
    return { sameObject: reused === old, freshUid: reused.getData('uid') !== uid,
      corpseIsSeparate: corpse !== reused, corpseHasBody: !!corpse.body, corpseX: corpse.x,
      corpseTexture: corpse.texture.key, reusedTexture: reused.texture.key, kills: b.kills - kills };
  });
  expect(setup).toEqual({ sameObject: true, freshUid: true, corpseIsSeparate: true, corpseHasBody: false,
    corpseX: 650, corpseTexture: 'reaction-clubman-enemy', reusedTexture: 'spearman-enemy', kills: 1 });
  await page.keyboard.press('Space');
  const paused = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene'), c = b.reactions.corpses[0].sprite;
    return { time: b.simulationTime, frame: c.frame.name, alpha: c.alpha, x: c.x };
  });
  await page.waitForTimeout(250);
  expect(await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene'), c = b.reactions.corpses[0].sprite;
    return { time: b.simulationTime, frame: c.frame.name, alpha: c.alpha, x: c.x };
  })).toEqual(paused);
  await page.keyboard.press('Space');
  const observed = await page.evaluate(() => new Promise<any>(resolve => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene'), frames: number[] = [];
    const start = b.simulationTime;
    const observe = () => {
      const corpse = b.reactions.corpses[0]?.sprite;
      if (corpse) frames.push(Number(corpse.frame.name));
      if (b.simulationTime - start > 1650) {
        b.events.off('postupdate', observe);
        resolve({ frames: [...new Set(frames)], remaining: b.reactions.corpses.length });
      }
    };
    b.events.on('postupdate', observe);
  }));
  expect(observed.frames).toContain(11);
  expect(observed.frames.some((f: number) => f > 4 && f < 11)).toBe(true);
  expect(observed.remaining).toBe(0);
});

test('Reduced motion omits flinching and skips the fall; large bursts and scene exit leave no corpses', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  const check = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    b.registry.set('settings', { ...b.registry.get('settings'), reducedMotion: true });
    b.spawnUnitByData('enemy', b.unitsDatabase.find((u: any) => u.id === 'clubman'));
    const u = b.enemyUnits.getChildren().find((u: any) => u.active);
    b.damageUnit(u, 1, 'player');
    b.updateUnitPresentation();
    const hitTexture = u.texture.key;
    b.damageUnit(u, 10000, 'player');
    const frame = Number(b.reactions.corpses[0].sprite.frame.name);
    for (let i = 0; i < 36; i++) {
      b.spawnUnitByData('enemy', b.unitsDatabase.find((u: any) => u.id === 'clubman'));
      const next = b.enemyUnits.getChildren().find((u: any) => u.active);
      b.damageUnit(next, 10000, 'player');
    }
    const count = b.reactions.corpses.length;
    return { hitTexture, frame, count };
  });
  expect(check).toEqual({ hitTexture: 'clubman-enemy', frame: 11, count: 28 });
  await page.keyboard.press('Space');
  await page.keyboard.press('ArrowUp');
  await page.keyboard.press('Enter');
  await sceneActive(page, 'MenuScene');
  expect(await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    return { reactions: !!b.reactions, corpseSprites: b.children.list.filter((x: any) => x.texture?.key.startsWith('reaction-')).length };
  })).toEqual({ reactions: false, corpseSprites: 0 });
});

test('Malformed reaction metadata blocks boot and keyboard reload recovers', async ({ page }) => {
  const route = '**/assets/reborn/reaction-metadata.json';
  await page.route(route, r => r.fulfill({ status: 200, contentType: 'application/json', body: '{"version":1,"units":{}}' }));
  await page.goto('/');
  await expect.poll(() => page.evaluate(() =>
    window.__AGE_OF_MAX__?.scene.getScene('BootScene')?.failed.has('reaction-metadata') ?? false)).toBe(true);
  expect(await page.evaluate(() => window.__AGE_OF_MAX__.scene.isActive('MenuScene'))).toBe(false);
  await page.unroute(route);
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button', { name: 'Erneut laden', exact: true })).toBeFocused();
  await Promise.all([page.waitForEvent('domcontentloaded'), page.keyboard.press('Enter')]);
  await sceneActive(page, 'MenuScene');
});
