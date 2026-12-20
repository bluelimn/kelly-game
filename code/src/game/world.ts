import chaptersJson from '../../../data/chapters.json';
import mapJson from '../../../data/map.json';
import questsJson from '../../../data/quests.json';
import recipesJson from '../../../data/recipes.json';
import townsJson from '../../../data/towns.json';

/**
 * 여정의 데이터(지도·마을·의뢰·조합). 숫자는 data/*.json 에서만 고친다. laundry = 빨래터(소아레 — 켈리의 품팔이 미니게임).
 * 할름(드란): field = 계단밭 일(하루 일하고 보리) · flail = 잉가네 마당(도리깨 탈곡 미니게임) · broker = 타르실 중개인(돈 → 보리).
 * 로엔 북부: stall = 장날 좌판(동료를 앉혀 하루 번다) · granary = 곡물청 창고(남은 보리 → 돈).
 */
export type Facility = 'shop' | 'smith' | 'clinic' | 'inn' | 'board' | 'gamble' | 'craft' | 'laundry' | 'field' | 'flail' | 'broker' | 'stall' | 'granary' | 'guide' | 'square';

/** 광장의 마을 사람 — 물건 하나를 갖고 있다(한 번만). 동료의 방법(계약 · 확률 · 힘 · 인사)으로 얻는다 */
export interface FolkDef {
  id: string;
  name: string;
  /** 처음 보면 하는 말 */
  line: string;
  items: Record<string, number>;
  /** 오벨의 계약 값(이 마을 값 — 할름은 보리 되) */
  price: number;
  /** 니카의 확률(0~1) */
  odds: number;
  /** 켈리의 힘 겨루기 — 이 Lv 이상이면 이긴다 */
  strength: number;
  /** 린이 인사하면 듣는 귀띔 */
  hint: string;
}

export interface TownDef {
  name: string;
  desc: string;
  bg: string;
  node: string;
  innPrice: number;
  facilities: Facility[];
  shop: string[];
  smith?: string[];
  /** 대장간 대신 쓰는 이름(실베인 「숲 공방」) */
  smithName?: string;
  /** false 면 대장간이 지팡이를 고치지 않는다(쇠를 다루지 않는 곳) — 상점의 땜장이가 대신 고친다 */
  smithRepair?: boolean;
  /** 이 마을의 지팡이 수리 값(없으면 ECONOMY.staffRepair). 소아레는 늪이라 쇠가 비싸다. */
  repairPrice?: number;
  /** 시설 이름을 이 마을에서만 바꿔 부른다(소아레: 의뢰소 → 「마을의 청」, 여관 → 「오나네」) */
  names?: Partial<Record<Facility, string>>;
  /**
   * 걷는 마을: 거리 그림·폭, 대문(여기로 가면 지도로 나간다)과 시설마다 문 자리(x).
   * tools/gen_towns.py 가 같은 자리에 건물을 그리므로, 자리를 바꾸면 그림도 다시 만든다.
   */
  street: { bg: string; width: number; gate: number; doors: Partial<Record<Facility, number>> };
  /** 이 마을만의 값(로엔 식량 4돈 등 — 보리 마을이면 보리 되) */
  prices?: Record<string, number>;
  /** barley = 값을 보리로 받는다(할름 — 돈은 쓰지 못한다) */
  currency?: 'barley';
  /** 의원이 없는 마을: 여관에서 의원을 불러 바르트의 혹을 뗀다 — 혹 하나 값(이 마을 값, 할름은 보리 되) */
  innClinic?: number;
  /** 귀한 물건: 값이 이만큼 곱절(바닷가 마을 — 곡식을 거둬 가서 식량 2배). 곡식 자루를 돌려주면 없어진다(23.7) */
  scarce?: Record<string, number>;
  /** 마을 곡(없으면 town) — 작은 마을은 village */
  bgm?: string;
  /** 광장의 마을 사람(설계서 20.7) */
  folk?: FolkDef[];
  /** 고슈가 냄새로 찾는 숨은 물건(마을마다 하나) */
  hidden?: { items: Record<string, number>; note: string };
  /** 이 배움(unlocks)이 있어야 열리는 시설(할름의 중개인 — 두 장의 계약서 뒤) */
  unlock?: Partial<Record<Facility, string>>;
  /** 자릿값(장터 — 칼 찬 사람은 하룻밤에 한 냥): 이 마을에서 하루를 넘길 때마다 낸다. 못 내면 감고가 내보낸다 */
  nightFee?: number;
  /** 이 이야기 전투를 이긴 뒤부터 자릿값을 받는다(장터 벽 — 칼 찬 사람으로 알려진 뒤) */
  nightFeeAfter?: string;
  /** 물길잡이 좌판(하렌 나루 — 타르실 값): 파는 물건. 사는 값 · 파는 값 모두 journey GUIDE.rate 배 */
  guide?: string[];
}

