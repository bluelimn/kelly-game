import { GAME_DATA } from '../battle/data';
import { averageLevel, BENCH_EXP, BODY, encounterOutlook, EROSION, expFromEnemies, type FoughtEnemy } from '../battle/engine';
import { expForLevel, learnedSkills, levelForExp, slotsAt, statsAt, type StatBlock } from '../battle/growth';
import type { BattleOptions, CharacterDef, GameData, PartyMemberSetup, SettlementLine, Stat, Weather } from '../battle/types';
import { readSlot, writeSlot, activeSlot } from './storage';
import { encounterHomeLevel, endChapter, nodeLevel, WORLD, type Wound } from './world';

/**
 * 저장 한 벌(슬롯 하나): 동료의 성장(레벨·경험치·장착 술법·장비)과 몸에 남는 것(HP·자원·피로·혹·침식·외상),
 * 편성, 그리고 여정(위치·날짜·날씨·돈·식량·가방·의뢰·장부). 계산 함수는 저장소와 분리된 순수 함수다.
 */
export type GearSlot = 'weapon' | 'armor' | 'accessory';

export interface MemberSave {
  level: number;
  exp: number;
  equipped: string[];
  /** 몸에 붙은 혹(바르트). 전투가 끝나도 남는다. */
  lumps: number;
  /** 침식(고슈). 전투가 끝나면 10 내려간다. */
  erosion: number;
  /** 예물 외상(린). 다음 전투 첫 차례에 정령이 삐친다. */
  offeringDebt: boolean;
  /** 지금 HP. null 이면 가득 */
  hp: number | null;
  /** 지금 자원(지팡이·시약·예물). 없는 칸은 가득 */
  resources: Record<string, number>;
  /** 피로 스택(최대 HP -10%씩, 여관에서 풀린다) */
  fatigue: number;
  gear: Partial<Record<GearSlot, string>>;
  /** 오래 가는 상처(10장 청구서) — 하루가 지날 때마다 하루씩 아문다. 없으면 null */
  wound: Wound | null;
}

export interface QuestState {
  /** active 진행 중 / ready 보고하면 보수 / half 보고하면 보수 절반(회유 의뢰를 죽여서 끝냄) */
  status: 'active' | 'ready' | 'half';
}

export interface LedgerEntry {
  day: number;
  text: string;
  /** 돈(+ 수입, - 지출, 0 기록만) */
  amount: number;
}

export interface JourneyState {
  node: string;
  /** 지난번에 있던 노드(이야기 전투에서 물러날 때 돌아간다) */
  prevNode: string;
  /** 마지막으로 들른 마을(전멸하면 실려 간다) */
  lastTown: string;
  day: number;
  weather: Weather;
  /** 돈(10돈 = 1냥) */
  money: number;
  food: number;
  items: Record<string, number>;
  quests: Record<string, QuestState>;
  done: string[];
  /** 이긴 이야기 전투의 노드 */
  cleared: string[];
  /** 숲의 호의 — 회유한 짐승 1마리에 +1, 사냥한 전투 하나에 -1. 0 아래는 숲의 분노(최저 FAVOR_FLOOR) */
  favor: number;
  /** 계약으로 얻은 요괴 술법(오벨) */
  captured: string[];
  gambleDay: number;
  gamblePlays: number;
  ledger: LedgerEntry[];
  /** 니카 등 저주가 되돌아온 횟수 */
  backfires: Record<string, number>;
  /** 이웃 노드에 미리 정해 둔 습격(고슈가 있으면 냄새로 보인다) */
  forecast: Record<string, string | null>;
  /** 노드별로 마지막으로 채집한 날 */
  gathered: Record<string, number>;
  /** 이미 본 이야기 장면·잡담(다시 나오지 않는다) */
  seen: string[];
  /** 오늘 걸은 칸(하루 4칸 + 강행군 1칸) */
  steps: number;
  /** 지금 장: 0 프롤로그 · 1 먹는 법 · 2 폐허의 사람 · 3 타르실 · 4 로엔 · 5 젖은 길 · 6 하렐 가도 · 7 흔한 막대기 · 8 스물세 번째 회의 · 9 회색이 도는 땅 · 10 청구서 · 11 사람을 받는 값 · 12 쓸만하네 · 13 이야기 끝 */
  chapter: number;
  /** 합류한 동료(이 동료만 편성·대기석에 든다) */
  joined: string[];
  /** 합류했지만 멀리 있는 동료(쇠 테 뒤의 고슈 — 늑대). 편성·대기석에 들지 않는다 */
  away: string[];
  /** 멀리 있는 늑대(고슈)의 거리 — 동료 화면 「늑대」 줄(멀리 앉아 있음 → 개를 데려감 → 토끼 1 → 조금 가까이) */
  wolf: string;
  /** 이야기로 배운 것: share 나눠 지기 · blast 접촉 폭발 · soemeogi 쇠먹이 · grassLine 풀 고를 줄 안대 · shareBear 어귀의 말 · ringCracked 쇠 테 갈라짐 */
  unlocks: string[];
  /** 도박장에서 이긴 판(니카의 판 경험) */
  gambleWins: number;
  /** 빨래터(소아레)에서 마지막으로 일한 날 — 하루 한 번 */
  laundryDay: number;
  /** 빨래터에서 깨끗이 빤 홑이불 수(쌓이면 「살짝」을 익힌다) */
  laundryClean: number;
  /** 보리(되) — 할름(드란)의 값. 돈과 따로 센다 */
  barley: number;
  /** 산 용병(조우 hire id — 호른 가르) */
  hired: string[];
  /** 자플랜 추적대가 산 밖 길을 돌기 시작한 날(북쪽 망루를 이긴 날, 0 = 아직) */
  pursuitDay: number;
  /** 잉가네 마당에서 마지막으로 탈곡한 날 — 하루 한 번 */
  flailDay: number;
  /** 유안이 잃은 것(장부 유안 칸 — 최근 것부터 열둘까지) */
  lost: string[];
  /** 호송 의뢰의 곡물청 수레(null = 의뢰 전) — 둑길에서 잃고 방앗간에서 되찾는다. 창고에 닿으면 남은 수만큼 사례 */
  carts: number | null;
  /** 장날 좌판을 마지막으로 편 날 — 하루 한 번 */
  stallDay: number;
  /** 닭 금고(니카의 잔액 — 피란 의뢰의 보수 「닭 2」, null = 의뢰 전). 야영한 새벽마다 달걀 하나 */
  hens: number | null;
  /** 적 도감: 적 id → 만난 수 · 쓰러뜨린 수(설계서 20.6) */
  bestiary: Record<string, { seen: number; defeated: number }>;
  /** 광장(설계서 20.7): 물건을 받은 마을 사람 · 오늘 퇴짜 놓은 사람(id → 날) · 린이 인사한 사람 · 고슈가 찾은 마을 */
  folk: { got: string[]; refused: Record<string, number>; greeted: string[]; sniffed: string[] };
  /** 야영하거나 여관에서 잔 날 — 그날 모닥불 이야기를 들을 수 있다(설계서 20.8) */
  fireDay: number;
  /** 지난 걸음 뒤에 가방에서 제조한 동료(한 칸 걸으면 비운다 — 동료마다 한 번) */
  crafted: string[];
}

