import { GAME_DATA } from '../battle/data';

const STAT_NAMES: Record<string, string> = { hp: 'HP', atk: '공격', def: '방어', mag: '술력', spd: '속도' };

/** 「공격+6 속도-1」 */
export function statText(stats: Partial<Record<string, number>> | undefined): string {
  return Object.entries(stats ?? {})
    .filter(([, v]) => v)
    .map(([k, v]) => `${STAT_NAMES[k] ?? k}${v! > 0 ? '+' : ''}${v}`)
    .join(' ');
}

/** 잘 맞는 동료: 「★린 술력+3」(없으면 빈 글자) */
export function fitText(itemId: string): string {
  return Object.entries(GAME_DATA.items[itemId]?.fits ?? {})
    .map(([id, bonus]) => `★${GAME_DATA.characters[id]?.name ?? id} ${statText(bonus)}`)
    .join(' · ');
}

/** 못 쓰는 동료: 「켈리·린·오벨 제외」(없으면 빈 글자) */
export function bannedText(itemId: string): string {
  const ids = GAME_DATA.items[itemId]?.notFor ?? [];
  return ids.length ? `${ids.map((id) => GAME_DATA.characters[id]?.name ?? id).join('·')} 제외` : '';
}

export function fitsMember(itemId: string, memberId: string): boolean {
  return !!GAME_DATA.items[itemId]?.fits?.[memberId];
}
