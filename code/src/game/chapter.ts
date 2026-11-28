import { GAME_DATA } from '../battle/data';
import { josa } from '../ui/josa';
import { hpOf, isJoined, joinedIds, joinMember, maxHpOf, type SaveData } from './progress';
import { WORLD, endChapter, type MapNode, type StoryEffect } from './world';

/**
 * 장(이야기) 진행: 지도의 어느 칸이 보이고 갈 수 있는지, 칸에 닿거나 이야기 전투를 앞두거나 이겼을 때 무엇이 바뀌는지.
 * 한 번 일어난 일은 journey.seen 에 「event.…」 열쇠로 적어 다시 일어나지 않는다.
 * 장 이름·순서는 data/chapters.json — 이야기를 더할 때는 뒤에 장을 덧붙인다.
 */
export function chapterName(chapter: number): string {
  if (chapter >= endChapter()) return WORLD.chapters.end.name;
  return WORLD.chapters.chapters[chapter]?.name ?? '';
}

/** 장이 넘어갈 때 한 번 나오는 장면: 장 이름 카드 `chapter.N`, 이야기 끝이면 `end.N`(장을 덧붙이면 N이 바뀌어 새 끝 장면이 다시 나온다). */
export function chapterCardKey(chapter: number): string {
  return chapter >= endChapter() ? `end.${chapter}` : `chapter.${chapter}`;
}

/** 막간(국가 이야기)의 장면 열쇠 — 이야기 효과에 막간이 없으면 빈 글자(장면이 없으니 아무것도 나오지 않는다) */
export function interludeKey(eff: StoryEffect | undefined): string {
  return eff?.interlude ? `interlude.${eff.interlude}` : '';
}

/** 지도에 보이는가(이 장에 이르렀다). 지나온 프롤로그 칸도 보이기는 한다. */
export function revealed(save: SaveData, id: string): boolean {
  return (WORLD.map.nodes[id]?.chapter ?? 0) <= save.journey.chapter;
}

/** 지금 갈 수 있는가: 장·지나온 곳(프롤로그)·먼저 이겨야 할 이야기 전투·합류해야 할 동료 */
export function nodeOpen(save: SaveData, id: string): boolean {
  const n = WORLD.map.nodes[id];
  if (!n || !revealed(save, id)) return false;
  if (n.until !== undefined && save.journey.chapter > n.until) return false;
  if (n.requires?.some((r) => !save.journey.cleared.includes(r))) return false;
  if (n.needs?.some((m) => !isJoined(save, m))) return false;
  return true;
}

/** 갈 수 없는 이유(보이는데 막힌 칸) */
export function lockReason(save: SaveData, id: string): string | null {
  const n = WORLD.map.nodes[id];
  if (!n) return null;
  if (n.until !== undefined && save.journey.chapter > n.until) return '지나온 곳 — 돌아갈 수 없다';
  const r = n.requires?.find((x) => !save.journey.cleared.includes(x));
  if (r) return `먼저 「${WORLD.map.nodes[r].name}」에서 할 일이 있다`;
  const m = n.needs?.find((x) => !isJoined(save, x));
  // 아직 만나지 않은 동료의 이름은 대지 않는다.
  if (m) return '길을 아는 사람이 있어야 지나갈 수 있다';
  return null;
}

export interface EffectNotes {
  joined: string[];
  unlocked: string[];
  chapter?: number;
  claim?: number;
  notes: string[];
}

const UNLOCK_NAMES: Record<string, string> = {
  share: '「나눠 지기」 — 청구서를 동료와 나눠 진다(전투 명령판 위 ⇄)',
  blast: '켈리의 「접촉 폭발」 — 동료·술법에서 장착',
  soemeogi: '오벨의 요괴 「쇠먹이」 — 동료·술법에서 장착',
};

/** 이야기 효과를 저장본에 적용한다. 장은 앞으로만 넘어간다. */
export function applyEffect(save: SaveData, eff: StoryEffect | undefined): EffectNotes {
  const out: EffectNotes = { joined: [], unlocked: [], notes: [] };
  if (!eff) return out;
  const j = save.journey;
  if (eff.chapter !== undefined && eff.chapter > j.chapter) {
    j.chapter = eff.chapter;
    out.chapter = eff.chapter;
    out.notes.push(`${chapterName(eff.chapter)} — 새 길이 열렸다`);
  }
  for (const id of eff.join ?? []) {
    if (joinMember(save, id)) {
      out.joined.push(id);
      out.notes.push(`${josa(GAME_DATA.characters[id].name, '이')} 일행에 들었다 (Lv${save.members[id].level})`);
    }
  }
  for (const key of eff.unlock ?? []) {
    if (j.unlocks.includes(key)) continue;
    j.unlocks.push(key);
    out.unlocked.push(key);
    out.notes.push(`배웠다: ${UNLOCK_NAMES[key] ?? key}`);
  }
  if (eff.food) {
    j.food += eff.food;
    out.notes.push(`식량 +${eff.food}`);
  }
  if (eff.money) {
    j.money += eff.money;
    out.notes.push(`돈 +${eff.money}돈`);
  }
  if (eff.heal) {
    for (const id of joinedIds(save)) {
      const max = maxHpOf(save, id);
      save.members[id].hp = Math.min(max, hpOf(save, id) + Math.ceil(max * eff.heal));
    }
    out.notes.push(eff.heal >= 1 ? '몸을 추슬렀다 — HP가 가득 찼다' : `몸을 추슬렀다 — HP +${Math.round(eff.heal * 100)}%`);
  }
  if (eff.claimPct) {
    out.claim = Math.floor(j.money * eff.claimPct);
  }
  return out;
}

/** 한 번만 일어나는 일: 이미 일어났으면 null */
function once(save: SaveData, key: string, eff: StoryEffect | undefined): EffectNotes | null {
  if (!eff || save.journey.seen.includes(key)) return null;
  save.journey.seen.push(key);
  return applyEffect(save, eff);
}

/** 칸에 처음 닿았을 때(합류 등) */
export function arriveEffects(save: SaveData, nodeId: string): EffectNotes | null {
  return once(save, `event.arrive.${nodeId}`, WORLD.map.nodes[nodeId]?.onArrive);
}

/** 이야기 전투를 앞두고(앞 장면이 끝날 때) */
export function beforeEffects(save: SaveData, nodeId: string): EffectNotes | null {
  return once(save, `event.before.${nodeId}`, WORLD.map.nodes[nodeId]?.onBefore);
}

/** 이야기 전투를 이겼을 때 */
export function winEffects(save: SaveData, nodeId: string): EffectNotes | null {
  return once(save, `event.win.${nodeId}`, WORLD.map.nodes[nodeId]?.onWin);
}

export function node(id: string): MapNode {
  return WORLD.map.nodes[id];
}