export interface SaveData {
  version: typeof SAVE_VERSION;
  name: string;
  updatedAt: number;
  members: Record<string, MemberSave>;
  /** 출전 동료(최대 4명, 순서 = 자리) */
  formation: string[];
  /** 지난 전투에 부른 요괴들(같은 요괴를 연달아 못 부른다) */
  lastSummons: string[];
  journey: JourneyState;
}

/** 3 = 장 구성(M4), 4 = 가파른 경험치 표(적 레벨이 지역에 고정된 뒤) */
export const SAVE_VERSION = 4;
/** 버전 3까지 쓰던 경험치 표 — 옛 저장본의 경험치를 같은 레벨·진행도로 옮길 때만 쓴다 */
const OLD_EXP_TABLE = [0, 30, 70, 120, 180, 250, 330, 420, 520, 630, 750, 880];

/** 옛 표의 경험치 → 새 표에서 같은 레벨, 그 레벨 안에서 같은 비율만큼 간 경험치 */
function rescaleExp(exp: number, data: GameData): number {
  const now = data.levels.expTable;
  let lv = 0;
  while (lv + 1 < OLD_EXP_TABLE.length && exp >= OLD_EXP_TABLE[lv + 1]) lv++;
  if (lv + 1 >= OLD_EXP_TABLE.length || lv + 1 >= now.length) return now[Math.min(lv, now.length - 1)];
  const frac = (exp - OLD_EXP_TABLE[lv]) / (OLD_EXP_TABLE[lv + 1] - OLD_EXP_TABLE[lv]);
  return Math.round(now[lv] + frac * (now[lv + 1] - now[lv]));
}

export const MAX_FRONT = 4;
/** 새로 시작: 켈리 혼자, 배급받은 이틀 치 건빵(식량 6) 말고는 아무것도 없다. */
export const START = { money: 0, food: 6, items: {} as Record<string, number> } as const;
/** 최종장 직전까지 온 일행(옛 저장본이 이어서 시작하는 자리). 그 지역(Lv6~10)에서 버티도록 모두 적어도 Lv8이다(정상 진행이면 Lv8~11). */
export const VETERAN = { chapter: 6, node: 'roen', money: 200, food: 6, items: { potion: 2 }, level: 8 } as const;
/** 시험판 최종장(하렐 가도)을 이긴 다음 장 번호 — 장이 없던 옛 저장본이 여울 건너편을 이겼으면 여기서 이어진다(뒤에 장을 덧붙이면 그 첫 장). */
const AFTER_TRIAL_CHAPTER = 7;

/** 이야기로 배우는 술법: 레벨과 상관없이 이 열쇠가 있어야(또는 이 조건이어야) 익힌다. */
const STORY_SKILLS: Record<string, string> = { kelly_blast: 'blast', yuan_door: 'gate', kelly_react: 'react', kelly_joint: 'joint' };
/** 이야기로 배우는 술법을 어디서 배우나(동료 화면 안내) */
const STORY_SKILL_WHERE: Record<string, string> = { blast: '6장', gate: '12장 굽이', react: '14장 장터 벽', joint: '14장 여관 뒷골목' };
/**
 * 바르트를 만나기 전(프롤로그·1장)의 켈리는 전선에서 배운 「폭파」 하나만 쓴다.
 * 바르트를 만나면 폭파는 버리고, 레벨로 익힌 강화 술법(실제 술법)을 쓴다.
 */
export const PROLOGUE_SKILL = 'kelly_breach';
/** 여섯 번째(17장 산사태 관문 — 전술의 완성): 이 배움(unlock)이 있으면 켈리가 계속 쓴다 */
export const SIXTH_UNLOCK = 'sixth';
export const SIXTH_SKILL = 'kelly_sixth';
const PROLOGUE_TEACHER = 'bart';

export function prologueKelly(save: SaveData): boolean {
  return !save.journey.joined.includes(PROLOGUE_TEACHER);
}
/** 숲의 손님(고슈)을 쓰는 숲의 호의 단계 — 내려가면 못 쓴다 */
export const GUEST_FAVOR_STAGE = 3;
/** 레벨보다 먼저 이야기·성장으로 익히는 술법 */
const EARLY_SKILLS: Record<string, (save: SaveData) => boolean> = {
  obel_soemeogi: (s) => s.journey.unlocks.includes('soemeogi'),
  nika_raise: (s) => luckStage(s) >= 1,
  gosh_guest: (s) => favorStage(s.journey.favor) >= GUEST_FAVOR_STAGE,
};

export interface LevelUp {
  id: string;
  from: number;
  to: number;
  gains: StatBlock;
  newSkills: string[];
  /** 빈 칸이 있어 자동으로 장착된 새 술법 */
  autoEquipped: string[];
}

const DEFAULT_FORMATION = ['kelly', 'bart', 'nika', 'obel'];

/**
 * 막간(국가 이야기)이 생기기 전의 저장본을 알아보는 표시. 이 표시가 없는 저장본은 이미 지나간 막간을 「본 것」으로 쳐서
 * 뒤늦게 튀어나오지 않게 한다(장부 「막간」에서 다시 볼 수 있다).
 */
const INTERLUDE_MARK = 'migrate.interludes';

/** 이 저장본에서 이미 지나간 막간의 장면 열쇠: 이긴 이야기 전투(onWin)·닿은 칸(onArrive) */
function passedInterludes(journey: Pick<JourneyState, 'cleared' | 'seen'>): string[] {
  const keys: string[] = [];
  for (const [id, n] of Object.entries(WORLD.map.nodes)) {
    if (n.onWin?.interlude && journey.cleared.includes(id)) keys.push(`interlude.${n.onWin.interlude}`);
    if (n.onArrive?.interlude && (journey.seen.includes(`arrive.${id}`) || journey.seen.includes(`event.arrive.${id}`))) {
      keys.push(`interlude.${n.onArrive.interlude}`);
    }
  }
  return keys;
}

/** 이름이 바뀐 술법 — 옛 저장본의 장착을 새 술법으로 옮긴다(부엉이 되기 → 백로 되기, 설계서 20.13) */
const RENAMED_SKILLS: Record<string, string> = { gosh_owl: 'gosh_egret' };

/**
 * 도감이 생기기 전(v0.11)의 저장본: 이긴 이야기 전투의 적은 만난 것 · 쓰러뜨린 것(1)으로 친다.
 * 지는 전투(쇠 테)는 만남만. 이미 적힌 적은 그대로 둔다.
 */
function fillStoryBestiary(save: SaveData, data: GameData): void {
  const book = save.journey.bestiary;
  for (const id of save.journey.cleared) {
    const encId = WORLD.map.nodes[id]?.story;
    const enc = encId ? data.encounters[encId] : undefined;
    if (!enc) continue;
    for (const e of enc.enemies) {
      if (!(e in data.enemies) || book[e]) continue;
      book[e] = { seen: 1, defeated: enc.rout ? 0 : 1 };
    }
  }
}

