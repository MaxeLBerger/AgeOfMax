import type { Page } from '@playwright/test';
import { UNIT_BODIES, BODY_CLEARANCE } from '../src/game/unitBody';
import { test, expect, startBattle, technicalSetup, sceneActive, clickGame } from './game-fixture';

async function gaitSamples(page: Page, count = 30): Promise<any[][]> {
  return page.evaluate(count => new Promise<any[][]>(resolve => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const samples: any[][] = [];
    const sample = () => {
      samples.push([battle.playerUnits, battle.enemyUnits].flatMap(group => group.getChildren()
        .filter((unit: any) => unit.active).map((unit: any) => ({
          id: unit.getData('unitId'), uid: unit.getData('uid'), x: unit.x,
          frame: Number(unit.frame.name), phase: { ...unit.getData('walkPhase') },
          gait: battle.gaitMetadata.units[unit.getData('unitId')], scale: unit.scaleX,
          inCombat: unit.getData('inCombat'), side: unit.getData('side'),
        }))));
      if (samples.length >= count) {
        battle.events.off('postupdate', sample);
        resolve(samples);
      }
    };
    // Registered after the production presentation listener and actual Arcade postUpdate.
    battle.events.on('postupdate', sample);
  }), count);
}

test('Rendered gait samples use current post-physics positions on both sides at 1× and 4×', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  await page.keyboard.press('q');
  await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    battle.spawnUnitByData('enemy', battle.unitsDatabase.find((unit: any) => unit.id === 'clubman'));
  });
  for (const speedKey of ['1', '3']) {
    await page.keyboard.press(speedKey);
    const samples = await gaitSamples(page);
    expect(samples.every(sample => sample.length === 2)).toBe(true);
    let travelled = 0;
    for (let index = 1; index < samples.length; index++) {
      for (const unit of samples[index]) {
        const before = samples[index - 1].find(previous => previous.uid === unit.uid);
        expect(unit.inCombat).toBe(false);
        expect(unit.phase.previousX).toBe(unit.x);
        const distance = Math.abs(unit.x - before.x);
        travelled += distance;
        const stride = unit.gait.cycleDistancePixels * Math.abs(unit.scale) / unit.gait.referenceDisplayScale;
        const expected = ((before.phase.phase + distance / stride) % 1 + 1) % 1;
        const phaseGap = Math.abs(expected - unit.phase.phase);
        expect(Math.min(phaseGap, 1 - phaseGap)).toBeLessThan(1e-8);
        expect(unit.frame).toBe(Math.floor(unit.phase.phase * 8 + 1e-9) % 8);
      }
    }
    expect(travelled).toBeGreaterThan(5);
  }
});

test('A real movement stop lands on an authored support pose and resumes from that same phase', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  await page.keyboard.press('q');
  await page.waitForTimeout(210);
  await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const unit = battle.playerUnits.getChildren().find((child: any) => child.active);
    // Technical halt of the real movement controller, without setting time or sprite frame.
    unit.setData('speed', 0);
  });
  await page.waitForTimeout(100);
  const stopped = await gaitSamples(page, 10);
  expect(stopped.every(sample => sample[0].x === stopped[0][0].x)).toBe(true);
  expect(stopped.every(sample => sample[0].frame === stopped[0][0].frame)).toBe(true);
  expect(stopped[0][0].gait.doubleSupportFrames).toContain(stopped[0][0].frame);
  await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const unit = battle.playerUnits.getChildren().find((child: any) => child.active);
    unit.setData('speed', unit.unitData.speed);
  });
  const resumed = await gaitSamples(page, 10);
  const first = stopped.at(-1)![0], last = resumed.at(-1)![0];
  expect(last.x).toBeGreaterThan(first.x);
  const expected = (first.phase.phase + (last.x - first.x) / last.gait.cycleDistancePixels) % 1;
  expect(last.phase.phase).toBeCloseTo(expected, 8);
});

