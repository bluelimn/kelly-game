import storyJson from '../../../data/story.json';
import { GAME_DATA } from '../battle/data';
import type { Weather } from '../battle/types';
import { josa } from '../ui/josa';
import { favorStage, isAway, isJoined, isStarving, wearsFreeClothes, wrathStage, type SaveData } from './progress';
import type { Rng } from './journey';

/**
 * 여정 중에 나오는 이야기.
 * - 장면(scenes): 한 번만 나온다. 열쇠로 부른다 — prologue / chapter.<장> / end.<장> / arrive.<칸> / story.<칸>.before·after /
 *   quest.<의뢰>.accept·battle·report / facility.<마을>.<시설> / interlude.<막간>(국가 이야기 — data/chapters.json interludes) /
 *   share.kelly.hit·share.cover.<동료>·share.done(접경의 몫)
 * - 잡담(banter): 길을 걸을 때 말풍선으로 흘러간다. 안 본 것부터 고르고, 다 보면 다시 돈다.
 * 한 줄 = [말하는 사람, 대사]. 말하는 사람은 동료 id, 빈 문자열(서술), 또는 그 밖의 이름(이레네 등).
 * 장면 안의 ["@cut", "cut.<이름>"] 은 대사가 아니라 지시다 — 그 줄부터 뒤에 원작 삽화 컷을 깐다("none" 이면 걷는다).
 */
export type Line = [who: string, text: string];

/** 컷 지시 줄의 말하는 사람 자리 */
export const CUT = '@cut';
export const CUT_NONE = 'none';
/** 음악 지시 줄: ["@bgm", "sad"] — 그 줄부터 장면이 끝날 때까지 그 곡(끝나면 원래 곡) */
export const BGM = '@bgm';

/** 대사가 아니라 지시(컷 · 음악)인 줄 */
export function isDirective(who: string): boolean {
  return who === CUT || who === BGM;
}

/** 초상화 표정(시트의 칸 순서). 말하는 사람 뒤에 붙인다 — "kelly:smile". 안 붙이면 대사에 「!」가 있으면 놀람, 아니면 보통. */
export const EXPRESSIONS = ['normal', 'smile', 'angry', 'surprised'] as const;
/** 동료가 아닌데 초상화가 있는 사람(대사의 이름 → 그림 이름) */
const NPC_PORTRAITS: Record<string, string> = {
  가브릴: 'gavril',
  비앙카: 'bianca',
  오나: 'ona',
  하벨: 'havel',
  '모라의 외는 이': 'mora_reciter',
  숲지기: 'keeper',
  '윗늪의 외는 이': 'upper_reciter',
  사냥꾼: 'hunter',
  지휘자: 'survey_chief',
  '회색 외투': 'grey_coat',
  잉가: 'inga',
  레크: 'lek',
  그렌: 'gren',
  호른: 'horn',
  '망루 노인': 'tower_elder',
  '남색 코트': 'navy_coat',
  중개인: 'broker',
  보른: 'born',
  케이: 'kei',
  헤델: 'hedel',
  위그: 'wieg',
  징발관: 'levy_officer',
  '정보부 사자': 'envoy',
  '분필 사내': 'chalk_man',
  '장터 감고': 'warden',
  '나루 아낙': 'ferry_wife',
  '화덕 노인': 'hearth_elder',
  '뱃사공 할머니': 'boat_granny',
  집검관: 'inspector',
  아르노: 'arno',
  사호: 'saho',
  수송대장: 'convoy_chief',
  '한 노마': 'han_noma',
  '이 노마': 'i_noma',
  '요 노마': 'yo_noma',
  노엘: 'noel',
  파스칼: 'pascal',
  '곡물청 관문지기': 'grain_keeper',
  수레꾼: 'carter',
  '밀밭 노인': 'wheat_elder',
  '상주 여자': 'mourner',
  세관장: 'customs_chief',
  '바닷가 할머니': 'shore_granny',
  '관문 할머니': 'gate_granny',
  회계원: 'accountant',
};

/** "kelly:smile" → 말하는 사람 id 와 표정 칸 */
export function parseSpeaker(who: string, text = ''): { id: string; expr: number } {
  const [id, tag] = who.split(':');
  const named = EXPRESSIONS.indexOf((tag ?? '') as (typeof EXPRESSIONS)[number]);
  return { id, expr: named >= 0 ? named : text.includes('!') ? 3 : 0 };
}

/** 이 사람의 초상화 그림 키(없으면 null). 저장본을 주면 옷이 바뀐 켈리는 바뀐 옷으로. */
export function portraitKey(id: string, save?: SaveData): string | null {
  if (save && wearsFreeClothes(save, id)) return `portrait.${id}_free`;
  if (GAME_DATA.characters[id]) return `portrait.${id}`;
  return NPC_PORTRAITS[id] ? `portrait.${NPC_PORTRAITS[id]}` : null;
}

