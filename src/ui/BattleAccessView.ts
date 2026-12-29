import { FIELD_BOTTOM, FIELD_TOP, type AccessButton, type AccessDialog, type BattleAccessModel } from './battleAccess';
import { PORTRAIT_BLOCK_QUERY } from './viewportGuard';

/** Native controls share the game's actions. Reconcile in place so live updates never steal focus. */
export class BattleAccessView {
  private root = document.createElement('section');
  private toggle = document.createElement('button');
  private panel = document.createElement('div');
  private tabs = document.createElement('div');
  private content = document.createElement('div');
  private status = document.createElement('p');
  private live = document.createElement('p');
  private modal = document.createElement('div');
  private dialog = document.createElement('section');
  private heading = document.createElement('h2');
  private description = document.createElement('p');
  private dialogButtons = document.createElement('div');
  private buttons = new Map<string, HTMLButtonElement>();
  private model?: BattleAccessModel;
  private group = 'units';
  private open = false;
  private dialogId?: string;
  private previousFocus?: HTMLElement;
  private portrait = window.matchMedia(PORTRAIT_BLOCK_QUERY);
  private compact = window.matchMedia('(orientation: landscape) and (max-height: 540px) and (max-width: 1100px)');
  private layoutFrame = 0;
  private layoutKey = '';
  private panelObserver = new ResizeObserver(() => this.scheduleLayout());
  private pointerEvents = ['pointerdown', 'pointerup', 'pointermove', 'mousedown', 'mouseup', 'mousemove', 'touchstart', 'touchend', 'touchmove', 'touchcancel', 'click'];
  private stopPointer = (event: Event) => event.stopPropagation();
  private onViewport = () => { this.render(); if (!this.portrait.matches && this.model?.dialog) this.dialogButtons.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus(); };

  constructor(private onCanvasLayout: () => void, private onShortcut: (event: KeyboardEvent) => boolean) {
    this.root.id = 'battle-access'; this.root.dataset.battleAccess = ''; this.root.setAttribute('aria-label', 'Schlacht bedienen');
    this.toggle.id = 'battle-access-toggle'; this.toggle.type = 'button'; this.toggle.textContent = 'Bedienfeld öffnen · B';
    this.toggle.setAttribute('aria-controls', 'battle-access-panel'); this.toggle.onclick = () => this.setOpen(!this.open);
    this.panel.id = 'battle-access-panel'; this.tabs.className = 'battle-access-tabs'; this.tabs.setAttribute('role', 'tablist');
    this.tabs.setAttribute('aria-label', 'Befehlsbereich'); this.content.className = 'battle-access-content';
    this.status.className = 'battle-access-status'; this.status.id = 'battle-access-status';
    this.live.className = 'visually-hidden'; this.live.setAttribute('role', 'status'); this.live.setAttribute('aria-live', 'polite');
    this.live.setAttribute('aria-atomic', 'true');
    this.panel.append(this.status, this.tabs, this.content); this.root.append(this.toggle, this.panel, this.live);
    this.modal.className = 'battle-access-modal'; this.modal.hidden = true;
    this.dialog.className = 'battle-access-dialog'; this.dialog.setAttribute('role', 'dialog'); this.dialog.setAttribute('aria-modal', 'true');
    this.heading.id = 'battle-dialog-title'; this.description.id = 'battle-dialog-description';
    this.dialog.setAttribute('aria-labelledby', this.heading.id); this.dialog.setAttribute('aria-describedby', this.description.id);
    this.dialogButtons.className = 'battle-access-dialog-buttons'; this.dialog.append(this.heading, this.description, this.dialogButtons);
    this.modal.append(this.dialog); this.root.append(this.modal);
    this.root.addEventListener('keydown', this.onKey);
    // Phaser listens on window for off-canvas mouse/touch events. A native order must never hit the canvas too.
    this.pointerEvents.forEach(type => this.root.addEventListener(type, this.stopPointer));
    document.body.append(this.root);
    this.portrait.addEventListener('change', this.onViewport); this.compact.addEventListener('change', this.onViewport);
    window.addEventListener('resize', this.onViewport); this.panelObserver.observe(this.panel);
    this.render();
  }

  update(model: BattleAccessModel): void { this.model = model; this.render(); }
  setOpen(open: boolean, group?: string): void {
    this.open = open; if (group) this.group = group; this.render();
    if (open) this.tabs.querySelector<HTMLButtonElement>('[aria-selected="true"]')?.focus(); else this.toggle.focus();
  }
  toggleOpen(): void { this.setOpen(!this.open); }
  announce(message: string): void { if (message && this.live.textContent !== message) this.live.textContent = message; }