for (const speed of [1, 4]) test('The real delayed hit shows the contact pose once at ' + speed + '×', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  await page.keyboard.press(speed === 1 ? '1' : '3');
  const contacts = await page.evaluate(gap => new Promise<any[]>(resolve => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const definition = battle.unitsDatabase.find((unit: any) => unit.id === 'clubman');
    battle.spawnUnitByData('player', definition);
    battle.spawnUnitByData('enemy', definition);
    const player = battle.playerUnits.getChildren().find((unit: any) => unit.active);
    const enemy = battle.enemyUnits.getChildren().find((unit: any) => unit.active);
    // Start just outside the measured bodies, within the unchanged short-weapon surface reach.
    for (const [unit, x] of [[player, 530], [enemy, 530 + gap]]) {
      unit.setData('formationRow', 1);
      unit.body.reset(x, 500);
      unit.setData('walkPhase', { previousX: x, phase: 0 });
    }
    const previousHp = new Map<any, number>([[player, player.getData('hp')], [enemy, enemy.getData('hp')]]);
    const start = battle.simulationTime, events: any[] = [];
    const observe = () => {
      for (const [victim, attacker] of [[enemy, player], [player, enemy]]) {
        const hp = victim.getData('hp');
        if (hp < previousHp.get(victim)!) events.push({
          elapsed: battle.simulationTime - attacker.getData('lastAttackTime'),
          frame: Number(attacker.frame.name), damage: previousHp.get(victim)! - hp,
          expectedDamage: attacker.getData('damage'), side: attacker.getData('side'),
        });
        previousHp.set(victim, hp);
      }
      if (battle.simulationTime - start >= 600) {
        battle.events.off('postupdate', observe);resolve(events);
      }
    };
    battle.events.on('postupdate', observe);
  }), UNIT_BODIES.clubman.front * 2 + BODY_CLEARANCE + 1);
  expect(contacts).toHaveLength(2);
  expect(contacts.map(contact => contact.side).sort()).toEqual(['enemy', 'player']);
  for (const contact of contacts) {
    expect(contact.frame).toBe(12);
    expect(contact.elapsed).toBeGreaterThanOrEqual(160);
    expect(contact.elapsed).toBeLessThan(speed === 1 ? 200 : 320);
    expect(contact.damage).toBe(contact.expectedDamage);
  }
});

test('Pool reuse clears a previous gait, attack cancellation and pending contact', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { gold: 1000, holdWaves: true });
  await page.keyboard.press('q');
  await page.waitForTimeout(230);
  const reused = await page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const old = battle.playerUnits.getChildren().find((unit: any) => unit.active);
    const oldUid = old.getData('uid'), oldPhase = old.getData('walkPhase').phase;
    old.setData('visualAttackCancelledAt', 1234);
    old.setData('attackContactPending', 1234);
    battle.recycleUnit(old);
    battle.spawnUnitByData('player', battle.unitsDatabase.find((unit: any) => unit.id === 'spearman'));
    const unit = battle.playerUnits.getChildren().find((child: any) => child.active);
    return { sameObject: unit === old, oldUid, newUid: unit.getData('uid'), oldPhase,
      phase: unit.getData('walkPhase'), x: unit.x, frame: Number(unit.frame.name),
      attackCancellationCleared: unit.getData('visualAttackCancelledAt') === -Infinity,
      pendingContactCleared: unit.getData('attackContactPending') === null,
      listenerCount: battle.events.listeners('postupdate').filter((listener: any) => listener === battle.updateUnitPresentation).length };
  });
  expect(reused.sameObject).toBe(true);
  expect(reused.newUid).toBeGreaterThan(reused.oldUid);
  expect(reused.oldPhase).toBeGreaterThan(0);
  expect(reused.phase).toEqual({ previousX: reused.x, phase: 0 });
  expect(reused.frame).toBe(0);
  expect(reused.attackCancellationCleared).toBe(true);
  expect(reused.pendingContactCleared).toBe(true);
  expect(reused.listenerCount).toBe(1);
});

