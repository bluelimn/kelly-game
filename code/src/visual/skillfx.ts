/**
 * 술법 이펙트 · 공격 몸짓 표(설계서 20.11) — 그림 파일 없이 코드로 그리는 이펙트를 기술마다 고른다.
 * 여기는 표만 둔다(Phaser 없음). 그리는 쪽은 visual/battlefx.ts.
 */
import type { Kind } from '../battle/types';

/**
 * 몸짓: melee = 대상 앞까지 달려가 친다 · cast = 발밑 술법 원 + 살짝 떠오름 · throw = 팔을 뻗어 던진다(날아가는 것)
 * · stand = 제자리에서 몸을 앞으로 · self = 제 몸에 빛.
 */
export type Motion = 'melee' | 'cast' | 'throw' | 'stand' | 'self';
/** 시전자에서 대상까지 날아가는 것 */
export type Travel = 'vial' | 'talisman' | 'coin' | 'meat' | 'bolt' | 'stone' | 'fireball' | 'net' | 'pack';
/** 닿은 자리의 이펙트 */
export type Impact =
  | 'slash'
  | 'twin'
  | 'slam'
  | 'xflash'
  | 'claw'
  | 'bash'
  | 'explosion'
  | 'nova'
  | 'aura'
  | 'shield'
  | 'dust'
  | 'splash'
  | 'curse'
  | 'luck'
  | 'coins'
  | 'stamp'
  | 'paper'
  | 'earth'
  | 'wind'
  | 'water'
  | 'fire'
  | 'steam'
  | 'heal'
  | 'leaves'
  | 'smoke'
  | 'feathers'
  | 'arrows'
  | 'split'
  | 'buff'
  | 'debuff'
  | 'scales'
  | 'mist'
  | 'eye'
  | 'shout'
  | 'pillar'
  | 'burst';

export const IMPACTS: readonly Impact[] = [
  'slash', 'twin', 'slam', 'xflash', 'claw', 'bash', 'explosion', 'nova', 'aura', 'shield', 'dust', 'splash', 'curse', 'luck', 'coins', 'stamp', 'paper',
  'earth', 'wind', 'water', 'fire', 'steam', 'heal', 'leaves', 'smoke', 'feathers', 'arrows', 'split', 'buff', 'debuff', 'scales', 'mist', 'eye', 'shout',
  'pillar', 'burst',
];

/** 맞히는 이펙트 — 피해가 없고 상태만 걸리면 강화(buff) · 약화(debuff)로 바꿔 그린다 */
export const HIT_IMPACTS: readonly Impact[] = ['slash', 'twin', 'slam', 'xflash', 'claw', 'bash', 'burst'];

export interface MoveFx {
  motion: Motion;
  travel?: Travel;
  impact: Impact;
  color?: number;
  /** 이펙트를 그릴 곳: 대상마다(기본) · 시전자 · 적 쪽 가운데 · 아군 쪽 가운데 */
  at?: 'targets' | 'self' | 'foes' | 'allies';
  /** 술법 원의 색(cast) — 없으면 color */
  circle?: number;
}

const WHITE = 0xffffff;
const GOLD = 0xffd060;
const ORANGE = 0xff8a3a;
const GREEN = 0x7ee08a;
const PURPLE = 0xb07aff;
const BLUE = 0x6ab8ff;
const EARTH = 0xc89a5a;
const SILVER = 0xd8e0ea;
const INK = 0x8a6aff;