function newJourney(): JourneyState {
  const start = WORLD.map.start;
  return {
    node: start,
    prevNode: start,
    lastTown: start,
    day: 1,
    weather: 'clear',
    money: START.money,
    food: START.food,
    items: { ...START.items },
    quests: {},
    done: [],
    cleared: [],
    favor: 0,
    captured: [],
    gambleDay: 0,
    gamblePlays: 0,
    ledger: [{ day: 1, text: '북부전선 막사에서 배급 장부에 이름을 적었다', amount: 0 }],
    backfires: {},
    forecast: {},
    gathered: {},
    seen: [INTERLUDE_MARK],
    steps: 0,
    chapter: 0,
    joined: ['kelly'],
    away: [],
    wolf: '',
    unlocks: [],
    gambleWins: 0,
    laundryDay: 0,
    laundryClean: 0,
    barley: 0,
    hired: [],
    pursuitDay: 0,
    flailDay: 0,
    lost: [],
    carts: null,
    stallDay: 0,
    hens: null,
    bestiary: {},
    folk: { got: [], refused: {}, greeted: [], sniffed: [] },
    fireDay: 0,
    crafted: [],
  };
}

/** 새로 시작: 프롤로그(북부전선)에서 켈리 혼자. 다른 동료는 장마다 합류한다. */
export function newSave(name = '켈리 일행', data: GameData = GAME_DATA): SaveData {
  const members: Record<string, MemberSave> = {};
  for (const id of Object.keys(data.characters)) {
    members[id] = {
      level: 1,
      exp: 0,
      equipped: [],
      lumps: 0,
      erosion: 0,
      offeringDebt: false,
      hp: null,
      resources: {},
      fatigue: 0,
      gear: {},
      wound: null,
    };
  }
  const save: SaveData = {
    version: SAVE_VERSION,
    name,
    updatedAt: Date.now(),
    members,
    formation: ['kelly'],
    lastSummons: [],
    journey: newJourney(),
  };
  for (const [id, def] of Object.entries(data.characters)) save.members[id].equipped = startEquip(save, id, def, 1, data);
  return save;
}

/** 이 장보다 앞선 이야기 전투 칸(옛 저장본이 이긴 것으로 친다) */
function storyNodesBefore(chapter: number): string[] {
  return Object.entries(WORLD.map.nodes)
    .filter(([, n]) => n.story && (n.chapter ?? 0) < chapter)
    .map(([id]) => id);
}

/** 이 장보다 앞선 이야기 장면 열쇠(옛 저장본이 본 것으로 친다) */
function scenesBefore(chapter: number): string[] {
  const keys = ['prologue'];
  for (let c = 1; c <= chapter; c++) keys.push(`chapter.${c}`);
  for (const [id, n] of Object.entries(WORLD.map.nodes)) {
    if ((n.chapter ?? 0) >= chapter) continue;
    keys.push(`arrive.${id}`, `event.arrive.${id}`);
    if (n.story) keys.push(`story.${id}.before`, `story.${id}.after`, `event.before.${id}`);
    for (const eff of [n.onArrive, n.onWin]) if (eff?.interlude) keys.push(`interlude.${eff.interlude}`);
  }
  return keys;
}

/** 이 동료가 이야기로 합류하는 장(지도 칸의 합류 효과 — 없으면 처음부터 · 켈리) */
function joinChapter(id: string): number {
  for (const n of Object.values(WORLD.map.nodes)) {
    if (n.onArrive?.join?.includes(id) || n.onBefore?.join?.includes(id) || n.onWin?.join?.includes(id)) return n.chapter ?? 0;
  }
  return 0;
}

/** 최종장 직전까지 온 일행: 그 장까지 합류하는 여섯이 모두 들었고(유안은 11장에서 만난다), 나눠 지기·쇠먹이를 배웠다. */
export function newVeteranSave(name = '켈리 일행', data: GameData = GAME_DATA): SaveData {
  const save = newSave(name, data);
  const j = save.journey;
  Object.assign(j, {
    chapter: VETERAN.chapter,
    node: VETERAN.node,
    prevNode: VETERAN.node,
    lastTown: VETERAN.node,
    money: VETERAN.money,
    food: VETERAN.food,
    items: { ...VETERAN.items },
    joined: Object.keys(data.characters).filter((id) => joinChapter(id) <= VETERAN.chapter),
    unlocks: ['share', 'soemeogi'],
    cleared: storyNodesBefore(VETERAN.chapter),
    seen: scenesBefore(VETERAN.chapter),
    ledger: [{ day: 1, text: '로엔에서 하렐 가도로 갈 채비를 한다', amount: 0 }],
  });
  save.formation = DEFAULT_FORMATION.filter((id) => id in save.members);
  for (const [id, def] of Object.entries(data.characters)) save.members[id].equipped = startEquip(save, id, def, 1, data);
  return save;
}

const num = (v: unknown, fallback = 0) => (typeof v === 'number' && Number.isFinite(v) ? v : fallback);

/** 저장된 상처를 읽는다(모양이 틀리면 없는 것으로). */
function readWound(raw: unknown): Wound | null {
  const w = raw as Partial<Wound> | null | undefined;
  if (!w || typeof w.name !== 'string' || num(w.days) <= 0) return null;
  const out: Wound = { name: w.name, days: Math.floor(num(w.days)) };
  for (const k of ['atk', 'mag', 'hp', 'spd'] as const) if (typeof w[k] === 'number') out[k] = w[k];
  if (w.later && typeof w.later.note === 'string') out.later = { fatigue: Math.max(0, Math.floor(num(w.later.fatigue))), note: w.later.note };
  return out;
}

/** 니카의 판 경험: 도박장 5승이면 1단계(판돈 올리기를 익힌다), 15승이면 2단계(판돈을 올려도 되돌아옴이 늘지 않는다). */
export function luckStage(save: SaveData): number {
  const w = save.journey.gambleWins;
  return w >= 15 ? 2 : w >= 5 ? 1 : 0;
}

/** 이 술법을 지금 익혔는가(이야기로 배우는 술법은 열쇠가 있어야 하고, 바르트를 만나기 전 켈리는 폭파뿐). */
function skillAllowed(save: SaveData, skill: string): boolean {
  if (skill === PROLOGUE_SKILL) return prologueKelly(save);
  if (prologueKelly(save) && GAME_DATA.skills[skill]?.owner === 'kelly') return false;
  const key = STORY_SKILLS[skill];
  return !key || save.journey.unlocks.includes(key);
}

/** 이야기로 배우는 술법이면 그 열쇠(접촉 폭발 → 'blast'). */
export function storySkillKey(skill: string): string | undefined {
  return STORY_SKILLS[skill];
}

function startEquip(save: SaveData, id: string, def: CharacterDef, level: number, data: GameData): string[] {
  return knownSkills(save, id, data).slice(0, slotsAt(def, level));
}

/** 동료가 익힌 술법: 레벨로 익힌 것(이야기로 배우는 것은 배운 뒤) + 이야기·성장으로 먼저 익힌 것 + 계약으로 얻은 요괴(오벨). */
export function knownSkills(save: SaveData, id: string, data: GameData = GAME_DATA): string[] {
  if (id === 'kelly' && prologueKelly(save)) return [PROLOGUE_SKILL];
  const def = data.characters[id];
  const learned = learnedSkills(def, save.members[id].level).filter((s) => skillAllowed(save, s));
  for (const [skill, ok] of Object.entries(EARLY_SKILLS)) {
    if (data.skills[skill]?.owner === id && !learned.includes(skill) && skillAllowed(save, skill) && ok(save)) learned.push(skill);
  }
  if (id === 'kelly' && save.journey.unlocks.includes('blast') && !learned.includes('kelly_blast')) learned.push('kelly_blast');
  // 여섯 번째(산사태 관문 — 전술의 완성): 한 번 익히면 계속 쓴다
  if (id === 'kelly' && save.journey.unlocks.includes(SIXTH_UNLOCK) && !learned.includes(SIXTH_SKILL)) learned.push(SIXTH_SKILL);
  const extra = save.journey.captured.filter((s) => data.skills[s]?.owner === id && !learned.includes(s));
  return [...learned, ...extra];
}

