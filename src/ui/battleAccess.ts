/** Read-only snapshots; all mutations still pass through BattleScene's normal guards. */
export interface TurretAccessState {
  slots: Array<{ index: number; occupied: boolean; name: string; level: number }>;
  menu: null | { slotIndex: number; name: string; level: number; upgradeCost: number | null; canUpgrade: boolean; sellRefund: number };
}
export interface UnitInspectionState {
  uid: number; side: 'player' | 'enemy'; id: string; name: string; hp: number; maxHp: number; damage: number; range: number; role: string;
}
export interface AccessButton {
  id: string; label: string; disabled?: boolean; pressed?: boolean; activate: () => void; focus?: () => void;
}
export interface AccessGroup { id: string; label: string; buttons: AccessButton[]; description?: string }
export interface AccessRect { x: number; y: number; width: number; height: number }
export interface CanvasDialogGeometry { bounds: AccessRect; buttons: Array<AccessRect & { id: string }> }
export interface AccessDialog {
  id: string; title: string; description: string; buttons: AccessButton[]; escape: () => void;
  canvas?: CanvasDialogGeometry;
}
export interface BattleAccessModel {
  status: string; announcement: string; groups: AccessGroup[]; pause: AccessButton; dialog: AccessDialog | null; blocked: boolean;
}
/** Canvas rows between the floating HUD bars: overview bar on top, command bar below. */
export const FIELD_TOP = 62, FIELD_BOTTOM = 618;
