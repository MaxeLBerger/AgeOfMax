import { describe, it, expect } from '@jest/globals';
import units from '../../data/units.json';
import { UNIT_BODIES, BODY_CLEARANCE, bodyExtents, bodySeparation, meleeReach } from '../game/unitBody';

describe('Measured unit body geometry', () => {
  it('covers the complete roster with positive asymmetric body extents', () => {
    expect(Object.keys(UNIT_BODIES).sort()).toEqual(units.map(unit => unit.id).sort());
    for (const body of Object.values(UNIT_BODIES)) {
      expect(body.front).toBeGreaterThan(0); expect(body.rear).toBeGreaterThan(0);
    }
    expect(UNIT_BODIES['dino-rider']).toMatchObject({ front: 43, rear: 55 });
    expect(UNIT_BODIES.knight).toMatchObject({ front: 38, rear: 35 });
    expect(UNIT_BODIES.cavalry).toMatchObject({ front: 38, rear: 36 });
    expect(UNIT_BODIES['super-heavy']).toMatchObject({ front: 27, rear: 27 });
  });

  it('mirrors the collider offset and preserves pair separation when factions swap', () => {
    expect(bodyExtents('dino-rider', 'player')).toEqual({ left: 55, right: 43 });
    expect(bodyExtents('dino-rider', 'enemy')).toEqual({ left: 43, right: 55 });
    for (const first of units) for (const second of units) {
      const gap = bodySeparation(first.id, 'player', 0, second.id, 'enemy', 100);
      expect(gap).toBe(bodySeparation(first.id, 'enemy', 100, second.id, 'player', 0));
      // Every melee attacker can reach across a legal collision contact, even across outer rows.
      if (first.type === 'melee') {
        expect(meleeReach(first.id, 'player', 0, second.id, 'enemy', 100, first.range))
          .toBeGreaterThan(Math.hypot(gap + BODY_CLEARANCE, 14));
      }
    }
  });

  it('keeps the existing difference between short and spear reach beyond the body', () => {
    const short = meleeReach('clubman', 'player', 0, 'dino-rider', 'enemy', 100, 34);
    const long = meleeReach('clubman', 'player', 0, 'dino-rider', 'enemy', 100, 54);
    expect(short).toBe(69); expect(long - short).toBe(20);
  });
});