/** 동료 기술마다(설계서 20.11 표) */
export const SKILL_FX: Record<string, MoveFx> = {
  attack: { motion: 'melee', impact: 'slash', color: WHITE },
  // 켈리 — 몸을 키우는 술법: 달려가 치거나, 제 몸에 빛
  kelly_strength: { motion: 'melee', impact: 'bash', color: 0xffb060 },
  kelly_speed: { motion: 'melee', impact: 'twin', color: 0x9fe8ff },
  kelly_weight: { motion: 'melee', impact: 'slam', color: EARTH },
  kelly_joint: { motion: 'melee', impact: 'xflash', color: WHITE },
  kelly_breach: { motion: 'stand', impact: 'explosion', color: ORANGE },
  kelly_blast: { motion: 'stand', impact: 'nova', color: ORANGE, at: 'self' },
  kelly_harden: { motion: 'self', impact: 'aura', color: SILVER, at: 'self' },
  kelly_painblock: { motion: 'self', impact: 'aura', color: 0xff8a8a, at: 'self' },
  kelly_react: { motion: 'self', impact: 'aura', color: GOLD, at: 'self' },
  kelly_barrier: { motion: 'stand', impact: 'shield', color: 0x9fd8ff },
  kelly_unwrap: { motion: 'self', impact: 'dust', color: SILVER, at: 'self' },
  kelly_call: { motion: 'stand', impact: 'buff', color: GOLD },
  kelly_bank: { motion: 'stand', impact: 'water', color: BLUE, at: 'foes' },
  kelly_cart: { motion: 'stand', impact: 'dust', color: EARTH, at: 'allies' },
  // 바르트 — 시약병을 던진다
  bart_corrode: { motion: 'throw', travel: 'vial', impact: 'splash', color: 0x9be05a },
  bart_powder: { motion: 'throw', travel: 'vial', impact: 'dust', color: 0x8a7a6a },
  bart_salve: { motion: 'throw', travel: 'vial', impact: 'heal', color: GREEN },
  bart_patch: { motion: 'throw', travel: 'vial', impact: 'buff', color: 0x9fd8ff },
  bart_fuel: { motion: 'throw', travel: 'vial', impact: 'splash', color: 0x3a3028 },
  // 니카 — 확률: 동전 · 보랏빛 저주
  nika_trip: { motion: 'cast', impact: 'curse', color: PURPLE },
  nika_stumble: { motion: 'cast', impact: 'curse', color: PURPLE },
  nika_jinx: { motion: 'cast', impact: 'curse', color: 0x8a4aff },
  nika_luck: { motion: 'cast', impact: 'luck', color: GOLD },
  nika_evade: { motion: 'cast', impact: 'luck', color: GOLD },
  nika_raise: { motion: 'self', impact: 'coins', color: GOLD, at: 'self' },
  // 오벨 — 계약 · 종이(요괴 그림은 summon 이 따로 보인다)
  obel_seogi: { motion: 'cast', impact: 'paper', color: WHITE, circle: INK },
  obel_eye: { motion: 'cast', impact: 'eye', color: WHITE, circle: INK },
  obel_clause: { motion: 'stand', impact: 'stamp', color: 0xe04a3a },
  obel_gulim: { motion: 'cast', impact: 'paper', color: WHITE, circle: INK, at: 'self' },
  obel_ttuksae: { motion: 'cast', impact: 'paper', color: WHITE, circle: INK, at: 'foes' },
  obel_soemeogi: { motion: 'cast', impact: 'burst', color: SILVER, circle: INK },
  obel_wisp: { motion: 'cast', impact: 'curse', color: 0x7affd0, circle: INK },
  obel_paper: { motion: 'cast', impact: 'paper', color: 0xe8e0c8, circle: INK },
  // 린 — 정령: 흙 · 바람 · 물 · 불
  rin_greet: { motion: 'cast', impact: 'buff', color: 0xffd8f0 },
  rin_prop: { motion: 'cast', impact: 'earth', color: EARTH },
  rin_tailwind: { motion: 'cast', impact: 'wind', color: 0xe8f4ff },
  rin_sip: { motion: 'cast', impact: 'water', color: BLUE },
  rin_divert: { motion: 'cast', impact: 'water', color: BLUE },
  rin_mist: { motion: 'cast', impact: 'steam', color: 0xeef2f6 },
  rin_hush: { motion: 'cast', impact: 'wind', color: 0xe8f4ff },
  rin_firebelt: { motion: 'cast', impact: 'fire', color: ORANGE },
  rin_wall: { motion: 'cast', impact: 'earth', color: EARTH, at: 'allies' },
  // 고슈 — 숲 · 짐승
  gosh_pacify: { motion: 'cast', impact: 'leaves', color: GREEN },
  gosh_bait: { motion: 'throw', travel: 'meat', impact: 'leaves', color: 0xffc89a },
  gosh_wolf: { motion: 'self', impact: 'smoke', color: 0xb8b0a8, at: 'self' },
  gosh_egret: { motion: 'self', impact: 'feathers', color: 0xe8e0d0, at: 'self' },
  gosh_guest: { motion: 'stand', travel: 'pack', impact: 'claw', color: WHITE },
  // 유안 — 부적
  yuan_wind: { motion: 'cast', impact: 'wind', color: 0xe8f4ff, at: 'allies', circle: 0xffe28a },
  yuan_wall: { motion: 'throw', travel: 'talisman', impact: 'scales', color: SILVER },
  yuan_fire: { motion: 'throw', travel: 'talisman', impact: 'explosion', color: 0xff6a3a },
  yuan_mist: { motion: 'throw', travel: 'talisman', impact: 'mist', color: 0xeef2f6 },
  yuan_arrows: { motion: 'cast', impact: 'arrows', color: 0xffe28a },
  yuan_door: { motion: 'cast', impact: 'pillar', color: 0xffe28a, at: 'allies' },
  yuan_eye: { motion: 'throw', travel: 'talisman', impact: 'eye', color: 0xffe28a },
  yuan_blade: { motion: 'cast', impact: 'split', color: 0xffe28a },
  free_net: { motion: 'stand', impact: 'xflash', color: WHITE },
  // 15 · 16장(이 전투에서만)
  kelly_planks: { motion: 'melee', impact: 'slam', color: EARTH, at: 'foes' },
  bart_2gram: { motion: 'stand', impact: 'dust', color: 0xd8c890, at: 'foes' },
  obel_feast: { motion: 'cast', impact: 'burst', color: SILVER, circle: INK, at: 'foes' },
  // 17 · 18 · 19장: 여섯 번째(문이 열린 쪽으로만) · 겨눈 손(하늘로 꺾인 폭발) · 접촉 폭발 · 기둥 · 짐칸 뒤집기 · 문 닫기
  kelly_sixth: { motion: 'stand', impact: 'explosion', color: 0xffc070, circle: 0xffe28a, at: 'foes' },
  kelly_aim: { motion: 'stand', impact: 'pillar', color: ORANGE, at: 'foes' },
  kelly_contact: { motion: 'melee', impact: 'xflash', color: ORANGE, at: 'foes' },
  kelly_pillar: { motion: 'self', impact: 'shield', color: BLUE, at: 'self' },
  kelly_tip: { motion: 'stand', impact: 'slam', color: EARTH, at: 'foes' },
  kelly_close: { motion: 'stand', impact: 'dust', color: SILVER, at: 'foes' },
  free_bowl: { motion: 'throw', travel: 'meat', impact: 'buff', color: 0xe8d8a0 },
};

