import unitDefinitions from '../../data/units.json';

export const REACTION_LAYOUT = Object.freeze({
  version: 1, frameWidth: 256, frameHeight: 256, frameCount: 12,
  anchor: Object.freeze([0.5, 0.92] as const),
  hit: Object.freeze({ start: 0, count: 4, frameMs: 40 }),
  death: Object.freeze({ start: 4, count: 8, frameMs: 80 }),
});
export type ReactionKind = 'hit' | 'death';
export interface ReactionAsset { readonly file: string; readonly sourceSha256: string; readonly sha256: string; }
export interface ReactionMetadata {
  readonly units: Readonly<Record<string, { readonly player: ReactionAsset; readonly enemy: ReactionAsset }>>;
}
function record(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid reaction metadata object.');
  return value as Record<string, unknown>;
}
export function parseReactionMetadata(value: unknown): ReactionMetadata {
  const data = record(value);
  for (const key of ['version', 'frameWidth', 'frameHeight', 'frameCount'] as const)
    if (data[key] !== REACTION_LAYOUT[key]) throw new Error('Invalid reaction metadata: ' + key);
  if (!Array.isArray(data.anchor) || data.anchor.length !== 2 || data.anchor[0] !== 0.5 || data.anchor[1] !== 0.92)
    throw new Error('Invalid reaction anchor.');
  for (const kind of ['hit', 'death'] as const) {
    const clip = record(data[kind]);
    for (const field of ['start', 'count', 'frameMs'] as const)
      if (clip[field] !== REACTION_LAYOUT[kind][field]) throw new Error('Invalid reaction clip: ' + kind + '.' + field);
  }
  const catalog = record(data.units), ids = unitDefinitions.map(unit => unit.id);
  if (Object.keys(catalog).length !== ids.length || ids.some(id => !Object.prototype.hasOwnProperty.call(catalog, id)))
    throw new Error('Reaction metadata must contain every unit type exactly once.');
  const units: Record<string, { player: ReactionAsset; enemy: ReactionAsset }> = {};
  for (const id of ids) {
    const pair = record(catalog[id]), assets: Partial<Record<'player' | 'enemy', ReactionAsset>> = {};
    for (const side of ['player', 'enemy'] as const) {
      const item = record(pair[side]), expected = 'reactions' + (side === 'enemy' ? '-enemy' : '') + '/' + id + '.png';
      if (item.file !== expected || ![item.sha256, item.sourceSha256].every(hash => typeof hash === 'string' && /^[0-9a-f]{64}$/i.test(hash)))
        throw new Error('Invalid reaction source or faction asset: ' + id + '/' + side);
      assets[side] = Object.freeze({ file: expected, sha256: item.sha256 as string, sourceSha256: item.sourceSha256 as string });
    }
    units[id] = Object.freeze({ player: assets.player!, enemy: assets.enemy! });
  }
  return Object.freeze({ units: Object.freeze(units) });
}
export function reactionTexture(id: string, side: 'player' | 'enemy'): string {
  return 'reaction-' + id + (side === 'enemy' ? '-enemy' : '');
}
export function reactionFrameAt(kind: ReactionKind, elapsedMs: number): number | null {
  const clip = REACTION_LAYOUT[kind];
  if (!Number.isFinite(elapsedMs) || elapsedMs < 0 || elapsedMs >= clip.count * clip.frameMs) return null;
  return clip.start + Math.floor(elapsedMs / clip.frameMs);
}
