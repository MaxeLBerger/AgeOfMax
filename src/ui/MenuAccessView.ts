import Phaser from 'phaser';
import type { MenuButton } from './theme';
import { consumeKeyboardEvent } from './keyboard';
import { isPortraitBlocked } from './viewportGuard';

export interface MenuRange {
  label: string;
  area: Phaser.GameObjects.Rectangle;
  value: () => number;
  change: (value: number) => void;
}
const ranges = new WeakMap<Phaser.Scene, MenuRange[]>();
export function menuRange(scene: Phaser.Scene, range: MenuRange): void {
  const entries = ranges.get(scene) ?? [];
  entries.push(range); ranges.set(scene, entries);
}

/** Native semantics over the existing canvas geometry, with one shared keyboard/action path. */
export class MenuAccessView {
  private root = document.createElement('section');
  private description = document.createElement('p');
  private touchToggle = document.createElement('button');
  private touchTitle = document.createElement('h2');
  private touchOpen = false;
  private controls = new Map<MenuButton | MenuRange, HTMLButtonElement | HTMLInputElement>();
  private entries: Array<MenuButton | MenuRange> = [];
  private index = -1;
  private modalParent?: Phaser.GameObjects.Container;
  private modalPrevious?: MenuButton | MenuRange;
  private pointerEvents = ['pointerdown', 'pointerup', 'pointermove', 'mousedown', 'mouseup', 'mousemove', 'touchstart', 'touchend', 'touchmove', 'touchcancel', 'click'];
  private stopPointer = (event: Event) => event.stopPropagation();

  constructor(private scene: Phaser.Scene, private getButtons: () => MenuButton[], private escape?: () => void) {
    this.root.className = 'menu-access'; this.root.dataset.menuAccess = scene.sys.settings.key;
    this.description.className = 'visually-hidden'; this.description.id = 'menu-description-' + scene.sys.settings.key;
    this.root.setAttribute('aria-describedby', this.description.id); this.root.append(this.description);
    this.touchToggle.type = 'button'; this.touchToggle.className = 'menu-touch-toggle'; this.touchToggle.tabIndex = -1;
    this.touchToggle.onclick = () => { this.touchOpen = !this.touchOpen; this.sync(); if (this.touchOpen) this.controls.get(this.entries[0])?.focus(); };
    this.touchTitle.className = 'menu-touch-title'; this.root.append(this.touchToggle, this.touchTitle);
    this.root.addEventListener('keydown', this.onNativeKey);
    // A native click must not also reach Phaser's off-canvas window mouse/touch listeners.
    this.pointerEvents.forEach(type => this.root.addEventListener(type, this.stopPointer));
    document.body.append(this.root);
    scene.input.keyboard?.on('keydown', this.onKey);
    scene.events.on(Phaser.Scenes.Events.POST_UPDATE, this.sync);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    this.sync();
  }

  private focus(entry: MenuButton | MenuRange): void {
    this.entries.forEach(item => { if ('activate' in item) item.focus(item === entry); });
    this.index = this.entries.indexOf(entry);
  }

  private onNativeKey = (event: KeyboardEvent): void => { event.stopPropagation(); this.onKey(event); };
  private onKey = (event: KeyboardEvent): void => {
    if (!consumeKeyboardEvent(event)) return;
    if (isPortraitBlocked()) { event.preventDefault(); return; }
    if (event.key === 'Escape') { event.preventDefault(); if (this.touchOpen) { this.touchOpen = false; this.sync(); this.touchToggle.focus(); } else this.escape?.(); return; }
    const entries = this.entries;
    if (!entries.length) return;
    const range = event.target instanceof HTMLInputElement && event.target.type === 'range';
    // Native range arrows/Home/End change and announce the actual persisted setting.
    if (range && event.key !== 'Tab') return;
    if (['Tab', 'ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight'].includes(event.key)) {
      event.preventDefault();
      const direction = event.key === 'ArrowUp' || event.key === 'ArrowLeft' || (event.key === 'Tab' && event.shiftKey) ? -1 : 1;
      const next = this.index < 0 ? (direction > 0 ? 0 : entries.length - 1) : Phaser.Math.Wrap(this.index + direction, 0, entries.length);
      this.controls.get(entries[next])?.focus();
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      const entry = entries[this.index >= 0 && this.index < entries.length ? this.index : 0];
      if ('activate' in entry && entry.area.input?.enabled) entry.activate();
    }
  };