test('An incomplete gait catalog blocks loading and the regular reload control recovers', async ({ page }) => {
  const route = '**/assets/reborn/gait-metadata.json';
  await page.route(route, request => request.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({ version: 1, units: {} }),
  }));
  await page.goto('/');
  await expect.poll(() => page.evaluate(() =>
    window.__AGE_OF_MAX__?.scene.getScene('BootScene')?.failed.has('gait-metadata') ?? false)).toBe(true);
  expect(await page.evaluate(() => window.__AGE_OF_MAX__.scene.isActive('MenuScene'))).toBe(false);
  await page.unroute(route);
  await Promise.all([page.waitForEvent('domcontentloaded'), clickGame(page, 640, 436)]);
  await sceneActive(page, 'MenuScene');
  expect(await page.evaluate(() => [...window.__AGE_OF_MAX__.scene.getScene('BootScene').failed])).toEqual([]);
});


for (const speed of [1, 4]) test('Both ranged weapons release from their Blender contact socket at ' + speed + '×', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  await page.keyboard.press(speed === 1 ? '1' : '3');
  const releases = await page.evaluate(() => new Promise<any[]>(resolve => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    const definition = battle.unitsDatabase.find((unit: any) => unit.id === 'slinger');
    battle.spawnUnitByData('player', definition);
    battle.spawnUnitByData('enemy', definition);
    const shooters = [battle.playerUnits, battle.enemyUnits].map(group => group.getChildren().find((unit: any) => unit.active));
    shooters.forEach((unit, index) => {
      const x = index === 0 ? 400 : 550;
      unit.setData('formationRow', 1);unit.body.reset(x, 500);
      unit.setData('walkPhase', { previousX: x, phase: 0 });unit.setData('speed', 0);
    });
    const original = battle.launchProjectile, releases: any[] = [];
    battle.launchProjectile = function (...args: any[]) {
      const side = args[4], shooter = shooters.find(unit => unit.getData('side') === side);
      const point = battle.cache.json.get('weapon-sockets').slinger[12], direction = side === 'player' ? 1 : -1;
      releases.push({ side, x: args[0], y: args[1],
        expectedX: shooter.x + direction * (point[0] - 128) * shooter.scaleX,
        expectedY: shooter.y + (point[1] - 256 * .92) * shooter.scaleY,
        elapsed: battle.simulationTime - shooter.getData('lastAttackTime'), frame: null,
      });
      return original.apply(battle, args);
    };
    const started = battle.simulationTime;
    const observe = () => {
      for (const event of releases.filter(item => item.frame === null)) {
        const shooter = shooters.find(unit => unit.getData('side') === event.side);
        event.frame = Number(shooter.frame.name);
      }
      if (battle.simulationTime - started >= 600) {
        battle.events.off('postupdate', observe);battle.launchProjectile = original;resolve(releases);
      }
    };
    battle.events.on('postupdate', observe);
  }));
  expect(releases).toHaveLength(2);
  expect(releases.map(release => release.side).sort()).toEqual(['enemy', 'player']);
  for (const release of releases) {
    expect(release.frame).toBe(12);
    expect(release.x).toBeCloseTo(release.expectedX, 6);
    expect(release.y).toBeCloseTo(release.expectedY, 6);
  }
});

