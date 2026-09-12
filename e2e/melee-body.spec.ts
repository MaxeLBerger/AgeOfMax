import { writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { test, expect, startBattle, technicalSetup } from './game-fixture';
import { UNIT_BODIES, BODY_CLEARANCE } from '../src/game/unitBody';

const output = resolve('art/qa/melee-body-fix-20260912');
const pairs = [
  ['clubman', 'clubman'], ['spearman', 'spearman'], ['swordsman', 'swordsman'], ['duelist', 'duelist'],
  ['dino-rider', 'dino-rider'], ['knight', 'knight'], ['cavalry', 'cavalry'], ['super-heavy', 'super-heavy'],
  ...[['clubman', 'dino-rider'], ['clubman', 'knight'], ['spearman', 'cavalry'], ['clubman', 'super-heavy'],
    ['clubman', 'tank'], ['clubman', 'ballista'], ['clubman', 'cannon'], ['clubman', 'mech']]
    .flatMap(([first, second]) => [[first, second], [second, first]]),
];

for (const speed of [1, 4]) test('Measured bodies remain separate and mixed opponents exchange real hits at ' + speed + 'x', async ({ page }) => {
  test.setTimeout(120000);
  mkdirSync(output, { recursive: true });
  await startBattle(page);
  await technicalSetup(page, { gold: 100000, holdWaves: true, clearUnits: true });
  await page.keyboard.press(speed === 1 ? '1' : '3');
  const records: any[] = [];
  for (const [playerId, enemyId] of pairs) {
    const minimum = UNIT_BODIES[playerId].front + UNIT_BODIES[enemyId].front + BODY_CLEARANCE;
    const record = await page.evaluate(({ playerId, enemyId, minimum, speed }) => new Promise<any>(resolve => {
      const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      for (const group of [b.playerUnits, b.enemyUnits]) for (const unit of group.getChildren()) if (unit.active) b.recycleUnit(unit);
      for (const shot of b.projectiles.getChildren()) if (shot.active) b.recycleProjectile(shot);
      b.phaseEndsAt = Number.MAX_SAFE_INTEGER; b.gold = 100000;
      const definitions = [playerId, enemyId].map(id => b.unitsDatabase.find((unit: any) => unit.id === id));
      b.currentEpochIndex = b.epochs.findIndex((epoch: any) => epoch.id === definitions[0].epoch);
      b.enemyEpochIndex = b.epochs.findIndex((epoch: any) => epoch.id === definitions[1].epoch);
      const tracked = ['player', 'enemy'].map((side, index) => {
        if (!b.spawnUnitByData(side, definitions[index])) throw new Error('Could not spawn ' + side);
        const unit = (side === 'player' ? b.playerUnits : b.enemyUnits).getChildren().find((unit: any) => unit.active);
        const x = 640 + (index ? 1 : -1) * (minimum + 120) / 2;
        unit.setData('formationRow', 1); unit.body.reset(x, 500); unit.setData('walkPhase', { previousX: x, phase: 0 });
        // Explicit nonlethal test setup: observe both attacks, including Titan vs one-hit infantry.
        unit.setData('hp', 100000); unit.setData('maxHp', 100000); unit.currentHp = 100000; unit.maxHp = 100000;
        return unit;
      });
      const start = b.simulationTime, oldHp = [100000, 100000];
      const result: any = { playerId, enemyId, speed, minimum, minAnchorGap: Infinity, minColliderGap: Infinity,
        damage: [0, 0], contactFrames: [], startX: tracked.map(unit => unit.x), samples: [], bodyWidths: tracked.map(unit => unit.body.width) };
      const observe = () => {
        const [player, enemy] = tracked, gap = enemy.x - player.x;
        result.minAnchorGap = Math.min(result.minAnchorGap, gap);
        result.minColliderGap = Math.min(result.minColliderGap, enemy.body.left - player.body.right);
        for (let index = 0; index < 2; index++) {
          const hp = tracked[index].getData('hp');
          if (hp < oldHp[index]) {
            result.damage[index] += oldHp[index] - hp;
            if (definitions[1-index].type === 'melee') result.contactFrames.push(Number(tracked[1-index].frame.name));
          }
          oldHp[index] = hp;
        }
        result.samples.push({ elapsed: b.simulationTime - start, gap, frames: tracked.map(unit => Number(unit.frame.name)) });
        if ((result.damage.every((value: number) => value > 0) && gap <= minimum + 28) || b.simulationTime - start > 8000) {
          result.endX = tracked.map(unit => unit.x); result.frames = tracked.map(unit => Number(unit.frame.name));
          result.inRange = [b.unitCanReach(player, enemy), b.unitCanReach(enemy, player)];
          b.events.off('postupdate', observe); resolve(result);
        }
      };
      b.events.on('postupdate', observe);
    }), { playerId, enemyId, minimum, speed });
    records.push(record);
    writeFileSync(resolve(output, 'contacts-' + speed + 'x.json'), JSON.stringify({ setup: 'Technical spawn/epoch/nonlethal HP; real simulation, damage timers, physics and animation thereafter.', records }, null, 2));
    expect(record.minAnchorGap, playerId + '/' + enemyId).toBeGreaterThanOrEqual(minimum - 0.05);
    expect(record.minColliderGap, playerId + '/' + enemyId).toBeGreaterThanOrEqual(-0.05);
    expect(record.damage.every((value: number) => value > 0), playerId + '/' + enemyId).toBe(true);
    expect(record.inRange, playerId + '/' + enemyId).toEqual([true, true]);
    expect(record.contactFrames.every((frame: number) => frame === 12), playerId + '/' + enemyId).toBe(true);
    if (speed === 1 && ['dino-rider', 'knight', 'cavalry', 'super-heavy'].includes(playerId) && playerId === enemyId) {
      await page.screenshot({ path: resolve(output, playerId + '-contact.png') });
    }
  }

  const before = await page.evaluate(() => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const unit = b.playerUnits.getChildren().find((unit: any) => unit.active);
    for (const enemy of b.enemyUnits.getChildren()) if (enemy.active) b.damageUnit(enemy, 1000000, 'player');
    return unit.x;
  });
  await page.waitForTimeout(400);
  const after = await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').playerUnits.getChildren().find((unit: any) => unit.active).x);
  expect(after).toBeGreaterThan(before);
});