  private sync = (): void => {
    const buttons = this.getButtons().filter(button => button.area.active && button.area.input?.enabled);
    const entries: Array<MenuButton | MenuRange> = [...buttons, ...(ranges.get(this.scene) ?? [])];
    const changed = entries.length !== this.entries.length || entries.some((entry, index) => entry !== this.entries[index]);
    const focused = this.entries.find(entry => this.controls.get(entry) === document.activeElement);
    const parent = buttons[0]?.area.parentContainer ?? undefined;
    let restore: MenuButton | MenuRange | undefined;
    if (parent !== this.modalParent) {
      if (parent) { this.modalPrevious = focused; restore = entries[0]; }
      else { restore = this.modalPrevious; this.modalPrevious = undefined; }
      this.modalParent = parent;
    }
    this.entries = entries;
    const blocked = isPortraitBlocked(); this.root.hidden = blocked; this.root.inert = blocked;
    const compact = innerWidth > innerHeight && innerWidth <= 1100 && innerHeight <= 540;
    if (!compact) this.touchOpen = false;
    this.root.classList.toggle('compact', compact); this.root.classList.toggle('compact-open', this.touchOpen);
    this.touchToggle.textContent = this.touchOpen ? 'Ansicht schließen' : 'Menü bedienen';
    this.touchToggle.setAttribute('aria-expanded', String(this.touchOpen));
    if (changed) {
      this.index = focused ? entries.indexOf(focused) : -1;
      const texts = (parent ? parent.list : this.scene.children.list).filter((child): child is Phaser.GameObjects.Text => child instanceof Phaser.GameObjects.Text)
        .map(text => text.text).filter(text => text.trim().length > 1 && text !== 'AUSGEWÄHLT');
      this.description.textContent = texts.join('. ');
      this.root.setAttribute('aria-label', parent ? 'Feldhandbuch' : this.scene.data.get('menuAccessTitle') || 'Age of Max Hauptmenü');
      this.touchTitle.textContent = this.root.getAttribute('aria-label');
      this.root.setAttribute('role', parent ? 'dialog' : 'region');
      if (parent) this.root.setAttribute('aria-modal', 'true'); else this.root.removeAttribute('aria-modal');
    }
    for (const [entry, control] of this.controls) if (!entries.includes(entry)) { if (control.previousElementSibling instanceof HTMLLabelElement) control.previousElementSibling.remove(); control.remove(); this.controls.delete(entry); }
    const canvas = this.scene.game.canvas.getBoundingClientRect(), sx = canvas.width / this.scene.scale.width, sy = canvas.height / this.scene.scale.height;
    for (const entry of entries) {
      let control = this.controls.get(entry);
      if (!control) {
        if ('activate' in entry) {
          const button = document.createElement('button'); button.type = 'button';
          button.onclick = () => { if (!isPortraitBlocked() && entry.area.active && entry.area.input?.enabled) entry.activate(); };
          button.onpointerenter = () => entry.focus(true); button.onpointerleave = () => entry.focus(document.activeElement === button);
          control = button;
        } else {
          const input = document.createElement('input'); input.type = 'range'; input.min = '0'; input.max = '100'; input.step = '1';
          input.className = 'menu-access-range'; input.setAttribute('aria-label', entry.label);
          input.id = 'menu-range-' + this.scene.sys.settings.key + '-' + entries.indexOf(entry);
          const caption = document.createElement('label'); caption.className = 'menu-range-caption'; caption.htmlFor = input.id; caption.textContent = entry.label; this.root.append(caption);
          input.oninput = () => { if (!isPortraitBlocked()) entry.change(Number(input.value) / 100); };
          control = input;
        }
        control.onfocus = () => this.focus(entry);
        this.controls.set(entry, control); this.root.append(control);
      }
      if ('activate' in entry) {
        const label = entry.accessLabel || entry.label.text;
        if (control.textContent !== label) control.textContent = label;
        if (entry.accessDescription) control.setAttribute('aria-description', entry.accessDescription);
        if (entry.accessPressed) control.setAttribute('aria-pressed', String(entry.accessPressed()));
      } else {
        const value = String(Math.round(entry.value() * 100));
        if ((control as HTMLInputElement).value !== value) (control as HTMLInputElement).value = value;
        control.setAttribute('aria-valuetext', value + ' Prozent');
      }
      const bounds = entry.area.getBounds();
      const style = `left:${canvas.left + bounds.x * sx}px;top:${canvas.top + bounds.y * sy}px;width:${bounds.width * sx}px;height:${bounds.height * sy}px`;
      if (control.getAttribute('style') !== style) control.setAttribute('style', style);
    }
    if (!blocked && restore && this.controls.has(restore)) this.controls.get(restore)?.focus();
  };

  private destroy(): void {
    this.scene.input.keyboard?.off('keydown', this.onKey);
    this.scene.events.off(Phaser.Scenes.Events.POST_UPDATE, this.sync);
    this.root.removeEventListener('keydown', this.onNativeKey);
    this.pointerEvents.forEach(type => this.root.removeEventListener(type, this.stopPointer));
    this.root.remove(); this.controls.clear(); ranges.delete(this.scene);
  }
}