/**
 * 술법 화면에 보일 술법: [술법, 익히는 레벨(레벨로 익히지 않으면 null)].
 * 바르트를 만나기 전 켈리는 폭파 하나만 보이고, 만난 뒤에는 폭파가 사라진다.
 */
export function skillList(save: SaveData, id: string, data: GameData = GAME_DATA): Array<[string, number | null]> {
  if (id === 'kelly' && prologueKelly(save)) return [[PROLOGUE_SKILL, null]];
  const def = data.characters[id];
  const all: Array<[string, number | null]> = Object.entries(def.learn).sort((a, b) => a[1] - b[1]);
  for (const s of knownSkills(save, id, data)) if (!(s in def.learn)) all.push([s, null]);
  return all;
}

/** 익힌 술법이 바뀌었을 때: 모르는 술법은 빼고, 빈 칸은 익힌 술법으로 채운다. */
export function refreshEquipped(save: SaveData, id: string, data: GameData = GAME_DATA): void {
  const m = save.members[id];
  const known = knownSkills(save, id, data);
  const kept = m.equipped.filter((s) => known.includes(s));
  const slots = slotsAt(data.characters[id], m.level);
  for (const s of known) if (kept.length < slots && !kept.includes(s)) kept.push(s);
  m.equipped = kept;
}

export function isJoined(save: SaveData, id: string): boolean {
  return save.journey.joined.includes(id);
}

/** 합류했지만 멀리 있다(쇠 테 뒤의 고슈) — 편성·대기석·회유·냄새 맡기에서 빠진다 */
export function isAway(save: SaveData, id: string): boolean {
  return save.journey.away.includes(id);
}

/** 합류한 동료(원래 순서대로) */
export function joinedIds(save: SaveData): string[] {
  return Object.keys(save.members).filter((id) => isJoined(save, id));
}

/** 함께 다니는 동료(합류했고 멀리 있지 않은) — 편성·대기석에 든다 */
export function presentIds(save: SaveData): string[] {
  return joinedIds(save).filter((id) => !isAway(save, id));
}

/**
 * 동료가 합류한다: 일행 평균 레벨까지 따라잡고(경험치), 출전 칸이 비어 있으면 출전한다.
 * 이미 합류했으면 false.
 */
export function joinMember(save: SaveData, id: string, data: GameData = GAME_DATA): boolean {
  if (!(id in save.members) || isJoined(save, id)) return false;
  const levels = joinedIds(save).map((m) => save.members[m].level);
  const target = Math.max(1, Math.floor(levels.reduce((a, b) => a + b, 0) / Math.max(1, levels.length)));
  const m = save.members[id];
  const need = expForLevel(target, data) ?? m.exp;
  if (need > m.exp) {
    m.exp = need;
    m.level = levelForExp(m.exp, data);
  }
  m.hp = null;
  save.journey.joined.push(id);
  m.equipped = startEquip(save, id, data.characters[id], m.level, data);
  if (save.formation.length < MAX_FRONT) save.formation.push(id);
  // 바르트를 만나면 켈리가 폭파 대신 강화 술법을 쓴다 — 합류로 익힌 술법이 바뀐 동료의 장착을 다시 맞춘다.
  for (const other of joinedIds(save)) if (other !== id) refreshEquipped(save, other, data);
  return true;
}

/**
 * 저장본을 현재 데이터에 맞춘다(옛 저장본 옮기기, 새 동료 추가, 모르는 술법·넘치는 장착 정리).
 * 장 구성이 없는 옛 저장본(M3까지)은 「최종장 직전까지 온 일행」으로 이어진다.
 */
