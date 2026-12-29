import { describe, it, expect, jest } from '@jest/globals';
import { EventEmitter } from 'node:events';

jest.mock('phaser', () => ({
  __esModule: true,
  default: { Scene: class {}, Math: { Clamp: (v: number, a: number, b: number) => Math.min(b, Math.max(a, v)) } },
}));
import { BattleScene } from '../scenes/BattleScene';
import { KillStreakManager } from '../utils/KillStreakManager';
import { DIFFICULTY } from '../game/combatRules';
import { calculateKillGoldBounty } from '../utils/gameHelpers';
import { defeatTip } from '../ui/battleFeedback';
import units from '../../data/units.json';

function payoutBattle() {
  const messages: string[] = [], events = new EventEmitter();
  const battle = new BattleScene() as any;
  Object.assign(battle, {
    gold: 0, goldEarned: 0, simulationTime: 0,
    scene: { get: () => ({ events, add: battle.add }) }, registry: { get: () => ({ reducedMotion: true }) },
    cameras: { main: { centerX: 640 } }, tweens: { add: jest.fn() },
    time: { delayedCall: jest.fn() }, soundEffects: { playGoldCollect: jest.fn() },
    goldFeedback: { showGoldGain: jest.fn() }, showGoldParticles: jest.fn(),
    add: { text: (_x: number, _y: number, text: string) => {
      messages.push(text);
      const label = { active: true, setOrigin: () => label, destroy: () => { label.active = false; } };
      return label;
    } },
  });
  battle.killStreakManager = new KillStreakManager(battle);
  return { battle, messages, events };
}

describe('Exact paid streak feedback', () => {
  it.each(['easy', 'medium', 'hard'] as const)('preserves every calibrated unit bounty on %s through the real award path', difficulty => {
    for (const unit of units) {
      const { battle, messages, events } = payoutBattle();
      battle.difficulty = difficulty;
      const updated: number[] = []; events.on('updateGold', gold => updated.push(gold));
      const share = DIFFICULTY[difficulty].bounty;
      const base = Math.round(calculateKillGoldBounty(unit.goldCost) * share);
      let expectedTotal = 0;
      for (let streak = 1; streak <= 10; streak++) {
        const multiplier = streak >= 10 ? 2 : streak >= 5 ? 1.5 : streak >= 3 ? 1.2 : 1;
        // This is the previously calibrated formula; changing it would change the balance.
        const expectedBonus = Math.round(Math.floor(base * (multiplier - 1)) * share);
        const beforeMessages = messages.length;
        battle.simulationTime += 1000;
        battle.awardEnemyKill({ x: 600, y: 500, getData: () => unit.goldCost });
        expectedTotal += base + expectedBonus;
        expect(battle.gold).toBe(expectedTotal);
        expect(battle.goldEarned).toBe(expectedTotal);
        expect(updated.at(-1)).toBe(expectedTotal);
        if (expectedBonus > 0) expect(messages.at(-1)).toBe(`${streak}er-Serie  ·  +${expectedBonus} Gold`);
        else expect(messages).toHaveLength(beforeMessages);
      }
      expect(battle.killStreakManager.bestStreak).toBe(10);
      battle.simulationTime += 5001;
      const beforeMessages = messages.length;
      battle.awardEnemyKill({ x: 600, y: 500, getData: () => unit.goldCost });
      expect(battle.gold).toBe(expectedTotal + base);
      expect(messages).toHaveLength(beforeMessages);
      battle.killStreakManager.reset();
      expect(battle.killStreakManager.bestStreak).toBe(0);
    }
  });
});

describe('Advice from real battle state', () => {
  it('teaches recruitment only when none succeeded, including tower-only kills', () => {
    expect(defeatTip({ recruitedUnits: 0, goldRemaining: 5000, recentBlockedRecruitments: 4 })).toContain('Rekrutiere früh');
    expect(defeatTip({ recruitedUnits: 1 })).toContain('Fernkämpfer');
  });
  it('addresses a congested late front before a large unused gold reserve', () => {
    expect(defeatTip({ recruitedUnits: 271, recentBlockedRecruitments: 8, goldRemaining: 11100,
      cheapestUnitCost: 340, enemyFortress: 0.2 })).toContain('blockiertem Ausgang');
  });
  it('distinguishes unused money from a nearly defeated fortress', () => {
    expect(defeatTip({ recruitedUnits: 20, goldRemaining: 300, cheapestUnitCost: 50, enemyFortress: 0.1 })).toContain('übriges Gold');
    expect(defeatTip({ recruitedUnits: 20, goldRemaining: 20, cheapestUnitCost: 50, enemyFortress: 0.1 })).toContain('angeschlagenen Festung');
  });
  it('keeps repeated army-cap rejection distinct from blocked exits without charging', () => {
    const { battle, events } = payoutBattle();
    const failed: string[] = []; events.on('commandFailed', message => failed.push(message));
    battle.gold = 500;
    battle.playerUnits = { countActive: () => 24, get: jest.fn() };
    battle.findFormationSpawn = jest.fn();
    for (let attempt = 0; attempt < 4; attempt++) {
      expect(battle.spawnUnitByData('player', units[0])).toBe(false);
    }
    expect(failed).toEqual(Array(4).fill('Armee voll (24): Türme und Fähigkeiten können die Front stärken.'));
    expect(battle.gold).toBe(500);
    expect(battle.recruitedUnits).toBe(0);
    expect(battle.recruitBlocks).toEqual([]);
    expect(battle.findFormationSpawn).not.toHaveBeenCalled();
    expect(battle.playerUnits.get).not.toHaveBeenCalled();
  });
  it('records rejected recruitment without charging and forgets old congestion for result advice', () => {
    const { battle, events } = payoutBattle();
    const failed: string[] = []; events.on('commandFailed', message => failed.push(message));
    battle.gold = 500; battle.currentEpochIndex = 0;
    battle.playerUnits = { countActive: () => 3, get: jest.fn() };
    battle.findFormationSpawn = () => null; // Deliberate collision fixture: no slot is free.
    for (let attempt = 0; attempt < 3; attempt++) {
      battle.simulationTime = attempt * 1000;
      expect(battle.spawnUnitByData('player', units[0])).toBe(false);
    }
    expect(battle.gold).toBe(500);
    expect(battle.recruitedUnits).toBe(0);
    expect(battle.playerUnits.get).not.toHaveBeenCalled();
    expect(failed[2]).toContain('Front entlasten');
    battle.simulationTime = 48001;
    battle.spawnUnitByData('player', units[0]);
    expect(battle.recruitBlocks).toEqual([48001]);
    expect(failed.at(-1)).toBe('Ausgang belegt: warte einen Moment.');
  });
});
