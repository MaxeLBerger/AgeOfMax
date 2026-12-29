import Phaser from 'phaser';
import { MenuAccessView } from './MenuAccessView';

export const UI = {
  ink: 0x221316, panel: 0x321d1e, panelHover: 0x4a2c28, line: 0x7a5744,
  gold: 0xe0a53e, goldBright: 0xffd27a, teal: 0x3fb5a5,
  /** Pergamentkarten mit Tuschekontur; Schrift darauf ist dunkel. */
  paper: 0xf1dfb8, paperHover: 0xfff3d2, paperDim: 0xcbb592, inkLine: 0x1d1216, inkText: '#2a1518', inkMuted: '#6d4532',
  text: '#fff3da', muted: '#d6c3ac', goldText: '#f3c15e',
  font: '"Segoe UI", Arial, sans-serif', display: 'Georgia, "Times New Roman", serif'
} as const;

export interface GameSettings {
  sfxVolume: number;
  musicVolume: number;
  reducedMotion: boolean;
  showFPS: boolean;
  showDebugOverlay: boolean;
  developerMode: boolean;
}

const SETTINGS_KEY = 'ageOfMax.settings.v1';
const defaultSettings: GameSettings = {
  sfxVolume: 0.7, musicVolume: 0.35, reducedMotion: false,
  showFPS: false, showDebugOverlay: false, developerMode: false
};

function normalizeSettings(raw: Partial<GameSettings>): GameSettings {
  return {
    sfxVolume: typeof raw.sfxVolume === 'number' && Number.isFinite(raw.sfxVolume)
      ? Phaser.Math.Clamp(raw.sfxVolume, 0, 1) : defaultSettings.sfxVolume,
    musicVolume: typeof raw.musicVolume === 'number' && Number.isFinite(raw.musicVolume)
      ? Phaser.Math.Clamp(raw.musicVolume, 0, 1) : defaultSettings.musicVolume,
    reducedMotion: typeof raw.reducedMotion === 'boolean' ? raw.reducedMotion : defaultSettings.reducedMotion,
    showFPS: raw.showFPS === true, showDebugOverlay: raw.showDebugOverlay === true, developerMode: raw.developerMode === true
  };
}

export function loadGameSettings(scene: Phaser.Scene): GameSettings {
  let saved: Partial<GameSettings> = {};
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(SETTINGS_KEY) ?? '{}');
    if (parsed && typeof parsed === 'object') saved = parsed as Partial<GameSettings>;
  } catch { /* A private browser session can still keep settings in memory. */ }
  const settings = normalizeSettings({ ...saved, ...(scene.registry.get('settings') ?? {}) });
  scene.registry.set('settings', settings);
  return settings;
}

/** Returns false when the browser cannot persist preferences between sessions. */
export function saveGameSettings(scene: Phaser.Scene, settings: GameSettings): boolean {
  const safe = normalizeSettings(settings);
  scene.registry.set('settings', safe);
  scene.game.events.emit('settingsChanged', safe);
  try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(safe)); return true; }
  catch { return false; }
}