export function normalize(raw: unknown, data: GameData = GAME_DATA): SaveData {
  const rawSave = (raw ?? {}) as Partial<SaveData> & { members?: Record<string, Partial<MemberSave>> };
  const j = (rawSave.journey ?? {}) as Partial<JourneyState>;
  const current = num(rawSave.version) >= 3 && typeof j.chapter === 'number';
  const name = typeof rawSave.name === 'string' && rawSave.name ? rawSave.name : '켈리 일행';
  const save = current ? newSave(name, data) : newVeteranSave(name, data);
  save.updatedAt = num(rawSave.updatedAt, Date.now());

  const nodes = WORLD.map.nodes;
  const validNode = (n: unknown) => (typeof n === 'string' && n in nodes ? n : undefined);
  const counts = (o: unknown) =>
    Object.fromEntries(Object.entries((o ?? {}) as Record<string, unknown>).filter(([, v]) => num(v) > 0).map(([k, v]) => [k, Math.floor(num(v))]));
  const strings = (a: unknown) => (Array.isArray(a) ? a.filter((s): s is string => typeof s === 'string') : []);
  const base = save.journey;
  const cleared = [...new Set([...base.cleared, ...strings(j.cleared).filter((n) => n in nodes)])];
  const chapter = current
    ? Math.min(endChapter(), Math.max(0, Math.floor(num(j.chapter))))
    : cleared.includes('ford_far')
      ? AFTER_TRIAL_CHAPTER
      : base.chapter;
  Object.assign(save.journey, {
    node: validNode(j.node) ?? base.node,
    prevNode: validNode(j.prevNode) ?? validNode(j.node) ?? base.prevNode,
    lastTown: validNode(j.lastTown) ?? base.lastTown,
    day: Math.max(1, Math.floor(num(j.day, 1))),
    weather: j.weather === 'rain' ? 'rain' : 'clear',
    money: Math.max(0, Math.floor(num(j.money, base.money))),
    food: Math.max(0, Math.floor(num(j.food, base.food))),
    items: j.items ? counts(j.items) : base.items,
    quests: Object.fromEntries(
      Object.entries(j.quests ?? {}).filter(([id, q]) => id in WORLD.quests && ['active', 'ready', 'half'].includes(q?.status)),
    ),
    done: strings(j.done).filter((id) => id in WORLD.quests),
    cleared,
    favor: Math.max(FAVOR_FLOOR, Math.floor(num(j.favor))),
    captured: strings(j.captured).filter((s) => s in data.skills),
    gambleDay: num(j.gambleDay),
    gamblePlays: num(j.gamblePlays),
    ledger: Array.isArray(j.ledger) ? j.ledger.slice(-60) : base.ledger,
    backfires: counts(j.backfires),
    forecast: j.forecast ?? {},
    gathered: j.gathered ?? {},
    seen: [...new Set([...base.seen, ...strings(j.seen)])],
    steps: Math.max(0, Math.floor(num(j.steps))),
    chapter,
    joined: current ? strings(j.joined).filter((id) => id in data.characters) : base.joined,
    away: strings(j.away).filter((id) => id in data.characters && id !== 'kelly'),
    wolf: typeof j.wolf === 'string' ? j.wolf : '',
    unlocks: [...new Set([...base.unlocks, ...strings(j.unlocks)])],
    gambleWins: Math.max(0, Math.floor(num(j.gambleWins))),
    laundryDay: Math.max(0, Math.floor(num(j.laundryDay))),
    laundryClean: Math.max(0, Math.floor(num(j.laundryClean))),
    barley: Math.max(0, Math.floor(num(j.barley))),
    hired: strings(j.hired),
    pursuitDay: Math.max(0, Math.floor(num(j.pursuitDay))),
    flailDay: Math.max(0, Math.floor(num(j.flailDay))),
    lost: strings(j.lost).slice(-12),
    carts: j.carts === null || j.carts === undefined ? null : Math.max(0, Math.floor(num(j.carts))),
    stallDay: Math.max(0, Math.floor(num(j.stallDay))),
    hens: j.hens === null || j.hens === undefined ? null : Math.max(0, Math.floor(num(j.hens))),
    bestiary: Object.fromEntries(
      Object.entries((j.bestiary ?? {}) as Record<string, { seen?: unknown; defeated?: unknown }>)
        .filter(([id]) => id in data.enemies)
        .map(([id, b]) => [id, { seen: Math.max(0, Math.floor(num(b?.seen))), defeated: Math.max(0, Math.floor(num(b?.defeated))) }]),
    ),
    folk: {
      got: strings(j.folk?.got),
      refused: counts(j.folk?.refused),
      greeted: strings(j.folk?.greeted),
      sniffed: strings(j.folk?.sniffed),
    },
    fireDay: Math.max(0, Math.floor(num(j.fireDay))),
    crafted: strings(j.crafted),
  });
  if (!save.journey.joined.includes('kelly')) save.journey.joined.unshift('kelly');
  fillStoryBestiary(save, data);
  // 막간이 생기기 전의 저장본: 이미 지나간 막간은 본 것으로 친다(뒤늦게 엉뚱한 때 나오지 않게).
  if (!strings(j.seen).includes(INTERLUDE_MARK)) {
    save.journey.seen = [...new Set([...save.journey.seen, ...passedInterludes(save.journey), INTERLUDE_MARK])];
  }
  // 시험판 에필로그(end.7)를 본 저장본: 그 장면은 막간 「막대기」(ep6)로 옮겨졌다 — 장부에서 다시 볼 수 있게 본 것으로 친다.
  if (save.journey.seen.includes('end.7') && !save.journey.seen.includes('interlude.ep6')) save.journey.seen.push('interlude.ep6');

  const src = rawSave.members ?? {};
  // M4 전반까지의 저장본은 완만한 경험치 표로 쌓였다 — 같은 레벨·같은 진행도가 되도록 새 표로 옮긴다.
  const oldCurve = num(rawSave.version) < SAVE_VERSION;
  // 장이 없던 옛 저장본은 최종장 직전으로 옮겨지므로, 기록이 없는 동료까지 모두 적어도 VETERAN.level로 올린다.
  const minExp = current ? 0 : (data.levels.expTable[VETERAN.level - 1] ?? 0);
  for (const [id, def] of Object.entries(data.characters)) {
    const m = src[id] ?? (current ? undefined : {});
    if (!m) continue;
    const raw = Math.max(0, num(m.exp));
    const exp = Math.max(minExp, oldCurve ? rescaleExp(raw, data) : raw);
    const level = Math.min(data.levels.maxLevel, Math.max(1, levelForExp(exp, data)));
    const target = save.members[id];
    // 지금은 이 동료가 못 쓰는 장비(규칙이 바뀌었을 때)는 가방으로 돌려놓는다.
    const gear: Partial<Record<GearSlot, string>> = {};
    for (const [slot, item] of Object.entries(m.gear ?? {})) {
      if (typeof item !== 'string' || data.items[item]?.slot !== slot) continue;
      if (data.items[item].notFor?.includes(id)) save.journey.items[item] = (save.journey.items[item] ?? 0) + 1;
      else gear[slot as GearSlot] = item;
    }
    Object.assign(target, {
      level,
      exp,
      lumps: Math.max(0, Math.floor(num(m.lumps))),
      erosion: Math.min(EROSION.max, Math.max(0, Math.floor(num(m.erosion)))),
      offeringDebt: m.offeringDebt === true,
      hp: m.hp === null || m.hp === undefined ? null : Math.max(1, Math.floor(num(m.hp, 1))),
      resources: Object.fromEntries(
        Object.entries(m.resources ?? {}).filter(([k, v]) => k in def.resources && typeof v === 'number').map(([k, v]) => [k, Math.min(def.resources[k], Math.max(0, v))]),
      ),
      fatigue: Math.min(BODY.maxFatigue, Math.max(0, Math.floor(num(m.fatigue)))),
      gear,
      wound: readWound(m.wound),
    });
    const known = knownSkills(save, id, data);
    const equipped = (Array.isArray(m.equipped) ? m.equipped : [])
      .map((s) => RENAMED_SKILLS[s] ?? s)
      .filter((s, i, all) => known.includes(s) && all.indexOf(s) === i)
      .slice(0, slotsAt(def, level));
    target.equipped = equipped.length ? equipped : startEquip(save, id, def, level, data);
  }
  if (Array.isArray(rawSave.formation)) {
    const f = rawSave.formation.filter((id, i, all) => isJoined(save, id) && all.indexOf(id) === i).slice(0, MAX_FRONT);
    if (f.length) save.formation = f;
  }
  save.formation = save.formation.filter((id) => isJoined(save, id) && !isAway(save, id));
  if (!save.formation.length) save.formation = ['kelly'];
  // 지난 전투에 부른 요괴: 예전 저장본은 하나(lastSummon), 지금은 여럿(lastSummons)
  const legacy = (raw ?? {}) as { lastSummon?: unknown };
  const summons = Array.isArray(rawSave.lastSummons) ? rawSave.lastSummons : typeof legacy.lastSummon === 'string' ? [legacy.lastSummon] : [];
  save.lastSummons = strings(summons).filter((s) => Object.values(data.skills).some((sk) => sk.summon === s));
  return save;
}

/** 지금 쓰는 슬롯의 저장본. 없으면 새 일행. */
export function loadSave(): SaveData {
  const raw = readSlot(activeSlot());
  return raw ? normalize(raw) : newSave();
}

export function storeSave(save: SaveData): void {
  save.updatedAt = Date.now();
  writeSlot(activeSlot(), save);
}

// ───────── 몸 ─────────

/** 이 동료가 끼면 이 장비가 더해 주는 능력치 — 잘 맞는 동료(★)면 그 몫까지 */
export function itemStatsFor(itemId: string, memberId: string, data: GameData = GAME_DATA): Partial<Record<'hp' | Stat, number>> {
  const def = data.items[itemId];
  const out: Partial<Record<'hp' | Stat, number>> = { ...(def?.stats ?? {}) };
  for (const [k, v] of Object.entries(def?.fits?.[memberId] ?? {})) {
    const key = k as 'hp' | Stat;
    out[key] = (out[key] ?? 0) + v;
  }
  return out;
}