export interface QuestDef {
  town: string;
  name: string;
  desc: string;
  /** defeat 퇴치 / pacify 회유(죽이면 절반) / deliver 납품 / talk 전투 없이 그 자리에서 교섭(동료 필요) */
  type: 'defeat' | 'pacify' | 'deliver' | 'talk';
  node?: string;
  encounter?: string;
  items?: Record<string, number>;
  /** talk: 이 동료가 출전해 있어야 한다 */
  needs?: string;
  /** 이 동료가 합류해 있어야 의뢰소에 붙는다(만나지 않은 동료의 일은 보이지 않는다) */
  joined?: string;
  reward: { money?: number; food?: number; items?: Record<string, number>; barley?: number };
}

export interface MapNode {
  name: string;
  /** town 마을 / road 길 / camp 야영지 / site 의뢰 지점 / boss 이야기 전투 */
  type: 'town' | 'road' | 'camp' | 'site' | 'boss';
  x: number;
  y: number;
  links: string[];
  town?: string;
  /** 야생 습격 후보(조우 id) */
  wild?: string[];
  /** 채집: 재료 → [최소, 최대]. 'food' 는 일행 식량(나무 열매 등) */
  gather?: Record<string, [number, number]>;
  /** 이야기 전투(한 번 이기면 지나갈 수 있다) */
  story?: string;
  /** 이 장부터 지도에 보이고 갈 수 있다 */
  chapter?: number;
  /** 이 장까지만 갈 수 있다(프롤로그 — 다시 돌아갈 수 없다) */
  until?: number;
  /** until 이 지나 막혔을 때의 까닭(없으면 「지나온 곳 — 돌아갈 수 없다」) */
  untilNote?: string;
  /** until 뒤에 막혔다가 이 장부터 다시 열린다(윗늪 — 조사대가 물러갔다, 설계서 20.13) */
  reopen?: number;
  /** 이 칸들을 먼저 끝내야 갈 수 있다(이야기 전투는 이겨야, 그 밖의 칸은 그 칸의 일을 마쳐야 — chapter.ts nodeDone) */
  requires?: string[];
  /** 이 동료가 합류해 있어야 갈 수 있다 */
  needs?: string[];
  /** 이 칸에서 마쳐야 하는 일(share = 접경의 몫). 마치기 전에는 이 칸을 끝낸 것으로 치지 않는다 */
  task?: 'share';
  /** 여기서 야영하면 식량이 들지 않는다(어귀 — 이슬이 선 바깥에만 내린다) */
  freeCamp?: boolean;
  /** 여기서 야영하면 상처가 하루 더 아문다(비탈 쉼터 — 오벨의 간병) */
  nurse?: boolean;
  /** 이야기 전투 앞에 들보 받치기(옛 돌산 구덩이 — ui/beam.ts) */
  beam?: boolean;
  /** 처음 닿았을 때 */
  onArrive?: StoryEffect;
  /** 이야기 전투 직전(앞 장면이 끝날 때) */
  onBefore?: StoryEffect;
  /** 이야기 전투를 이겼을 때 */
  onWin?: StoryEffect;
  /** 마을 안 — 켈리가 부순 만큼 배상금을 낸다 */
  inTown?: boolean;
  /** 지역 레벨: 여기서 만나는 적의 레벨(이야기 진행에 따라 정해 둔다) */
  level?: number;
  /** 산안개: 길잡이(유안의 부적 · 출전한 고슈) 없이 들어가면 절반은 길을 잃고 떠난 칸으로 돌아온다 */
  fog?: boolean;
  /** 추적대 순찰 길: 북쪽 망루를 이긴 날부터 날마다 습격이 잦아지고 절반은 추적대다(틈을 이기면 끝) */
  pursuit?: boolean;
  /** 이야기 전투 앞에 용병을 고른다(굽이의 밤 — 호른 가르). 조우의 hire 가 값과 동행을 정한다 */
  hire?: string;
  /** 현상금 길: 현상금이 붙은 뒤(unlock bounty) 습격이 잦아지고 절반은 현상금 사냥꾼이다 */
  bounty?: boolean;
  /** 수배 길(17~19장 — 「연료를 망친 술사 집단」): 습격이 잦아지고 절반은 이 조우(자플랜 수색조)다 */
  wanted?: string;
  /** 이 배움(unlocks)이 생기면 이 칸은 닫힌다(장터 — 쫓겨났다). closedNote = 까닭 */
  closedBy?: string;
  closedNote?: string;
}

