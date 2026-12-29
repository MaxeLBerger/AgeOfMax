/** One place for the measures of the long front. World pixels; the lane runs from fortress to fortress. */
export const LANE_Y = 500;
export const LANE_WIDTH = 2400;
export const LANE_CENTER = LANE_WIDTH / 2;
export const PLAYER_BASE_X = 100;
export const ENEMY_BASE_X = LANE_WIDTH - PLAYER_BASE_X;
export const PLAYER_SPAWN_X = 150;
export const ENEMY_SPAWN_X = LANE_WIDTH - PLAYER_SPAWN_X;

/** The painted ground reaches a little behind both fortresses. */
export const VIEW_LEFT = -96;
export const VIEW_RIGHT = LANE_WIDTH + 96;
export const SCREEN_WIDTH = 1280;
export const SCREEN_HEIGHT = 720;

/** The front is more than twice as long: troops march faster, reach and damage stay as listed on the cards. */
export const MARCH_PACE = 1.6;

/** The banner in the middle pays its owner every second. */
export const FLAG = { radius: 120, captureMs: 3000, income: [2, 3, 5, 8, 12] };

export type FlagOwner = 'player' | 'enemy' | null;
/** control runs from -1 (enemy) to 1 (player); the owner keeps the banner until it is pulled down. */
export interface FlagState { control: number; owner: FlagOwner }

/** Only one army near the banner moves it; two armies contest it and it stands still. */
export function advanceFlag(state: FlagState, playerNear: boolean, enemyNear: boolean, stepMs: number): FlagState {
  if (playerNear === enemyNear) return state;
  const control = Math.max(-1, Math.min(1, state.control + (playerNear ? 1 : -1) * stepMs / FLAG.captureMs));
  let owner = state.owner;
  if (control >= 1) owner = 'player';
  else if (control <= -1) owner = 'enemy';
  else if ((owner === 'player' && control <= 0) || (owner === 'enemy' && control >= 0)) owner = null;
  return { control, owner };
}

/** Where the camera looks: between the two leading troops, but never so far ahead that the own army leaves the picture. */
export function frontFocus(playerLead: number | null, enemyLead: number | null, viewWidth: number): number {
  if (playerLead === null) return VIEW_LEFT + viewWidth / 2;
  return Math.min((playerLead + (enemyLead ?? ENEMY_BASE_X)) / 2, playerLead + viewWidth * 0.3);
}

/** What the HUD needs to draw the overview bar. */
export interface FrontState {
  left: number; right: number; zoom: number; following: boolean;
  player: number[]; enemy: number[]; flag: FlagState;
}