/** 장비가 더해 주는 능력치 */
export function gearBonus(save: SaveData, id: string, data: GameData = GAME_DATA): Partial<Record<'hp' | Stat, number>> {
  const sum: Partial<Record<'hp' | Stat, number>> = {};
  for (const item of Object.values(save.members[id].gear)) {
    for (const [k, v] of Object.entries(itemStatsFor(item!, id, data))) {
      const key = k as 'hp' | Stat;
      sum[key] = (sum[key] ?? 0) + v;
    }
  }
  return sum;
}

/** 상처가 깎는 능력치(장비까지 더한 값의 비율, 속도는 칸) — 음수 */
export function woundBonus(save: SaveData, id: string, data: GameData = GAME_DATA): Partial<Record<'hp' | Stat, number>> {
  const w = save.members[id].wound;
  if (!w) return {};
  const s = statsAt(data.characters[id], save.members[id].level);
  const g = gearBonus(save, id, data);
  const out: Partial<Record<'hp' | Stat, number>> = {};
  for (const k of ['atk', 'mag', 'hp'] as const) if (w[k]) out[k] = Math.round((s[k] + (g[k] ?? 0)) * w[k]!);
  if (w.spd) out.spd = w.spd;
  return out;
}

/** 장비 + 상처가 더하고 깎는 능력치(전투·동료 화면) */
export function bodyBonus(save: SaveData, id: string, data: GameData = GAME_DATA): Partial<Record<'hp' | Stat, number>> {
  const sum = { ...gearBonus(save, id, data) };
  for (const [k, v] of Object.entries(woundBonus(save, id, data))) {
    const key = k as 'hp' | Stat;
    sum[key] = (sum[key] ?? 0) + v;
  }
  return sum;
}

/** 쇠 테가 갈라진 켈리의 지팡이(10장 — M9 은실 테까지)는 이만큼만 찬다 */
export const RING_CRACKED_STAFF = 70;

/** 자원의 최대치(쇠 테가 갈라지면 지팡이 70) */
export function resourceMax(save: SaveData, id: string, res: string, data: GameData = GAME_DATA): number {
  const max = data.characters[id].resources[res] ?? 0;
  if (res === 'staff' && save.journey.unlocks.includes('ringCracked')) return Math.min(max, RING_CRACKED_STAFF);
  return max;
}

export function isStarving(save: SaveData): boolean {
  // 호송 의뢰(세 끼) 동안은 수송대가 끼니를 댄다
  return save.journey.food <= 0 && !convoyActive(save);
}

/** 여정 중 최대 HP(장비 + 상처 + 피로 + 굶주림) */
export function maxHpOf(save: SaveData, id: string, data: GameData = GAME_DATA): number {
  const m = save.members[id];
  const base = statsAt(data.characters[id], m.level).hp + (bodyBonus(save, id, data).hp ?? 0);
  const mul = (1 - Math.min(BODY.maxFatigue, m.fatigue) * BODY.fatiguePct) * (isStarving(save) ? 1 - BODY.starvingPct : 1);
  return Math.max(1, Math.round(base * mul));
}

export function hpOf(save: SaveData, id: string, data: GameData = GAME_DATA): number {
  const max = maxHpOf(save, id, data);
  const hp = save.members[id].hp;
  return hp === null ? max : Math.min(max, Math.max(1, hp));
}

export function resourceOf(save: SaveData, id: string, res: string, data: GameData = GAME_DATA): number {
  const max = resourceMax(save, id, res, data);
  return Math.min(max, save.members[id].resources[res] ?? max);
}

/** 동료마다 고유한 몸 상태 한 줄(동료·편성 화면): 지팡이 · 시약과 혹 · 예물과 외상 · 침식 · 쉬는 요괴 · 판 경험 · 상처 · 멀리 있는 늑대. */
export function bodyLine(save: SaveData, id: string, data: GameData = GAME_DATA): { label: string; value: string; bad: boolean } | null {
  const line = resourceLine(save, id, data);
  const w = save.members[id].wound;
  if (!w) return line;
  const wound = `${w.name} ${w.days}일`;
  return line ? { ...line, value: `${line.value} · ${wound}`, bad: true } : { label: '상처', value: wound, bad: true };
}

function resourceLine(save: SaveData, id: string, data: GameData): { label: string; value: string; bad: boolean } | null {
  const def = data.characters[id];
  const m = save.members[id];
  if (isAway(save, id)) return { label: '늑대', value: save.journey.wolf || '멀리 앉아 있음', bad: false };
  const res = (k: string) => `${resourceOf(save, id, k, data)}/${resourceMax(save, id, k, data)}`;
  if ('staff' in def.resources) {
    const n = resourceOf(save, id, 'staff', data);
    return { label: '지팡이', value: `${res('staff')}${n === 0 ? ' · 금' : ''}`, bad: n < 30 };
  }
  if ('reagent' in def.resources) {
    const n = resourceOf(save, id, 'reagent', data);
    return { label: '시약', value: `${res('reagent')}${m.lumps ? ` · 혹 ${m.lumps}` : ''}`, bad: n <= 2 };
  }
  if ('offering' in def.resources) {
    const n = resourceOf(save, id, 'offering', data);
    return { label: '예물', value: `${res('offering')}${m.offeringDebt ? ' · 외상' : ''}`, bad: n <= 2 || m.offeringDebt };
  }
  if ('paper' in def.resources) {
    const n = resourceOf(save, id, 'paper', data);
    const lost = save.journey.lost.length;
    return { label: '부적 종이', value: `${res('paper')}${lost ? ` · 잃은 것 ${lost}` : ''}`, bad: n <= 2 };
  }
  if (def.erodes) return { label: '침식', value: `${m.erosion}/100`, bad: m.erosion >= 80 };
  if (Object.keys(def.learn).some((s) => data.skills[s]?.summon)) {
    const names = save.lastSummons.map((s) => Object.values(data.skills).find((sk) => sk.summon === s)?.name ?? s);
    return { label: '쉬는 요괴', value: names.length ? names.join('·') : '없음', bad: false };
  }
  if (def.oddsReader) return { label: '판 경험', value: `${save.journey.gambleWins}판(단계 ${luckStage(save)})`, bad: false };
  return null;
}

export function partySetup(save: SaveData, ids: string[], fresh = false): PartyMemberSetup[] {
  return ids.map((id) => {
    const m = save.members[id];
    const body = fresh ? {} : { hp: hpOf(save, id), resources: { ...m.resources }, fatigue: m.fatigue };
    const sprite = memberSprite(save, id);
    const ring = !fresh && 'staff' in GAME_DATA.characters[id].resources && resourceMax(save, id, 'staff') < GAME_DATA.characters[id].resources.staff;
    return {
      id,
      level: m.level,
      equipped: [...m.equipped],
      lumps: m.lumps,
      erosion: m.erosion,
      offeringDebt: m.offeringDebt,
      bonus: fresh ? gearBonus(save, id) : bodyBonus(save, id),
      ...(ring ? { maxResources: { staff: resourceMax(save, id, 'staff') } } : {}),
      ...(sprite !== GAME_DATA.characters[id].sprite ? { sprite } : {}),
      ...body,
    };
  });
}

/** 난민이 정해 준 값(짝이 안 맞는 옷) — 여울 건너편을 이긴 뒤 켈리는 남색 로브 대신 이 옷을 입는다. */
export function wearsFreeClothes(save: SaveData, id: string): boolean {
  return id === 'kelly' && save.journey.cleared.includes('ford_far');
}