/** 표에 없는 기술(새로 더한 기술 등): 효과 종류로 고른다 */
export function fallbackFx(effectType: string, stat: string | undefined, target: string): MoveFx {
  if (effectType === 'damage') return stat === 'mag' ? { motion: 'cast', impact: 'burst', color: GOLD } : { motion: 'melee', impact: 'slash', color: WHITE };
  if (effectType === 'heal') return { motion: 'cast', impact: 'heal', color: GREEN };
  if (effectType === 'barrier') return { motion: 'stand', impact: 'shield', color: 0x9fd8ff };
  if (target === 'self') return { motion: 'self', impact: 'aura', color: GOLD, at: 'self' };
  if (/ally|allies/i.test(target)) return { motion: 'cast', impact: 'buff', color: GOLD };
  return { motion: 'cast', impact: 'debuff', color: PURPLE };
}

/** 적 · 동행의 행동: 행동 이름(쇠뇌 · 돌팔매 · 포격 …)과 적 종류로 고른다 */
export function enemyFx(kind: Kind | undefined, actionName: string, guard = false): MoveFx {
  if (guard) return { motion: 'self', impact: 'shield', color: SILVER, at: 'self' };
  if (/쇠뇌|사격|화살/.test(actionName)) return { motion: 'throw', travel: 'bolt', impact: 'burst', color: WHITE };
  if (/돌팔매|돌 던지기/.test(actionName)) return { motion: 'throw', travel: 'stone', impact: 'burst', color: EARTH };
  if (/그물|오랏줄/.test(actionName)) return { motion: 'throw', travel: 'net', impact: 'debuff', color: SILVER };
  if (/유리병/.test(actionName)) return { motion: 'throw', travel: 'vial', impact: 'splash', color: 0x8a7a5a };
  if (/포격|불꽃|불씨|남색 불/.test(actionName)) return { motion: 'cast', travel: 'fireball', impact: 'explosion', color: kind === 'caster' && /남색/.test(actionName) ? 0x6a8aff : ORANGE };
  if (/증기|김 뿜/.test(actionName)) return { motion: 'stand', impact: 'steam', color: 0xeef2f6 };
  if (/모래/.test(actionName)) return { motion: 'throw', impact: 'dust', color: EARTH };
  if (/울부짖|짖기|고함|으르렁|휘파람|독려|앞으로!|적힌 길로/.test(actionName)) return { motion: 'stand', impact: 'shout', color: 0xffe0a0, at: 'self' };
  switch (kind) {
    case 'beast':
      return { motion: 'melee', impact: 'claw', color: WHITE };
    case 'iron':
      return { motion: 'melee', impact: 'bash', color: 0xffc080 };
    case 'caster':
      return { motion: 'cast', impact: 'burst', color: PURPLE };
    case 'yokai':
      return { motion: 'cast', impact: 'curse', color: 0x7affd0 };
    default:
      return { motion: 'melee', impact: 'slash', color: WHITE };
  }
}
