import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test, expect, startBattle, technicalSetup } from './game-fixture';

for (const speed of [1, 4]) test('Besieged fortress retains three paid, physical defender exits at ' + speed + 'x', async ({ page }) => {
  await startBattle(page);
  await page.keyboard.press(speed === 1 ? '1' : '3');
  const records: any[] = [];
  for (const side of ['player', 'enemy'] as const) {
    await technicalSetup(page, { gold: 1000, holdWaves: true, clearUnits: true });
    const result = await page.evaluate(side => new Promise<any>(resolve => {
      const b = window.__AGE_OF_MAX__.scene.getScene('BattleScene');
      b.setPaused(false);
      b.phaseEndsAt = b.simulationTime + 60000;
      const definition = b.unitsDatabase.find((unit: any) => unit.id === 'dino-rider');
      const attackerSide = side === 'player' ? 'enemy' : 'player';
      if (!b.spawnUnitByData(attackerSide, definition)) throw new Error('Could not create the technical siege fixture.');
      const attackers = attackerSide === 'player' ? b.playerUnits : b.enemyUnits;
      const attacker = attackers.getChildren().find((unit: any) => unit.active);
      // Reproduce the measured bug: a normally attacking mount at the opposite wall.
      attacker.setData('formationRow', 1);
      attacker.body.reset(side === 'player' ? 193 : 1087, 500);
      attacker.setData('walkPhase', { previousX: attacker.x, phase: 0 });
      const initialAttackerX = attacker.x, initialAttackerHp = attacker.getData('hp');
      const goldBefore = b.gold;
      const buys = [0, 1, 2, 3].map(() => b.spawnUnitByData(side, definition));
      const defenders = (side === 'player' ? b.playerUnits : b.enemyUnits).getChildren().filter((unit: any) => unit.active);
      const initialDefenderHp = defenders.map((unit: any) => unit.getData('hp'));
      const data: any = { side, buys, goldBefore, goldAfter: b.gold, normalUnitPrice: definition.goldCost,
        defenderCount: defenders.length, rows: defenders.map((unit: any) => unit.getData('formationRow')),
        startPositions: defenders.map((unit: any) => unit.x), attackerStartX: initialAttackerX,
        attackerAfterRecruitX: attacker.x, queuedOrders: b.spawnQueue.length,
        minColliderGap: Infinity, minBodyLeft: Infinity, maxBodyRight: -Infinity, samples: 0 };
      const start = b.simulationTime;
      const observe = () => {
        for (const unit of defenders) {
          data.minBodyLeft = Math.min(data.minBodyLeft, unit.body.left);
          data.maxBodyRight = Math.max(data.maxBodyRight, unit.body.right);
          data.minColliderGap = Math.min(data.minColliderGap,
            side === 'player' ? attacker.body.left - unit.body.right : unit.body.left - attacker.body.right);
        }
        data.samples++;
        if (b.simulationTime - start < 800) return;
        b.events.off('postupdate', observe);
        data.attackerDamage = initialAttackerHp - attacker.getData('hp');
        data.defenderDamage = defenders.map((unit: any, index: number) => initialDefenderHp[index] - unit.getData('hp'));
        data.finalPositions = defenders.map((unit: any) => unit.x);
        data.simulationMs = b.simulationTime - start;
        b.setPaused(true);
        resolve(data);
      };
      b.events.on('postupdate', observe);
    }), side);
    expect(result.buys).toEqual([true, true, true, false]);
    expect(result.defenderCount).toBe(3);
    expect([...new Set(result.rows)].sort()).toEqual([0, 1, 2]);
    expect(result.goldBefore - result.goldAfter).toBe(side === 'player' ? 3 * result.normalUnitPrice : 0);
    expect(result.queuedOrders).toBe(0);
    expect(result.attackerAfterRecruitX).toBe(result.attackerStartX);
    expect(result.startPositions.every((x: number) => side === 'player' ? x < 130 : x > 1150)).toBe(true);
    expect(result.minColliderGap).toBeGreaterThanOrEqual(-0.001);
    expect(result.minBodyLeft).toBeGreaterThanOrEqual(0);
    expect(result.maxBodyRight).toBeLessThanOrEqual(1280);
    expect(result.attackerDamage).toBeGreaterThan(0);
    expect(Math.max(...result.defenderDamage)).toBeGreaterThan(0);
    const imagePath = process.env.QA_CAPTURE_EVIDENCE === '1'
      ? resolve('art/qa/fortress-spawn-fix-20260912/visible', side + '-' + speed + 'x.png')
      : test.info().outputPath(side + '-' + speed + 'x.png');
    if (process.env.QA_CAPTURE_EVIDENCE === '1') mkdirSync(resolve('art/qa/fortress-spawn-fix-20260912/visible'), { recursive: true });
    // Capture the real battle without the pause shade hiding the reserve positions.
    await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').setPaused(false));
    await page.screenshot({ path: imagePath });
    await page.evaluate(() => window.__AGE_OF_MAX__.scene.getScene('BattleScene').setPaused(true));
    records.push(result);
  }
  expect(records[0].startPositions.map((x: number, index: number) => x + records[1].startPositions[index])).toEqual([1280, 1280, 1280]);
  const reportPath = process.env.QA_CAPTURE_EVIDENCE === '1'
    ? resolve('art/qa/fortress-spawn-fix-20260912/visible', 'browser-' + speed + 'x.json')
    : test.info().outputPath('browser-' + speed + 'x.json');
  writeFileSync(reportPath, JSON.stringify({ setup: 'Technical siege positions and starting gold; normal HP, damage, paid recruitment, real browser physics and time thereafter.', speed, records }, null, 2));
});