test('Losing a ranged target resumes the walk instead of sliding in the old attack pose', async ({ page }) => {
  await startBattle(page);
  await technicalSetup(page, { holdWaves: true });
  const result = await page.evaluate(() => new Promise<any>(resolve => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    battle.spawnUnitByData('player', battle.unitsDatabase.find((unit: any) => unit.id === 'slinger'));
    battle.spawnUnitByData('enemy', battle.unitsDatabase.find((unit: any) => unit.id === 'clubman'));
    const shooter = battle.playerUnits.getChildren().find((unit: any) => unit.active);
    const target = battle.enemyUnits.getChildren().find((unit: any) => unit.active);
    for (const [unit, x] of [[shooter, 400], [target, 540]]) {
      unit.setData('formationRow', 1);unit.body.reset(x, 500);
      unit.setData('walkPhase', { previousX: x, phase: 0 });
    }
    target.setData('speed', 0);
    const started = battle.simulationTime;let removedAt: number | null = null;
    const observe = () => {
      if (removedAt === null && Number(shooter.frame.name) === 12
          && battle.projectiles.countActive(true) > 0) {
        removedAt = battle.simulationTime;
        battle.recycleUnit(target); // Deliberate technical target loss immediately after a real release.
      } else if (removedAt !== null && shooter.getData('visualAttackCancelledAt') === shooter.getData('lastAttackTime')) {
        const value = { cancelledBeforeClipEnd: battle.simulationTime < shooter.getData('attackUntil'),
          frame: Number(shooter.frame.name), velocity: shooter.body.velocity.x,
          inCombat: shooter.getData('inCombat'), contactPending: shooter.getData('attackContactPending') };
        battle.events.off('postupdate', observe);resolve(value);
      }
      if (battle.simulationTime - started > 900) {
        battle.events.off('postupdate', observe);resolve({ timeout: true, removedAt });
      }
    };
    battle.events.on('postupdate', observe);
  }));
  expect(result.timeout).toBeUndefined();
  expect(result.cancelledBeforeClipEnd).toBe(true);
  expect(result.frame).toBeLessThan(8);
  expect(result.velocity).toBeGreaterThan(0);
  expect(result.inCombat).toBe(false);
  expect(result.contactPending).toBeNull();
});

test('Actual menu returns and fresh battles remove then register exactly one presentation listener', async ({ page }) => {
  await startBattle(page);
  const listenerCount = () => page.evaluate(() => {
    const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    return battle.events.listeners('postupdate').filter((listener: any) => listener === battle.updateUnitPresentation).length;
  });
  expect(await listenerCount()).toBe(1);
  for (let restart = 0; restart < 2; restart++) {
    await page.keyboard.press('Space');
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await sceneActive(page, 'MenuScene');
    expect(await listenerCount()).toBe(0);
    await clickGame(page, 250, 370);
    await sceneActive(page, 'DifficultyScene');
    await clickGame(page, 640, 370);await clickGame(page, 1050, 610);
    await sceneActive(page, 'BattleScene');
    expect(await listenerCount()).toBe(1);
    await page.keyboard.press('q');
    const units = await gaitSamples(page, 3);
    expect(units.every(sample => sample.length === 1 && sample[0].uid === 1)).toBe(true);
    expect(units.every(sample => sample[0].phase.previousX === sample[0].x)).toBe(true);
  }
});


