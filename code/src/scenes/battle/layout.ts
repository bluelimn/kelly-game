/** 전투 화면 배치(내부 해상도 480×270 기준). */
export const ORDER_Y = 2;
export const MSG_Y = 17;
export const MSG_H = 14;
export const PANEL_Y = 198;
export const PANEL_H = 72;
export const MENU_X = 2;
export const MENU_W = 186;
export const PARTY_X = 190;
export const PARTY_W = 288;

/**
 * 적의 발 위치(아래 가운데) — 적 수마다 따로 둔다. 이름표(발 아래 23px)와 머리 위 상태 글자가 서로 겹치지 않게
 * 두 줄(왼쪽·오른쪽)로 엇갈려 세운다. 4마리일 때는 아래쪽 이름표가 명령판(y 198) 바로 위에서 끝난다.
 */
const ENEMY_LAYOUTS: Record<number, Array<{ x: number; y: number }>> = {
  1: [{ x: 110, y: 140 }],
  2: [
    { x: 130, y: 112 },
    { x: 70, y: 166 },
  ],
  3: [
    { x: 130, y: 98 },
    { x: 62, y: 134 },
    { x: 150, y: 170 },
  ],
  4: [
    { x: 64, y: 86 },
    { x: 152, y: 104 },
    { x: 70, y: 154 },
    { x: 158, y: 170 },
  ],
};

export function enemySlots(count: number): Array<{ x: number; y: number }> {
  return ENEMY_LAYOUTS[Math.min(4, Math.max(1, count))];
}

export const PARTY_SLOTS = [
  { x: 380, y: 118 },
  { x: 428, y: 148 },
  { x: 380, y: 176 },
  { x: 432, y: 190 },
];

/** 지켜야 하는 수레(목표형 전투)는 적과 동료 사이에 선다. */
export const ESCORT_SLOT = { x: 300, y: 172 };
/** 출전 자리가 다 찼을 때 동행이 서는 곳 */
export const GUEST_EXTRA_SLOT = { x: 336, y: 132 };