/** 이 동료의 지금 전투 그림 */
export function memberSprite(save: SaveData, id: string): string {
  return wearsFreeClothes(save, id) ? 'party.kelly_free.battle' : GAME_DATA.characters[id].sprite;
}

/** 마을 거리에서 걷는 그림(전투 그림과 같은 옷, tools/gen_anims.py walk_sheets) */
export function walkSprite(save: SaveData, id: string): string {
  return memberSprite(save, id).replace(/\.battle$/, '.walk');
}

/** 마을 거리를 함께 걷는 일행: 켈리가 앞장서고 출전 동료가 뒤따른다(넷까지). */
export function townWalkers(save: SaveData): string[] {
  const front = save.formation.slice(0, MAX_FRONT).filter((id) => id !== 'kelly' && isJoined(save, id) && !isAway(save, id));
  return ['kelly', ...front].slice(0, MAX_FRONT);
}

/**
 * 이 전투의 지역 레벨: 여정이면 지금 서 있는 칸(습격은 가던 칸), 전투 시험이면 그 전투가 처음 나오는 곳.
 */
export function battleAreaLevel(save: SaveData, encounterId: string, fresh: boolean): number {
  return fresh ? encounterHomeLevel(encounterId) : nodeLevel(save.journey.node);
}

/** 계약 제2조(호송 의뢰 — 세 끼 동안 이야기 전투): 이 술법은 쓸 수 없다 */
export const ARTICLE2 = { skills: ['kelly_blast', 'kelly_breach'], reason: '계약 제2조 — 막되 사람을 죽이지 않는다' } as const;

/** 호송 의뢰(세 끼) 중인가: 수레 터를 이긴 뒤 · 남쪽 큰 창고에 닿기 전 */
export function convoyActive(save: SaveData): boolean {
  return save.journey.unlocks.includes('convoy') && !save.journey.unlocks.includes('convoyDone');
}

/** 피란 의뢰(피란 행렬) 중인가: 하렌 나루에 닿은 뒤 · 모래밭(2그램)을 이기기 전 */
export function refugeesActive(save: SaveData): boolean {
  return save.journey.unlocks.includes('refugees') && !save.journey.unlocks.includes('refugeesDone');
}

/**
 * 편성대로 출전 동료와 대기 동료(합류한 나머지)를 나눈다.
 * fresh(전투 시험)면 HP·자원이 가득한 채로 나가고, 여정이면 지금 몸 그대로·가방의 도구·식량·돈·날씨를 가지고 나간다.
 * 아직 배우지 않은 장치(나눠 지기)는 잠긴다. 적 레벨은 지역 레벨로 정한다.
 */
export function battleSetup(
  save: SaveData,
  opts: { formation?: string[]; fresh?: boolean; encounter?: string } = {},
): { front: PartyMemberSetup[]; opts: BattleOptions; useWaterproof: boolean } {
  const formation = opts.formation ?? save.formation;
  const front = formation.filter((id) => id in save.members && isJoined(save, id) && !isAway(save, id)).slice(0, MAX_FRONT);
  if (!front.length) front.push('kelly');
  // 결투(세관 마당): 그 동료 혼자 — 나머지는 대기석에서 지켜본다
  const solo = opts.encounter ? GAME_DATA.encounters[opts.encounter]?.solo : undefined;
  if (solo && isJoined(save, solo)) front.splice(0, front.length, solo);
  // 반드시 나가야 하는 동료(쇠 테의 켈리): 출전에 없으면 마지막 자리를 내주고 들어간다.
  for (const id of (opts.encounter && GAME_DATA.encounters[opts.encounter]?.forceFront) || []) {
    if (front.includes(id) || !isJoined(save, id) || isAway(save, id)) continue;
    if (front.length >= MAX_FRONT) front.pop();
    front.unshift(id);
  }
  const bench = presentIds(save).filter((id) => !front.includes(id));
  const j = save.journey;
  const battleItems = Object.fromEntries(
    Object.entries(j.items).filter(([id, n]) => n > 0 && GAME_DATA.items[id]?.battle),
  );
  const fresh = !!opts.fresh;
  // 산 용병(호른 가르): 이 조우에 살 수 있는 용병을 샀으면 동행으로 함께 싸운다.
  const hire = opts.encounter ? GAME_DATA.encounters[opts.encounter]?.hire : undefined;
  const guest = !fresh && hire && j.hired.includes(hire.id) ? hire.guest : undefined;
  const rain = !fresh && j.weather === 'rain';
  const useWaterproof = rain && (j.items.waterproof ?? 0) > 0;
  // 호송 의뢰(세 끼) · 피란 의뢰(피란 행렬) 동안 이야기 전투에서는 계약 제2조 — 「막되 사람을 죽이지 않는다」: 폭발 · 폭파를 쓸 수 없다.
  const article2 = !fresh && (convoyActive(save) || refugeesActive(save)) && !!opts.encounter && Object.values(WORLD.map.nodes).some((n) => n.story === opts.encounter);
  const locked = [...(j.unlocks.includes('share') ? [] : ['share']), ...(article2 ? ARTICLE2.skills : [])];
  return {
    front: partySetup(save, front, fresh),
    useWaterproof,
    opts: {
      bench: partySetup(save, bench, fresh),
      lastSummons: save.lastSummons,
      favor: favorStage(j.favor),
      food: fresh ? 3 : j.food,
      starving: !fresh && isStarving(save),
      items: fresh ? {} : battleItems,
      weather: fresh ? 'clear' : j.weather,
      contractsDry: useWaterproof,
      money: fresh ? 0 : j.money,
      locked,
      ...(article2 ? { lockReason: ARTICLE2.reason } : {}),
      allot: !fresh && j.unlocks.includes('allot'),
      shareBear: !fresh && j.unlocks.includes('shareBear'),
      luckStage: luckStage(save),
      areaLevel: opts.encounter ? battleAreaLevel(save, opts.encounter, fresh) : undefined,
      ...(guest ? { guest } : {}),
    },
  };
}

/** 숲의 호의 단계: 호의 1·3·6·10에 한 단계씩. */
export function favorStage(favor: number): number {
  return [1, 3, 6, 10].filter((n) => favor >= n).length;
}

/** 숲의 호의는 여기까지만 내려간다(분노가 끝없이 커지지 않게). */
export const FAVOR_FLOOR = -6;

/** 숲의 분노 단계: 호의 -3 이하 1단계, -6 2단계. 단계마다 습격 +1할. */
export function wrathStage(favor: number): number {
  return [-3, -6].filter((n) => favor <= n).length;
}

/**
 * 전투가 끝나면(이기든 지든 도망치든) 몸에 남는 것을 기록한다.
 * 혹은 그대로, 침식은 10 내려가고, 외상은 이번 전투에 새로 졌을 때만 남는다(지난 외상은 이번 첫 차례로 치렀다).
 */
export function carryOver(save: SaveData, lines: SettlementLine[], summoned: readonly string[]): void {
  for (const l of lines) {
    const m = save.members[l.id];
    if (!m) continue;
    m.lumps = Math.max(0, l.lumps);
    m.erosion = Math.max(0, l.erosion - EROSION.afterBattle);
    m.offeringDebt = l.offeringDebt;
  }
  save.lastSummons = [...summoned];
}

