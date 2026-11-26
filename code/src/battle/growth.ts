import type { CharacterDef, GameData, Stat } from './types';

/** 레벨·경험치·능력치·술법 습득 계산. 저장 방식과 무관한 순수 함수만 둔다. */
export type StatBlock = Record<'hp' | Stat, number>;

export function levelForExp(exp: number, data: GameData): number {
  const table = data.levels.expTable;
  let level = 1;
  for (let i = 0; i < table.length; i++) if (exp >= table[i]) level = i + 1;
  return Math.min(level, data.levels.maxLevel);
}

/** 그 레벨에 도달하는 누적 경험치. 최고 레벨이면 null. */
export function expForLevel(level: number, data: GameData): number | null {
  if (level > data.levels.maxLevel) return null;
  return data.levels.expTable[level - 1] ?? null;
}

export function statsAt(def: CharacterDef, level: number): StatBlock {
  const n = level - 1;
  const g = def.growth;
  return {
    hp: def.hp + Math.floor(g.hp * n),
    atk: def.atk + Math.floor(g.atk * n),
    def: def.def + Math.floor(g.def * n),
    mag: def.mag + Math.floor(g.mag * n),
    spd: def.spd + Math.floor(g.spd * n),
  };
}

/** 그 레벨까지 익힌 술법(익힌 순서). */
export function learnedSkills(def: CharacterDef, level: number): string[] {
  return Object.entries(def.learn)
    .filter(([, lv]) => lv <= level)
    .sort((a, b) => a[1] - b[1])
    .map(([id]) => id);
}

export function slotsAt(def: CharacterDef, level: number): number {
  let slots = 0;
  for (const [lv, n] of Object.entries(def.slots)) if (Number(lv) <= level) slots = Math.max(slots, n);
  return slots;
}

export function defaultEquip(def: CharacterDef, level: number): string[] {
  return learnedSkills(def, level).slice(0, slotsAt(def, level));
}