for (const [id, motionKind] of [
  ['cannon', 'wheel-or-track'], ['tank', 'wheel-or-track'],
  ['knight', 'mounted'], ['mech', 'mechanical-biped'],
] as const) {
  test('Technical setup: ' + id + ' follows real distance, stops in its own gait and resumes at 1×/4×', async ({ page }) => {
    await startBattle(page);
    await technicalSetup(page, { gold: 10000, holdWaves: true });
    const epoch = await page.evaluate(id => {
      const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      const definition = battle.unitsDatabase.find((unit: any) => unit.id === id);
      return battle.epochs.findIndex((value: any) => value.id === definition.epoch);
    }, id);
    for (let index = 0; index < epoch; index++) {
      const xp = await page.evaluate(() => {
        const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
        return battle.epochs[battle.currentEpochIndex].xpToNext;
      });
      await technicalSetup(page, { xp });
      await page.keyboard.press('u');
    }
    await page.evaluate(id => {
      const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      battle.spawnUnitByData('player', battle.unitsDatabase.find((unit: any) => unit.id === id));
    }, id);

    for (const speedKey of ['1', '3']) {
      await page.keyboard.press(speedKey);
      const samples = await gaitSamples(page, 20);
      expect(samples.every(sample => sample.length === 1 && sample[0].id === id)).toBe(true);
      let travel = 0;
      for (let index = 1; index < samples.length; index++) {
        const before = samples[index - 1][0], current = samples[index][0];
        expect(current.gait.motionKind).toBe(motionKind);
        expect(current.inCombat).toBe(false);
        expect(current.phase.previousX).toBe(current.x);
        const distance = Math.abs(current.x - before.x);
        travel += distance;
        const stride = current.gait.cycleDistancePixels * Math.abs(current.scale) / current.gait.referenceDisplayScale;
        const expected = (before.phase.phase + distance / stride) % 1;
        const difference = Math.abs(current.phase.phase - expected);
        expect(Math.min(difference, 1 - difference)).toBeLessThan(1e-8);
        expect(current.frame).toBe(Math.floor(current.phase.phase * 8 + 1e-9) % 8);
      }
      expect(travel).toBeGreaterThan(0);
    }

    // Choose a non-rest wheel phase so an accidental reset-to-zero cannot pass the stop check.
    if (motionKind === 'wheel-or-track') {
      await expect.poll(() => page.evaluate(() => {
        const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
        const phase = battle.playerUnits.getChildren().find((unit: any) => unit.active).getData('walkPhase').phase;
        return phase > .125 && phase < .875;
      })).toBe(true);
    }
    const halted = await page.evaluate(() => new Promise<any[]>(resolve => {
      const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      const unit = battle.playerUnits.getChildren().find((child: any) => child.active);
      const value = () => ({ x: unit.x, frame: Number(unit.frame.name), phase: unit.getData('walkPhase').phase,
        gait: battle.gaitMetadata.units[unit.getData('unitId')], scale: unit.scaleX });
      const samples = [value()];
      // This halts the actual movement controller, without setting position, phase or sprite frame.
      unit.setData('speed', 0);
      const observe = () => {
        samples.push(value());
        if (samples.length >= 13) {
          battle.events.off('postupdate', observe);
          resolve(samples);
        }
      };
      battle.events.on('postupdate', observe);
    }));
    let stoppedFrames = 0;
    for (let index = 1; index < halted.length; index++) {
      const before = halted[index - 1], current = halted[index];
      if (current.x !== before.x) continue; // The last already-computed physics displacement may still land.
      stoppedFrames++;
      if (motionKind === 'wheel-or-track') {
        expect(current.phase).toBe(before.phase);
        expect(current.frame).toBe(before.frame);
      } else {
        expect(current.gait.doubleSupportFrames).toContain(current.frame);
      }
    }
    expect(stoppedFrames).toBeGreaterThanOrEqual(10);
    const beforeResume = halted.at(-1)!;
    await page.evaluate(() => {
      const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      const unit = battle.playerUnits.getChildren().find((child: any) => child.active);
      unit.setData('speed', unit.unitData.speed);
    });
    const resumed = (await gaitSamples(page, 20)).at(-1)![0];
    expect(resumed.x).toBeGreaterThan(beforeResume.x);
    const stride = resumed.gait.cycleDistancePixels * Math.abs(resumed.scale) / resumed.gait.referenceDisplayScale;
    const expected = (beforeResume.phase + Math.abs(resumed.x - beforeResume.x) / stride) % 1;
    const difference = Math.abs(resumed.phase.phase - expected);
    expect(Math.min(difference, 1 - difference)).toBeLessThan(1e-8);
  });
}

