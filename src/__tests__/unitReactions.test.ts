import units from '../../data/units.json';
import { REACTION_LAYOUT, parseReactionMetadata, reactionFrameAt } from '../game/unitReactionLayout';

function metadata() {
  return { ...REACTION_LAYOUT, anchor: [...REACTION_LAYOUT.anchor],
    hit: { ...REACTION_LAYOUT.hit }, death: { ...REACTION_LAYOUT.death },
    units: Object.fromEntries(units.map(unit => [unit.id, Object.fromEntries(['player', 'enemy'].map(side => [side, {
      file: 'reactions' + (side === 'enemy' ? '-enemy' : '') + '/' + unit.id + '.png',
      sourceSha256: 'a'.repeat(64), sha256: 'b'.repeat(64),
    }]))])),
  };
}
test('Reaction metadata covers exactly the current roster and both distinct faction exports', () => {
  const result = parseReactionMetadata(metadata());
  expect(Object.keys(result.units).sort()).toEqual(units.map(unit => unit.id).sort());
  expect(result.units.knight.enemy.file).toBe('reactions-enemy/knight.png');
  expect(Object.isFrozen(result.units)).toBe(true);
});
test('Wrong faction images, missing types and incomplete source proofs are rejected', () => {
  const swapped = metadata(); swapped.units.knight.enemy.file = swapped.units.knight.player.file;
  expect(() => parseReactionMetadata(swapped)).toThrow();
  const missing = metadata(); delete missing.units.mech;
  expect(() => parseReactionMetadata(missing)).toThrow();
  const source = metadata(); source.units.tank.player.sourceSha256 = '';
  expect(() => parseReactionMetadata(source)).toThrow();
});
test('A clip cannot silently change its timing or anchor under the runtime', () => {
  const timing = metadata(); Object.assign(timing.death, { frameMs: 40 });
  expect(() => parseReactionMetadata(timing)).toThrow();
  const anchor = metadata(); anchor.anchor[1] = 0.5;
  expect(() => parseReactionMetadata(anchor)).toThrow();
});
test('Hit and death frames have bounded, non-looping simulation-time intervals', () => {
  expect([0, 39, 40, 159, 160].map(time => reactionFrameAt('hit', time))).toEqual([0, 0, 1, 3, null]);
  expect([0, 79, 80, 639, 640].map(time => reactionFrameAt('death', time))).toEqual([4, 4, 5, 11, null]);
  for (const value of [-1, NaN, Infinity]) expect(reactionFrameAt('death', value)).toBeNull();
});
