import Phaser from 'phaser';
import { LANE_CENTER, LANE_WIDTH, VIEW_LEFT, VIEW_RIGHT, type FrontState } from '../game/battlefield';
import { UI } from './theme';

const TEAL = 0x3fc0ae, RED = 0xec6a50, GOLD = 0xf0b84a, INK = 0x241418;

/** The whole front in one bar: both fortresses, every troop, the banner and the visible part. */
export class FrontOverview {
  private readonly graphics: Phaser.GameObjects.Graphics;
  private readonly bounds: Phaser.Geom.Rectangle;
  private dragging = false;

  constructor(scene: Phaser.Scene, x: number, y: number, width: number, height: number, lookAt: (worldX: number) => void) {
    this.bounds = new Phaser.Geom.Rectangle(x, y, width, height);
    const back = scene.add.graphics();
    back.fillStyle(INK, 0.94).fillRoundedRect(x, y, width, height, 7).lineStyle(2, GOLD, 0.9).strokeRoundedRect(x, y, width, height, 7);
    this.graphics = scene.add.graphics();
    const zone = scene.add.zone(x, y, width, height).setOrigin(0).setInteractive({ useHandCursor: true }).setName('front-overview');
    const look = (pointer: Phaser.Input.Pointer) => lookAt(VIEW_LEFT + (pointer.x - x - 8) / (width - 16) * (VIEW_RIGHT - VIEW_LEFT));
    zone.on('pointerdown', (pointer: Phaser.Input.Pointer) => { this.dragging = true; look(pointer); });
    scene.input.on('pointermove', (pointer: Phaser.Input.Pointer) => { if (this.dragging && pointer.isDown) look(pointer); else this.dragging = false; });
    scene.input.on('pointerup', () => { this.dragging = false; });
  }

  update(state: FrontState): void {
    const g = this.graphics.clear(), { y, height } = this.bounds, middle = y + height / 2;
    g.lineStyle(2, UI.line, 0.9).lineBetween(this.at(0), middle, this.at(LANE_WIDTH), middle);
    for (const [x, color] of [[60, TEAL], [LANE_WIDTH - 60, RED]]) {
      const cx = this.at(x);
      g.fillStyle(color).fillRect(cx - 8, middle - 5, 16, 11);
      for (const dx of [-8, -2, 4]) g.fillRect(cx + dx, middle - 9, 4, 5);
    }
    const flag = this.at(LANE_CENTER), owner = state.flag.owner;
    g.fillStyle(0xfbeed2).fillRect(flag - 1, y + 5, 2, height - 10);
    g.fillStyle(owner === 'player' ? TEAL : owner === 'enemy' ? RED : 0xf1dfb8).fillTriangle(flag + 1, y + 5, flag + 12, y + 9, flag + 1, y + 13);
    for (const [list, color] of [[state.enemy, RED], [state.player, TEAL]] as const)
      for (const x of list) g.fillStyle(INK).fillCircle(this.at(x), middle, 5).fillStyle(color).fillCircle(this.at(x), middle, 3.8);
    const left = this.at(state.left), right = this.at(state.right);
    g.fillStyle(0xffffff, 0.07).fillRoundedRect(left, y + 2, right - left, height - 4, 5);
    g.lineStyle(2, 0xfff3d2, 0.95).strokeRoundedRect(left, y + 2, right - left, height - 4, 5);
  }

  private at(worldX: number): number {
    return this.bounds.x + 8 + (worldX - VIEW_LEFT) / (VIEW_RIGHT - VIEW_LEFT) * (this.bounds.width - 16);
  }
}
