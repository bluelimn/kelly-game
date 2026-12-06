/**
 * 화면 효과 설정(설계서 20.1): 켬(필터 + 입자) / 가볍게(입자 · 손맛만) / 끔(예전과 같음).
 * localStorage 'kelly-visual' 에 저장한다.
 */
export type FxLevel = 'full' | 'light' | 'off';

export const FX_LEVELS: FxLevel[] = ['full', 'light', 'off'];
export const FX_NAMES: Record<FxLevel, string> = { full: '효과 켬', light: '효과 가볍게', off: '효과 끔' };

const KEY = 'kelly-visual';
let level: FxLevel | null = null;

function storage(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

export function fxLevel(): FxLevel {
  if (level) return level;
  try {
    const v = (JSON.parse(storage()?.getItem(KEY) ?? '{}') as { fx?: unknown }).fx;
    level = FX_LEVELS.includes(v as FxLevel) ? (v as FxLevel) : 'full';
  } catch {
    level = 'full';
  }
  return level;
}

export function setFxLevel(v: FxLevel): void {
  level = v;
  try {
    storage()?.setItem(KEY, JSON.stringify({ fx: v }));
  } catch {
    // 저장이 막힌 환경에서는 이번 실행 동안만.
  }
}

/** 켬 → 가볍게 → 끔 → 켬 */
export function cycleFxLevel(): FxLevel {
  const next = FX_LEVELS[(FX_LEVELS.indexOf(fxLevel()) + 1) % FX_LEVELS.length];
  setFxLevel(next);
  return next;
}

/** 입자 · 손맛(멈춤 · 컷인 · 튐) · 겹을 쓰는가 */
export function fxOn(): boolean {
  return fxLevel() !== 'off';
}

/** 원근 흐림 · 빛 번짐(미리 구운 그림)을 얹는가 — 웹GL에서만(캔버스 그리기는 부드럽게 늘리지 못한다) */
export function filtersOn(): boolean {
  return fxLevel() === 'full';
}
