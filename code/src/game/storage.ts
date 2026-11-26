/**
 * 저장 슬롯(3개)과 저장 코드. 브라우저 localStorage 에만 쓰므로 서버·아이디가 필요 없다.
 * 슬롯 하나 = 저장본 한 벌. 「지금 쓰는 슬롯」에 자동 저장되고, 타이틀의 「이어하기」는 마지막에 쓴 슬롯을 연다.
 */
export const SLOT_COUNT = 3;

const slotKey = (n: number) => `kelly-slot-${n}`;
const ACTIVE_KEY = 'kelly-active-slot';
const LEGACY_KEY = 'kelly-trial-save-v1';
const CODE_PREFIX = 'KELLY2';

function storage(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

export function activeSlot(): number {
  const n = Number(storage()?.getItem(ACTIVE_KEY));
  return n >= 1 && n <= SLOT_COUNT ? n : 1;
}

export function setActiveSlot(n: number): void {
  storage()?.setItem(ACTIVE_KEY, String(n));
}

export function readSlot(n: number): unknown | null {
  migrateLegacy();
  try {
    const raw = storage()?.getItem(slotKey(n));
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function writeSlot(n: number, save: unknown): void {
  try {
    storage()?.setItem(slotKey(n), JSON.stringify(save));
  } catch {
    // 저장이 막힌 환경(시크릿 창 등)에서는 이번 실행 동안만 유지된다.
  }
}

export function deleteSlot(n: number): void {
  storage()?.removeItem(slotKey(n));
}

export function hasSlot(n: number): boolean {
  return !!storage()?.getItem(slotKey(n));
}

/** M1~M2 의 자동 저장 한 벌을 슬롯 1로 옮긴다(슬롯 1이 비어 있을 때만). */
function migrateLegacy(): void {
  const s = storage();
  if (!s) return;
  const legacy = s.getItem(LEGACY_KEY);
  if (!legacy) return;
  if (!s.getItem(slotKey(1))) s.setItem(slotKey(1), legacy);
  s.removeItem(LEGACY_KEY);
}

// ───────── 저장 코드(다른 기기로 옮기기) ─────────

function checksum(text: string): string {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(36);
}

function toBase64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

function fromBase64(b64: string): string {
  const bin = atob(b64);
  const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  return new TextDecoder().decode(bytes);
}

/** 저장본 → 글자 코드(「KELLY2.본문.검사값」). 복사해서 다른 기기에 붙여 넣는다. */
export function encodeSave(save: unknown): string {
  const body = toBase64(JSON.stringify(save));
  return `${CODE_PREFIX}.${body}.${checksum(body)}`;
}

/** 글자 코드 → 저장본. 잘렸거나 다른 글자면 null. */
export function decodeSave(code: string): unknown | null {
  const parts = code.trim().replace(/\s+/g, '').split('.');
  if (parts.length !== 3 || parts[0] !== CODE_PREFIX || checksum(parts[1]) !== parts[2]) return null;
  try {
    return JSON.parse(fromBase64(parts[1]));
  } catch {
    return null;
  }
}