/** 이야기가 바꾸는 것: 장 넘김, 합류, 배움, 배상 청구, 식량·돈 */
export interface StoryEffect {
  chapter?: number;
  join?: string[];
  unlock?: string[];
  /** 가진 돈의 이 비율을 배상금으로 낸다 */
  claimPct?: number;
  food?: number;
  money?: number;
  /** 합류한 동료의 HP를 최대 HP의 이 비율만큼 채운다(1 = 가득) */
  heal?: number;
  /** 이 일 뒤에 막간(국가 이야기) interlude.<id> 를 한 번 보여 준다 — 장 카드보다 먼저 */
  interlude?: string;
  /** 받는 물건(가방으로) — 국자 */
  items?: Record<string, number>;
  /** 동료의 침식이 는다(고슈가 백로가 되어 길을 안내 — 반나절) */
  erosion?: Record<string, number>;
  /**
   * 이야기가 일행을 옮긴다(onWin — 여울 건너편을 이기면 피란민과 함께 실베인 마을로). 뒷이야기·막간·장 카드를 본 뒤
   * 지도가 열릴 때 한 번 옮기고 하루(days)가 지난다(journey.ts storyTravel). 이미 다음 장의 칸에 닿은 저장본은 옮기지 않는다.
   */
  travel?: { node: string; days?: number; note?: string };
  /** 오래 가는 상처(쇠 테 뒤의 청구서) — 동료마다. 합류한 동료에게만 */
  wounds?: Record<string, Wound>;
  /** 동료가 멀리 간다(고슈 — 늑대). 편성에서 빠진다 */
  away?: string[];
  /** 멀리 있는 늑대의 거리(동료 화면) */
  wolf?: string;
  /** 동료의 자원이 바뀐다(린 예물 -2 — 불을 두 번 빌렸다) */
  resources?: Record<string, Record<string, number>>;
  /** 보리(되)를 받는다 — 품삯 보리 한 자루 */
  barley?: number;
  /** 이 배움(unlocks)을 지운다(은실 테 — 쇠 테 갈라짐이 풀린다) */
  drop?: string[];
  /** 동료의 혹이 는다(은실 테 — 바르트 혹 아홉) */
  lumps?: Record<string, number>;
  /** 이 날수만큼 머문다(이름 — 사흘 동안 부른다). 하루마다 상처가 아문다 */
  days?: number;
  /** 멀리 있던 동료가 돌아온다(고슈) */
  back?: string[];
  /** 호송 의뢰: 수레를 이만큼으로 센다(곡물청 수레 서른) */
  cartsStart?: number;
  /** 수레가 늘거나 준다(빼앗김 -3 · 되찾음 +3) */
  carts?: number;
  /** 의뢰 끝(남쪽 큰 창고): 세 끼 · 제2조가 끝나고 남은 수레 하나에 이만큼(돈) 사례 */
  convoyEnd?: number;
  /** 피란 의뢰의 보수: 닭 금고를 이만큼으로 센다(니카의 잔액 「닭 2」) */
  hens?: number;
  /** 통행세(아르베인 관문 — 「세 내」): 닭을 모두 낸다. 닭이 없으면 식량, 그것도 없으면 돈(23.7) */
  toll?: boolean;
}

/** 오래 가는 상처: 능력치 비율(-0.3 = 30% 깎임)과 속도(칸). 하루가 지날 때마다 하루씩 아문다. */
export interface Wound {
  name: string;
  days: number;
  atk?: number;
  mag?: number;
  hp?: number;
  spd?: number;
  /** 아무는 날 오는 값 — 린의 손 「그거 나중에 와」(피로) */
  later?: { fatigue: number; note: string };
}

