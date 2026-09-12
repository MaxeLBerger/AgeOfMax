export type UnitSide = 'player' | 'enemy';

/** Body extents in world pixels at the game's authored display scale, excluding weapons. */
export interface UnitBodyProfile {
  readonly front: number;
  readonly rear: number;
  readonly height: number;
}

// Maximum evaluated body vertices across 16 poses and both factions, rounded outward
// with a 1px margin. See art/qa/melee-body-fix-20260912/body-projection.json.
// Height retains the existing ground-lane collision band; width follows the artwork.
export const UNIT_BODIES: Readonly<Record<string, UnitBodyProfile>> = {
  'archer': { rear: 12, front: 19, height: 44 },
  'ballista': { rear: 37, front: 33, height: 44 },
  'cannon': { rear: 31, front: 18, height: 44 },
  'cavalry': { rear: 36, front: 38, height: 44 },
  'clubman': { rear: 12, front: 20, height: 44 },
  'dino-rider': { rear: 55, front: 43, height: 44 },
  'duelist': { rear: 13, front: 21, height: 44 },
  'grenadier': { rear: 13, front: 19, height: 44 },
  'knight': { rear: 35, front: 38, height: 44 },
  'laser-soldier': { rear: 14, front: 21, height: 44 },
  'mech': { rear: 26, front: 29, height: 44 },
  'musketeer': { rear: 14, front: 20, height: 44 },
  'plasma-trooper': { rear: 13, front: 20, height: 44 },
  'rifleman': { rear: 13, front: 20, height: 44 },
  'slinger': { rear: 12, front: 19, height: 44 },
  'sniper': { rear: 14, front: 19, height: 44 },
  'spearman': { rear: 12, front: 19, height: 44 },
  'super-heavy': { rear: 27, front: 27, height: 44 },
  'swordsman': { rear: 13, front: 20, height: 44 },
  'tank': { rear: 45, front: 39, height: 44 },
};

const fallback: UnitBodyProfile = { front: 14, rear: 14, height: 44 };
export const BODY_CLEARANCE = 2;
export const FORMATION_CLEARANCE = 4;

export function unitBody(id: string): UnitBodyProfile {
  return UNIT_BODIES[id] ?? fallback;
}

export function bodyExtents(id: string, side: UnitSide): { left: number; right: number } {
  const body = unitBody(id);
  return side === 'player' ? { left: body.rear, right: body.front } : { left: body.front, right: body.rear };
}

/** Minimum anchor separation for this actual left/right ordering, including mirrored bodies. */
export function bodySeparation(firstId: string, firstSide: UnitSide, firstX: number,
  secondId: string, secondSide: UnitSide, secondX: number): number {
  const first = bodyExtents(firstId, firstSide), second = bodyExtents(secondId, secondSide);
  return firstX <= secondX ? first.right + second.left : first.left + second.right;
}

/** Both sizes matter: a short weapon must still reach the surface of a large opponent. */
export function meleeReach(firstId: string, firstSide: UnitSide, firstX: number,
  secondId: string, secondSide: UnitSide, secondX: number, oldAnchorRange: number): number {
  return bodySeparation(firstId, firstSide, firstX, secondId, secondSide, secondX)
    + Math.max(34, oldAnchorRange) - 28;
}

/** Ordered column spacing: follower's nose plus leader's rear, on either faction. */
export function followingDistance(followerId: string, leaderId: string): number {
  return unitBody(followerId).front + unitBody(leaderId).rear + FORMATION_CLEARANCE;
}