export interface BanterDef {
  id: string;
  lines: Line[];
  /** 이 조건일 때만 나온다 */
  when?: {
    weather?: Weather;
    starving?: boolean;
    /** 이 이야기 전투 칸을 모두 이긴 뒤 */
    cleared?: string[];
    /** 이 이야기 전투 칸을 아직 못 이겼을 때 */
    notCleared?: string[];
    /** 숲의 호의 단계 이상 */
    favor?: number;
    /** 숲의 분노 단계 이상 */
    wrath?: number;
    /** 이 장부터 */
    chapter?: number;
    /** 이 장까지 */
    until?: number;
  };
}

/** 모닥불 이야기(설계서 20.8): 쉰 날 동료 둘의 짧은 대화. 한 번 들으면 끝 */
export interface CampfireDef extends BanterDef {
  title: string;
  pair: [string, string];
}

export interface StoryData {
  scenes: Record<string, Line[]>;
  banter: BanterDef[];
  campfire?: CampfireDef[];
}

export const STORY = storyJson as unknown as StoryData;

/** 말하는 사람의 이름(서술이면 빈 문자열). 표정 꼬리("kelly:smile")는 뗀다. */
export function speakerName(who: string): string {
  const { id } = parseSpeaker(who);
  return GAME_DATA.characters[id]?.name ?? id;
}

export function seenScene(save: SaveData, key: string): boolean {
  return save.journey.seen.includes(key);
}

/** 대사의 말하는 사람이 동료라면 이미 일행에 들어 있어야 한다(아직 만나지 않은 동료·멀리 있는 동료의 말은 뺀다). */
function speaks(save: SaveData, who: string): boolean {
  if (isDirective(who)) return true;
  const { id } = parseSpeaker(who);
  return !GAME_DATA.characters[id] || (isJoined(save, id) && !isAway(save, id));
}

/** 아직 보지 않은 장면이면 대사를 돌려주고 본 것으로 적는다. 없거나 봤으면 null. 아직 만나지 않은 동료의 대사는 빠진다. */
export function takeScene(save: SaveData, key: string, story: StoryData = STORY): Line[] | null {
  const lines = story.scenes[key]?.filter(([who]) => speaks(save, who));
  if (!lines?.length || seenScene(save, key)) return null;
  save.journey.seen.push(key);
  return lines;
}

function banterOk(save: SaveData, b: BanterDef): boolean {
  if (!b.lines.every(([who]) => speaks(save, who))) return false;
  const w = b.when;
  if (!w) return true;
  const j = save.journey;
  if (w.weather && j.weather !== w.weather) return false;
  if (w.starving !== undefined && isStarving(save) !== w.starving) return false;
  if (w.cleared && !w.cleared.every((n) => j.cleared.includes(n))) return false;
  if (w.notCleared && w.notCleared.some((n) => j.cleared.includes(n))) return false;
  if (w.favor !== undefined && favorStage(j.favor) < w.favor) return false;
  if (w.wrath !== undefined && wrathStage(j.favor) < w.wrath) return false;
  if (w.chapter !== undefined && j.chapter < w.chapter) return false;
  if (w.until !== undefined && j.chapter > w.until) return false;
  return true;
}

/** 오늘 들을 수 있는 모닥불 이야기(쉰 날 · 두 사람이 곁에 있고 · 아직 안 들은 것 중 앞의 것). 없으면 null */
export function campfireReady(save: SaveData, story: StoryData = STORY): CampfireDef | null {
  const j = save.journey;
  if (j.fireDay !== j.day) return null;
  return (
    (story.campfire ?? []).find(
      (f) => !j.seen.includes(`fire.${f.id}`) && f.pair.every((id) => isJoined(save, id) && !isAway(save, id)) && banterOk(save, f),
    ) ?? null
  );
}

/** 모닥불 이야기를 듣는다(본 것으로 적는다). 들을 수 없으면 null */
export function takeCampfire(save: SaveData, id: string, story: StoryData = STORY): Line[] | null {
  const f = campfireReady(save, story);
  if (!f || f.id !== id) return null;
  save.journey.seen.push(`fire.${f.id}`);
  return f.lines;
}

/** 「모닥불 이야기 — 니카와 린 「제목」」 */
export function campfireLabel(f: CampfireDef): string {
  const [a, b] = f.pair.map((id) => GAME_DATA.characters[id]?.name ?? id);
  return `모닥불 이야기 — ${josa(a, '과')} ${b} 「${f.title}」`;
}

/** 길 위 잡담 하나. 지금 조건에 맞는 것 중 안 본 것부터. 다 봤으면 조건에 맞는 것 중 아무거나. */
export function takeBanter(save: SaveData, rng: Rng, story: StoryData = STORY): Line[] | null {
  const ok = story.banter.filter((b) => banterOk(save, b));
  if (!ok.length) return null;
  const seen = save.journey.seen;
  let pool = ok.filter((b) => !seen.includes(`banter.${b.id}`));
  if (!pool.length) {
    // 한 바퀴 돌았다 — 잡담 기록만 지우고 다시 돈다.
    save.journey.seen = seen.filter((s) => !s.startsWith('banter.'));
    pool = ok;
  }
  const pick = pool[Math.floor(rng() * pool.length)];
  save.journey.seen.push(`banter.${pick.id}`);
  return pick.lines;
}