  private reconcile(container: HTMLElement, entries: AccessButton[], prefix: string): void {
    const ids = new Set(entries.map(entry => prefix + entry.id));
    for (const child of [...container.children]) if (!ids.has((child as HTMLElement).dataset.action || '')) child.remove();
    entries.forEach(entry => {
      const key = prefix + entry.id;
      let button = this.buttons.get(key);
      if (!button) { button = document.createElement('button'); button.type = 'button'; button.dataset.action = key; this.buttons.set(key, button); }
      if (button.parentElement !== container) container.append(button);
      if (button.textContent !== entry.label) button.textContent = entry.label; button.disabled = !!entry.disabled;
      if (entry.pressed !== undefined) button.setAttribute('aria-pressed', String(entry.pressed)); else button.removeAttribute('aria-pressed');
      button.onclick = () => { if (!button.disabled && !this.portrait.matches) entry.activate(); };
      button.onfocus = () => entry.focus?.();
      button.onpointerenter = () => { if (prefix === 'dialog-' && !button.disabled) button.focus(); };
    });
  }

  private render(): void {
    const model = this.model, blocked = this.portrait.matches || !!model?.blocked;
    this.root.hidden = blocked; this.root.inert = blocked;
    this.root.classList.toggle('compact', this.compact.matches);
    this.scheduleLayout();
    this.panel.hidden = !(this.open || this.compact.matches);
    this.toggle.setAttribute('aria-expanded', String(!this.panel.hidden));
    this.toggle.textContent = this.open ? 'Bedienfeld schließen · B' : 'Bedienfeld öffnen · B';
    if (!model) return;
    if (this.status.textContent !== model.status) this.status.textContent = model.status;
    this.announce(model.announcement);
    for (const old of [...this.tabs.children]) if (!(old instanceof HTMLButtonElement) || (old.dataset.action !== 'bar-pause' && !model.groups.some(group => group.id === old.dataset.group))) old.remove();
    for (const group of model.groups) {
      let tab = this.tabs.querySelector<HTMLButtonElement>('[data-group="' + group.id + '"]');
      if (!tab) { tab = document.createElement('button'); tab.type = 'button'; tab.dataset.group = group.id; tab.setAttribute('role', 'tab'); this.tabs.append(tab); }
      tab.id = 'battle-tab-' + group.id; if (tab.textContent !== group.label) tab.textContent = group.label; tab.setAttribute('aria-controls', 'battle-group-' + group.id);
      tab.setAttribute('aria-selected', String(this.group === group.id)); tab.tabIndex = this.group === group.id ? 0 : -1;
      tab.onclick = () => { this.group = group.id; this.render(); };
    }
    let pause = this.tabs.querySelector<HTMLButtonElement>('[data-action="bar-pause"]');
    if (!pause) { pause = document.createElement('button'); pause.type = 'button'; pause.dataset.action = 'bar-pause'; this.tabs.append(pause); }
    if (pause.textContent !== model.pause.label) pause.textContent = model.pause.label; pause.disabled = !!model.pause.disabled; pause.onclick = () => { if (!blocked) model.pause.activate(); };
    for (const old of [...this.content.children]) if (!model.groups.some(group => old.id === 'battle-group-' + group.id)) old.remove();
    for (const group of model.groups) {
      let section = this.content.querySelector<HTMLElement>('#battle-group-' + group.id);
      if (!section) { section = document.createElement('section'); section.id = 'battle-group-' + group.id; section.setAttribute('role', 'tabpanel'); section.setAttribute('aria-labelledby', 'battle-tab-' + group.id); const actions = document.createElement('div'); actions.className = 'battle-access-actions'; const description = document.createElement('p'); section.append(actions, description); this.content.append(section); }
      section.hidden = this.group !== group.id;
      this.reconcile(section.firstElementChild as HTMLElement, group.buttons, group.id + '-');
      const text = section.lastElementChild as HTMLElement; if (text.textContent !== (group.description || '')) text.textContent = group.description || ''; text.hidden = !group.description;
    }
    const dialog = model.dialog;
    this.panel.inert = !!dialog; this.toggle.inert = !!dialog;
    this.modal.hidden = !dialog;
    if (dialog) {
      if (this.heading.textContent !== dialog.title) this.heading.textContent = dialog.title;
      if (this.description.textContent !== dialog.description) this.description.textContent = dialog.description;
      this.reconcile(this.dialogButtons, dialog.buttons, 'dialog-');
      this.positionDialog(dialog);
      if (this.dialogId !== dialog.id) {
        if (!this.dialogId) this.previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : undefined;
        this.dialogId = dialog.id;
        if (!blocked) this.dialogButtons.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus();
      }
      // An affordability update may disable the focused upgrade; keep focus inside the dialog.
      if (!blocked && !this.dialog.contains(document.activeElement)) this.dialogButtons.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus();
    } else if (this.dialogId) {
      this.dialogId = undefined;
      // Hiding a focused dialog can defer blur until layout. The next immediate key must reach its real destination.
      if (document.activeElement instanceof HTMLElement && this.dialog.contains(document.activeElement)) document.activeElement.blur();
      if (!blocked && this.previousFocus?.isConnected && !this.dialog.contains(this.previousFocus)) this.previousFocus.focus();
      this.previousFocus = undefined;
    }
  }