/** German number format for the one-decimal timings shown in tooltips and tower menus. */
export function formatSeconds(value: number): string {
  return value.toLocaleString('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

export function uiText(scene: Phaser.Scene, x: number, y: number, text: string, size = 18,
  color: string = UI.text, width?: number): Phaser.GameObjects.Text {
  return scene.add.text(x, y, text, {
    fontFamily: UI.font, fontSize: `${size}px`, color, lineSpacing: 7,
    ...(width ? { wordWrap: { width, useAdvancedWrap: true } } : {})
  });
}

export function displayText(scene: Phaser.Scene, x: number, y: number, text: string, size: number): Phaser.GameObjects.Text {
  return scene.add.text(x, y, text, {
    fontFamily: UI.display, fontSize: `${size}px`, fontStyle: 'bold', color: UI.text,
    stroke: '#1d1216', strokeThickness: Math.max(3, Math.round(size / 9)),
    shadow: { offsetX: 0, offsetY: Math.max(2, Math.round(size / 18)), color: '#12090b', blur: 0, stroke: true, fill: true }
  });
}

/** Handgezogene Tuschekontur: zwei leicht versetzte, unterschiedlich dicke Striche je Kante. */
export function inkFrame(scene: Phaser.Scene, x: number, y: number, width: number, height: number, seed = 1): Phaser.GameObjects.Graphics {
  const g = scene.add.graphics();
  const wobble = (i: number) => Math.sin((seed + i) * 12.9898) * 1.3;
  const corners = [[x, y], [x + width, y], [x + width, y + height], [x, y + height]];
  corners.forEach(([ax, ay], i) => {
    const [bx, by] = corners[(i + 1) % 4], horizontal = i % 2 === 0;
    const mx = (ax + bx) / 2 + (horizontal ? 0 : wobble(i)), my = (ay + by) / 2 + (horizontal ? wobble(i) : 0);
    g.lineStyle(i === 1 || i === 2 ? 3.5 : 2.5, UI.inkLine).lineBetween(ax, ay, mx, my).lineBetween(mx, my, bx, by);
    g.fillStyle(UI.inkLine).fillCircle(ax, ay, 2);
  });
  return g;
}

/** Ausgefranste Pinselkante fuer die dunklen Leisten; `down` zeigt ins Spielfeld nach unten. */
export function inkEdge(scene: Phaser.Scene, y: number, down: boolean, color: number): Phaser.GameObjects.Graphics {
  const g = scene.add.graphics(), sign = down ? 1 : -1;
  const edge = (offset: number) => {
    const points: Phaser.Types.Math.Vector2Like[] = [{ x: 0, y: y - sign }];
    for (let x = 0; x <= 1280; x += 10)
      points.push({ x, y: y + sign * (offset + 2.2 * Math.sin(x * 0.021) + 1.5 * Math.sin(x * 0.083 + 1) + 0.9 * Math.sin(x * 0.31)) });
    points.push({ x: 1280, y: y - sign });
    return points;
  };
  g.fillStyle(UI.gold).fillPoints(edge(7), true);
  g.fillStyle(color).fillPoints(edge(4.5), true);
  return g;
}

export function menuBackdrop(scene: Phaser.Scene, cinematic = false): void {
  const { width, height } = scene.scale;
  scene.add.rectangle(0, 0, width, height, UI.ink).setOrigin(0);
  if (scene.textures.exists('stone-age-bg')) {
    const art = scene.add.image(width / 2, height / 2, 'stone-age-bg');
    art.setScale(Math.max(width / art.width, height / art.height));
    art.setAlpha(cinematic ? 1 : 0.34);
    // The painted lane is a layer of its own since the battlefield scrolls: its first 1280 world pixels complete the picture.
    if (scene.textures.exists('lane-stone')) scene.add.image(-16, height, 'lane-stone').setOrigin(0, 1).setScale(0.8 * height / 720).setAlpha(art.alpha);
  }
  // Canvas textures preserve the vignette in both the WebGL and Canvas renderers.
  const shadeKey = `menu-shade-${cinematic ? 'hero' : 'page'}-${width}-${height}`;
  if (!scene.textures.exists(shadeKey)) {
    const texture = scene.textures.createCanvas(shadeKey, width, height);
    if (texture) {
      const context = texture.context;
      const horizontal = context.createLinearGradient(0, 0, width, 0);
      horizontal.addColorStop(0, 'rgba(34,19,22,0.97)');
      horizontal.addColorStop(0.45, cinematic ? 'rgba(34,19,22,0.42)' : 'rgba(34,19,22,0.82)');
      horizontal.addColorStop(1, cinematic ? 'rgba(34,19,22,0)' : 'rgba(34,19,22,0.65)');
      context.fillStyle = horizontal;
      context.fillRect(0, 0, width, height);
      const vertical = context.createLinearGradient(0, height * (cinematic ? 0.62 : 0.48), 0, height);
      vertical.addColorStop(0, 'rgba(34,19,22,0)');
      vertical.addColorStop(1, 'rgba(34,19,22,0.85)');
      context.fillStyle = vertical;
      context.fillRect(0, 0, width, height);
      texture.refresh();
    }
  }
  if (scene.textures.exists(shadeKey)) scene.add.image(0, 0, shadeKey).setOrigin(0);
  const shade = scene.add.graphics();
  shade.fillStyle(UI.ink, 0.86).fillRect(0, height - 66, width, 66);
  shade.lineStyle(1, UI.gold, 0.24).lineBetween(48, height - 66, width - 48, height - 66);
  uiText(scene, 54, height - 41, 'AGE OF MAX', 12, UI.goldText).setLetterSpacing(3);
  uiText(scene, width - 54, height - 41, 'Fünf Zeitalter. Ein Schlachtfeld.', 13, UI.muted).setOrigin(1, 0);
}

export function menuHeader(scene: Phaser.Scene, eyebrow: string, title: string, description: string): void {
  scene.data.set('menuAccessTitle', title);
  uiText(scene, 80, 53, eyebrow, 13, UI.goldText).setLetterSpacing(3);
  displayText(scene, 78, 83, title, 46);
  uiText(scene, 80, 146, description, 18, UI.muted);
}

export interface MenuButton {
  area: Phaser.GameObjects.Rectangle;
  label: Phaser.GameObjects.Text;
  focus: (active: boolean) => void;
  activate: () => void;
  accessLabel?: string;
  accessDescription?: string;
  accessPressed?: () => boolean;
}

export function menuButton(scene: Phaser.Scene, x: number, y: number, width: number, height: number,
  text: string, action: () => void, primary = false): MenuButton {
  const area = scene.add.rectangle(x, y, width, height, primary ? UI.gold : UI.paper)
    .setOrigin(0).setStrokeStyle(3, UI.inkLine)
    .setInteractive({ useHandCursor: true });
  const label = uiText(scene, x + 22, y + height / 2, text, 18, UI.inkText).setFontStyle('bold').setOrigin(0, 0.5);
  const arrow = uiText(scene, x + width - 23, y + height / 2, '›', 26, primary ? UI.inkText : '#9a4a1e').setOrigin(1, 0.5);
  const focus = (active: boolean) => {
    area.setFillStyle(primary ? (active ? UI.goldBright : UI.gold) : (active ? UI.paperHover : UI.paper), 1);
    area.setStrokeStyle(active ? 4 : 3, active && !primary ? UI.gold : UI.inkLine);
    arrow.setX(x + width - (active ? 19 : 23));
  };
  const activate = () => { if (area.input?.enabled) action(); };
  area.on('pointerover', () => focus(true)).on('pointerout', () => focus(false)).on('pointerdown', activate);
  return { area, label, focus, activate };
}

/** Menus accept mouse, touch, Tab / arrow navigation and Enter. */
export function menuKeyboard(scene: Phaser.Scene, getButtons: () => MenuButton[], escape?: () => void): void {
  new MenuAccessView(scene, getButtons, escape);
}