for (const speed of [1, 4]) {
  test('Technical setup: recycled in-range target receives no stale release and the shooter settles at ' + speed + '×', async ({ page }) => {
    await startBattle(page);
    await technicalSetup(page, { holdWaves: true });
    await page.keyboard.press(speed === 1 ? '1' : '3');
    const result = await page.evaluate(() => new Promise<any>(resolve => {
      const battle = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      const slinger = battle.unitsDatabase.find((unit: any) => unit.id === 'slinger');
      const clubman = battle.unitsDatabase.find((unit: any) => unit.id === 'clubman');
      battle.spawnUnitByData('player', slinger);
      battle.spawnUnitByData('enemy', clubman);
      const shooter = battle.playerUnits.getChildren().find((unit: any) => unit.active);
      const target = battle.enemyUnits.getChildren().find((unit: any) => unit.active);
      for (const [unit, x] of [[shooter, 400], [target, 540]]) {
        unit.setData('formationRow', 1);
        unit.body.reset(x, 500);
        unit.setData('walkPhase', { previousX: x, phase: 0 });
      }
      target.setData('speed', 0);
      const oldTargetUid = target.getData('uid'), initialShooterHP = shooter.getData('hp');
      const started = battle.simulationTime;
      let attackStart: number | null = null, replacement: any;
      let replacementUsesOldObject = false, recycledDuringWindupMs = -1, windupFrame = -1;
      const observe = () => {
        if (attackStart === null && Number.isFinite(shooter.getData('lastAttackTime'))
            && battle.simulationTime < shooter.getData('attackUntil')) {
          attackStart = shooter.getData('lastAttackTime');
          recycledDuringWindupMs = battle.simulationTime - attackStart!;
          windupFrame = Number(shooter.frame.name);
          // Keep the replacement in range: otherwise the range guard could hide a broken UID guard.
          battle.recycleUnit(target);
          battle.spawnUnitByData('enemy', clubman);
          replacement = battle.enemyUnits.getChildren().find((unit: any) => unit.active);
          replacementUsesOldObject = replacement === target;
          replacement.setData('formationRow', 1);
          replacement.body.reset(540, 500);
          replacement.setData('walkPhase', { previousX: 540, phase: 0 });
          replacement.setData('speed', 0);
        }
        if (battle.simulationTime - started >= 600) {
          battle.events.off('postupdate', observe);
          resolve({
            recycledDuringWindupMs, windupFrame, replacementUsesOldObject, oldTargetUid,
            newTargetUid: replacement?.getData('uid'), hp: replacement?.getData('hp'),
            maxHp: replacement?.getData('maxHp'), shooterHp: shooter.getData('hp'), initialShooterHP,
            activeProjectiles: battle.projectiles.countActive(true),
            elapsedSinceWindup: battle.simulationTime - shooter.getData('lastAttackTime'),
            nextAttackAfter: slinger.attackSpeed * 1000,
            frame: Number(shooter.frame.name), supportFrames: battle.gaitMetadata.units.slinger.doubleSupportFrames,
            inCombat: shooter.getData('inCombat'), velocity: shooter.body.velocity.x,
            replacementStillInRange: Math.abs(replacement.x - shooter.x) <= slinger.range,
            pending: shooter.getData('attackContactPending'),
          });
        }
      };
      battle.events.on('postupdate', observe);
    }));
    expect(result.recycledDuringWindupMs).toBeGreaterThanOrEqual(0);
    expect(result.recycledDuringWindupMs).toBeLessThan(160);
    expect(result.windupFrame).toBeGreaterThanOrEqual(8);
    expect(result.windupFrame).toBeLessThan(12);
    expect(result.replacementUsesOldObject).toBe(true);
    expect(result.newTargetUid).toBeGreaterThan(result.oldTargetUid);
    expect(result.hp).toBe(result.maxHp);
    expect(result.shooterHp).toBe(result.initialShooterHP);
    expect(result.activeProjectiles).toBe(0);
    expect(result.pending).toBeNull();
    expect(result.replacementStillInRange).toBe(true);
    expect(result.elapsedSinceWindup).toBeGreaterThanOrEqual(320);
    expect(result.elapsedSinceWindup).toBeLessThan(result.nextAttackAfter);
    expect(result.frame).toBeLessThan(8);
    expect(result.supportFrames).toContain(result.frame);
    expect(result.inCombat).toBe(true);
    expect(result.velocity).toBe(0);
  });
}
