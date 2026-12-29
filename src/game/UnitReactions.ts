import Phaser from 'phaser';
import { REACTION_LAYOUT, reactionFrameAt, reactionTexture } from './unitReactionLayout';

interface Hit { uid: number; startedAt: number; }
interface Corpse { sprite: Phaser.GameObjects.Sprite; startedAt: number; reduced: boolean; x: number; push: number; }
const MAX_CORPSES = 28;
const HOLD_MS = 520;
const FADE_MS = 320;

/** Authored cosmetic poses. No physics, attack timers, HP, rewards or pooled corpse references. */
export class UnitReactions {
  private readonly hits = new Map<Phaser.Physics.Arcade.Sprite, Hit>();
  private readonly corpses: Corpse[] = [];
  private disposed = false;

  constructor(private readonly scene: Phaser.Scene) {
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
  }

  hit(unit: Phaser.Physics.Arcade.Sprite, now: number): void {
    if (this.disposed || this.reducedMotion || !unit.active) return;
    const key = reactionTexture(unit.getData('unitId'), unit.getData('side'));
    if (!this.scene.textures.exists(key)) return;
    const previous = this.hits.get(unit);
    if (previous && previous.uid === unit.getData('uid') && now - previous.startedAt < 200) return;
    this.hits.set(unit, { uid: unit.getData('uid'), startedAt: now });
  }

  /** The committed attack/contact pose always wins over a cosmetic flinch. */
  present(unit: Phaser.Physics.Arcade.Sprite, now: number, committedAttack: boolean): boolean {
    const hit = this.hits.get(unit);
    if (hit && hit.uid === unit.getData('uid') && !this.reducedMotion) {
      const frame = reactionFrameAt('hit', now - hit.startedAt);
      if (frame !== null && !committedAttack) {
        unit.setTexture(reactionTexture(unit.getData('unitId'), unit.getData('side')), frame);
        return true;
      }
      if (frame === null) this.hits.delete(unit);
    } else if (hit) this.hits.delete(unit);
    this.restoreTexture(unit);
    return false;
  }

  death(unit: Phaser.Physics.Arcade.Sprite, now: number): void {
    if (this.disposed) return;
    const key = reactionTexture(unit.getData('unitId'), unit.getData('side'));
    if (!this.scene.textures.exists(key)) return;
    while (this.corpses.length >= MAX_CORPSES) this.corpses.shift()!.sprite.destroy();
    const reduced = this.reducedMotion;
    const sprite = this.scene.add.sprite(unit.x, unit.y, key, reduced ? 11 : 4)
      .setOrigin(...REACTION_LAYOUT.anchor).setScale(unit.scaleX, unit.scaleY)
      .setFlipX(unit.flipX).setDepth(unit.depth - 0.5);
    this.corpses.push({ sprite, startedAt: now, reduced, x: unit.x, push: reduced ? 0 : unit.flipX ? 22 : -22 });
  }

  update(now: number): void {
    for (let i = this.corpses.length - 1; i >= 0; i--) {
      const corpse = this.corpses[i], elapsed = Math.max(0, now - corpse.startedAt);
      const duration = corpse.reduced ? 0 : REACTION_LAYOUT.death.count * REACTION_LAYOUT.death.frameMs;
      const hold = corpse.reduced ? 100 : HOLD_MS;
      if (elapsed >= duration + hold + FADE_MS) {
        corpse.sprite.destroy(); this.corpses.splice(i, 1);
      } else {
        corpse.sprite.setFrame(corpse.reduced ? 11 : reactionFrameAt('death', elapsed) ?? 11);
        // Thrown back while falling, then at rest.
        const slide = Math.min(1, elapsed / 260);
        corpse.sprite.x = corpse.x + corpse.push * (1 - (1 - slide) ** 2);
        corpse.sprite.setAlpha(1 - Math.max(0, elapsed - duration - hold) / FADE_MS);
      }
    }
  }

  forget(unit: Phaser.Physics.Arcade.Sprite): void {
    this.hits.delete(unit);
    this.restoreTexture(unit);
  }

  destroy(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.scene.events.off(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    for (const corpse of this.corpses) corpse.sprite.destroy();
    this.corpses.length = 0; this.hits.clear();
  }

  private restoreTexture(unit: Phaser.Physics.Arcade.Sprite): void {
    const key = unit.getData('unitId') + (unit.getData('side') === 'enemy' ? '-enemy' : '');
    if (unit.texture.key.startsWith('reaction-') && this.scene.textures.exists(key)) unit.setTexture(key, 0);
  }
  private get reducedMotion(): boolean { return this.scene.registry.get('settings')?.reducedMotion === true; }
}