for (const speed of [1, 4]) test('Dense mixed formation preserves physical space on every row at ' + speed + 'x', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { gold: 100000, holdWaves: true, clearUnits: true });
  await page.keyboard.press(speed === 1 ? '1' : '3');
  const result = await page.evaluate(({ profiles, speed }) => new Promise<any>(resolve => {
    const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const ids = ['dino-rider', 'clubman', 'spearman', 'cavalry', 'knight', 'duelist', 'super-heavy', 'tank', 'mech', 'ballista', 'cannon', 'archer'];
    const tracked: any[] = [];
    for (const side of ['player', 'enemy']) {
      const created: any[] = [];
      for (const [index, id] of ids.entries()) {
        const definition = b.unitsDatabase.find((unit: any) => unit.id === id);
        b.currentEpochIndex = b.epochs.findIndex((epoch: any) => epoch.id === definition.epoch);
        const goldBefore = b.gold;
        if (!b.spawnUnitByData(side, definition)) throw new Error('Dense setup spawn blocked: ' + side + id);
        if (goldBefore - b.gold !== (side === 'player' ? definition.goldCost : 0)) throw new Error('Dense setup recruitment did not use the normal price.');
        const unit = (side === 'player' ? b.playerUnits : b.enemyUnits).getChildren().filter((unit: any) => unit.active).at(-1);
        // Release the real exit before the next paid recruit. Off-screen parking
        // behind the fortress would correctly retain the exit corridor's reservation.
        // 110px columns fit the largest measured body and stay clear of the opposing formation.
        const stagingX = side === 'player' ? 300 + Math.floor(index / 3) * 110 : 980 - Math.floor(index / 3) * 110;
        unit.body.reset(stagingX, 500 + [-7, 0, 7][unit.getData('formationRow')]);
        created.push(unit); unit.setData('hp', 100000);
      }
      for (let row = 0; row < 3; row++) {
        const line = created.filter((_, index) => index % 3 === row); let x = side === 'player' ? 540 - row * 12 : 740 + row * 12;
        for (let index = 0; index < line.length; index++) {
          const unit = line[index];
          if (index) x += (side === 'player' ? -1 : 1) * (profiles[unit.getData('unitId')].front + profiles[line[index - 1].getData('unitId')].rear + 14);
          unit.setData('formationRow', row); unit.body.reset(x, 500 + [-7, 0, 7][row]); unit.setData('walkPhase', { previousX: x, phase: 0 });
        }
      }
      tracked.push(...created);
    }
    const start = b.simulationTime, report: any = { speed, units: tracked.length, samples: 0, minFriendlyBodyGap: Infinity, minOpponentBodyGap: Infinity, maxRowDrift: 0, moved: false };
    const previous = tracked.map(unit => unit.x);
    const observe = () => {
      report.samples++;
      for (const side of ['player', 'enemy']) for (let row = 0; row < 3; row++) {
        const direction = side === 'player' ? 1 : -1;
        const line = tracked.filter(unit => unit.active && unit.getData('side') === side && unit.getData('formationRow') === row).sort((a, c) => direction * (c.x - a.x));
        for (let index = 1; index < line.length; index++) {
          const leader = line[index - 1], follower = line[index];
          const gap = direction * (leader.x - follower.x) - profiles[leader.getData('unitId')].rear - profiles[follower.getData('unitId')].front;
          report.minFriendlyBodyGap = Math.min(report.minFriendlyBodyGap, gap);
        }
      }
      for (const player of tracked.filter(unit => unit.getData('side') === 'player')) for (const enemy of tracked.filter(unit => unit.getData('side') === 'enemy')) {
        report.minOpponentBodyGap = Math.min(report.minOpponentBodyGap, enemy.x - player.x - profiles[player.getData('unitId')].front - profiles[enemy.getData('unitId')].front);
      }
      for (const [index, unit] of tracked.entries()) {
        report.maxRowDrift = Math.max(report.maxRowDrift, Math.abs(unit.y - (500 + [-7, 0, 7][unit.getData('formationRow')])));
        if (Math.abs(unit.x - previous[index]) > 15) report.moved = true;
      }
      if (b.simulationTime - start > 6500) { b.events.off('postupdate', observe); resolve(report); }
    };
    b.events.on('postupdate', observe);
  }), { profiles: UNIT_BODIES, speed });
  const measurementPath = test.info().outputPath('formation-' + speed + 'x.json');
  writeFileSync(measurementPath, JSON.stringify(result, null, 2));
  await test.info().attach('formation-measurements', { path: measurementPath, contentType: 'application/json' });
  expect(result.units).toBe(24); expect(result.moved).toBe(true);
  expect(result.minFriendlyBodyGap).toBeGreaterThanOrEqual(-0.05);
  expect(result.minOpponentBodyGap).toBeGreaterThanOrEqual(-0.05);
  expect(result.maxRowDrift).toBeLessThan(0.05);
});

