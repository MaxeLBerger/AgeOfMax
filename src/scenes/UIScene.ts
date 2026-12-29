import Phaser from 'phaser';
import { consumeKeyboardEvent } from '../ui/keyboard';
import type { EnemyWavePlan } from '../game/enemyWaves';
import type { Epoch, TurretType, UnitType } from '../game/types';
import epochsData from '../../data/epochs.json';
import unitsData from '../../data/units.json';
import turretsData from '../../data/turrets.json';
import { epochNames, unitNames, unitRoles, turretNames, turretTexture } from '../ui/catalog';
import { UI, formatSeconds, inkFrame } from '../ui/theme';
import { FrontOverview } from '../ui/FrontOverview';
import { PLAYER_BASE_X, type FrontState } from '../game/battlefield';
import { isPortraitBlocked } from '../ui/viewportGuard';
import { BattleAccessView } from '../ui/BattleAccessView';
import type { AccessDialog, CanvasDialogGeometry, TurretAccessState, UnitInspectionState } from '../ui/battleAccess';
import { defeatTip, type DefeatContext } from '../ui/battleFeedback';

const C = { ink: 0x241418, panel: 0x301c1d, card: UI.paper, hover: UI.paperHover, dim: UI.paperDim, border: 0x6a4a3a, line: UI.inkLine,
  gold: 0xf0b84a, teal: 0x3fc0ae, red: 0xec6a50, text: '#fbeed2', muted: '#cfb79f',
  dark: UI.inkText, soft: UI.inkMuted, pick: 0xf5c451, ready: '#0f5f58', lack: '#8f2a22' };
type Card = { bg: Phaser.GameObjects.Rectangle; image: Phaser.GameObjects.Image; name: Phaser.GameObjects.Text;
  price: Phaser.GameObjects.Text; id: string; index: number };
type Wave = { number: number; phase: 'prepare' | 'assault' | 'respite'; remainingMs: number;
  enemyEpoch: string; incomePerSecond: number; elapsedMs: number; army: number; armyLimit: number;
  plan?: EnemyWavePlan; surge?: number; attempted?: number; arrived?: number };
type Result = DefeatContext & { winner: 'player' | 'enemy'; elapsedMs: number; kills: number; epoch: string; enemyFortress?: number;
  goldEarned?: number; waves?: number; bestStreak?: number };

/** The opening hint belongs to a session, not to every restart of a battle. */
let openingHintCompleted = false;

export class UIScene extends Phaser.Scene {
  private gold = 0;
  private xp = 0;
  private currentEpoch: Epoch = epochsData[0];
  private paused = false;
  private gameOver = false;
  private epochReady = false;
  private selectedTurretIndex = -1;
  private units = unitsData as UnitType[];
  private turrets = turretsData as TurretType[];
  private unitCards: Card[] = [];
  private turretCards: Card[] = [];
  private goldText!: Phaser.GameObjects.Text;
  private incomeText!: Phaser.GameObjects.Text;
  private xpText!: Phaser.GameObjects.Text;
  private xpFill!: Phaser.GameObjects.Rectangle;
  private epochText!: Phaser.GameObjects.Text;
  private enemyEpochText!: Phaser.GameObjects.Text;
  private waveText!: Phaser.GameObjects.Text;
  private waveDetail!: Phaser.GameObjects.Text;
  private scout!: Phaser.GameObjects.Container;
  private scoutStatus!: Phaser.GameObjects.Text;
  private scoutWave?: Wave;
  private scoutPinned = false;
  private scoutHover = false;
  private scoutRevision = '';
  private timerText!: Phaser.GameObjects.Text;
  private armyText!: Phaser.GameObjects.Text;
  private evolveButton!: Phaser.GameObjects.Rectangle;
  private evolveText!: Phaser.GameObjects.Text;
  private abilityButtons: Phaser.GameObjects.Rectangle[] = [];
  private abilityTexts: Phaser.GameObjects.Text[] = [];
  private cooldowns = [0, 0];
  private speed = 1;
  private speedButtons: Phaser.GameObjects.Rectangle[] = [];
  private feedback!: Phaser.GameObjects.Container;
  private feedbackText!: Phaser.GameObjects.Text;
  private feedbackTimer?: Phaser.Time.TimerEvent;
  private tooltip!: Phaser.GameObjects.Container;
  private tooltipTitle!: Phaser.GameObjects.Text;
  private tooltipRole!: Phaser.GameObjects.Text;
  private tooltipStats!: Phaser.GameObjects.Text;
  private overlay?: Phaser.GameObjects.Container;
  private overlayButtons: Array<{ bg: Phaser.GameObjects.Rectangle; activate: () => void; label: string }> = [];
  private access?: BattleAccessView;
  private turretAccess: TurretAccessState = { slots: [], menu: null };
  private inspection: UnitInspectionState | null = null;
  private overlayTitle = '';
  private overlayDescription = '';
  private overlayFocus = 0;
  private towerMenuOpen = false;
  private epochBanner?: Phaser.GameObjects.Container;
  private epochTimers: Phaser.Time.TimerEvent[] = [];
  private xpTween?: Phaser.Tweens.Tween;
  private openingHintPending = false;
  private overview!: FrontOverview;
  private followButton!: Phaser.GameObjects.Rectangle;
  private following = true;
  private hp: Record<string, { fill: Phaser.GameObjects.Rectangle; text: Phaser.GameObjects.Text }> = {};

  constructor() { super({ key: 'UIScene' }); }

