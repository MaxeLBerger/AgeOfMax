import Phaser from 'phaser';
import { LANE_Y, SCREEN_HEIGHT, SCREEN_WIDTH, VIEW_LEFT, VIEW_RIGHT } from './battlefield';

export const MIN_ZOOM = SCREEN_WIDTH / (VIEW_RIGHT - VIEW_LEFT);
export const DEFAULT_ZOOM = 1.18;
export const MAX_ZOOM = 2;
/** After the last camera input the picture stays put this long before it follows the front again. */
const HOLD_MS = 8000;
const DRAG_START = 7;

/** Stepless zoom and scrolling along the front. The ground always rests above the command bar. */
export class BattleCamera {
  zoom = DEFAULT_ZOOM;
  centerX = 0;
  /** Set while building or while a tower menu is open: the picture must not move under the pointer. */
  pinned = false;
  private targetZoom = DEFAULT_ZOOM;
  private targetX = 0;
  private holdMs = 0;
  private drag?: { id: number; x: number; center: number; moved: boolean };
  private pinch?: number;

  constructor(private readonly scene: Phaser.Scene, private readonly front: (viewWidth: number) => number, private readonly onManual: () => void) {
    this.centerX = this.targetX = this.clampX(front(SCREEN_WIDTH / DEFAULT_ZOOM), DEFAULT_ZOOM);
    if (scene.input.pointer2 === undefined) scene.input.addPointer(1);
    const down = (pointer: Phaser.Input.Pointer) => { this.drag = { id: pointer.id, x: pointer.x, center: this.centerX, moved: false }; };
    const wheel = (pointer: Phaser.Input.Pointer, _over: unknown, dx: number, dy: number) => {
      if (Math.abs(dx) > Math.abs(dy)) this.scrollBy(dx);
      else this.zoomBy(Math.exp(-dy * 0.0012), pointer.x);
    };
    scene.input.on('pointerdown', down); scene.input.on('wheel', wheel);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => { scene.input.off('pointerdown', down); scene.input.off('wheel', wheel); });
    this.apply();
  }

  get left(): number { return this.centerX - SCREEN_WIDTH / 2 / this.zoom; }
  get right(): number { return this.centerX + SCREEN_WIDTH / 2 / this.zoom; }
  get top(): number { return LANE_Y - this.groundLine(this.zoom) / this.zoom; }
  get following(): boolean { return this.holdMs <= 0 && !this.drag?.moved; }
  /** 0 at the own fortress, 1 at the enemy fortress; drives the slower movement of the distant scenery. */
  get progress(): number {
    const room = VIEW_RIGHT - VIEW_LEFT - (this.right - this.left);
    return room < 1 ? 0.5 : Phaser.Math.Clamp((this.left - VIEW_LEFT) / room, 0, 1);
  }

  toScreen(x: number, y: number): { x: number; y: number } { return { x: (x - this.left) * this.zoom, y: (y - this.top) * this.zoom }; }
  toWorld(x: number, y: number): { x: number; y: number } { return { x: this.left + x / this.zoom, y: this.top + y / this.zoom }; }

  /** factor > 1 moves closer. The world point under the pointer keeps its place. */
  zoomBy(factor: number, screenX = SCREEN_WIDTH / 2): void {
    this.manual();
    const next = Phaser.Math.Clamp(this.targetZoom * factor, MIN_ZOOM, MAX_ZOOM);
    const offset = screenX - SCREEN_WIDTH / 2;
    this.targetX = this.clampX(this.targetX + offset / this.targetZoom - offset / next, next);
    this.targetZoom = next;
  }
  scrollBy(screenPixels: number): void {
    this.manual();
    this.targetX = this.clampX(this.targetX + screenPixels / this.targetZoom, this.targetZoom);
  }
  lookAt(worldX: number): void {
    this.manual();
    this.targetX = this.clampX(worldX, this.targetZoom);
  }
  /** Switches between the whole front and the normal distance. */
  toggleOverview(): void {
    this.manual();
    this.targetZoom = this.targetZoom > MIN_ZOOM * 1.05 ? MIN_ZOOM : DEFAULT_ZOOM;
    if (this.targetZoom !== MIN_ZOOM) this.targetX = this.front(SCREEN_WIDTH / this.targetZoom);
    this.targetX = this.clampX(this.targetX, this.targetZoom);
  }
  /** Back to the normal distance, following the front again. */
  follow(): void { this.holdMs = 0; this.drag = undefined; this.targetZoom = DEFAULT_ZOOM; }
  /** Building needs the own fortress in the picture at once: the next click must land where the player looks. */
  showHome(): void {
    this.targetZoom = Math.max(this.targetZoom, 0.8);
    this.targetX = this.clampX(VIEW_LEFT, this.targetZoom);
    this.drag = undefined;
    this.zoom = this.targetZoom; this.centerX = this.targetX;
    this.apply();
  }

  /** Real milliseconds: the camera answers at the same pace at every game speed. */
  update(realMs: number, speed = 1): void {
    this.readPointers();
    const seconds = Math.min(0.1, Math.max(0, realMs) / 1000);
    if (this.pinned) this.holdMs = 0;
    else if (this.holdMs > 0) this.holdMs -= realMs;
    else if (!this.drag?.moved) this.targetX = this.clampX(this.front(SCREEN_WIDTH / this.targetZoom), this.targetZoom);
    const rate = this.holdMs > 0 || this.drag?.moved ? 14 : 1.8 * Math.sqrt(speed);
    this.zoom += (this.targetZoom - this.zoom) * (1 - Math.exp(-12 * seconds));
    if (Math.abs(this.zoom - this.targetZoom) < 0.0005) this.zoom = this.targetZoom;
    this.centerX = this.clampX(this.centerX + (this.targetX - this.centerX) * (1 - Math.exp(-rate * seconds)), this.zoom);
    this.apply();
  }

  /** A short jolt for a heavy impact inside the picture; never with reduced motion. */
  shake(worldX: number, pixels: number, durationMs = 130): void {
    if (this.scene.registry.get('settings')?.reducedMotion || worldX < this.left - 60 || worldX > this.right + 60) return;
    this.scene.cameras.main.shake(durationMs, pixels / SCREEN_WIDTH);
  }

  private manual(): void { this.holdMs = HOLD_MS; this.onManual(); }

  private readPointers(): void {
    const { pointer1, pointer2 } = this.scene.input;
    if (pointer1?.isDown && pointer2?.isDown) {
      const distance = Math.max(20, Phaser.Math.Distance.Between(pointer1.x, pointer1.y, pointer2.x, pointer2.y));
      if (this.pinch) this.zoomBy(distance / this.pinch, (pointer1.x + pointer2.x) / 2);
      this.pinch = distance; this.drag = undefined;
      return;
    }
    this.pinch = undefined;
    if (!this.drag) return;
    const pointer = this.scene.input.manager.pointers.find(item => item.id === this.drag!.id);
    if (!pointer?.isDown) { this.drag = undefined; return; }
    const moved = this.drag.x - pointer.x;
    if (!this.drag.moved && Math.abs(moved) < DRAG_START) return;
    if (!this.drag.moved) { this.drag.moved = true; this.drag.x = pointer.x; this.drag.center = this.centerX; this.manual(); return; }
    this.holdMs = HOLD_MS;
    this.targetX = this.clampX(this.drag.center + moved / this.zoom, this.zoom);
  }

  private clampX(x: number, zoom: number): number {
    const half = SCREEN_WIDTH / 2 / zoom;
    return Phaser.Math.Clamp(x, VIEW_LEFT + half, Math.max(VIEW_LEFT + half, VIEW_RIGHT - half));
  }
  /** Screen height of the marching ground: just above the command bar, a little higher in the overview. */
  private groundLine(zoom: number): number { return 522 + 34 * Phaser.Math.Clamp((zoom - MIN_ZOOM) / (1.1 - MIN_ZOOM), 0, 1); }

  private apply(): void {
    const camera = this.scene.cameras.main;
    camera.setZoom(this.zoom);
    camera.setScroll(this.centerX - SCREEN_WIDTH / 2, this.top - SCREEN_HEIGHT / 2 + SCREEN_HEIGHT / 2 / this.zoom);
  }
}