test('Representative large-unit contact screenshots use ordinary stats and real contact animation', async ({ page }) => {
  await startBattle(page); await technicalSetup(page, { clearUnits: true });
  const records: any[] = [];
  for (const id of ['dino-rider', 'knight', 'cavalry', 'super-heavy']) {
    await page.evaluate(id => {
      const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      for (const group of [b.playerUnits, b.enemyUnits]) for (const unit of group.getChildren()) if (unit.active) b.recycleUnit(unit);
      b.phaseEndsAt = b.simulationTime + 60000; b.gold = 2500; b.xp = 0;
      const definition = b.unitsDatabase.find((unit: any) => unit.id === id);
      b.currentEpochIndex = b.enemyEpochIndex = b.epochs.findIndex((epoch: any) => epoch.id === definition.epoch);
      for (const side of ['player', 'enemy']) { const base = side === 'player' ? b.playerBase : b.enemyBase; base.maxHp = b.getBaseMaxHP(b.currentEpochIndex, side); base.hp = base.maxHp; b.updateBaseHealthBar(side); }
      b.updateBackground(); b.syncInitialStateToUI();
      for (const side of ['player', 'enemy']) {
        if (!b.spawnUnitByData(side, definition)) throw new Error('Visual setup spawn failed');
        const unit = (side === 'player' ? b.playerUnits : b.enemyUnits).getChildren().find((unit: any) => unit.active);
        const x = side === 'player' ? 540 : 740;
        unit.setData('formationRow', 1); unit.body.reset(x, 500); unit.setData('walkPhase', { previousX: x, phase: 0 });
      }
    }, id);
    await page.waitForFunction(() => {
      const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      const units = [b.playerUnits, b.enemyUnits].map(group => group.getChildren().find((unit: any) => unit.active));
      return units.every(unit => Number(unit.frame.name) === 12 && unit.getData('hp') < unit.getData('maxHp'));
    });
    const state = await page.evaluate(() => {
      const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      return [b.playerUnits, b.enemyUnits].map(group => { const u = group.getChildren().find((unit: any) => unit.active); return { id: u.getData('unitId'), side: u.getData('side'), x: u.x, y: u.y, frame: Number(u.frame.name), hp: u.getData('hp'), maxHp: u.getData('maxHp'), collider: { x: u.body.x, width: u.body.width } }; });
    });
    records.push(state);
    await page.screenshot({ path: resolve(output, id + '-ordinary-contact.png') });
  }
  writeFileSync(resolve(output, 'ordinary-contact.json'), JSON.stringify({ setup: 'Epoch/gold/starting positions set; ordinary unit HP, damage, speed, real approach and contact thereafter.', records }, null, 2));
});
