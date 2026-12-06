/**
 * 어느 곡을 트는가(설계서 20.4). 지도 = 장별, 마을 = 마을 데이터 bgm, 전투 = 조우 bgm,
 * 장 카드 · 이야기 전투 앞뒤 = event, 막간 = interlude. 대사 줄 ["@bgm", 곡]은 ui/dialogue 가 따로 바꾼다.
 */
import type { BgmKey } from '../audio';
import { GAME_DATA } from '../battle/data';
import { WORLD } from './world';

/** 지도: 전선(0~2장) · 늪(5 · 8 · 9장) · 산(10~12장) · 들(13장~), 나머지는 여정 */
export function journeyBgm(chapter: number): BgmKey {
  if (chapter <= 2) return 'front';
  if (chapter === 5 || chapter === 8 || chapter === 9) return 'swamp';
  if (chapter >= 10 && chapter <= 12) return 'mountain';
  if (chapter >= 13) return 'plains';
  return 'journey';
}

export function townBgm(town: string): BgmKey {
  return (WORLD.towns[town]?.bgm as BgmKey | undefined) ?? 'town';
}

/** 전투: 조우가 정한 곡(추적 등), 없으면 도주 불가 · 우두머리면 보스, 아니면 전투 */
export function battleBgm(encounter: string, boss: boolean): BgmKey {
  return (GAME_DATA.encounters[encounter]?.bgm as BgmKey | undefined) ?? (boss ? 'boss' : 'battle');
}

/** 지도에서 장면을 볼 때 바꿀 곡(없으면 지도 곡 그대로) */
export function sceneBgm(key: string): BgmKey | null {
  if (key.startsWith('interlude.')) return 'interlude';
  if (key.startsWith('chapter.') || key.startsWith('end.') || key.startsWith('story.') || key === 'prologue') return 'event';
  return null;
}