  create(): void {
    this.gold = 0; this.xp = 0; this.currentEpoch = epochsData[0]; this.paused = false; this.gameOver = false;
    this.epochReady = false; this.selectedTurretIndex = -1; this.unitCards = []; this.turretCards = [];
    this.abilityButtons = []; this.abilityTexts = []; this.speedButtons = []; this.cooldowns = [0, 0];
    this.hp = {}; this.overlay = undefined; this.overlayButtons = []; this.overlayFocus = 0; this.speed = 1;
    this.scoutWave = undefined; this.scoutPinned = false; this.scoutHover = false; this.scoutRevision = '';
    this.following = true;
    this.towerMenuOpen = false; this.epochBanner = undefined; this.epochTimers = []; this.xpTween = undefined;
    this.openingHintPending = !openingHintCompleted;
    this.turretAccess = { slots: [], menu: null }; this.inspection = null;
    this.buildHUD(); this.listenToBattle(); this.refreshEpoch();
    this.access = new BattleAccessView(() => { this.scale.getParentBounds(); this.scale.refresh(); }, event => this.nativeShortcut(event)); this.syncAccessibleControls();
    // One sentence for a first-time commander, once per session, standing until the first order.
    this.showOpeningHint();
    const keyboard = (event: KeyboardEvent) => this.onKey(event);
    this.input.keyboard?.on('keydown', keyboard);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.input.keyboard?.off('keydown', keyboard); this.feedbackTimer?.remove(); this.clearEpochPresentation();
      this.access?.destroy(); this.access = undefined;
    });
  }

  private text(x: number, y: number, value: string, size = 16, color = C.text): Phaser.GameObjects.Text {
    return this.add.text(x, y, value, { fontFamily: 'Segoe UI, Arial, sans-serif', fontSize: `${size}px`, color });
  }
  private rect(x: number, y: number, width: number, height: number, color: number, alpha = 1): Phaser.GameObjects.Rectangle {
    return this.add.rectangle(x, y, width, height, color, alpha).setOrigin(0);
  }
  private button(x: number, y: number, w: number, h: number, action: () => void): Phaser.GameObjects.Rectangle {
    const button = this.rect(x, y, w, h, C.card).setStrokeStyle(2, C.line).setInteractive({ useHandCursor: true });
    inkFrame(this, x, y, w, h, x + y);
    button.on('pointerover', () => { if (!this.gameOver && !this.paused) button.setFillStyle(C.hover); });
    button.on('pointerout', () => this.refreshStates()); button.on('pointerdown', action);
    return button;
  }

  /** A floating bar with ink ground and a fine gold edge. */
  private bar(x: number, y: number, width: number, height: number, radius = 10): void {
    this.add.graphics().fillStyle(C.ink, 0.94).fillRoundedRect(x, y, width, height, radius)
      .lineStyle(3, C.line).strokeRoundedRect(x, y, width, height, radius)
      .lineStyle(1.5, C.gold, 0.75).strokeRoundedRect(x + 1.5, y + 1.5, width - 3, height - 3, radius - 1);
  }

  private buildHUD(): void {
    this.bar(12, 8, 1256, 50);
    this.add.graphics().lineStyle(1.5, C.gold).strokeTriangle(24, 46, 40, 18, 56, 46).lineBetween(31, 36, 49, 36);
    this.text(68, 14, 'AGE OF MAX', 11, '#f0b84a').setLetterSpacing(2);
    this.epochText = this.text(68, 29, 'Steinzeit', 17);
    this.rect(212, 17, 1, 32, C.border);
    this.text(231, 13, 'GOLD', 10, C.muted).setLetterSpacing(2);
    this.goldText = this.text(230, 24, '0', 23, '#ffd27a').setFontStyle('bold');
    this.incomeText = this.text(326, 34, '+0 / s', 12, C.muted);
    this.text(414, 13, 'FORTSCHRITT', 10, C.muted).setLetterSpacing(2);
    this.xpText = this.text(414, 26, '0 EP', 14);
    this.rect(414, 47, 174, 4, C.border); this.xpFill = this.rect(414, 47, 1, 4, C.gold);
    this.rect(619, 17, 1, 32, C.border);
    this.waveText = this.text(647, 15, 'VORBEREITUNG', 13, '#f0b84a').setLetterSpacing(1);
    this.waveDetail = this.text(647, 34, 'Front und Fernkampf kombinieren.', 13, C.muted);
    this.scout = this.add.container(630, 104).setDepth(180).setVisible(false).setName('wave-intel-panel');
    const scoutTarget = this.rect(640, 10, 306, 46, C.ink, 0).setInteractive({ useHandCursor: true }).setName('wave-intel-toggle');
    scoutTarget.on('pointerover', () => { this.scoutHover = true; this.refreshScoutVisibility(); });
    scoutTarget.on('pointerout', () => { this.scoutHover = false; this.refreshScoutVisibility(); });
    scoutTarget.on('pointerdown', () => this.setScoutPinned(!this.scoutPinned));
    this.rect(918, 14, 18, 18, C.card).setStrokeStyle(2, C.line);
    this.text(927, 23, 'I', 11, C.dark).setFontStyle('bold').setOrigin(0.5);
    this.timerText = this.text(1001, 23, '00:00', 16, C.muted).setOrigin(1, 0);
    [1, 2, 4].forEach((speed, index) => {
      const x = 1025 + index * 49;
      this.speedButtons.push(this.button(x, 16, 43, 34, () => { if (!this.paused && !this.gameOver) this.events.emit('setSimulationSpeed', speed); }));
      this.text(x + 21.5, 22, `${speed}×`, 15, C.dark).setFontStyle('bold').setOrigin(0.5, 0);
    });
    this.button(1190, 16, 65, 34, () => this.requestPause()).setName('pause-button');
    this.text(1222, 24, 'Pause', 13, C.dark).setFontStyle('bold').setOrigin(0.5, 0);
    for (const [side, x] of [['player', 12], ['enemy', 856]] as const) {
      this.bar(x, 64, 246, 32, 7);
      const heading = this.text(x + 10, 68, side === 'player' ? 'DEINE FESTUNG' : 'GEGNER · STEINZEIT', 10, C.muted).setLetterSpacing(0.6);
      if (side === 'enemy') this.enemyEpochText = heading;
      const value = this.text(x + 236, 67, '-', 11).setOrigin(1, 0);
      this.rect(x + 10, 85, 226, 5, C.border);
      const fill = this.rect(x + 10, 85, 226, 5, side === 'player' ? C.teal : C.red);
      this.hp[side] = { fill, text: value };
    }
    this.overview = new FrontOverview(this, 264, 64, 586, 32, x => { if (!this.paused && !this.gameOver) this.events.emit('cameraLookAt', x); });
    const camera = (x: number, width: number, label: string, name: string, action: () => void) => {
      const button = this.button(x, 64, width, 32, () => { if (!this.paused && !this.gameOver) action(); }).setName(name);
      this.text(x + width / 2, 80, label, label.length > 1 ? 13 : 19, C.dark).setFontStyle('bold').setOrigin(0.5);
      return button;
    };
    camera(1112, 36, '-', 'zoom-out', () => this.events.emit('cameraZoom', 1 / 1.3));
    camera(1152, 36, '+', 'zoom-in', () => this.events.emit('cameraZoom', 1.3));
    this.followButton = camera(1192, 76, 'Zur Front', 'camera-follow', () => this.events.emit('cameraFollow'));

    this.bar(12, 600, 128, 34, 8);
    this.text(24, 604, 'ARMEE', 10, C.muted).setLetterSpacing(1.5);
    this.armyText = this.text(130, 603, '0 / 24', 11).setOrigin(1, 0);
    this.bar(12, 620, 1256, 92);
    this.rect(606, 632, 1, 68, C.border); this.rect(919, 632, 1, 68, C.border);
    for (let i = 0; i < 4; i++) this.unitCards.push(this.makeCard(24 + i * 143, 629, 132, ['Q', 'W', 'E', 'R'][i], false, i));
    for (let i = 0; i < 3; i++) this.turretCards.push(this.makeCard(625 + i * 96, 629, 86, ['A', 'S', 'D'][i], true, i));
    this.evolveButton = this.button(939, 629, 316, 31, () => this.advanceEpoch());
    this.evolveText = this.text(1097, 635, 'Weiterentwickeln  ·  U', 14, C.dark).setFontStyle('bold').setOrigin(0.5, 0);
    ['Meteorregen  ·  F', 'Artillerie  ·  G'].forEach((name, i) => {
      const x = 939 + i * 163;
      this.abilityButtons.push(this.button(x, 666, 153, 37, () => this.useAbility(i)));
      this.text(x + 76.5, 668, name, 13, C.dark).setFontStyle('bold').setOrigin(0.5, 0);
      this.abilityTexts.push(this.text(x + 76.5, 686, 'BEREIT', 10, C.ready).setFontStyle('bold').setOrigin(0.5, 0));
    });
    this.feedbackText = this.text(0, 0, '', 14).setOrigin(0.5);
    const feedbackBG = this.add.rectangle(0, 0, 620, 39, C.ink, 0.95).setStrokeStyle(2, C.gold);
    this.feedback = this.add.container(640, 124, [feedbackBG, this.feedbackText]).setDepth(50).setVisible(false);
    const tooltipBG = this.rect(0, 0, 430, 92, C.ink, 0.98).setStrokeStyle(2, C.gold);
    this.tooltipTitle = this.text(16, 10, '', 17, '#ffd27a'); this.tooltipRole = this.text(16, 36, '', 12);
    this.tooltipStats = this.text(16, 63, '', 12, C.muted);
    this.tooltip = this.add.container(24, 506, [tooltipBG, this.tooltipTitle, this.tooltipRole, this.tooltipStats]).setDepth(100).setVisible(false);
    this.updateSpeed(1);
  }

  private makeCard(x: number, y: number, width: number, key: string, tower: boolean, slot: number): Card {
    const bg = this.button(x, y, width, 74, () => tower ? this.selectTower(slot) : this.recruit(slot));
    const image = this.add.image(x + width / 2, y + 32, tower ? 'stone-tower-1' : 'clubman', 0).setDisplaySize(54, 54);
    this.text(x + 7, y + 4, key, 11, C.soft).setFontStyle('bold');
    const price = this.text(x + width - 7, y + 3, '', 13, C.dark).setFontStyle('bold').setOrigin(1, 0);
    const name = this.text(x + width / 2, y + 57, '', tower ? 11 : 12, C.dark).setFontStyle('bold').setOrigin(0.5, 0);
    const card = { bg, image, name, price, id: '', index: -1 };
    bg.on('pointerover', () => this.showTooltip(card, tower)); bg.on('pointerout', () => this.tooltip.setVisible(false));
    return card;
  }

  private listenToBattle(): void {
    const listeners: Array<[string, (...args: any[]) => void]> = [];
    const on = (event: string, fn: (...args: any[]) => void) => { this.events.on(event, fn); listeners.push([event, fn]); };
    on('updateGold', (gold: number) => { this.gold = gold; this.goldText.setText(Math.floor(gold).toLocaleString('de-DE')); this.refreshStates(); });
    on('updateXP', (xp: number, threshold: number) => { this.xp = xp; this.currentEpoch = { ...this.currentEpoch, xpToNext: threshold }; this.updateXP(); });
    on('updateEpoch', (epoch: Epoch) => {
      const previous = this.currentEpoch.id;
      this.currentEpoch = { ...epoch }; this.selectedTurretIndex = -1; this.tooltip.setVisible(false); this.refreshEpoch();
      // Reaching a new age is the biggest moment of a battle; give it a stage and repeat it in the HUD.
      if (previous !== epoch.id) { this.announceEpoch(epoch); this.pulseEpochHud(); }
    });
    on('turretMenuOpen', (open: boolean) => { this.towerMenuOpen = open; if (!open) this.turretAccess.menu = null; this.syncAccessibleControls(); });
    on('updateTurretAccess', (state: TurretAccessState) => {
      const changed = state.slots.find(slot => { const old = this.turretAccess.slots.find(old => old.index === slot.index); return old?.occupied && (old.level !== slot.level || !slot.occupied); });
      this.turretAccess = state; this.syncAccessibleControls();
      if (changed) this.access?.announce(changed.occupied ? `${changed.name} auf Bauplatz ${changed.index + 1}: Stufe ${changed.level}.` : `Turm verkauft. Bauplatz ${changed.index + 1} ist frei.`);
    });
    on('updateUnitInspection', (state: UnitInspectionState | null) => {
      const changed = state?.uid !== this.inspection?.uid; this.inspection = state; this.syncAccessibleControls();
      if (changed && state) this.access?.announce(this.inspectionDescription());
    });
    on('updateEpochReady', (ready: boolean) => {
      // Say it once, the moment the experience is there; the button stays lit afterwards.
      const unlocked = ready && !this.epochReady && !this.gameOver;
      this.epochReady = ready; this.refreshStates();
      if (unlocked) this.showFeedback('Neue Epoche verfügbar: drücke U für stärkere Truppen und Türme.');
    });
    on('updateBaseHP', (hp: number, max: number, side: string) => {
      const bar = this.hp[side]; if (!bar) return;
      bar.text.setText(`${Math.max(0, Math.ceil(hp))} / ${max}`); bar.fill.width = 226 * Phaser.Math.Clamp(hp / max, 0, 1);
    });
    on('updateWave', (wave: Wave) => this.updateWave(wave));
    on('updateFront', (front: FrontState) => {
      this.overview.update(front);
      if (front.following !== this.following) { this.following = front.following; this.refreshFollow(); }
    });
    on('updateSimulationSpeed', (speed: number) => this.updateSpeed(speed));
    on('updatePaused', (paused: boolean) => this.setPaused(paused));
    on('updateRainingRocksCooldown', (remaining: number) => this.updateCooldown(0, remaining));
    on('updateArtilleryStrikeCooldown', (remaining: number) => this.updateCooldown(1, remaining));
    on('turretPlacementFailed', (message: string) => this.showFeedback(message));
    on('feedback', (message: string) => this.showFeedback(message));
    on('commandFailed', (message: string) => this.showFeedback(message));
    on('purchaseCompleted', () => {
      openingHintCompleted = true; this.openingHintPending = false; this.hideFeedback();
    });
    on('selectTurret', (index: number) => { this.selectedTurretIndex = index; this.refreshStates(); });
    on('gameOver', (result: Result) => this.showResult(result));
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => listeners.forEach(([event, fn]) => this.events.off(event, fn)));
  }

  private refreshEpoch(): void {
    this.epochText.setText(epochNames[this.currentEpoch.id] || this.currentEpoch.name);
    const available = this.units.filter(unit => unit.epoch === this.currentEpoch.id);
    this.unitCards.forEach((card, index) => {
      const unit = available[index]; if (!unit) return;
      card.id = unit.id; card.index = this.units.indexOf(unit);
      card.image.setTexture(unit.id, this.textures.get(unit.id).has('portrait') ? 'portrait' : 0);
      card.image.setScale(Math.min(78 / card.image.width, 54 / card.image.height)).setY(card.bg.y + 30);
      card.name.setFontSize(12).setText(unitNames[unit.id] || unit.name); if (card.name.width > 123) card.name.setFontSize(11);
      card.price.setText(`${unit.goldCost}`);
    });
    const towers = this.turrets.filter(tower => tower.epoch === this.currentEpoch.id);
    this.turretCards.forEach((card, index) => {
      const tower = towers[index]; if (!tower) return;
      card.id = tower.id; card.index = this.turrets.indexOf(tower);
      card.image.setTexture(turretTexture(tower.epoch, index)).setDisplaySize(56, 56);
      card.name.setFontSize(11).setText(turretNames[tower.id] || tower.name); if (card.name.width > 78) card.name.setFontSize(9);
      card.price.setText(`${tower.goldCost}`);
    });
    this.epochReady = this.currentEpoch.xpToNext > 0 && this.xp >= this.currentEpoch.xpToNext;
    this.updateXP(); this.refreshStates(); this.updateCooldown(1, this.cooldowns[1]);
  }

  private updateXP(): void {
    this.xpTween?.remove(); this.xpTween = undefined;
    const threshold = this.currentEpoch.xpToNext;
    this.xpText.setText(threshold > 0 ? `${Math.floor(this.xp)} / ${threshold} EP` : 'Höchste Epoche erreicht');
    this.xpFill.width = threshold > 0 ? 174 * Phaser.Math.Clamp(this.xp / threshold, 0, 1) : 174;
  }

  /** A short banner across the battlefield: an age changes a few times per battle, so it may take the stage. */
  private announceEpoch(epoch: Epoch): void {
    const reduced = this.registry.get('settings')?.reducedMotion === true;
    this.clearEpochPresentation();
    const title = this.add.text(640, 306, (epochNames[epoch.id] || epoch.name).toUpperCase(),
      { fontFamily: 'Georgia, "Times New Roman", serif', fontSize: '34px', color: '#ffe2a0' }).setOrigin(0.5).setLetterSpacing(2);
    const banner = this.add.container(0, 0, [
      this.rect(0, 258, 1280, 96, C.ink, 0.93),
      this.rect(0, 258, 1280, 1, C.gold, 0.8),
      this.rect(0, 353, 1280, 1, C.gold, 0.8),
      this.text(640, 274, 'NEUE EPOCHE', 12, '#f0b84a').setOrigin(0.5).setLetterSpacing(3),
      title,
      this.text(640, 336, 'Neue Truppen und Verteidigungen stehen bereit.', 13, C.muted).setOrigin(0.5),
    ]).setDepth(300);
    this.epochBanner = banner;
    const clear = () => { if (this.epochBanner === banner) this.epochBanner = undefined; banner.destroy(); };
    if (reduced) { this.epochTimers.push(this.time.delayedCall(1600, clear)); return; }
    banner.setAlpha(0);
    title.setScale(0.92);
    this.tweens.add({ targets: banner, alpha: 1, duration: 200, ease: 'Quad.easeOut' });
    this.tweens.add({ targets: title, scale: 1, duration: 420, ease: 'Back.easeOut' });
    this.tweens.add({ targets: banner, alpha: 0, delay: 1180, duration: 340, ease: 'Quad.easeIn', onComplete: clear });
  }

  /** The same news where the player is already looking: age label, the fresh catalogue, the spent experience. */
  private pulseEpochHud(): void {
    const reduced = this.registry.get('settings')?.reducedMotion === true;
    for (const card of [...this.unitCards, ...this.turretCards]) card.bg.setStrokeStyle(6, C.gold);
    this.epochTimers.push(this.time.delayedCall(620, () => this.refreshStates()));
    this.epochText.setColor('#ffe2a0');
    this.epochTimers.push(this.time.delayedCall(reduced ? 620 : 220, () => this.epochText.setColor(C.text)));
    if (reduced) return;
    this.epochTimers.push(this.time.delayedCall(380, () => this.epochText.setColor('#ffe2a0')));
    this.epochTimers.push(this.time.delayedCall(620, () => this.epochText.setColor(C.text)));
    // The bar was full a moment ago: let the player watch that experience being spent.
    const target = this.xpFill.width;
    this.xpFill.width = 174;
    this.xpTween = this.tweens.add({ targets: this.xpFill, width: target, duration: 560, ease: 'Quad.easeOut',
      onComplete: () => { this.xpTween = undefined; } });
  }

  private clearEpochPresentation(): void {
    this.xpTween?.remove(); this.xpTween = undefined;
    this.epochTimers.forEach(timer => timer.remove()); this.epochTimers = [];
    if (this.epochBanner?.active) {
      this.tweens.killTweensOf([this.epochBanner, ...this.epochBanner.list]);
      this.epochBanner.destroy(); this.epochBanner = undefined;
    }
    this.epochBanner = undefined;
    if (this.epochText?.active) this.epochText.setColor(C.text);
  }

  private refreshStates(): void {
    for (const [cards, database] of [[this.unitCards, this.units], [this.turretCards, this.turrets]] as const) cards.forEach(card => {
      const item = database[card.index]; if (!item) return;
      const affordable = this.gold >= item.goldCost, selected = cards === this.turretCards && card.index === this.selectedTurretIndex;
      card.bg.setFillStyle(selected ? C.pick : affordable ? C.card : C.dim).setStrokeStyle(selected ? 6 : 2, selected ? C.gold : C.line);
      card.image.setAlpha(affordable ? 1 : 0.5); card.price.setColor(affordable ? C.dark : C.lack);
    });
    if (this.evolveButton) {
      this.evolveButton.setFillStyle(this.epochReady ? C.pick : C.dim).setStrokeStyle(this.epochReady ? 6 : 2, this.epochReady ? C.gold : C.line);
      this.evolveText.setText(this.currentEpoch.xpToNext <= 0 ? 'Höchste Epoche erreicht' : this.epochReady ? 'Neue Epoche freischalten  ·  U' : 'Weiterentwickeln  ·  U');
      this.evolveText.setColor(this.epochReady ? C.dark : C.soft);
    }
    this.abilityButtons.forEach((button, i) => button.setFillStyle(this.cooldowns[i] <= 0 ? C.card : C.dim));
    this.refreshFollow(); this.updateSpeed(this.speed); this.syncAccessibleControls();
  }

  private refreshFollow(): void {
    this.followButton?.setFillStyle(this.following ? C.dim : C.pick).setStrokeStyle(this.following ? 2 : 4, this.following ? C.line : C.gold);
  }

  private recruit(slot: number): void {
    if (this.paused || this.gameOver) return;
    // The card tooltip sits over the marching lane: never let it hide the troop just paid for.
    this.tooltip.setVisible(false);
    const unit = this.units[this.unitCards[slot]?.index]; if (!unit) return;
    if (this.gold < unit.goldCost) { this.showFeedback(`Noch ${Math.ceil(unit.goldCost - this.gold)} Gold für ${unitNames[unit.id]} nötig.`); return; }
    this.events.emit('spawnUnit', unit.id);
  }
  private selectTower(slot: number): void {
    if (this.paused || this.gameOver) return;
    this.tooltip.setVisible(false);
    const card = this.turretCards[slot], tower = this.turrets[card?.index]; if (!tower) return;
    if (this.gold < tower.goldCost) { this.showFeedback(`Für ${turretNames[tower.id]} fehlen ${Math.ceil(tower.goldCost - this.gold)} Gold.`); return; }
    const index = card.index === this.selectedTurretIndex ? -1 : card.index;
    this.events.emit('selectTurret', index);
    this.showFeedback(index >= 0 ? `${turretNames[tower.id]}: Bauplatz wählen oder 4 / 5 / 6 drücken. Escape bricht ab.` : 'Bauauswahl aufgehoben.');
  }
  private advanceEpoch(): void {
    if (this.paused || this.gameOver || this.currentEpoch.xpToNext <= 0) return;
    if (!this.epochReady) { this.showFeedback(`Noch ${Math.max(0, this.currentEpoch.xpToNext - Math.floor(this.xp))} Erfahrung bis zur nächsten Epoche.`); return; }
    this.events.emit('advanceEpoch');
  }
  private useAbility(index: number): void {
    if (this.paused || this.gameOver) return;
    if (index === 1 && ['stone', 'castle'].includes(this.currentEpoch.id)) { this.showFeedback('Artillerie wird ab der Renaissance verfügbar.'); return; }
    if (this.cooldowns[index] > 0) { this.showFeedback(`In ${Math.ceil(this.cooldowns[index] / 1000)} Sekunden wieder bereit.`); return; }
    this.events.emit(index === 0 ? 'useRainingRocks' : 'useArtilleryStrike');
  }
  private updateCooldown(index: number, remaining: number): void {
    this.cooldowns[index] = remaining;
    const locked = index === 1 && ['stone', 'castle'].includes(this.currentEpoch.id);
    const label = locked ? 'AB RENAISSANCE' : remaining > 0 ? `${Math.ceil(remaining / 1000)} s` : 'BEREIT';
    const changed = this.abilityTexts[index].text !== label;
    this.abilityTexts[index].setText(label).setColor(locked || remaining > 0 ? C.soft : C.ready);
    this.abilityButtons[index].setFillStyle(locked || remaining > 0 ? C.dim : C.card);
    // Battle publishes cooldown milliseconds every frame; native labels only change once per second.
    if (changed) this.syncAccessibleControls();
  }
  private setScoutPinned(pinned: boolean): void {
    if (this.paused || this.gameOver) return;
    this.scoutPinned = pinned;
    if (!pinned) this.scoutHover = false;
    this.refreshScoutVisibility(); this.syncAccessibleControls();
    if (pinned) this.access?.announce(this.scoutDescription());
  }
  private refreshScoutVisibility(): void {
    this.scout?.setVisible(!this.paused && !this.gameOver && !!this.scoutWave?.plan && (this.scoutPinned || this.scoutHover));
  }
  private rebuildScout(plan: EnemyWavePlan, surge: number): void {
    this.scout.removeAll(true);
    const background = this.rect(0, 0, 344, 240, C.ink, 0.98).setStrokeStyle(2, C.gold).setInteractive();
    const title = this.text(16, 12, plan.title, 18, '#ffd27a');
    const subtitle = this.text(16, 38, `Welle ${plan.number} · ${epochNames[plan.epoch]} · ${plan.unitIds.length} Einheiten`
      + (surge > 0 ? ` · Stärke +${surge} %` : ''), 11, surge > 0 ? '#e0afa1' : C.muted);
    const close = this.rect(310, 10, 24, 24, C.card).setInteractive({ useHandCursor: true });
    close.on('pointerdown', () => this.setScoutPinned(false));
    this.scout.add([background, title, subtitle, close, this.text(322, 22, '×', 18, C.dark).setOrigin(0.5)]);
    const startX = (344 - plan.roster.length * 72 - (plan.roster.length - 1) * 7) / 2;
    plan.roster.forEach((entry, index) => {
      const x = startX + index * 79;
      const card = this.rect(x, 62, 72, 82, C.card).setStrokeStyle(2, C.line);
      const key = `${entry.id}-enemy`;
      const texture = this.textures.get(key);
      const portrait = this.add.image(x + 36, 92, key, texture.has('portrait') ? 'portrait' : 0);
      portrait.setScale(Math.min(57 / portrait.width, 57 / portrait.height));
      const count = this.text(x + 65, 65, `${entry.count}×`, 12, C.dark).setFontStyle('bold').setStroke('#f1dfb8', 4).setOrigin(1, 0);
      const name = this.text(x + 36, 127, unitNames[entry.id] || entry.id, 11, C.dark).setOrigin(0.5, 0);
      if (name.width > 68) name.setFontSize(9);
      this.scout.add([card, portrait, count, name]);
    });
    const advice = this.text(16, 158, plan.advice, 12, C.text).setWordWrapWidth(310);
    this.scoutStatus = this.text(16, 216, '', 11, C.muted);
    this.scout.add([this.rect(16, 150, 312, 1, C.border), advice, this.scoutStatus]);
  }

  private updateWave(wave: Wave): void {
    const seconds = Math.max(0, Math.ceil(wave.remainingMs / 1000));
    this.scoutWave = wave;
    const plan = wave.plan;
    this.waveText.setText(plan ? `${wave.phase === 'assault' ? 'ANGRIFF' : 'WELLE'} ${plan.number} · ${plan.title}` : `WELLE ${wave.number}`)
      .setFontSize(12).setLetterSpacing(0.3).setColor(wave.phase === 'assault' ? '#e0afa1' : '#f0b84a');
    if (this.waveText.width > 266) this.waveText.setFontSize(11);
    this.waveDetail.setText(wave.phase === 'assault' ? `Noch ${seconds} s · Aufklärung mit I` : `Angriff in ${seconds} s · Aufklärung mit I`);
    if (plan) {
      const surge = Math.round(((wave.surge ?? 1) - 1) * 100);
      const revision = `${plan.number}:${plan.epoch}:${plan.tactic}:${surge}`;
      if (revision !== this.scoutRevision) { this.scoutRevision = revision; this.rebuildScout(plan, surge); }
      this.scoutStatus.setText(wave.phase === 'assault'
        ? `Geplant: ${plan.unitIds.length} · Eingetroffen: ${wave.arrived ?? 0} · Aufklärung: I`
        : `Geplante Aufstellung · Angriff in ${seconds} s`);
    }
    this.refreshScoutVisibility();
    this.enemyEpochText.setText(`GEGNER · ${(epochNames[wave.enemyEpoch] || wave.enemyEpoch).toUpperCase()}`);
    this.incomeText.setText(`+${wave.incomePerSecond.toLocaleString('de-DE', { maximumFractionDigits: 1 })} / s`);
    this.timerText.setText(this.formatTime(wave.elapsedMs)); this.armyText.setText(`${wave.army} / ${wave.armyLimit}`); this.syncAccessibleControls();
  }
  private updateSpeed(speed: number): void {
    this.speed = speed;
    this.speedButtons.forEach((button, index) => button.setFillStyle([1, 2, 4][index] === speed ? C.pick : C.card)
      .setStrokeStyle([1, 2, 4][index] === speed ? 5 : 2, [1, 2, 4][index] === speed ? C.gold : C.line));
    this.syncAccessibleControls();
  }
  private showTooltip(card: Card, tower: boolean): void {
    if (this.gameOver || this.paused || card.index < 0) return;
    const item = tower ? this.turrets[card.index] : this.units[card.index];
    this.tooltip.setPosition(Phaser.Math.Clamp(card.bg.x, 24, 826), 506).setVisible(true);
    this.tooltipTitle.setText((tower ? turretNames : unitNames)[item.id] || item.name);
    this.tooltipRole.setText(tower ? 'Bauplatz wählen. Gebaute Türme: verbessern oder verkaufen.' : unitRoles[item.id]);
    this.tooltipStats.setText(`${item.hp} LP   ·   ${item.damage} Schaden   ·   ${item.range} Reichweite   ·   alle ${formatSeconds(item.attackSpeed)} s`);
  }
  private showFeedback(message: string, durationMs = 3600): void {
    if (this.gameOver) return;
    const translated = message.replace('Not enough gold!', 'Nicht genug Gold.');
    this.feedbackText.setText(translated).setFontSize(translated.length > 84 ? 12 : 14); this.feedback.setVisible(true);
    this.access?.announce(translated);
    this.feedbackTimer?.remove(); this.feedbackTimer = undefined;
    if (durationMs > 0) this.feedbackTimer = this.time.delayedCall(durationMs, () => {
      this.feedback.setVisible(false); this.showOpeningHint();
    });
  }
  private showOpeningHint(): void {
    if (this.openingHintPending && !this.gameOver) this.showFeedback('Rekrutiere deine erste Truppe: Karte anklicken oder Q W E R drücken.', 0);
  }
  private hideFeedback(): void { this.feedbackTimer?.remove(); this.feedbackTimer = undefined; this.feedback.setVisible(false); }

  private requestPause(): void { if (!this.gameOver && !isPortraitBlocked()) this.events.emit('togglePause'); }
  private setPaused(paused: boolean): void {
    if (this.gameOver) return;
    this.paused = paused; this.tooltip.setVisible(false); this.overlay?.destroy(); this.overlay = undefined;
    if (paused) { this.clearEpochPresentation(); this.updateXP(); }
    if (paused) { this.scoutPinned = false; this.scoutHover = false; }
    this.refreshScoutVisibility();
    this.overlayButtons = []; this.overlayFocus = 0;
    if (!paused) { this.syncAccessibleControls(); return; }
    this.overlay = this.makeOverlay('Eine Pause für deinen Plan.', 'PAUSIERT', 'Die Schlacht wartet auf dich.');
    this.overlayButton(514, 392, 252, 'Weiterspielen', () => this.requestPause());
    this.overlayButton(514, 448, 252, 'Zum Hauptmenü', () => this.returnToMenu());
    this.overlay.add(this.text(640, 538, 'Leertaste oder Escape zum Fortsetzen', 12, C.muted).setOrigin(0.5));
    this.syncAccessibleControls();
  }
  private makeOverlay(title: string, eyebrow: string, description: string): Phaser.GameObjects.Container {
    this.overlayButtons = []; this.overlayFocus = 0;
    this.overlayTitle = eyebrow + ' · ' + title; this.overlayDescription = description;
    const blocker = this.rect(0, 0, 1280, 720, 0x12090b, 0.82).setInteractive();
    const panel = this.rect(354, 173, 572, 394, C.panel).setStrokeStyle(3, C.gold);
    const line = this.rect(608, 205, 64, 2, C.gold);
    const top = this.text(640, 229, eyebrow, 12, '#f0b84a').setLetterSpacing(3).setOrigin(0.5);
    const heading = this.text(640, 277, title, 27).setFontFamily(UI.display).setFontStyle('bold').setOrigin(0.5);
    const sub = this.text(640, 326, description, 14, C.muted).setOrigin(0.5);
    const controls = this.text(640, 511, '↑ / ↓ oder Tab: wählen  ·  Enter: bestätigen', 12, C.muted).setOrigin(0.5);
    return this.add.container(0, 0, [blocker, panel, line, top, heading, sub, controls]).setDepth(500);
  }
  private focusOverlay(index: number): void {
    if (!this.overlay?.active || !this.overlayButtons.length) return;
    this.overlayFocus = Phaser.Math.Wrap(index, 0, this.overlayButtons.length);
    this.overlayButtons.forEach(({ bg }, position) => {
      const focused = position === this.overlayFocus;
      bg.setFillStyle(focused ? C.pick : C.card).setStrokeStyle(focused ? 2 : 1, C.gold, focused ? 1 : 0.6);
    });
  }
  private overlayButton(x: number, y: number, width: number, title: string, action: () => void): void {
    const bg = this.rect(x, y, width, 43, C.card).setInteractive({ useHandCursor: true });
    const index = this.overlayButtons.length;
    const activate = () => {
      if (!this.overlay?.active || !bg.active || !bg.input?.enabled) return;
      this.focusOverlay(index);
      // Scene transitions are queued; reject a second activation until that transition runs.
      this.overlayButtons.forEach(button => button.bg.disableInteractive());
      action();
    };
    bg.on('pointerover', () => this.focusOverlay(index)).on('pointerdown', activate);
    this.overlayButtons.push({ bg, activate, label: title });
    this.overlay?.add([bg, this.text(x + width / 2, y + 21.5, title, 15, C.dark).setFontStyle('bold').setOrigin(0.5)]);
    this.focusOverlay(this.overlayFocus);
  }
  private showResult(result: Result): void {
    this.gameOver = true; this.paused = false; this.tooltip.setVisible(false); this.feedback.setVisible(false); this.overlay?.destroy();
    this.clearEpochPresentation(); this.updateXP();
    this.scoutPinned = false; this.scoutHover = false; this.refreshScoutVisibility();
    const won = result?.winner === 'player';
    this.overlay = this.makeOverlay(won ? 'Dein Reich besteht.' : 'Ein Reich fällt. Ein neues wartet.', won ? 'SIEG' : 'NIEDERLAGE',
      `${this.formatTime(result?.elapsedMs || 0)} gespielt  ·  ${result?.kills || 0} Gegner besiegt  ·  ${epochNames[this.currentEpoch.id]}`);
    const streak = (result?.bestStreak ?? 0) >= 2 ? `beste Serie ${result!.bestStreak}` : 'keine Serie';
    const waves = result?.waves ?? 0;
    this.overlay.add(this.text(640, 356, `${Math.round(result?.goldEarned ?? 0).toLocaleString('de-DE')} Gold verdient`
      + `   ·   ${waves} ${waves === 1 ? 'Welle' : 'Wellen'}   ·   ${streak}`, 13, '#e6d8c2').setOrigin(0.5));
    this.overlayButton(514, 392, 252, 'Noch eine Schlacht', () => this.restart());
    this.overlayButton(514, 448, 252, 'Zum Hauptmenü', () => this.returnToMenu());
    const tip = won ? 'Andere Taktik. Neue Herausforderung.' : defeatTip(result || {});
    this.overlay.add(this.text(640, 538, tip, 12, C.muted).setOrigin(0.5));
    this.overlayDescription += ' ' + tip; this.syncAccessibleControls();
  }
  private restart(): void { this.scene.stop('BattleScene'); this.scene.restart(); this.scene.launch('BattleScene'); }
  private returnToMenu(): void { this.scene.stop('BattleScene'); this.scene.start('MenuScene'); }
  private nativeShortcut(event: KeyboardEvent): boolean {
    if (event.key === 'Escape' && this.selectedTurretIndex < 0 && !this.towerMenuOpen && !this.scoutPinned && !this.inspection) return false;
    this.onKey(event, true); return true;
  }
  private onKey(event: KeyboardEvent, fromNative = false): void {
    if (isPortraitBlocked()) { event.preventDefault(); return; }
    if (!fromNative && (event.target as HTMLElement | null)?.closest?.('[data-battle-access], input, textarea, select, [contenteditable="true"]')) return;
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const key = event.key.toLowerCase();
    const pauseKey = event.code === 'Space' || event.code === 'Escape';
    const overlayOpen = !!this.overlay?.active && (this.paused || this.gameOver);
    const overlayKey = overlayOpen && ['arrowup', 'arrowdown', 'tab', 'enter'].includes(key);
    const cameraKey = this.cameraCommand(event);
    if (!pauseKey && !overlayKey && !cameraKey && !['q', 'w', 'e', 'r', 'a', 's', 'd', 'f', 'g', 'u', 'i', 'b', '1', '2', '3', '4', '5', '6', 'arrowleft', 'arrowright'].includes(key)) return;
    if (!consumeKeyboardEvent(event) || (event.repeat && !cameraKey)) return;
    if (overlayOpen) {
      if (overlayKey) {
        event.preventDefault();
        if (key === 'enter') this.overlayButtons[this.overlayFocus]?.activate();
        else this.focusOverlay(this.overlayFocus + (key === 'arrowup' || (key === 'tab' && event.shiftKey) ? -1 : 1));
      } else if (pauseKey) {
        event.preventDefault();
        if (this.paused) this.requestPause();
      }
      return;
    }
    if (this.gameOver) return;
    if (event.code === 'Escape' && this.selectedTurretIndex >= 0 && !this.paused) { this.events.emit('selectTurret', -1); this.showFeedback('Bauauswahl aufgehoben.'); return; }
    // An open tower menu is the closest dialog: Escape dismisses it before it reaches the pause screen.
    if (event.code === 'Escape' && this.towerMenuOpen && !this.paused) { event.preventDefault(); this.events.emit('closeTurretMenu'); return; }
    if (event.code === 'Escape' && this.scoutPinned) { event.preventDefault(); this.setScoutPinned(false); return; }
    if (event.code === 'Escape' && this.inspection) { event.preventDefault(); this.events.emit('clearUnitInspection'); return; }
    if (pauseKey) { event.preventDefault(); this.requestPause(); return; }
    if (this.paused) return;
    if (cameraKey) { event.preventDefault(); cameraKey(); return; }
    if (key === 'b') { event.preventDefault(); this.access?.toggleOpen(); return; }
    if (['4', '5', '6'].includes(key)) { event.preventDefault(); this.events.emit('activateTurretSlot', Number(key) - 4); return; }
    if (key === 'arrowleft' || key === 'arrowright') { event.preventDefault(); this.events.emit('inspectUnit', key === 'arrowleft' ? -1 : 1); return; }
    if (key === 'i') { event.preventDefault(); this.setScoutPinned(!this.scoutPinned); return; }
    const unit = ['q', 'w', 'e', 'r'].indexOf(key), tower = ['a', 's', 'd'].indexOf(key);
    if (unit >= 0) { this.recruit(unit); return; } if (tower >= 0) { this.selectTower(tower); return; }
    if (key === 'f') this.useAbility(0); if (key === 'g') this.useAbility(1); if (key === 'u') this.advanceEpoch();
    if (['1', '2', '3'].includes(key)) this.events.emit('setSimulationSpeed', [1, 2, 4][Number(key) - 1]);
  }
  /** + and - zoom, the two keys left of C scroll (Y and X on a German keyboard), 0 returns to the front. */
  private cameraCommand(event: KeyboardEvent): (() => void) | undefined {
    const key = event.key.toLowerCase(), step = 0.22;
    if (key === '+' || key === '=') return () => this.events.emit('cameraZoom', 1.18);
    if (key === '-') return () => this.events.emit('cameraZoom', 1 / 1.18);
    if (key === '0') return () => this.events.emit('cameraFollow');
    if (key === 'o') return () => this.events.emit('cameraOverview');
    if (event.code === 'Home') return () => this.events.emit('cameraLookAt', PLAYER_BASE_X);
    if (event.code === 'KeyZ' || (event.shiftKey && key === 'arrowleft')) return () => this.events.emit('cameraScroll', -step);
    if (event.code === 'KeyX' || (event.shiftKey && key === 'arrowright')) return () => this.events.emit('cameraScroll', step);
    return undefined;
  }
  private inspectionDescription(): string {
    const unit = this.inspection;
    return unit ? `${unit.side === 'player' ? 'Deine Einheit' : 'Gegner'}: ${unit.name}. ${Math.ceil(unit.hp)} von ${unit.maxHp} Lebenspunkten. ${unit.damage} Schaden, ${unit.range} Reichweite. ${unit.role}`
      : 'Mit Pfeil links/rechts oder den Tasten unten lebende Einheiten beider Seiten inspizieren.';
  }

  private scoutDescription(): string {
    const plan = this.scoutWave?.plan;
    return plan ? `Aufklärung · Welle ${plan.number}: ${plan.title}. ${plan.roster.map(entry => entry.count + ' ' + (unitNames[entry.id] || entry.id)).join(', ')}. ${plan.advice}` : '';
  }

  /** Read real display geometry, so native and canvas pointer targets never disagree. */
  private turretDialogPresentation(): { canvas: CanvasDialogGeometry; description: string } | undefined {
    const menu = this.children.list.find((child): child is Phaser.GameObjects.Container =>
      child instanceof Phaser.GameObjects.Container && !!child.getByName('turret-upgrade'));
    if (!menu) return;
    const controls = ['upgrade', 'sell', 'close'].map(id => ({ id, object: menu.getByName('turret-' + id) }));
    if (!controls.every(control => control.object instanceof Phaser.GameObjects.Rectangle || control.object instanceof Phaser.GameObjects.Text)) return;
    const buttons = controls.map(({ id, object }) => ({ id, ...(object as Phaser.GameObjects.Rectangle | Phaser.GameObjects.Text).getBounds() }));
    const description = menu.list.filter((child): child is Phaser.GameObjects.Text => child instanceof Phaser.GameObjects.Text)
      .map(text => text.text).filter(text => text.length > 1).join('. ');
    return { canvas: { bounds: menu.getBounds(), buttons }, description };
  }

  private syncAccessibleControls(): void {
    if (!this.access) return;
    const inactive = this.paused || this.gameOver || isPortraitBlocked();
    const unitButtons = this.unitCards.map((card, slot) => ({ id: card.id, label: `${unitNames[card.id] || card.id} · ${this.units[card.index]?.goldCost ?? 0} Gold`, disabled: inactive, activate: () => this.recruit(slot) }));
    const towerButtons = this.turretCards.map((card, slot) => ({ id: card.id, label: `${turretNames[card.id] || card.id} · ${this.turrets[card.index]?.goldCost ?? 0} Gold`, disabled: inactive, pressed: card.index === this.selectedTurretIndex, activate: () => this.selectTower(slot) }));
    const slots = this.turretAccess.slots.length ? this.turretAccess.slots : [0, 1, 2].map(index => ({ index, occupied: false, name: 'frei', level: 0 }));
    const placementButtons = slots.map(slot => ({ id: 'slot-' + slot.index, label: `Bauplatz ${slot.index + 1} · ${slot.occupied ? slot.name + ', Stufe ' + slot.level : 'frei'} · Taste ${slot.index + 4}`, disabled: inactive, activate: () => this.events.emit('activateTurretSlot', slot.index) }));
    let dialog: AccessDialog | null = null;
    if (this.overlay?.active && (this.paused || this.gameOver)) {
      dialog = { id: this.gameOver ? 'result' : 'pause', title: this.overlayTitle, description: this.overlayDescription,
        buttons: this.overlayButtons.map((button, index) => ({ id: 'overlay-' + index, label: button.label, activate: button.activate, focus: () => this.focusOverlay(index) })),
        escape: () => { if (this.paused) this.requestPause(); } };
    } else if (this.towerMenuOpen && this.turretAccess.menu) {
      const tower = this.turretAccess.menu, presentation = this.turretDialogPresentation();
      dialog = { id: 'tower-' + tower.slotIndex, title: `${tower.name} · Stufe ${tower.level}`,
        canvas: presentation?.canvas, description: `Bauplatz ${tower.slotIndex + 1}. Gold: ${Math.floor(this.gold)}. ${presentation?.description || ''}`.trim(),
        buttons: [
          { id: 'upgrade', label: tower.upgradeCost === null ? 'Höchste Turmstufe erreicht' : `Turm verbessern · ${tower.upgradeCost} Gold`, disabled: inactive || !tower.canUpgrade, activate: () => this.events.emit('turretMenuAction', 'upgrade') },
          { id: 'sell', label: `Turm verkaufen · ${tower.sellRefund} Gold zurück`, disabled: inactive, activate: () => this.events.emit('turretMenuAction', 'sell') },
          { id: 'close', label: 'Turmmenü schließen', activate: () => this.events.emit('closeTurretMenu') }], escape: () => this.events.emit('closeTurretMenu') };

    }
    this.access.update({ blocked: isPortraitBlocked(), status: `${epochNames[this.currentEpoch.id]} · ${Math.floor(this.gold)} Gold · Armee ${this.scoutWave?.army ?? 0}/${this.scoutWave?.armyLimit ?? 24} · ${this.waveText.text}`,
      announcement: '', pause: { id: 'pause', label: 'Pause', disabled: this.gameOver, activate: () => this.requestPause() }, dialog,
      groups: [
        { id: 'units', label: 'Truppen', buttons: unitButtons },
        { id: 'build', label: 'Bauen', buttons: [...towerButtons, ...placementButtons], description: this.selectedTurretIndex >= 0 ? 'Turm gewählt. Jetzt Bauplatz 1, 2 oder 3 wählen.' : 'Erst Turmtyp, dann freien Bauplatz wählen. Belegte Plätze öffnen Ausbau und Verkauf.' },
        { id: 'commands', label: 'Befehle', buttons: [
          { id: 'evolve', label: this.currentEpoch.xpToNext <= 0 ? 'Höchste Epoche erreicht' : 'Epoche weiterentwickeln', disabled: inactive || this.currentEpoch.xpToNext <= 0, activate: () => this.advanceEpoch() },
          ...['Meteorregen', 'Artillerie'].map((label, index) => ({ id: 'ability-' + index, label: `${label} · ${this.abilityTexts[index].text}`, disabled: inactive, activate: () => this.useAbility(index) })),
          ...[1, 2, 4].map(speed => ({ id: 'speed-' + speed, label: `${speed}× Tempo`, disabled: inactive, pressed: this.speed === speed, activate: () => this.events.emit('setSimulationSpeed', speed) })),
          { id: 'scout', label: this.scoutPinned ? 'Aufklärung schließen' : 'Wellenaufklärung', pressed: this.scoutPinned, disabled: inactive, activate: () => this.setScoutPinned(!this.scoutPinned) }],
          description: this.scoutPinned ? this.scoutDescription() : undefined },
        { id: 'camera', label: 'Karte', description: 'Tasten: + und - zoomen, Y und X bewegen die Karte, O zeigt die ganze Front, 0 folgt der Front.', buttons: [
          ...([['closer', 'Näher heran', 'cameraZoom', 1.3], ['farther', 'Weiter weg', 'cameraZoom', 1 / 1.3], ['west', 'Nach links', 'cameraScroll', -0.4],
            ['east', 'Nach rechts', 'cameraScroll', 0.4]] as const).map(([id, label, event, value]) => ({ id, label, disabled: inactive, activate: () => this.events.emit(event, value) })),
          { id: 'overview', label: 'Ganze Front', disabled: inactive, activate: () => this.events.emit('cameraOverview') },
          { id: 'follow', label: 'Zur Front', disabled: inactive, activate: () => this.events.emit('cameraFollow') }] },
        { id: 'inspect', label: 'Einheiten', description: this.inspectionDescription(), buttons: [
          { id: 'previous', label: 'Vorherige Einheit', disabled: inactive, activate: () => this.events.emit('inspectUnit', -1) },
          { id: 'next', label: 'Nächste Einheit', disabled: inactive, activate: () => this.events.emit('inspectUnit', 1) },
          { id: 'clear', label: 'Inspektion schließen', disabled: !this.inspection, activate: () => this.events.emit('clearUnitInspection') }] }],
    });
  }

  private formatTime(milliseconds: number): string {
    const seconds = Math.floor(milliseconds / 1000);
    return `${Math.floor(seconds / 60).toString().padStart(2, '0')}:${(seconds % 60).toString().padStart(2, '0')}`;
  }
}