/** 이긴 전투의 경험치: 끝까지 서 있던 출전 동료는 전부, 대기석의 동료는 절반. 쓰러진 동료는 없다. */
export function expShares(lines: SettlementLine[], exp: number): { full: string[]; half: string[]; halfExp: number } {
  const alive = lines.filter((l) => l.hp > 0);
  return {
    full: alive.filter((l) => !l.bench).map((l) => l.id),
    half: alive.filter((l) => l.bench).map((l) => l.id),
    halfExp: Math.round(exp * BENCH_EXP),
  };
}

/**
 * 이 전투에 나가면 적이 몇 레벨로 나오고(지역 레벨), 경험치가 얼마인가.
 * exp = 적 레벨 그대로의 경험치, partyExp = 출전 평균 레벨로 받는 경험치(레벨이 높으면 적고, 낮으면 조금 더).
 */
export function encounterPreview(
  save: SaveData,
  encounterId: string,
  fresh = false,
  data: GameData = GAME_DATA,
): { levels: number[]; minLevel: number; maxLevel: number; exp: number; partyExp: number; partyLevel: number; areaLevel: number } {
  const front = save.formation.filter((id) => id in save.members && isJoined(save, id)).slice(0, MAX_FRONT);
  const partyLevel = averageLevel(front.map((id) => save.members[id].level));
  const areaLevel = battleAreaLevel(save, encounterId, fresh);
  const enc = data.encounters[encounterId];
  const { levels, exp } = encounterOutlook(enc, areaLevel, data);
  const partyExp = encounterOutlook(enc, areaLevel, data, partyLevel).exp;
  return { levels, minLevel: Math.min(...levels), maxLevel: Math.max(...levels), exp, partyExp, partyLevel, areaLevel };
}

/** 이긴 전투에서 동료마다 받는 경험치: 출전해 끝까지 선 동료는 제 레벨에 맞춘 경험치, 대기석은 그 절반. */
export function memberExp(save: SaveData, lines: SettlementLine[], enemies: FoughtEnemy[], data: GameData = GAME_DATA): Record<string, number> {
  const out: Record<string, number> = {};
  for (const l of lines) {
    if (l.hp <= 0 || !save.members[l.id]) continue;
    const full = expFromEnemies(enemies, save.members[l.id].level, data);
    out[l.id] = l.bench ? Math.round(full * BENCH_EXP) : full;
  }
  return out;
}

/** 경험치를 주고 레벨이 오르면 능력치·새 술법을 계산한다. 새 술법은 빈 칸이 있을 때만 자동 장착한다. 오른 HP만큼 지금 HP도 오른다. */
export function grantExp(save: SaveData, ids: string[], amount: number, data: GameData = GAME_DATA): LevelUp[] {
  const ups: LevelUp[] = [];
  for (const id of ids) {
    const m = save.members[id];
    const def = data.characters[id];
    m.exp += amount;
    const to = levelForExp(m.exp, data);
    if (to <= m.level) continue;
    const before = statsAt(def, m.level);
    const after = statsAt(def, to);
    const gains = Object.fromEntries(
      (Object.keys(after) as Array<keyof StatBlock>).map((k) => [k, after[k] - before[k]]),
    ) as StatBlock;
    const oldSkills = learnedSkills(def, m.level);
    const newSkills = learnedSkills(def, to).filter((s) => !oldSkills.includes(s) && skillAllowed(save, s));
    const autoEquipped: string[] = [];
    for (const s of newSkills) {
      if (m.equipped.length < slotsAt(def, to)) {
        m.equipped.push(s);
        autoEquipped.push(s);
      }
    }
    if (m.hp !== null) m.hp += gains.hp;
    ups.push({ id, from: m.level, to, gains, newSkills, autoEquipped });
    m.level = to;
  }
  return ups;
}

/** 다음 레벨까지 남은 경험치. 최고 레벨이면 null. */
export function expToNext(member: MemberSave, data: GameData = GAME_DATA): number | null {
  const next = expForLevel(member.level + 1, data);
  return next === null ? null : Math.max(0, next - member.exp);
}

/** 장착을 켜고 끈다. 익히지 않았거나 칸이 가득하면 이유를 돌려준다. */
export function toggleEquip(
  save: SaveData,
  id: string,
  skill: string,
  data: GameData = GAME_DATA,
): { ok: boolean; reason?: string } {
  const m = save.members[id];
  const def = data.characters[id];
  if (m.equipped.includes(skill)) {
    if (m.equipped.length <= 1) return { ok: false, reason: '술법을 하나는 장착해야 한다' };
    m.equipped = m.equipped.filter((s) => s !== skill);
    return { ok: true };
  }
  if (!knownSkills(save, id, data).includes(skill)) {
    const lv = def.learn[skill];
    if (skill === PROLOGUE_SKILL) return { ok: false, reason: '이제는 터뜨리지 않는다' };
    if (STORY_SKILLS[skill]) return { ok: false, reason: `이야기에서 배운다(${STORY_SKILL_WHERE[STORY_SKILLS[skill]] ?? '이야기'})` };
    return { ok: false, reason: lv === undefined ? '아직 익히지 않았다' : `Lv${lv}에 익힌다` };
  }
  if (m.equipped.length >= slotsAt(def, m.level)) return { ok: false, reason: '장착 칸이 가득 찼다 — 하나를 먼저 뺀다' };
  m.equipped.push(skill);
  return { ok: true };
}

/** 시험용: 다음 레벨까지 필요한 경험치를 바로 준다. */
export function devLevelUp(save: SaveData, id: string, data: GameData = GAME_DATA): LevelUp[] {
  const need = expToNext(save.members[id], data);
  return need === null ? [] : grantExp(save, [id], need, data);
}

/** 시험용: 혹을 뗀다(정식판에서는 마을 의원에서 돈을 내고 뗀다). 뗀 개수를 돌려준다. */
export function devRemoveLumps(save: SaveData, id: string): number {
  const m = save.members[id];
  const removed = m.lumps;
  m.lumps = 0;
  return removed;
}

/** 출전 칸을 켜고 끈다(최대 4명, 최소 1명). 켜면 맨 뒤 자리에 선다. 합류한 동료만. */
export function toggleFormation(save: SaveData, id: string, encounterId?: string): { ok: boolean; reason?: string } {
  if (save.formation.includes(id)) {
    if (save.formation.length <= 1) return { ok: false, reason: '한 명은 나가야 한다' };
    if (encounterId && GAME_DATA.encounters[encounterId]?.forceFront?.includes(id)) {
      return { ok: false, reason: `${GAME_DATA.characters[id].name}${id === 'kelly' ? '는' : '은'} 이 싸움에서 빠질 수 없다` };
    }
    save.formation = save.formation.filter((x) => x !== id);
    return { ok: true };
  }
  if (!isJoined(save, id)) return { ok: false, reason: '아직 만나지 않았다' };
  if (isAway(save, id)) return { ok: false, reason: '멀리 있다 — 늑대로 거리를 두고 따라온다' };
  if (save.formation.length >= MAX_FRONT) return { ok: false, reason: '출전은 4명까지 — 한 명을 먼저 뺀다' };
  save.formation = [...save.formation, id];
  return { ok: true };
}

export function inFront(save: SaveData, id: string): boolean {
  return save.formation.slice(0, MAX_FRONT).includes(id) && !isAway(save, id);
}
