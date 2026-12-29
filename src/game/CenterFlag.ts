import Phaser from 'phaser';
import { FLAG, LANE_CENTER, LANE_Y, type FlagState } from './battlefield';

const INK = 0x4a2a24, POLE_X = LANE_CENTER, FOOT_Y = LANE_Y - 22, HEIGHT = 178;

/** The painted banner in the middle of the front. It only shows the state, the scene owns the rule. */
export class CenterFlag {
  private readonly ring: Phaser.GameObjects.Graphics;
  private readonly banner: Phaser.GameObjects.Graphics;

  constructor(private readonly scene: Phaser.Scene) {
    this.ring = scene.add.graphics().setDepth(0);
    this.banner = scene.add.graphics().setDepth(40);
  }

  draw(state: FlagState, timeMs: number): void {
    const color = state.owner === 'player' ? 0x3fc0ae : state.owner === 'enemy' ? 0xe2503f : 0xf1dfb8;
    const calm = this.scene.registry.get('settings')?.reducedMotion === true;
    const ring = this.ring.clear();
    ring.fillStyle(color, 0.12).fillEllipse(LANE_CENTER, LANE_Y + 1, FLAG.radius * 2, 38);
    ring.lineStyle(2.5, state.owner ? color : 0xf0b84a, 0.85).strokeEllipse(LANE_CENTER, LANE_Y + 1, FLAG.radius * 2, 38);

    const g = this.banner.clear();
    g.fillStyle(INK, 0.25).fillEllipse(POLE_X, FOOT_Y + 1, 46, 9);
    for (const [dx, dy, r] of [[-11, 0, 9], [9, 1, 10], [-1, 3, 9]]) {
      g.fillStyle(INK).fillEllipse(POLE_X + dx, FOOT_Y + dy, r * 2 + 4, r * 1.3 + 4);
      g.fillStyle(0xb39a80).fillEllipse(POLE_X + dx, FOOT_Y + dy, r * 2, r * 1.3);
    }
    g.fillStyle(INK).fillRect(POLE_X - 4.5, FOOT_Y - HEIGHT, 9, HEIGHT);
    g.fillStyle(0xa56f48).fillRect(POLE_X - 2.5, FOOT_Y - HEIGHT, 5, HEIGHT - 2);
    g.fillStyle(0xd6a878).fillRect(POLE_X - 2.5, FOOT_Y - HEIGHT, 1.8, HEIGHT - 2);
    g.fillStyle(INK).fillCircle(POLE_X, FOOT_Y - HEIGHT, 8.5);
    g.fillStyle(0xf0b84a).fillCircle(POLE_X, FOOT_Y - HEIGHT, 6);
    g.fillStyle(0xffe9b0).fillCircle(POLE_X - 2, FOOT_Y - HEIGHT - 2, 2);

    // The cloth climbs with the control of the side that is taking the banner.
    const raised = state.owner || Math.abs(state.control) > 0.02 ? Math.abs(state.control) : 1;
    const top = FOOT_Y - 74 - (HEIGHT - 86) * raised, length = 88, height = 50;
    const sway = (t: number) => calm ? 3 * Math.sin(t * 5) : (2 + 5 * t) * Math.sin(t * 5 - timeMs * 0.0055);
    const cloth = (grow: number, from: number, to: number) => {
      const points: Phaser.Types.Math.Vector2Like[] = [];
      for (let i = 0; i <= 10; i++) { const t = i / 10; points.push({ x: POLE_X + 3 + t * length + grow * (t * 2 - 1), y: top + from * height - grow + sway(t) + t * 5 }); }
      if (from === 0 && to === 1) points.push({ x: POLE_X + 3 + length * 0.8 + grow, y: top + height / 2 + sway(0.8) + 2 });
      for (let i = 10; i >= 0; i--) { const t = i / 10; points.push({ x: POLE_X + 3 + t * length + grow * (t * 2 - 1), y: top + to * height + grow + sway(t) - t * 3 }); }
      return points;
    };
    const taking = state.owner ? color : state.control > 0.02 ? 0x8fd6c9 : state.control < -0.02 ? 0xeba090 : color;
    const shade = Phaser.Display.Color.IntegerToColor(taking).darken(16).color;
    g.fillStyle(INK).fillPoints(cloth(3, 0, 1), true);
    g.fillStyle(taking).fillPoints(cloth(0, 0, 1), true);
    g.fillStyle(shade, 0.75).fillPoints(cloth(0, 0.7, 0.86), true);
    const heart = sway(0.4);
    g.fillStyle(INK).fillCircle(POLE_X + 40, top + height * 0.42 + heart, 12);
    g.fillStyle(0xf0b84a).fillCircle(POLE_X + 40, top + height * 0.42 + heart, 9.5);
    g.fillStyle(0xffe9b0).fillCircle(POLE_X + 38, top + height * 0.42 + heart - 2, 4);
  }
}