  private positionDialog(dialog: AccessDialog): void {
    const geometry = !this.compact.matches ? dialog.canvas : undefined;
    this.modal.classList.toggle('canvas-dialog', !!geometry);
    if (!geometry) {
      this.dialog.removeAttribute('style');
      for (const button of this.dialogButtons.children) button.removeAttribute('style');
      return;
    }
    const canvas = document.querySelector<HTMLCanvasElement>('#game-canvas canvas')?.getBoundingClientRect();
    if (!canvas) return;
    const sx = canvas.width / 1280, sy = canvas.height / 720, bounds = geometry.bounds;
    const panelStyle = `left:${canvas.left + bounds.x * sx}px;top:${canvas.top + bounds.y * sy}px;width:${bounds.width * sx}px;height:${bounds.height * sy}px`;
    if (this.dialog.getAttribute('style') !== panelStyle) this.dialog.setAttribute('style', panelStyle);
    for (const bounds of geometry.buttons) {
      const button = this.buttons.get('dialog-' + bounds.id); if (!button) continue;
      const style = `left:${(bounds.x - geometry.bounds.x) * sx}px;top:${(bounds.y - geometry.bounds.y) * sy}px;width:${bounds.width * sx}px;height:${bounds.height * sy}px`;
      if (button.getAttribute('style') !== style) button.setAttribute('style', style);
    }
  }

  private scheduleLayout(): void {
    if (this.layoutFrame) return;
    this.layoutFrame = requestAnimationFrame(() => {
      this.layoutFrame = 0;
      const compact = this.compact.matches && !this.portrait.matches && !!this.model;
      const panelHeight = compact ? this.panel.getBoundingClientRect().height : 0;
      // The native panel replaces the canvas HUD bars. Fit the actual field between them above it.
      const available = Math.max(80, window.innerHeight - panelHeight);
      const height = available * 720 / (FIELD_BOTTOM - FIELD_TOP);
      const scale = Math.min(window.innerWidth / 1280, height / 720);
      const offset = -(FIELD_TOP * scale + (height - 720 * scale) / 2);
      const key = compact ? `${height}:${offset}` : 'regular';
      if (key === this.layoutKey) return;
      this.layoutKey = key; document.body.classList.toggle('battle-compact-controls', compact);
      if (compact) {
        document.body.style.setProperty('--battle-canvas-height', `${height}px`);
        document.body.style.setProperty('--battle-canvas-offset', `${offset}px`);
      } else {
        document.body.style.removeProperty('--battle-canvas-height'); document.body.style.removeProperty('--battle-canvas-offset');
      }
      this.onCanvasLayout();
    });
  }

  private onKey = (event: KeyboardEvent): void => {
    // Debug inspection remains available in paused developer sessions.
    if (event.code === 'F2' || event.code === 'F3') return;
    // Native Enter/Space must click once, not also trigger Phaser's global shortcuts.
    event.stopPropagation();
    if (this.portrait.matches) { event.preventDefault(); return; }
    const dialog = this.model?.dialog;
    if (dialog) {
      if (event.key === 'Escape') { event.preventDefault(); dialog.escape(); return; }
      if (['Tab', 'ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault();
        const buttons = [...this.dialogButtons.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')];
        const current = buttons.indexOf(document.activeElement as HTMLButtonElement), direction = event.key === 'ArrowUp' || (event.key === 'Tab' && event.shiftKey) ? -1 : 1;
        buttons[(current + direction + buttons.length) % buttons.length]?.focus();
      }
      return;
    }
    if (event.key === 'Escape') { event.preventDefault(); if (!this.onShortcut(event)) this.setOpen(false); return; }
    // A pinned intelligence panel is supplementary: ordinary battle orders remain available.
    if (!event.ctrlKey && !event.metaKey && !event.altKey && /^([qwerasdfguibozyx0-6+=-]|Home)$/i.test(event.key)) {
      event.preventDefault(); this.onShortcut(event); return;
    }
    const tab = (event.target as HTMLElement).closest<HTMLButtonElement>('[role="tab"]');
    if (tab && ['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) {
      event.preventDefault(); const tabs = [...this.tabs.querySelectorAll<HTMLButtonElement>('[role="tab"]')];
      const index = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (tabs.indexOf(tab) + (event.key === 'ArrowLeft' ? -1 : 1) + tabs.length) % tabs.length;
      this.group = tabs[index].dataset.group!; this.render(); tabs[index].focus();
    }
  };

  destroy(): void {
    this.portrait.removeEventListener('change', this.onViewport); this.compact.removeEventListener('change', this.onViewport);
    window.removeEventListener('resize', this.onViewport); this.panelObserver.disconnect(); cancelAnimationFrame(this.layoutFrame);
    document.body.classList.remove('battle-compact-controls');
    document.body.style.removeProperty('--battle-canvas-height'); document.body.style.removeProperty('--battle-canvas-offset'); this.onCanvasLayout();
    this.root.removeEventListener('keydown', this.onKey);
    this.pointerEvents.forEach(type => this.root.removeEventListener(type, this.stopPointer));
    this.root.remove(); this.buttons.clear();
  }
}