/** 지도 장식: 땅 덩어리(자플랜·대치 회랑·경계의 숲·실베인 늪지·벨류엔·옛 돌산·드란)·강·글씨. 위쪽이 북이다. */
export interface MapDecor {
  regions: Array<{
    /** mist = 산안개(드란 — 흰 안개 무늬, 이름 없음) · wheat = 로엔 북부 들(밀밭 줄무늬) */
    kind: 'zaflan' | 'corridor' | 'forest' | 'wetland' | 'belluen' | 'mountain' | 'dran' | 'mist' | 'wheat' | 'sand' | 'sea';
    label?: string;
    labelAt?: [number, number];
    points: Array<[number, number]>;
  }>;
  /** ashen = 잿빛 개울(윗늪) — 회색으로 그린다 */
  rivers: Array<{ points: Array<[number, number]>; ashen?: boolean }>;
  notes: Array<{ text: string; x: number; y: number; originX?: number }>;
}

export interface RegionDef {
  name: string;
  start: string;
  rainChance: number;
  /** 이 장(우기)에는 비가 더 자주 온다 */
  rainyChapter?: { chapter: number; chance: number };
  encounterRate: number;
  /** 지도 전체 크기(화면보다 크면 끌어서 본다) */
  width: number;
  height: number;
  nodes: Record<string, MapNode>;
  decor?: MapDecor;
}

export interface RecipeDef {
  name: string;
  desc: string;
  inputs: Record<string, number>;
  output: Record<string, number>;
  /** 만드는 동료(바르트 · 켈리 · 유안) — 길에서는 한 칸 걸을 때마다 동료마다 한 번 만든다 */
  by: string;
  /** 이 동료도 합류해 있어야 조합대에 보인다(방수 먹임 — 오벨의 계약서) */
  joined?: string;
  /** 마을 조합대(약품 솥)에서만 만든다 — 가방의 「제조」에는 나오지 않는다(방수 먹임) */
  station?: boolean;
  /** 동료의 자원을 가득까지만 채운다(넘치는 만큼은 버린다 — 지팡이 손질). 없으면 다 들어갈 자리가 있을 때만 만든다 */
  cap?: boolean;
}

/** 장 하나. 번호 = 목록의 자리(0 = 프롤로그). novel 은 원작의 어디에 해당하는지 적어 두는 메모(화면에는 안 나온다). */
export interface ChapterDef {
  name: string;
  novel?: string;
}

/**
 * 장 목록. 이야기를 더할 때는 **뒤에만 덧붙인다**(저장본은 장 번호를 기억하므로 중간에 끼우면 어긋난다).
 * 마지막 장을 이기면 「이야기 끝」 상태(번호 = 장 수)가 되고, 뒤에 장을 덧붙이면 그 번호가 새 장이 되어 저장본이 그대로 이어진다.
 */
export interface ChapterList {
  chapters: ChapterDef[];
  end: ChapterDef;
  /** 막간(국가 이야기): 장면 열쇠 interlude.<id>. 지도 칸의 이야기 효과 interlude 가 부른다. 장부에서 다시 본다(이 순서로). */
  interludes: Array<{ id: string; title: string; novel?: string }>;
}

export const WORLD = {
  towns: townsJson as unknown as Record<string, TownDef>,
  quests: questsJson as unknown as Record<string, QuestDef>,
  map: mapJson as unknown as RegionDef,
  recipes: recipesJson as unknown as Record<string, RecipeDef>,
  chapters: chaptersJson as unknown as ChapterList,
};

/** 「이야기 끝」 장 번호(= 장 수). 지금 있는 이야기를 다 본 저장본이 여기 머문다. */
export function endChapter(): number {
  return WORLD.chapters.chapters.length;
}

/** 이 칸의 지역 레벨(적 레벨의 기준) */
export function nodeLevel(id: string): number {
  return WORLD.map.nodes[id]?.level ?? 1;
}

/** 이 전투를 만나는 칸들(이야기 전투·야생 습격·의뢰 지점) */
export function encounterNodes(encounterId: string): string[] {
  const nodes = Object.entries(WORLD.map.nodes)
    .filter(([, n]) => n.story === encounterId || n.wild?.includes(encounterId))
    .map(([id]) => id);
  for (const q of Object.values(WORLD.quests)) if (q.encounter === encounterId && q.node && !nodes.includes(q.node)) nodes.push(q.node);
  return nodes;
}

/** 이 전투가 처음 나오는 곳의 지역 레벨(전투 시험용) */
export function encounterHomeLevel(encounterId: string): number {
  const levels = encounterNodes(encounterId).map(nodeLevel);
  return levels.length ? Math.min(...levels) : 1;
}
