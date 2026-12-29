import Phaser from 'phaser';
import type { BattleCamera } from './BattleCamera';
import { LANE_WIDTH, SCREEN_HEIGHT, SCREEN_WIDTH, VIEW_LEFT } from './battlefield';

/** Colours of the painted edges, so nothing ends abruptly when the camera moves out. */
const EDGE: Record<string, { sky: number; ground: number }> = {
  stone: { sky: 0x93bdb8, ground: 0x5c692f }, castle: { sky: 0x86b8d4, ground: 0x3e592f },
  renaissance: { sky: 0x9ac3d8, ground: 0x4c592b }, modern: { sky: 0x7db3d4, ground: 0x3e522f },
  future: { sky: 0x7c8fd0, ground: 0x334949 },
};
/** Image row of the far horizon, and the world height it belongs to. */
const HORIZON = 0.478, HORIZON_Y = 344;
const NEAR_SCALE = 0.8;

/** Distant scenery that glides slowly, the long painted lane in front of it, and a soft vignette. */
export class BattleBackdrop {
  readonly far: Phaser.GameObjects.Image;
  private readonly near: Phaser.GameObjects.Image;
  private readonly ground: Phaser.GameObjects.Rectangle;
  private readonly vignette: Phaser.GameObjects.Image;
  private readonly fading: Phaser.GameObjects.Image[] = [];

  constructor(private readonly scene: Phaser.Scene, private readonly farKey: (epoch: string) => string, epoch: string) {
    this.far = scene.add.image(0, 0, farKey(epoch)).setOrigin(0).setDepth(-100);
    this.near = this.lane(epoch, -98);
    this.ground = scene.add.rectangle(VIEW_LEFT - 200, SCREEN_HEIGHT - 2, LANE_WIDTH + 600, 900, 0).setOrigin(0).setDepth(-96);
    this.vignette = scene.add.image(0, 0, 'battle-vignette').setDepth(-90).setAlpha(0.3).setOrigin(0.5);
    this.colour(epoch);
  }

  change(epoch: string, durationMs: number): void {
    const key = this.farKey(epoch);
    if (this.far.texture.key === key) return;
    const oldFar = this.scene.add.image(0, 0, this.far.texture.key).setOrigin(0).setDepth(-99);
    const oldNear = this.scene.add.image(this.near.x, this.near.y, this.near.texture.key).setOrigin(0, 1).setScale(NEAR_SCALE).setDepth(-97);
    this.fading.push(oldFar);
    this.far.setTexture(key); this.near.setTexture(`lane-${epoch}`); this.colour(epoch);
    this.scene.tweens.add({ targets: [oldFar, oldNear], alpha: 0, duration: durationMs, onComplete: () => {
      this.fading.splice(this.fading.indexOf(oldFar), 1); oldFar.destroy(); oldNear.destroy();
    } });
  }

  update(view: BattleCamera): void {
    const { zoom, left, top } = view;
    // Farther away than the lane: it grows and glides only a little. Eight pixels of slack hide the camera shake.
    const width = SCREEN_WIDTH * (1.06 + 0.12 * zoom) + 16, height = width * 9 / 16;
    const x = left - (8 + (width - 16 - SCREEN_WIDTH) * view.progress) / zoom;
    const y = HORIZON_Y - HORIZON * height / zoom;
    for (const image of [this.far, ...this.fading]) image.setPosition(x, y).setDisplaySize(width / zoom, height / zoom);
    this.vignette.setPosition(view.centerX, top + SCREEN_HEIGHT / 2 / zoom).setDisplaySize((SCREEN_WIDTH + 24) / zoom, (SCREEN_HEIGHT + 24) / zoom);
  }

  private lane(epoch: string, depth: number): Phaser.GameObjects.Image {
    return this.scene.add.image(VIEW_LEFT, SCREEN_HEIGHT, `lane-${epoch}`).setOrigin(0, 1).setScale(NEAR_SCALE).setDepth(depth);
  }
  private colour(epoch: string): void {
    const edge = EDGE[epoch] ?? EDGE.stone;
    this.scene.cameras.main.setBackgroundColor(edge.sky); this.ground.setFillStyle(edge.ground);
  }
}
