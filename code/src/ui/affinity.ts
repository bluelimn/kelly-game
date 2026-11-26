import { GAME_DATA } from '../battle/data';
import type { Kind } from '../battle/types';
import { COLORS } from '../config';

/** 동료 하나의 상성 배지: 이 적 종류들 가운데 ▲유리한 것이 있으면 ▲, ▼불리한 것만 있으면 ▼, 아니면 보통. */
export function affinityBadge(charId: string, kinds: Iterable<Kind>): { label: string; color: string } {
  const ch = GAME_DATA.characters[charId];
  const set = new Set(kinds);
  const strong = ch.strongVs.filter((k) => set.has(k));
  const weak = ch.weakVs.filter((k) => set.has(k));
  const name = (k: Kind) => GAME_DATA.kinds[k].name;
  if (strong.length) return { label: `▲유리 ${strong.map(name).join('·')}`, color: COLORS.good };
  if (weak.length) return { label: `▼불리 ${weak.map(name).join('·')}`, color: COLORS.bad };
  return { label: '보통', color: COLORS.dim };
}
