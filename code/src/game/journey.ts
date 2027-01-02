import { GAME_DATA } from '../battle/data';
import { BODY, canTame, enemyLevelFor, EROSION, PACIFY, SIXTH, TALISMAN, type FoughtEnemy } from '../battle/engine';
import type { Outcome, SettlementLine } from '../battle/types';
import {
  expShares,
  favorStage,
  FAVOR_FLOOR,
  grantExp,
  GUEST_FAVOR_STAGE,
  hpOf,
  inFront,
  isAway,
  isJoined,
  joinedIds,
  maxHpOf,
  MAX_FRONT,
  memberExp,
  refreshEquipped,
  resourceMax,
  resourceOf,
  carryOver,
  convoyActive,
  refugeesActive,
  wrathStage,
  type GearSlot,
  type LevelUp,
  type SaveData,
} from './progress';
import { halPun, josa } from '../ui/josa';
import { doneKey, nodeDone, nodeOpen, winEffects } from './chapter';
import { nodeLevel, WORLD, type FolkDef, type MapNode, type TownDef } from './world';

/**
 * 여정의 규칙(돈·상점·여관·야영·의원·대장간·조합·채집·의뢰·도박·지도 이동·전투 정산).
 * 저장본을 고치는 순수 함수들이다(무작위는 rng 로 받는다).
 */
export type Rng = () => number;

export interface Result {
  ok: boolean;
  reason?: string;
  note?: string;
}

export const ECONOMY = {
  /** 린이 출전 중이면 상점가 -10%(인사 잘하는 손님) */
  rinDiscount: 0.1,
  /** 오벨이 출전 중이면 의뢰 보수 +20%(함정 조항을 찾는다) */
  obelBonus: 0.2,
  staffRepair: 20,
  lumpRemoval: 5,
  campFood: 2,
  /** 켈리 혼자(바르트를 만나기 전)면 야영에 식량 1 — 한 사람 몫 */
  campFoodSolo: 1,
  /** 야영하면 침식이 이만큼 내려간다(굶으면 절반). 여관에서 자면 0. */
  campErosion: 25,
  /** 전멸하면 돈의 10%를 잃는다(치료비) */
  wipeLoss: 0.1,
  maxQuests: 3,
  gamblePlays: 3,
  gambleBets: [10, 20, 30, 40, 50],
  /** 채집으로 먹을 것을 줍는 것은 식량이 이 수 이하일 때만 */
  gatherFoodMax: 5,
  /** 숲의 호의 1단계부터 습격 -10% */
  favorEncounterCut: 0.1,
  /** 하루에 걸을 수 있는 칸. 다 걸으면 강행군 한 칸(전원 피로 +1)까지만 더 간다. */
  stepsPerDay: 4,
  forcedSteps: 1,
  /** 야영: 최대 HP의 이만큼 오른다. 식량이 모자라 있는 만큼만 먹으면 campHealPartial, 하나도 못 먹으면 회복 없음. */
  campHeal: 0.25,
  campHealPartial: 0.12,
  /** 대장간이 없는(고치지 않는) 마을은 상점에서 땜장이에게 지팡이를 맡긴다 — 가득 고치는 값 */
  staffRepairShop: 30,
  /** 멀리 있는 늑대(고슈)가 야영한 새벽에 두고 가는 토끼(식량) */
  wolfRabbit: 1,
  /** 전멸하고 깨어나면 식량이 적어도 이만큼은 있다(구해 준 사람이 나눠 준다) */
  wipeFood: 3,
  /** 숲의 호의 4단계부터 이 마을(실베인) 상점 할인 */
  favorShop: 'sylvain',
  favorDiscount: 0.1,
  /** 마을 안 전투: 켈리가 부순 1만큼 배상금(돈) */
  wreckPrice: 6,
} as const;

/**
 * 할름(드란)의 보리: 값은 원래 값(돈) ÷ rate(최소 1되). 중개인은 돈 broker 돈에 1되로 바꿔 준다(키엔 뒤 보리값이 올랐다).
 * 계단밭 일은 하루 field 되. 용병(호른 가르)은 조우의 hire.barley.
 */
export const BARLEY = { rate: 6, broker: 10, field: 6 } as const;
/** 산안개: 길잡이 없이 들어가면 이 확률로 길을 잃는다. 유안의 바람의 길잡이는 부적 종이 paper 장. */
export const FOG = { lost: 0.5, paper: 1 } as const;
/** 추적대 순찰: 북쪽 망루 뒤 하루마다 습격 +perDay(최대 max), 습격의 share 는 추적대(조우 encounter). */
export const PURSUIT = { perDay: 0.06, max: 0.3, share: 0.5, encounter: 'w_tracker' } as const;
/**
 * 사냥: 짐승만 나온 싸움(야생 습격·의뢰 — 이야기 전투는 빼고)에서 짐승을 쓰러뜨리면 그 전투 하나에 숲의 호의 -hunt.
 * 고슈가 일행에 있을 때만 센다. 호의가 0 아래로 내려가면 숲의 분노 — 분노 단계마다 습격 +rate, 그 몫의 습격은 짐승이다.
 */
export const FOREST = { hunt: 1, rate: 0.1 } as const;
/** 현상금(「두 방」 뒤): 현상금 칸의 습격 +rate, 그 습격의 share 는 현상금 사냥꾼(조우 encounter) — 날짜로 늘지 않는다 */
export const BOUNTY = { rate: 0.1, share: 0.5, encounter: 'w_hunters' } as const;
/** 호송: 수레가 받은 피해 1할마다 수레 하나를 잃는다(최대 perTenth × 10) */
export const CONVOY = { perTenth: 1 } as const;
/**
 * 피란 행렬(15 · 16장 피란 의뢰): 화덕의 걸음 — 하루 steps 칸, 강행군 없음. 화덕의 온기 — 야영 HP campHeal(모자라면 campHealPartial), 피로 -fatigue.
 * 사람이 많아 짐승 습격은 beastCut 만큼 덜 온다.
 */
export const REFUGEES = { steps: 2, campHeal: 0.4, campHealPartial: 0.2, fatigue: 1, beastCut: 0.5 } as const;
/** 닭 금고: 야영 · 노숙한 새벽마다 닭이 있으면 달걀 egg(식량). 닭 하나를 잡으면 식량 eat */
export const HENS = { egg: 1, eat: 3 } as const;
/** 아르베인 관문 통행세(23.7 — 「세 내」 → 「그럼 닭 모이나 주고 가」): 닭이 없으면 식량 food, 그것도 없으면 돈 money */
export const TOLL = { food: 3, money: 30 } as const;
/**
 * 곡식 자루(23.7 — 통과로 짐칸에 실려 온 자플랜 징발 곡식): 이기면 pending 이 생기고 지도에서 고른다.
 * 돌려주면(returned) 바닷가 마을이 숨겨 준다 — 상점 discount 싸게 · 귀한 값(식량 2배) 없음 · chapter 장 수배 습격 returnedCut 배.
 * 싣고 가면(kept) 식량 food · 돈 money, chapter 장 수배 습격 +keptRate.
 */
export const SACKS = {
  town: 'shore_village',
  chapter: 19,
  discount: 0.2,
  returnedCut: 0.5,
  keptRate: 0.1,
  food: 10,
  money: 60,
  pending: 'sacksChoice',
  returned: 'sacksReturned',
  kept: 'sacksKept',
} as const;
/** 수배 길(17~19장 — 「연료를 망친 술사 집단」): 습격 +rate, 그 습격의 share 는 칸의 wanted 조우(자플랜 수색조) */
export const WANTED = { rate: 0.1, share: 0.5 } as const;
/** 물길잡이 좌판(타르실 값): 사는 값 · 파는 값 모두 rate 배 */
export const GUIDE = { rate: 1.5 } as const;

const OK: Result = { ok: true };
const fail = (reason: string): Result => ({ ok: false, reason });

/** 이 마을은 보리로 값을 받는가(할름) */
export function barleyTown(townId: string | undefined): boolean {
  return !!townId && WORLD.towns[townId]?.currency === 'barley';
}

/** 「보리 3되」 */
export function formatBarley(n: number): string {
  return `보리 ${n}되`;
}

/** 이 마을의 값 글자: 보리 마을이면 「보리 N되」, 아니면 돈 */
export function formatPrice(townId: string | undefined, amount: number): string {
  return barleyTown(townId) ? formatBarley(amount) : formatMoney(amount);
}

/** 이 마을에서 이만큼 낼 수 있는가(보리 마을이면 보리) */
export function canPay(save: SaveData, townId: string | undefined, amount: number): boolean {
  return (barleyTown(townId) ? save.journey.barley : save.journey.money) >= amount;
}

/** 이 마을의 값으로 낸다(보리 마을이면 보리 — 장부에는 돈 0으로 적는다) */
function payIn(save: SaveData, townId: string | undefined, amount: number, text: string): Result {
  if (!barleyTown(townId)) return pay(save, amount, text);
  if (save.journey.barley < amount) return fail(`보리가 모자라다 (${formatBarley(amount)} 필요)`);
  save.journey.barley -= amount;
  log(save, `${text} — ${formatBarley(amount)}`);
  return OK;
}

/** 「3냥 4돈」 (10돈 = 1냥) */
export function formatMoney(don: number): string {
  const sign = don < 0 ? '-' : '';
  const a = Math.abs(Math.round(don));
  const nyang = Math.floor(a / 10);
  const d = a % 10;
  if (!nyang) return `${sign}${d}돈`;
  return d ? `${sign}${nyang}냥 ${d}돈` : `${sign}${nyang}냥`;
}

export function log(save: SaveData, text: string, amount = 0): void {
  const j = save.journey;
  j.ledger.push({ day: j.day, text, amount });
  if (j.ledger.length > 60) j.ledger.splice(0, j.ledger.length - 60);
}

function pay(save: SaveData, amount: number, text: string): Result {
  if (save.journey.money < amount) return fail(`돈이 모자라다 (${formatMoney(amount)} 필요)`);
  save.journey.money -= amount;
  log(save, text, -amount);
  return OK;
}

function earn(save: SaveData, amount: number, text: string): void {
  if (amount <= 0) return;
  save.journey.money += amount;
  log(save, text, amount);
}

function addItems(save: SaveData, items: Record<string, number> | undefined): void {
  for (const [id, n] of Object.entries(items ?? {})) {
    const def = GAME_DATA.items[id];
    if (def?.supply) supply(save, id, n);
    else save.journey.items[id] = (save.journey.items[id] ?? 0) + n;
  }
}

/** 보급품(식량·시약·예물)은 가방이 아니라 바로 일행·동료에게 들어간다. 넘친 만큼 돌려준다. */
function supply(save: SaveData, itemId: string, n: number): number {
  const s = GAME_DATA.items[itemId].supply!;
  if (s.resource === 'food') {
    save.journey.food += n * s.amount;
    return 0;
  }
  const member = s.member!;
  const max = resourceMax(save, member, s.resource);
  const cur = resourceOf(save, member, s.resource);
  const next = Math.min(max, cur + n * s.amount);
  save.members[member].resources[s.resource] = next;
  return cur + n * s.amount - next;
}

// ───────── 상점 ─────────

export function priceOf(save: SaveData, itemId: string, townId: string, guide = false): number {
  const own = WORLD.towns[townId]?.prices?.[itemId];
  // 보리 마을(할름): 마을이 정한 값이 없으면 원래 값(돈) ÷ 6
  const base = own ?? (barleyTown(townId) ? Math.max(1, Math.round(GAME_DATA.items[itemId].price / BARLEY.rate)) : GAME_DATA.items[itemId].price);
  let discount = inFront(save, 'rin') ? 1 - ECONOMY.rinDiscount : 1;
  // 숲의 호의 4단계: 실베인 숲지기 상점 1할 할인
  if (townId === ECONOMY.favorShop && favorStage(save.journey.favor) >= 4) discount *= 1 - ECONOMY.favorDiscount;
  // 물길잡이(타르실 값): 「먼저 지나가시는 값이 있습니다」
  if (guide) discount *= GUIDE.rate;
  // 바닷가 마을: 곡식을 거둬 가서 귀하다(식량 2배) — 곡식 자루를 돌려주면 제값에 2할 싸게(숨겨 주는 마을)
  const returned = townId === SACKS.town && save.journey.unlocks.includes(SACKS.returned);
  const scarce = returned ? 1 : (WORLD.towns[townId]?.scarce?.[itemId] ?? 1);
  if (returned) discount *= 1 - SACKS.discount;
  return Math.max(1, Math.round(base * scarce * discount));
}

export function buy(save: SaveData, itemId: string, townId: string, guide = false): Result {
  const def = GAME_DATA.items[itemId];
  if (!itemVisible(save, itemId)) return fail('지금은 살 수 없다');
  const price = priceOf(save, itemId, townId, guide);
  if (!canPay(save, townId, price)) return fail(barleyTown(townId) ? `보리가 모자라다 (${formatBarley(price)} 필요)` : `돈이 모자라다 (${formatMoney(price)} 필요)`);
  if (def.supply?.member) {
    const { member, resource } = def.supply;
    const max = GAME_DATA.characters[member].resources[resource] ?? 0;
    if (resourceOf(save, member, resource) >= max) return fail(`${GAME_DATA.characters[member].name}의 ${josa(def.name, '이')} 이미 가득하다`);
  }
  payIn(save, townId, price, `${def.name} 구입`);
  if (def.supply) supply(save, itemId, 1);
  else save.journey.items[itemId] = (save.journey.items[itemId] ?? 0) + 1;
  return OK;
}

/** 이 마을에서 판 값(보리 마을이면 보리 — 판 값 ÷ 6, 최소 1되) */
export function sellPrice(itemId: string, townId?: string, guide = false): number {
  const sell = GAME_DATA.items[itemId]?.sell ?? 0;
  if (!sell) return 0;
  if (guide) return Math.round(sell * GUIDE.rate);
  return barleyTown(townId) ? Math.max(1, Math.round(sell / BARLEY.rate)) : sell;
}

export function sell(save: SaveData, itemId: string, townId?: string, guide = false): Result {
  const def = GAME_DATA.items[itemId];
  if ((save.journey.items[itemId] ?? 0) <= 0) return fail('가방에 없다');
  if (!def.sell) return fail('팔 수 없다');
  save.journey.items[itemId] -= 1;
  if (barleyTown(townId) && !guide) {
    const n = sellPrice(itemId, townId);
    save.journey.barley += n;
    log(save, `${def.name} 판매 — ${formatBarley(n)}`);
  } else earn(save, sellPrice(itemId, townId, guide), `${def.name} 판매${guide ? '(물길잡이)' : ''}`);
  return OK;
}

/** 닭 금고의 원금을 먹는다: 닭 하나 → 식량 +3(이자가 끊긴다). */
export function eatHen(save: SaveData): Result {
  const j = save.journey;
  if (!j.hens) return fail('닭이 없다');
  j.hens -= 1;
  j.food += HENS.eat;
  log(save, `닭 한 마리를 잡았다 — 식량 +${HENS.eat}(남은 닭 ${j.hens})`);
  return { ok: true, note: `「원금을 먹으면 이자가 끊깁니다.」 — 닭 한 마리를 잡았다(식량 +${HENS.eat}, 남은 닭 ${j.hens})` };
}

/** 전투 밖에서 회복약을 쓴다(최대 HP의 4할). */
export function useOutside(save: SaveData, itemId: string, memberId: string): Result {
  const def = GAME_DATA.items[itemId];
  if (def.battle?.effect !== 'heal') return fail('전투에서만 쓴다');
  if ((save.journey.items[itemId] ?? 0) <= 0) return fail('가방에 없다');
  const max = maxHpOf(save, memberId);
  const hp = hpOf(save, memberId);
  if (hp >= max) return fail('다친 데가 없다');
  save.journey.items[itemId] -= 1;
  save.members[memberId].hp = Math.min(max, hp + Math.round(max * (def.battle.power ?? 0.4)));
  return OK;
}

// ───────── 장비 ─────────

export function equipGear(save: SaveData, memberId: string, itemId: string): Result {
  const def = GAME_DATA.items[itemId];
  if (!def?.slot) return fail('장비가 아니다');
  if ((save.journey.items[itemId] ?? 0) <= 0) return fail('가방에 없다');
  if (def.notFor?.includes(memberId)) return fail(GAME_DATA.characters[memberId]?.gearRefusal ?? '이 동료는 쓸 수 없다');
  const m = save.members[memberId];
  const old = m.gear[def.slot];
  if (old) save.journey.items[old] = (save.journey.items[old] ?? 0) + 1;
  save.journey.items[itemId] -= 1;
  m.gear[def.slot] = itemId;
  if (m.hp !== null) m.hp = Math.min(m.hp, maxHpOf(save, memberId));
  return OK;
}

export function unequipGear(save: SaveData, memberId: string, slot: GearSlot): Result {
  const m = save.members[memberId];
  const item = m.gear[slot];
  if (!item) return fail('비어 있다');
  delete m.gear[slot];
  save.journey.items[item] = (save.journey.items[item] ?? 0) + 1;
  if (m.hp !== null) m.hp = Math.min(m.hp, maxHpOf(save, memberId));
  return OK;
}

// ───────── 쉬기 ─────────

/** 하루가 지난다: 날씨를 새로 정하고 도박 횟수·걸음을 되돌린다. 상처는 하루씩 아문다(아문 것을 글로 돌려준다 — 밤새 달아난 날처럼 쉬지 못했으면 heal=false). */
export function newDay(save: SaveData, rng: Rng, heal = true): string[] {
  const j = save.journey;
  j.day += 1;
  const rainy = WORLD.map.rainyChapter;
  const chance = rainy && j.chapter === rainy.chapter ? rainy.chance : WORLD.map.rainChance;
  j.weather = rng() < chance ? 'rain' : 'clear';
  j.gamblePlays = 0;
  j.gambleDay = j.day;
  j.steps = 0;
  return heal ? healWounds(save, 1) : [];
}

/**
 * 상처가 n일 아문다. 다 아물면 상처가 사라지고, 「나중에 오는」 값(린의 손)이 있으면 그때 온다.
 * 치유사가 없다 — 여관에서 자도 하루는 하루다.
 */
export function healWounds(save: SaveData, n: number): string[] {
  const notes: string[] = [];
  for (const id of joinedIds(save)) {
    const m = save.members[id];
    const w = m.wound;
    if (!w) continue;
    w.days -= n;
    if (w.days > 0) continue;
    m.wound = null;
    const name = GAME_DATA.characters[id].name;
    notes.push(`${name}의 ${josa(w.name, '이')} 아물었다`);
    if (w.later) {
      m.fatigue = Math.min(BODY.maxFatigue, m.fatigue + w.later.fatigue);
      notes.push(`${w.later.note} — ${name} 피로 +${w.later.fatigue}`);
    }
    log(save, `${name}의 ${josa(w.name, '이')} 아물었다`);
  }
  return notes;
}

/** 오늘 더 걸을 수 있는가: normal 남은 칸, forced 남은 강행군 칸 */
export function stepsLeft(save: SaveData): { normal: number; forced: number } {
  const s = save.journey.steps;
  const per = stepsPerDay(save);
  return {
    normal: Math.max(0, per - s),
    // 피란 행렬: 「…끊어지면 못 찾아」 — 강행군 없음
    forced: refugeesActive(save) ? 0 : Math.max(0, ECONOMY.forcedSteps - Math.max(0, s - per)),
  };
}

/** 하루에 걸을 수 있는 칸(피란 행렬 동안은 화덕의 걸음) */
export function stepsPerDay(save: SaveData): number {
  return refugeesActive(save) ? REFUGEES.steps : ECONOMY.stepsPerDay;
}

/** 지금 이 마을에서 하루를 넘길 때 내는 자릿값(장터 — 장터 벽 전투 뒤부터, 칼 찬 사람으로 알려진 뒤) */
export function nightFee(save: SaveData, townId: string): number {
  const t = WORLD.towns[townId];
  if (!t?.nightFee) return 0;
  return !t.nightFeeAfter || save.journey.cleared.includes(t.nightFeeAfter) ? t.nightFee : 0;
}

/** 여관: 전원 HP 가득, 피로·침식 0, 하루가 지난다. 장터는 자릿값을 함께 낸다 — 못 내면 감고가 내보낸다. */
export function rest(save: SaveData, townId: string, rng: Rng): Result & { expelled?: boolean } {
  const town = WORLD.towns[townId];
  const fee = nightFee(save, townId);
  if (fee && !canPay(save, townId, town.innPrice + fee)) return expel(save, townId, rng, `여관 값과 자릿값 ${formatMoney(town.innPrice + fee)}을 낼 돈이 없다`);
  const r = payIn(save, townId, town.innPrice + fee, `${town.name} ${town.names?.inn ?? '여관'} 1박${fee ? `(자릿값 ${formatMoney(fee)} 포함)` : ''}`);
  if (!r.ok) return r;
  for (const m of Object.values(save.members)) {
    m.hp = null;
    m.fatigue = 0;
    m.erosion = 0;
  }
  newDay(save, rng);
  save.journey.fireDay = save.journey.day;
  return { ok: true, note: `푹 쉬었다 — 전원 회복, 피로·침식이 풀렸다. ${save.journey.day}일째, ${weatherName(save)}.` };
}
/** 야영에 드는 식량: 일행이면 2, 켈리 혼자면 1. 어귀처럼 식량이 들지 않는 곳이면 0. 호송 의뢰(세 끼) 동안도 0. */
export function campFoodCost(save: SaveData): number {
  if (WORLD.map.nodes[save.journey.node]?.freeCamp || convoyActive(save)) return 0;
  return joinedIds(save).length <= 1 ? ECONOMY.campFoodSolo : ECONOMY.campFood;
}

/** 지금 야영하면 오를 HP 비율: 식량을 다 먹으면 25%, 모자라 있는 만큼만 먹으면 12%, 하나도 없으면 0. */
export function campHealRate(save: SaveData): number {
  const food = save.journey.food;
  const cost = campFoodCost(save);
  // 피란 행렬: 화덕의 온기 — 「사십 년 된 불이야. 굳은 다리쯤이야」
  const warm = refugeesActive(save);
  return food >= cost ? (warm ? REFUGEES.campHeal : ECONOMY.campHeal) : food > 0 ? (warm ? REFUGEES.campHealPartial : ECONOMY.campHealPartial) : 0;
}

/** 야영 안내 글: 「식량 2로 HP +25%」·「식량 1뿐이라 HP +12%」·「식량이 없어 회복 없음」 */
export function campHint(save: SaveData): string {
  const cost = campFoodCost(save);
  const rate = campHealRate(save);
  if (!rate) return '식량이 없어 회복 없음';
  const hp = `HP +${Math.round(rate * 100)}%`;
  if (!cost) return convoyActive(save) ? `세 끼 — 수송대 끼니로 ${hp}` : hp;
  const warm = refugeesActive(save) ? `화덕의 온기 — ` : '';
  const fat = refugeesActive(save) ? ` · 피로 -${REFUGEES.fatigue}` : '';
  return save.journey.food >= cost ? `${warm}식량 ${cost}로 ${hp}${fat}` : `${warm}식량 ${save.journey.food}뿐이라 ${hp}${fat}`;
}

/**
 * 야영(마을에서 돈이 없으면 「성 밖 노숙」): 하루가 지나고 걸음이 다시 찬다.
 * 식량 2(켈리 혼자면 1)를 먹으면 HP +25%·침식 -25. 모자라면 있는 만큼만 먹고 HP +12%·침식 -12,
 * 하나도 없으면 굶은 채 자서 몸이 회복되지 않는다(HP·침식 그대로 — 상처는 날짜대로 아문다).
 */
export function camp(save: SaveData, rng: Rng): Result {
  const j = save.journey;
  const here = WORLD.map.nodes[j.node];
  if (here.type === 'town' && here.town && canPay(save, here.town, WORLD.towns[here.town].innPrice)) {
    return fail('마을에서는 여관에 묵는다 — 값이 모자랄 때만 성 밖에서 노숙한다');
  }
  const cost = campFoodCost(save);
  const heal = campHealRate(save);
  const eaten = Math.min(j.food, cost);
  const fed = eaten >= cost;
  j.food -= eaten;
  const ease = fed ? ECONOMY.campErosion : eaten > 0 ? Math.floor(ECONOMY.campErosion / 2) : 0;
  for (const id of Object.keys(save.members)) {
    const m = save.members[id];
    const max = maxHpOf(save, id);
    m.hp = Math.min(max, hpOf(save, id) + Math.round(max * heal));
    m.erosion = Math.max(0, m.erosion - ease);
  }
  const where = here.type === 'town' ? '성 밖 노숙' : '야영';
  log(save, fed ? `${where} — 식량 ${cost}` : eaten ? `${where} — 식량 ${eaten}(모자람)` : `${where} — 굶은 채`);
  const healed = newDay(save, rng);
  j.fireDay = j.day;
  // 비탈 쉼터: 쉬는 날 — 오벨의 간병으로 상처가 하루 더 아문다.
  if (here.nurse) healed.push(...healWounds(save, 1));
  // 멀리 있는 늑대(고슈)가 새벽에 토끼를 두고 간다.
  const rabbit = isAway(save, 'gosh') ? ECONOMY.wolfRabbit : 0;
  j.food += rabbit;
  // 닭 금고: 「이자는 달걀이에요. 하루 하나요」
  const egg = (j.hens ?? 0) > 0 ? HENS.egg : 0;
  j.food += egg;
  // 피란 행렬: 화덕의 온기 — 굳은 다리가 풀린다
  const warm = refugeesActive(save) && cost > 0 && eaten > 0;
  if (warm) for (const id of Object.keys(save.members)) save.members[id].fatigue = Math.max(0, save.members[id].fatigue - REFUGEES.fatigue);
  const how = !cost
    ? `불 없이 잤다 — 이슬이 선 바깥에만 내렸다(식량이 들지 않았다, HP +${Math.round(heal * 100)}%)`
    : fed
      ? `불을 피우고 잤다 — HP가 조금 올랐다(+${Math.round(heal * 100)}%)`
      : eaten
        ? `식량이 모자라 ${eaten}만 나눠 먹고 잤다 — HP가 아주 조금 올랐다(+${Math.round(heal * 100)}%)`
        : '먹지 못하고 잤다 — 몸이 회복되지 않았다';
  const extra = [
    rabbit ? `새벽에 토끼 한 마리가 놓여 있었다 — 목만 깨끗이 물렸다(식량 +${rabbit})` : '',
    egg ? `닭이 달걀을 낳았다 — 「이자예요」(식량 +${egg})` : '',
    warm ? `화덕의 온기 — 사십 년 된 불 곁에서 굳은 다리가 풀렸다(피로 -${REFUGEES.fatigue})` : '',
    here.nurse && joinedIds(save).some((id) => save.members[id].wound) ? '쉬는 날 — 오벨이 붕대를 갈았다(상처가 하루 더 아문다)' : '',
    ...healed,
  ].filter((s) => s);
  return {
    ok: true,
    note: `${how}. ${j.day}일째, ${weatherName(save)}, 다시 ${stepsPerDay(save)}칸을 걸을 수 있다.${extra.length ? ` ${extra.join('. ')}.` : ''}`,
  };
}

export function weatherName(save: SaveData): string {
  return save.journey.weather === 'rain' ? '비' : '맑음';
}

/** 이 마을에서 지팡이를 가득 고치는 값. 대장간이 고치면 대장간 값, 아니면(대장간이 없거나 쇠를 다루지 않는 숲 공방) 상점의 땜장이 값. */
export function staffRepairPrice(townId: string): number {
  const town = WORLD.towns[townId];
  return town.repairPrice ?? (staffRepairInShop(townId) ? ECONOMY.staffRepairShop : ECONOMY.staffRepair);
}

/** 이 마을은 지팡이를 상점(땜장이)에서 맡기는가 — 대장간이 없거나 고치지 않는 마을 */
export function staffRepairInShop(townId: string): boolean {
  const town = WORLD.towns[townId];
  return !town?.facilities.includes('smith') || town.smithRepair === false;
}

/** 대장간(또는 상점의 땜장이): 지팡이 수리(내구도 전부, 금도 메운다). */
export function repairStaff(save: SaveData, townId: string): Result {
  if (!WORLD.towns[townId]) return fail('마을에서만 고친다');
  const price = staffRepairPrice(townId);
  const max = resourceMax(save, 'kelly', 'staff');
  if (resourceOf(save, 'kelly', 'staff') >= max) return fail('지팡이는 멀쩡하다');
  const r = payIn(save, townId, price, '지팡이 수리');
  if (!r.ok) return r;
  save.members.kelly.resources.staff = max;
  return OK;
}

/** 혹 하나를 떼는 값: 의원은 5돈, 의원이 없는 마을은 여관에서 의원을 부르는 값(innClinic — 이 마을 값) */
export function lumpPrice(townId?: string): number {
  return (townId && WORLD.towns[townId]?.innClinic) || ECONOMY.lumpRemoval;
}

/** 의원(또는 여관에서 부른 의원): 바르트의 혹을 뗀다. 뗀 혹은 시약으로 돌아온다. */
export function removeLumps(save: SaveData, townId?: string): Result {
  const lumps = save.members.bart.lumps;
  if (!lumps) return fail('뗄 혹이 없다');
  const r = payIn(save, townId, lumps * lumpPrice(townId), `혹 ${lumps}개 떼기`);
  if (!r.ok) return r;
  save.members.bart.lumps = 0;
  const lost = supply(save, 'reagent', lumps);
  return { ok: true, note: `혹 ${lumps}개를 뗐다 — 남은 질량이 시약 ${lumps - lost}로 돌아왔다.` };
}

/**
 * 제조 결과가 동료의 자원(시약 등)으로 바로 들어가는 것이면, 다 들어갈 자리가 있어야 한다(넘쳐서 버려지지 않게).
 * 가득까지만 채우는 것(cap — 지팡이 손질)은 가득이 아니기만 하면 된다.
 */
export function craftRoom(save: SaveData, recipeId: string): Result {
  const recipe = WORLD.recipes[recipeId];
  for (const [id, n] of Object.entries(recipe.output)) {
    const s = GAME_DATA.items[id]?.supply;
    if (!s?.member) continue;
    const max = resourceMax(save, s.member, s.resource);
    const cur = resourceOf(save, s.member, s.resource);
    const gain = n * s.amount;
    const who = GAME_DATA.characters[s.member].name;
    const name = GAME_DATA.items[id].name;
    if (recipe.cap) {
      if (cur >= max) return fail(`${who}의 ${josa(name, '은')} 가득이다(${cur}/${max})`);
      continue;
    }
    if (cur + gain > max) {
      return fail(`${who}의 ${name} 자리가 모자라다 — 지금 ${cur}/${max}, ${gain}개가 다 들어가려면 ${max - gain} 이하일 때 만든다`);
    }
  }
  return OK;
}

/** 이 동료가 지금 제조할 수 있는 자리에 있는가(합류했고 멀리 있지 않다) */
function crafterHere(save: SaveData, id: string): boolean {
  return isJoined(save, id) && !isAway(save, id);
}

/** 「시약 +3」 · 「지팡이 내구도 +30」 · 「회복약 1」 — 동료의 자원으로 바로 들어가는 것은 +로 */
export function craftOutputText(recipeId: string): string {
  return Object.entries(WORLD.recipes[recipeId].output)
    .map(([it, n]) => {
      const def = GAME_DATA.items[it];
      return def.supply?.member ? `${def.name} +${n * def.supply.amount}` : `${def.name} ${n}`;
    })
    .join(', ');
}

/** 가방의 제조에서 이 동료가 지난 걸음 뒤에 이미 만들었는가(한 칸 걸으면 다시 만든다) */
export function craftedThisStep(save: SaveData, id: string): boolean {
  return save.journey.crafted.includes(id);
}

/**
 * 제조. 가방(bag — 길 어디서나)에서는 한 칸 걸을 때마다 동료마다 한 번(바르트 · 켈리 · 유안 · 린), 마을 조합대에서는 몇 번이든 만든다.
 * 방수 먹임처럼 조합대에서만 만드는 것(station)은 가방에서 못 만든다.
 */
export function craft(save: SaveData, recipeId: string, opts: { bag?: boolean } = {}): Result {
  const recipe = WORLD.recipes[recipeId];
  if (!recipesShown(save).includes(recipeId)) return fail('아직 모르는 제조법이다');
  const who = GAME_DATA.characters[recipe.by].name;
  if (!crafterHere(save, recipe.by)) return fail(`${josa(who, '이')} 있어야 만든다`);
  if (opts.bag && recipe.station) return fail(`${josa(recipe.name, '은')} 마을 조합대(약품 솥)에서만 만든다`);
  if (opts.bag && craftedThisStep(save, recipe.by)) return fail(`${josa(who, '은')} 이번 걸음에 만들었다 — 한 칸 걸으면 다시`);
  for (const [id, n] of Object.entries(recipe.inputs)) {
    if ((save.journey.items[id] ?? 0) < n) return fail(`${josa(GAME_DATA.items[id].name, '이')} ${n}개 필요하다`);
  }
  const room = craftRoom(save, recipeId);
  if (!room.ok) return room;
  for (const [id, n] of Object.entries(recipe.inputs)) save.journey.items[id] -= n;
  addItems(save, recipe.output);
  if (opts.bag) save.journey.crafted.push(recipe.by);
  log(save, `제조: ${recipe.name}(${who})`);
  return OK;
}

/**
 * 채집: 노드마다 하루에 한 번. 숲의 호의 2단계부터 하나 더.
 * 먹을 것은 식량이 ECONOMY.gatherFoodMax(5) 이하일 때만 줍는다(넉넉할 때 쌓아 두지 못하게). 고철·약초 같은 재료는 언제든.
 * 만나지 않은 동료의 재료(조가비 — 린)는 줍지 않는다.
 */
export function gather(save: SaveData, rng: Rng): Result {
  const j = save.journey;
  const node = WORLD.map.nodes[j.node];
  if (!node.gather) return fail('여기에는 캘 것이 없다');
  if (j.gathered[j.node] === j.day) return fail('오늘은 이미 캤다 — 하루를 쉬어야 다시 자란다');
  const plenty = j.food > ECONOMY.gatherFoodMax;
  const known = Object.keys(node.gather).filter((id) => itemVisible(save, id));
  if (!known.length) return fail('여기에는 캘 것이 없다');
  const kinds = known.filter((id) => !(plenty && id === 'food'));
  if (!kinds.length) return fail(`식량이 넉넉하다(${j.food}) — 먹을 것은 식량이 ${ECONOMY.gatherFoodMax} 이하일 때만 줍는다`);
  j.gathered[j.node] = j.day;
  const bonus = favorStage(j.favor) >= 2 ? 1 : 0;
  // 소문 둘째 줄 「풀 고를 줄 안대」: 실베인 땅(7장부터)에서 켈리가 출전해 있으면 먹을 것을 하나 더 고른다.
  const grass = j.unlocks.includes('grassLine') && (node.chapter ?? 0) >= GRASS_CHAPTER && inFront(save, 'kelly') ? 1 : 0;
  const got: string[] = [];
  for (const id of kinds) {
    const [lo, hi] = node.gather[id];
    const n = lo + Math.floor(rng() * (hi - lo + 1)) + bonus + (id === 'food' ? grass : 0);
    // 'food' 는 나무 열매·풀뿌리 — 바로 일행 식량이 된다.
    if (id === 'food') {
      j.food += n;
      got.push(`먹을 것 ${n}`);
      continue;
    }
    j.items[id] = (j.items[id] ?? 0) + n;
    got.push(`${GAME_DATA.items[id].name} ${n}`);
  }
  log(save, `채집(${node.name}): ${got.join(', ')}`);
  const skipped = plenty && 'food' in node.gather ? ` · 식량이 넉넉해 먹을 것은 줍지 않았다(${ECONOMY.gatherFoodMax} 이하일 때)` : '';
  const extra = [bonus ? '숲의 호의 +1' : '', grass && kinds.includes('food') ? '켈리가 풀을 골랐다 +1' : ''].filter(Boolean);
  return { ok: true, note: `캤다 — ${got.join(', ')}${extra.length ? ` (${extra.join(', ')})` : ''}${skipped}` };
}

/** 「풀 고를 줄 안대」가 듣는 땅: 7장(실베인 접경)부터의 칸 */
const GRASS_CHAPTER = 7;

// ───────── 접경의 몫 (7장) ─────────

/**
 * 몫: 실베인은 통행세를 받지 않는다. 무리마다 마을에 해 줄 일을 하나씩 말하고 하면 들어온다.
 * 일할 수 없는 사람(니카 — 타르실 사람이라 맡을 일이 없다)의 몫은 다른 사람이 진다.
 * 마치면 죽이 걸쭉해진다(합류한 동료 HP +3할, 식량 +3)·소문 둘째 줄 「풀 고를 줄 안대」.
 */
export const SHARE_TASK = { heal: 0.3, food: 3, goshErosion: 10 } as const;
export const SHARE_NODE = 'border';

const SHARE_TASKS: Record<string, { task: string; cost: string }> = {
  kelly: { task: '풀 고르기 — 늪가에서 아이 둘과, 죽에 넣을 풀을 여섯 줄로 가린다', cost: '값 없음' },
  bart: { task: '깨진 낫·솥 고치기', cost: '고철 1 (없으면 시약 1)' },
  nika: { task: '타르실 사람이라 맡을 일이 없다 — 누가 대신 진다', cost: '대신 진 동료 피로 +1' },
  obel: { task: '물 긷기 마흔한 번 — 「적는 일」은 「실베인은 적지 않소」', cost: '피로 +1' },
  rin: { task: '막힌 도랑 풀기', cost: '피로 +1' },
  gosh: { task: '늪가 짐승 길 비켜 두기', cost: `침식 +${SHARE_TASK.goshErosion}` },
};

export function shareTasks(save: SaveData): Array<{ id: string; task: string; cost: string }> {
  return Object.keys(SHARE_TASKS)
    .filter((id) => isJoined(save, id))
    .map((id) => ({ id, ...SHARE_TASKS[id] }));
}

/** 니카의 몫을 대신 질 수 있는 동료 */
export function shareCoverCandidates(save: SaveData): string[] {
  return joinedIds(save).filter((id) => id !== 'nika');
}

export function shareDone(save: SaveData): boolean {
  return nodeDone(save, SHARE_NODE);
}

/** 몫을 마친다. cover = 니카의 몫을 대신 질 동료(니카가 없으면 무시). */
export function doShare(save: SaveData, cover: string): Result {
  const j = save.journey;
  if (j.node !== SHARE_NODE) return fail('몫은 접경 둔덕에서 말한다');
  if (shareDone(save)) return fail('몫은 이미 마쳤다 — 「기억했소」');
  const nika = isJoined(save, 'nika');
  if (nika && !shareCoverCandidates(save).includes(cover)) return fail('니카의 몫을 누가 질지 정해야 한다');
  const tire = (id: string, n: number) => {
    if (isJoined(save, id)) save.members[id].fatigue = Math.min(BODY.maxFatigue, save.members[id].fatigue + n);
  };
  const paid: string[] = [];
  if (isJoined(save, 'bart')) {
    if ((j.items.scrap ?? 0) > 0) {
      j.items.scrap -= 1;
      paid.push('고철 1');
    } else if (resourceOf(save, 'bart', 'reagent') > 0) {
      save.members.bart.resources.reagent = resourceOf(save, 'bart', 'reagent') - 1;
      paid.push('시약 1');
    }
  }
  tire('rin', 1);
  tire('obel', 1);
  if (isJoined(save, 'gosh')) {
    save.members.gosh.erosion = Math.min(EROSION.max, save.members.gosh.erosion + SHARE_TASK.goshErosion);
  }
  if (nika) tire(cover, 1);
  for (const id of joinedIds(save)) {
    const max = maxHpOf(save, id);
    save.members[id].hp = Math.min(max, hpOf(save, id) + Math.ceil(max * SHARE_TASK.heal));
  }
  j.food += SHARE_TASK.food;
  if (!j.unlocks.includes('grassLine')) j.unlocks.push('grassLine');
  j.seen.push(doneKey(SHARE_NODE));
  log(save, `접경의 몫 — ${paid.length ? `${paid.join(', ')} · ` : ''}죽이 걸쭉해졌다`);
  const who = nika ? ` · 니카의 몫은 ${josa(GAME_DATA.characters[cover].name, '이')} 졌다` : '';
  return { ok: true, note: `몫을 마쳤다 — 「기억했소. 내일도 하시오.」 HP +${SHARE_TASK.heal * 10}할 · 식량 +${SHARE_TASK.food}${who}` };
}

// ───────── 빨래터 (소아레) ─────────

/**
 * 빨래터 「살짝이 몇째예요?」: 하루 한 번 홑이불 세 장. 힘 눈금 1~6에서 바늘이 오르내린다(4~6은 켈리의 눈금).
 * 1~3(살짝)에서 내리치면 깨끗이 6돈, 4면 홑이불이 반쪽 둘(0돈), 5~6이면 방망이가 갈라져 그날 일 끝(방망이 값 3돈).
 * 셋 다 깨끗이면 +4돈. 깨끗이 10장을 넘기면 바늘이 아래쪽에 조금 더 머문다(올라온 걸 도로 내려보내는 법을 익힌다).
 */
export const LAUNDRY = { sheets: 3, pay: 6, allBonus: 4, paddle: 3, learnAt: 10, cleanMax: 3, tornMax: 4 } as const;
export type LaundryHit = 'clean' | 'torn' | 'snap';

/** 눈금(0~6, 바늘 높이) → 판정 */
export function laundryJudge(level: number): LaundryHit {
  if (level <= LAUNDRY.cleanMax) return 'clean';
  if (level <= LAUNDRY.tornMax) return 'torn';
  return 'snap';
}

/** 켈리가 「살짝」을 익혔는가(바늘이 아래쪽에 더 머문다) */
export function laundryLearned(save: SaveData): boolean {
  return save.journey.laundryClean >= LAUNDRY.learnAt;
}

export function laundryCheck(save: SaveData): Result {
  if (save.journey.laundryDay === save.journey.day) return fail('오늘 빨래는 끝났다 — 내일 또 오시오');
  return OK;
}

/** 빨래를 마친다. hits = 홑이불마다 판정(방망이가 갈라지면 거기서 끝). */
export function laundry(save: SaveData, hits: LaundryHit[]): Result & { earned?: number; note2?: string } {
  const check = laundryCheck(save);
  if (!check.ok) return check;
  const j = save.journey;
  const done: LaundryHit[] = [];
  for (const h of hits.slice(0, LAUNDRY.sheets)) {
    done.push(h);
    if (h === 'snap') break;
  }
  const clean = done.filter((h) => h === 'clean').length;
  const torn = done.filter((h) => h === 'torn').length;
  const snapped = done.includes('snap');
  const allClean = clean === LAUNDRY.sheets;
  const wage = clean * LAUNDRY.pay + (allClean ? LAUNDRY.allBonus : 0);
  const fee = snapped ? LAUNDRY.paddle : 0;
  j.laundryDay = j.day;
  const learnedBefore = laundryLearned(save);
  j.laundryClean += clean;
  j.money = Math.max(0, j.money + wage - fee);
  log(save, `빨래터 품삯 — 깨끗이 ${clean}${torn ? `·반쪽 ${torn}` : ''}${snapped ? '·방망이' : ''}`, wage - fee);
  // 바르트의 노트(원작 ch39 「빨래 1. 빵 2.」)
  const note2 = isJoined(save, 'bart')
    ? snapped
      ? `바르트의 노트: 「방망이 1. 빵 2. 생선 1.」`
      : `바르트의 노트: 「빨래 ${clean}.${torn ? ` 반 ${torn * 2}.` : ''} 빵 2.」`
    : undefined;
  const learned = !learnedBefore && laundryLearned(save) ? ' · 켈리가 「살짝」을 조금 익혔다 — 바늘이 아래쪽에 더 머문다' : '';
  const money = `${wage ? `품삯 ${formatMoney(wage)}` : '품삯 없음'}${fee ? ` − 방망이 값 ${formatMoney(fee)}` : ''}`;
  return { ok: true, earned: wage - fee, note: `${money}${learned}`, note2 };
}

// ───────── 들보 받치기 (옛 돌산 구덩이 — 9장) ─────────

/**
 * 들보 받치기: 켈리가 지팡이를 놓고 세 번 건다 — 속도(다리) · 근력(팔) · 받치기.
 * 앞의 둘은 켈리의 눈금(4~6)에서, 받치기는 4~5에서만 맞는다(6이면 넘침이 들보로 간다, 3 이하면 힘이 모자란다).
 * 어긋날 때마다 넘침이 손등으로 — 켈리 HP -15%. 어떻게 해도 인부는 구해진다(오른팔 띠 인부가 손으로 판다). 한 번만.
 */
export const BEAM = { tries: 3, lo: 4, hi: [6, 6, 5], missHp: 0.15 } as const;

/** 눈금(0~6, 바늘 높이) → step 번째 걸기가 맞았는가 */
export function beamJudge(step: number, level: number): boolean {
  const n = Math.max(1, Math.ceil(level));
  return n >= BEAM.lo && n <= (BEAM.hi[step] ?? BEAM.hi[BEAM.hi.length - 1]);
}

export function beamDone(save: SaveData, nodeId: string): boolean {
  return save.journey.seen.includes(`beam.${nodeId}`);
}

/** 들보 받치기를 마친다. hits = 세 번의 걸기가 맞았는가. saved = 셋 다 맞아 켈리가 끝까지 받쳤다. */
export function beam(save: SaveData, nodeId: string, hits: boolean[]): Result & { saved?: boolean } {
  if (beamDone(save, nodeId)) return fail('이미 받쳤다');
  save.journey.seen.push(`beam.${nodeId}`);
  const misses = Array.from({ length: BEAM.tries }, (_, i) => !hits[i]).filter((m) => m).length;
  const loss = misses ? Math.round(maxHpOf(save, 'kelly') * BEAM.missHp * misses) : 0;
  if (loss) save.members.kelly.hp = Math.max(1, hpOf(save, 'kelly') - loss);
  log(save, `구덩이 — 들보를 받쳤다${misses ? `(어긋남 ${misses})` : ''}`);
  return {
    ok: true,
    saved: misses === 0,
    note: misses ? `넘침이 손등으로 왔다 — 켈리 HP -${loss}. 인부 둘을 꺼냈다` : '끝까지 받쳤다 — 인부 둘을 꺼냈다',
  };
}

// ───────── 할름(드란) — 계단밭 일 · 도리깨 탈곡 · 중개인 · 용병 ─────────

/** 이 마을의 시설이 열려 있는가(할름의 중개인은 두 장의 계약서 뒤에) */
export function facilityOpen(save: SaveData, townId: string, facility: string): boolean {
  const need = WORLD.towns[townId]?.unlock?.[facility as keyof NonNullable<TownDef['unlock']>];
  return !need || save.journey.unlocks.includes(need);
}

/** 계단밭 일(보리 거두기): 하루 일하고 보리 6되. 끼니는 잉가네 — 식량이 들지 않는다. HP는 오르지 않는다. */
export function work(save: SaveData, townId: string, rng: Rng): Result {
  if (!WORLD.towns[townId]?.facilities.includes('field')) return fail('여기에는 일할 밭이 없다');
  const j = save.journey;
  j.barley += BARLEY.field;
  log(save, `계단밭 일 — ${formatBarley(BARLEY.field)}`);
  const healed = newDay(save, rng);
  return {
    ok: true,
    note: `하루 보리를 거뒀다 — ${formatBarley(BARLEY.field)} (가진 보리 ${j.barley}되). ${j.day}일째, ${weatherName(save)}.${healed.length ? ` ${healed.join('. ')}.` : ''}`,
  };
}

/**
 * 도리깨 탈곡(잉가네 마당 — 원작 ch55): 세 번 내리친다. 바늘이 1~2(살살)면 이삭이 떨어진다 — 보리 2되,
 * 3~4면 낟알째 가루(「그건 방아야」 — 0되), 5~6이면 끈이 끊어져 막대가 돌담 너머로(그날 탈곡 끝). 셋 다 살살이면 +2되. 하루 한 번.
 * 빨래터에서 「살짝」을 익혔으면 바늘이 아래쪽에 조금 더 머문다(ui/flail.ts).
 */
export const FLAIL = { strokes: 3, pay: 2, allBonus: 2, softMax: 2, mealMax: 4 } as const;
export type FlailHit = 'soft' | 'meal' | 'snap';

export function flailJudge(level: number): FlailHit {
  const n = Math.max(1, Math.ceil(level));
  if (n <= FLAIL.softMax) return 'soft';
  if (n <= FLAIL.mealMax) return 'meal';
  return 'snap';
}

export function flailCheck(save: SaveData): Result {
  if (save.journey.flailDay === save.journey.day) return fail('오늘 탈곡은 끝났다 — 막대는 이따 주워 온다');
  return OK;
}

export function flail(save: SaveData, hits: FlailHit[]): Result & { earned?: number } {
  const check = flailCheck(save);
  if (!check.ok) return check;
  const j = save.journey;
  const done: FlailHit[] = [];
  for (const h of hits.slice(0, FLAIL.strokes)) {
    done.push(h);
    if (h === 'snap') break;
  }
  const soft = done.filter((h) => h === 'soft').length;
  const meal = done.filter((h) => h === 'meal').length;
  const snapped = done.includes('snap');
  const earned = soft * FLAIL.pay + (soft === FLAIL.strokes ? FLAIL.allBonus : 0);
  j.flailDay = j.day;
  j.barley += earned;
  log(save, `잉가네 마당 탈곡 — 살살 ${soft}${meal ? `·방아 ${meal}` : ''}${snapped ? '·끈' : ''} (${formatBarley(earned)})`);
  const what = [
    earned ? `${formatBarley(earned)}` : '보리 없음',
    meal ? '「그건 탈곡이 아니라 방아야」' : '',
    snapped ? '끈이 끊어져 막대가 돌담 너머로 — 「…이따 주워 와」' : '',
  ].filter(Boolean);
  return { ok: true, earned, note: what.join(' · ') };
}

/** 타르실 중개인: 돈 10돈 → 보리 1되(n되를 산다). */
export function exchange(save: SaveData, townId: string, n: number): Result {
  if (!facilityOpen(save, townId, 'broker') || !WORLD.towns[townId]?.facilities.includes('broker')) return fail('바꿔 줄 사람이 없다');
  const cost = n * BARLEY.broker;
  const r = pay(save, cost, `중개인 — 보리 ${n}되로 바꿈`);
  if (!r.ok) return r;
  save.journey.barley += n;
  return { ok: true, note: `${formatMoney(cost)}을 ${formatBarley(n)}로 바꿨다 — 「키엔 뒤로 보리값이 올랐습니다」` };
}

/** 이 이야기 전투 칸에서 살 수 있는 용병(굽이의 밤 — 호른 가르) */
export function hireAt(nodeId: string): { id: string; barley: number; name: string } | null {
  const n = WORLD.map.nodes[nodeId];
  const h = n?.story ? GAME_DATA.encounters[n.story]?.hire : undefined;
  return n?.hire && h ? { id: h.id, barley: h.barley, name: h.guest.name } : null;
}

/** 용병을 산다(보리). 이미 샀으면 그대로. */
export function hire(save: SaveData, nodeId: string): Result {
  const h = hireAt(nodeId);
  if (!h) return fail('여기서는 살 사람이 없다');
  const j = save.journey;
  if (j.hired.includes(h.id)) return { ok: true, note: `${josa(h.name, '은')} 이미 계약서에 서명했다` };
  if (j.barley < h.barley) return fail(`보리가 모자라다 (${formatBarley(h.barley)} 필요)`);
  j.barley -= h.barley;
  j.hired.push(h.id);
  log(save, `${josa(h.name, '과')} 열셋을 샀다 — ${formatBarley(h.barley)}`);
  return { ok: true, note: `${josa(h.name, '이')} 함께 굽이를 지킨다 — ${formatBarley(h.barley)}` };
}

// ───────── 로엔 북부 — 장날 좌판 · 자릿값 · 곡물청 창고 ─────────

/**
 * 장날 좌판(장터 마을 — 원작 ch64 「돈벌이」 표): 동료를 셋까지 앉혀 하루 번다. 동료마다 벌이와 사고가 다르다.
 * 니카는 앉지 않고 셈을 맡는다(일행에 있으면 벌이 전체 +1할). 하루가 지나고 걸음이 다시 찬다. 자릿값은 벌이에서 먼저 뗀다.
 */
export const STALL = {
  max: 3,
  nikaBonus: 0.1,
  stalls: {
    kelly: { name: '대리 줄서기', money: 20, mishap: { chance: 0.2, money: 6, note: '「본인입니까」 「…아니. 대신 섰어」 — 맨 뒤로(바스 영감이 한 푼 더)' } },
    bart: { name: '저울 한 푼', money: 12 },
    obel: { name: '대서', money: 15 },
    rin: { name: '두레박 인사법', money: 8, food: 1 },
    gosh: { name: '짐승 보기', money: 6, food: 2, mishap: { chance: 0.2, money: 6, food: 3, note: '배 부푼 염소가 하루 따라왔다 — 달걀이 하나 더' } },
    yuan: { name: '쥐를 쫓는 바람', money: 18, mishap: { chance: 0.3, money: 0, note: '오자 — 쥐가 옆 가게로 갔다. 옆 가게가 손님을 받았다' } },
  } as Record<string, { name: string; money: number; food?: number; mishap?: { chance: number; money: number; food?: number; note: string } }>,
} as const;

/** 좌판에 앉을 수 있는 동료(합류 · 멀리 있지 않음 · 좌판이 있는 동료) */
export function stallMembers(save: SaveData): string[] {
  return joinedIds(save).filter((id) => STALL.stalls[id] && !isAway(save, id));
}

export function stallCheck(save: SaveData, townId: string): Result {
  if (!WORLD.towns[townId]?.facilities.includes('stall')) return fail('여기에는 장이 서지 않는다');
  if (save.journey.stallDay === save.journey.day) return fail('오늘 장은 파했다 — 좌판은 내일 다시 편다');
  return OK;
}

export function stall(save: SaveData, townId: string, members: string[], rng: Rng): Result & { earned?: number; expelled?: boolean } {
  const check = stallCheck(save, townId);
  if (!check.ok) return check;
  const seated = [...new Set(members)].filter((id) => stallMembers(save).includes(id)).slice(0, STALL.max);
  if (!seated.length) return fail('좌판에 앉을 동료를 고른다(셋까지)');
  const j = save.journey;
  let money = 0;
  let food = 0;
  const lines: string[] = [];
  for (const id of seated) {
    const s = STALL.stalls[id];
    const name = GAME_DATA.characters[id].name;
    if (s.mishap && rng() < s.mishap.chance) {
      money += s.mishap.money;
      food += s.mishap.food ?? 0;
      lines.push(`${name} ${s.name} — ${s.mishap.note}`);
    } else {
      money += s.money;
      food += s.food ?? 0;
      lines.push(`${name} ${s.name} ${formatMoney(s.money)}${s.food ? ` · 식량 +${s.food}` : ''}`);
    }
  }
  if (isJoined(save, 'nika') && !isAway(save, 'nika')) {
    const bonus = Math.round(money * STALL.nikaBonus);
    if (bonus) {
      money += bonus;
      lines.push(`니카의 셈 +${formatMoney(bonus)}`);
    }
  }
  j.stallDay = j.day;
  j.money += money;
  j.food += food;
  log(save, `장날 좌판 — ${seated.map((id) => GAME_DATA.characters[id].name).join(' · ')}`, money);
  const fee = nightFee(save, townId);
  if (fee && !canPay(save, townId, fee)) {
    const r = expel(save, townId, rng, `벌이 ${formatMoney(money)}로는 자릿값 ${formatMoney(fee)}이 모자라다`);
    return { ...r, earned: money, note: `${lines.join(' · ')} — ${r.note}` };
  }
  if (fee) payIn(save, townId, fee, `${WORLD.towns[townId].name} 자릿값`);
  const healed = newDay(save, rng);
  return {
    ok: true,
    earned: money,
    note: `${lines.join(' · ')} — 하루 벌이 ${formatMoney(money)}${fee ? `(자릿값 ${formatMoney(fee)}을 냈다)` : ''}. ${j.day}일째, ${weatherName(save)}.${healed.length ? ` ${healed.join('. ')}.` : ''}`,
  };
}

/** 쫓겨날 때 옮겨지는 곳(장터 → 장터 남쪽 둑) */
export const EXPEL_TO: Record<string, string> = { market: 'levee_camp' };

/**
 * 장터 감고가 칼 찬 사람들을 내보낸다(원작 ch64): 가진 돈을 모두 내고(잔액 0) 밤에 마을 밖 둑으로 옮겨진다 — 하루.
 * 장터 마을은 다시 들어갈 수 없다(unlock expelled). 대사 `expel.<마을>`.
 */
export function expel(save: SaveData, townId: string, rng: Rng, why: string): Result & { expelled: true } {
  const j = save.journey;
  const paid = j.money;
  if (paid) log(save, `${WORLD.towns[townId].name} — 감고에게 가진 돈을 다 냈다`, -paid);
  j.money = 0;
  if (!j.unlocks.includes('expelled')) j.unlocks.push('expelled');
  j.node = EXPEL_TO[townId] ?? j.node;
  const healed = newDay(save, rng, false);
  refreshForecast(save, rng);
  return {
    ok: true,
    expelled: true,
    note: `${why} — 장터 감고가 내보냈다${paid ? `(가진 ${formatMoney(paid)}을 다 냈다)` : ''}. 「다음 장날에도 오지 마시오」 — ${josa(node(j.node).name, '으로')}. ${j.day}일째.${healed.length ? ` ${healed.join('. ')}.` : ''}`,
  };
}

/** 곡물청 창고: 남은 보리를 돈으로 사 준다(1되에 5돈 — 곡물청 값표). n 되(없으면 전부) */
export const GRANARY = { rate: 5 } as const;
export function sellBarley(save: SaveData, townId: string, n?: number): Result {
  if (!WORLD.towns[townId]?.facilities.includes('granary')) return fail('보리를 사 줄 곳이 없다');
  const j = save.journey;
  const amount = Math.min(j.barley, n ?? j.barley);
  if (amount <= 0) return fail('팔 보리가 없다');
  j.barley -= amount;
  const money = amount * GRANARY.rate;
  j.money += money;
  log(save, `곡물청 창고 — 보리 ${amount}되`, money);
  return { ok: true, note: `보리 ${amount}되를 ${formatMoney(money)}에 팔았다 — 「곡물청 값표대로요」 (남은 보리 ${j.barley}되)` };
}

// ───────── 광장 — 마을 사람과 동료 기술(설계서 20.7) ─────────

/** 켈리가 힘 겨루기에 지면 HP −15%, 린이 인사하면 오벨의 값 −3할 */
export const SQUARE = { strengthLoss: 0.15, greetDiscount: 0.3 } as const;
export type FolkWay = 'contract' | 'odds' | 'strength' | 'greet';
export const FOLK_WAYS: Record<FolkWay, { member: string; name: string }> = {
  contract: { member: 'obel', name: '계약' },
  odds: { member: 'nika', name: '확률 보기' },
  strength: { member: 'kelly', name: '힘 겨루기' },
  greet: { member: 'rin', name: '인사' },
};

const folkKey = (townId: string, folkId: string) => `${townId}.${folkId}`;
const ready = (save: SaveData, id: string) => isJoined(save, id) && !isAway(save, id);

export function folkOf(townId: string, folkId: string): FolkDef | undefined {
  return WORLD.towns[townId]?.folk?.find((f) => f.id === folkId);
}

/** 오벨의 계약 값(린이 인사한 사람은 3할 싸다) */
export function folkPrice(save: SaveData, townId: string, folk: FolkDef): number {
  const greeted = save.journey.folk.greeted.includes(folkKey(townId, folk.id));
  return Math.max(1, Math.round(folk.price * (greeted ? 1 - SQUARE.greetDiscount : 1)));
}

/** 이 사람이 지금 어떤가: 물건을 이미 받았다 · 오늘 퇴짜 · 상대해 준다 */
export function folkState(save: SaveData, townId: string, folkId: string): 'got' | 'refused' | 'open' {
  const key = folkKey(townId, folkId);
  if (save.journey.folk.got.includes(key)) return 'got';
  return save.journey.folk.refused[key] === save.journey.day ? 'refused' : 'open';
}

/** 이 방법을 지금 쓸 수 있는가(그 동료가 곁에 있고, 사람이 상대해 주고, 인사는 한 번만) */
export function folkWayCheck(save: SaveData, townId: string, folkId: string, way: FolkWay): Result {
  const folk = folkOf(townId, folkId);
  if (!folk) return fail('그런 사람은 없다');
  const who = FOLK_WAYS[way].member;
  if (!ready(save, who)) return fail(`${GAME_DATA.characters[who].name}${isJoined(save, who) ? '가 곁에 없다' : ''}`);
  const state = folkState(save, townId, folkId);
  if (way === 'greet') return save.journey.folk.greeted.includes(folkKey(townId, folkId)) ? fail('이미 인사했다') : OK;
  if (state === 'got') return fail('이미 물건을 받았다');
  if (state === 'refused') return fail('오늘은 더 상대해 주지 않는다 — 내일 다시');
  if (way === 'contract' && !canPay(save, townId, folkPrice(save, townId, folk))) return fail(barleyTown(townId) ? '보리가 모자라다' : '돈이 모자라다');
  return OK;
}

const itemList = (items: Record<string, number>) =>
  Object.entries(items)
    .map(([id, n]) => `${GAME_DATA.items[id]?.name ?? id}${n > 1 ? ` ${n}` : ''}`)
    .join(' · ');

/** 마을 사람에게 동료의 방법을 쓴다. 받으면 got, 인사면 hint. */
export function approachFolk(save: SaveData, townId: string, folkId: string, way: FolkWay, rng: Rng): Result & { got?: boolean; hint?: string } {
  const check = folkWayCheck(save, townId, folkId, way);
  if (!check.ok) return check;
  const folk = folkOf(townId, folkId)!;
  const j = save.journey;
  const key = folkKey(townId, folkId);
  const give = (how: string) => {
    addItems(save, folk.items);
    j.folk.got.push(key);
    log(save, `광장 — ${folk.name}에게서 ${itemList(folk.items)}(${how})`);
    return { ok: true, got: true, note: `${folk.name}에게서 ${josa(itemList(folk.items), '을')} 받았다 — ${how}` };
  };
  switch (way) {
    case 'contract': {
      const price = folkPrice(save, townId, folk);
      payIn(save, townId, price, `광장 계약 — ${folk.name}`);
      return give(`오벨의 계약(${formatPrice(townId, price)})`);
    }
    case 'odds': {
      // 확률 숫자는 니카가 출전해 있을 때만(광장에 함께 온 니카는 셈을 말하지 않고 해 본다)
      const odds = inFront(save, 'nika') ? halPun(folk.odds) : '';
      if (rng() < folk.odds) return give(odds ? `니카가 ${josa(odds, '을')} 맞혔다` : '니카의 셈이 맞았다');
      j.folk.refused[key] = j.day;
      return { ok: true, note: `${odds ? `니카의 ${odds}` : '니카의 셈'} — 빗나갔다. ${josa(folk.name, '은')} 오늘은 더 상대해 주지 않는다` };
    }
    case 'strength': {
      const lv = save.members.kelly.level;
      if (lv >= folk.strength) return give(`켈리가 힘 겨루기에서 이겼다(Lv${lv} — ${folk.strength} 넘게)`);
      const max = maxHpOf(save, 'kelly');
      save.members.kelly.hp = Math.max(1, hpOf(save, 'kelly') - Math.round(max * SQUARE.strengthLoss));
      j.folk.refused[key] = j.day;
      return { ok: true, note: `힘 겨루기에서 졌다(켈리 Lv${lv} — Lv${folk.strength}이 필요) · 켈리 HP −${Math.round(SQUARE.strengthLoss * 100)}%. 내일 다시` };
    }
    case 'greet':
      j.folk.greeted.push(key);
      return { ok: true, hint: folk.hint, note: `린이 인사했다 — 「${folk.hint}」 · 오벨의 계약 값 ${Math.round(SQUARE.greetDiscount * 10)}할 깎임` };
  }
}

/** 고슈의 냄새: 마을마다 숨은 물건 하나(고슈가 곁에 있을 때, 한 번만) */
export function sniffCheck(save: SaveData, townId: string): Result {
  const hidden = WORLD.towns[townId]?.hidden;
  if (!hidden) return fail('냄새 날 것이 없다');
  if (!ready(save, 'gosh')) return fail(isJoined(save, 'gosh') ? '고슈가 곁에 없다' : '고슈');
  if (save.journey.folk.sniffed.includes(townId)) return fail('이미 찾았다');
  return OK;
}

export function sniff(save: SaveData, townId: string): Result {
  const check = sniffCheck(save, townId);
  if (!check.ok) return check;
  const hidden = WORLD.towns[townId].hidden!;
  addItems(save, hidden.items);
  save.journey.folk.sniffed.push(townId);
  log(save, `광장 — 고슈가 ${itemList(hidden.items)}을 찾았다`);
  return { ok: true, note: `고슈: 「…냄새.」 — ${hidden.note}. ${josa(itemList(hidden.items), '을')} 찾았다` };
}

// ───────── 의뢰 ─────────

export function questsOfTown(townId: string, save?: SaveData): string[] {
  return Object.entries(WORLD.quests)
    .filter(([, q]) => q.town === townId && (!save || !q.joined || isJoined(save, q.joined)))
    .map(([id]) => id);
}

/** 상점에 보이는 물건: 만나지 않은 동료의 보급품(예물·빈 계약지 등)과 재료(조가비)는 보이지 않는다. */
export function itemVisible(save: SaveData, itemId: string): boolean {
  const def = GAME_DATA.items[itemId];
  const owner = def?.supply?.member ?? def?.battle?.user ?? def?.joined;
  return !owner || isJoined(save, owner);
}

/** 제조법 목록(조합대): 만드는 동료가 합류했고, 함께 있어야 할 동료(joined)도 합류했을 때 */
export function recipesShown(save: SaveData): string[] {
  return Object.entries(WORLD.recipes)
    .filter(([, r]) => isJoined(save, r.by) && (!r.joined || isJoined(save, r.joined)))
    .map(([id]) => id);
}

/** 가방의 「제조」 — 길 어디서나(만드는 동료가 함께 있을 때). 조합대에서만 만드는 것(station)은 빠진다. */
export function bagRecipes(save: SaveData): string[] {
  return recipesShown(save).filter((id) => !WORLD.recipes[id].station && crafterHere(save, WORLD.recipes[id].by));
}

export function acceptQuest(save: SaveData, id: string): Result {
  const j = save.journey;
  const need = WORLD.quests[id].joined;
  if (need && !isJoined(save, need)) return fail('아직 받을 수 없는 의뢰다');
  if (j.done.includes(id)) return fail('이미 끝낸 의뢰다');
  if (j.quests[id]) return fail('이미 받은 의뢰다');
  if (Object.keys(j.quests).length >= ECONOMY.maxQuests) return fail(`의뢰는 ${ECONOMY.maxQuests}개까지 받는다`);
  j.quests[id] = { status: 'active' };
  log(save, `의뢰 받음: ${WORLD.quests[id].name}`);
  return OK;
}

/** 이 노드에서 싸울 수 있는 진행 중 의뢰 */
export function questAt(save: SaveData, nodeId: string): string | null {
  return (
    Object.entries(save.journey.quests).find(
      ([id, q]) => q.status === 'active' && WORLD.quests[id].node === nodeId && WORLD.quests[id].encounter,
    )?.[0] ?? null
  );
}

/** 이 노드에서 할 수 있는 교섭 의뢰(전투 없음) */
export function talkAt(save: SaveData, nodeId: string): string | null {
  return (
    Object.entries(save.journey.quests).find(
      ([id, q]) => q.status === 'active' && WORLD.quests[id].type === 'talk' && WORLD.quests[id].node === nodeId,
    )?.[0] ?? null
  );
}

/** 교섭: 필요한 동료가 출전해 있으면 그 자리에서 끝난다(보고 대기). */
export function talk(save: SaveData, id: string): Result {
  const q = WORLD.quests[id];
  const st = save.journey.quests[id];
  if (!st || st.status !== 'active') return fail('진행 중인 교섭이 없다');
  if (q.needs && !inFront(save, q.needs)) return fail(`${josa(GAME_DATA.characters[q.needs].name, '이')} 출전해 있어야 말을 건다`);
  st.status = 'ready';
  log(save, `교섭: ${q.name}`);
  return { ok: true, note: `교섭을 마쳤다 — ${WORLD.towns[q.town].name} 의뢰소에 보고하자` };
}

/** 보고할 수 있는가(전투 의뢰는 끝냈는지, 납품은 물건이 있는지) */
export function canTurnIn(save: SaveData, id: string): Result {
  const q = WORLD.quests[id];
  const st = save.journey.quests[id];
  if (!st) return fail('받지 않은 의뢰');
  if (q.type === 'deliver') {
    for (const [item, n] of Object.entries(q.items ?? {})) {
      if ((save.journey.items[item] ?? 0) < n) return fail(`${GAME_DATA.items[item].name} ${n}개가 필요하다`);
    }
    return OK;
  }
  return st.status === 'active' ? fail('아직 끝내지 않았다') : OK;
}

/** 보고: 보수를 받는다. 오벨이 출전 중이면 돈 +20%, 회유 의뢰를 죽여서 끝냈으면 절반. */
export function turnIn(save: SaveData, id: string): Result {
  const check = canTurnIn(save, id);
  if (!check.ok) return check;
  const q = WORLD.quests[id];
  const j = save.journey;
  if (q.type === 'deliver') for (const [item, n] of Object.entries(q.items ?? {})) j.items[item] -= n;
  const half = j.quests[id].status === 'half';
  const obel = inFront(save, 'obel');
  const money = Math.round((q.reward.money ?? 0) * (half ? 0.5 : 1) * (obel ? 1 + ECONOMY.obelBonus : 1));
  earn(save, money, `의뢰 보수: ${q.name}${half ? ' (절반)' : ''}${obel ? ' (오벨 +20%)' : ''}`);
  // 보리 보수(할름): 오벨이 조항을 읽어도 산은 정한 만큼만 준다.
  const barley = Math.round((q.reward.barley ?? 0) * (half ? 0.5 : 1));
  if (barley) {
    j.barley += barley;
    log(save, `의뢰 보수: ${q.name} — ${formatBarley(barley)}`);
  }
  if (q.reward.food) j.food += q.reward.food;
  addItems(save, q.reward.items);
  delete j.quests[id];
  j.done.push(id);
  const paid = [money ? `보수 ${formatMoney(money)}` : '', barley ? `보수 ${formatBarley(barley)}` : '', q.reward.food ? `식량 ${q.reward.food}` : ''].filter(Boolean);
  return { ok: true, note: `${paid.join(' · ') || '보수 없음'}${obel && money ? ' — 오벨이 조항을 읽어 20% 더 받았다' : ''}` };
}

// ───────── 도박장 ─────────

/** 주사위 셋의 합: 높음 = 11~18, 낮음 = 3~10. 셋이 같으면(트리플) 집이 먹는다. 맞히면 판돈의 2배. */
export function gambleOdds(): number {
  return 105 / 216;
}

export function gamble(
  save: SaveData,
  bet: number,
  guess: 'high' | 'low',
  rng: Rng,
): Result & { dice?: [number, number, number]; win?: boolean } {
  const j = save.journey;
  if (j.gambleDay !== j.day) {
    j.gambleDay = j.day;
    j.gamblePlays = 0;
  }
  if (j.gamblePlays >= ECONOMY.gamblePlays) return fail('오늘은 더 못 한다 — 하루에 세 판');
  const r = pay(save, bet, `도박 판돈 (${guess === 'high' ? '높음' : '낮음'})`);
  if (!r.ok) return r;
  j.gamblePlays += 1;
  const dice = [0, 0, 0].map(() => 1 + Math.floor(rng() * 6)) as [number, number, number];
  const sum = dice[0] + dice[1] + dice[2];
  const triple = dice[0] === dice[1] && dice[1] === dice[2];
  const win = !triple && (guess === 'high' ? sum >= 11 : sum <= 10);
  if (win) {
    earn(save, bet * 2, '도박 딴 돈');
    // 니카의 판 경험: 니카가 함께 있을 때 이긴 판만 센다.
    if (isJoined(save, 'nika')) j.gambleWins += 1;
  }
  return { ok: true, dice, win, note: triple ? '트리플 — 집이 먹었다' : undefined };
}

// ───────── 지도 ─────────

export function node(id: string): MapNode {
  return WORLD.map.nodes[id];
}

/** 갈 수 있는 이웃(장·지나온 곳·먼저 이길 전투로 막힌 칸은 뺀다). 이야기 전투를 이기지 못한 칸에서는 왔던 길로만 물러난다. */
export function neighbors(save: SaveData): string[] {
  const j = save.journey;
  const here = node(j.node);
  if (here.story && !j.cleared.includes(j.node)) return [j.prevNode].filter((n) => n !== j.node);
  return here.links.filter((id) => nodeOpen(save, id));
}

/**
 * 고슈의 코: 출전해 있으면 이웃 길에 무엇이 기다리는지 미리 맡는다(습격이 기습이 아니다 — 회유 · 피하기).
 * 비 오는 날은 멀리 있는 것을 맡지 못한다(원작 ch81 「비가 냄새를 먹었어」) — 출전해 있어도 기습을 받는다.
 */
export function goshScents(save: SaveData): boolean {
  return inFront(save, 'gosh') && save.journey.weather !== 'rain';
}

/** 고슈가 출전해 있는데 비 때문에 냄새를 못 맡는 날 */
export function rainMasksScent(save: SaveData): boolean {
  return inFront(save, 'gosh') && save.journey.weather === 'rain';
}

/**
 * 이야기가 일행을 옮긴다(이야기 효과 travel — 여울 건너편을 이기면 피란민과 함께 실베인 마을로, 하루).
 * 지도가 열릴 때 뒷이야기·막간·장 카드를 본 뒤 한 번 부른다. 그 뒤 장의 칸에 이미 닿은(걸어간) 저장본은 옮기지 않는다.
 */
export function storyTravel(save: SaveData, rng: Rng): { to: string; note: string } | null {
  const j = save.journey;
  for (const [id, n] of Object.entries(WORLD.map.nodes)) {
    const t = n.onWin?.travel;
    const key = `event.travel.${id}`;
    if (!t || !j.cleared.includes(id) || j.seen.includes(key)) continue;
    j.seen.push(key);
    const from = n.chapter ?? 0;
    const ahead = Object.entries(WORLD.map.nodes).some(
      ([other, m]) => (m.chapter ?? 0) > from && (j.cleared.includes(other) || j.seen.includes(`arrive.${other}`)),
    );
    if (ahead || j.node === t.node) continue;
    const dest = node(t.node);
    j.node = t.node;
    // 옮겨 간 곳이 이야기 전투면 물러날 곳은 떠나온 칸(구덩이 → 뿌리 밑)
    j.prevNode = dest.story && !j.cleared.includes(t.node) ? id : t.node;
    if (dest.type === 'town' || dest.type === 'camp') j.lastTown = t.node;
    for (let d = 0; d < (t.days ?? 1); d++) newDay(save, rng, false);
    j.forecast = {};
    const how = t.note ?? `${dest.name}까지 갔다`;
    log(save, `${how} — ${dest.name}`);
    const days = t.days ?? 1;
    return { to: t.node, note: `${how} — ${dest.name}${days ? ` (${days === 1 ? '하루' : `${days}일`}가 지났다)` : ''}` };
  }
  return null;
}

/**
 * 전멸하면 깨어날 곳(마지막 마을이 봉쇄로 막혔을 때): 지금 장의 열린 야영지 가운데 데이터 순서로 첫째(10장 — 바위 밑).
 * 그것도 없으면 지금 칸.
 */
export function wakeNode(save: SaveData): string {
  const j = save.journey;
  const camp = Object.entries(WORLD.map.nodes).find(([id, n]) => n.type === 'camp' && (n.chapter ?? 0) === j.chapter && nodeOpen(save, id));
  return camp?.[0] ?? j.node;
}

/** 추적대가 산 밖 길을 도는 중인가(북쪽 망루를 이긴 뒤 · 그렌의 통행 허가 전) */
export function pursuitActive(save: SaveData): boolean {
  return save.journey.pursuitDay > 0 && !save.journey.unlocks.includes('passage');
}

/** 추적대 순찰 때문에 순찰 길의 습격이 더해지는 몫(북쪽 망루를 이긴 날부터 하루 +6%, 최대 +30%) */
export function pursuitBonus(save: SaveData): number {
  if (!pursuitActive(save)) return 0;
  return Math.min(PURSUIT.max, PURSUIT.perDay * Math.max(0, save.journey.day - save.journey.pursuitDay));
}

/** 이웃 노드의 습격을 미리 정해 둔다(고슈가 출전 중이면 냄새로 보인다). 추적대 순찰 길은 날이 갈수록 잦고, 절반은 추적대다. 숲이 성나 있으면 더 잦고, 그 몫은 짐승이다. */
export function refreshForecast(save: SaveData, rng: Rng): void {
  const j = save.journey;
  const rate = WORLD.map.encounterRate * (favorStage(j.favor) >= 1 ? 1 - ECONOMY.favorEncounterCut : 1);
  const wrath = wrathBonus(save);
  const chase = pursuitActive(save);
  j.forecast = {};
  for (const id of node(j.node).links) {
    const n = node(id);
    const wild = n.wild;
    if (!wild?.length || !nodeOpen(save, id)) continue;
    const patrol = chase && !!n.pursuit;
    const hunted = !!n.bounty && bountyActive(save);
    const wanted = wantedRate(save, n);
    const calm = rate + (patrol ? pursuitBonus(save) : 0) + (hunted ? BOUNTY.rate : 0) + wanted;
    const roll = rng();
    if (roll >= calm + wrath) {
      j.forecast[id] = null;
      continue;
    }
    const beasts = roll >= calm ? wild.filter(beastPack) : [];
    if (beasts.length) {
      j.forecast[id] = beasts[Math.floor(rng() * beasts.length)];
      continue;
    }
    if (hunted && rng() < BOUNTY.share) {
      j.forecast[id] = BOUNTY.encounter;
      continue;
    }
    if (wanted > 0 && rng() < wantedShare(save, n)) {
      j.forecast[id] = n.wanted!;
      continue;
    }
    j.forecast[id] = patrol && rng() < PURSUIT.share ? PURSUIT.encounter : wild[Math.floor(rng() * wild.length)];
  }
  // 피란 행렬: 사람이 많아 짐승은 덜 다가온다
  if (refugeesActive(save)) {
    for (const [id, enc] of Object.entries(j.forecast)) if (enc && beastPack(enc) && rng() < REFUGEES.beastCut) j.forecast[id] = null;
  }
}

/** 현상금이 붙었는가(「두 방」 뒤 — 막간 값표) */
export function bountyActive(save: SaveData): boolean {
  return save.journey.unlocks.includes('bounty');
}

/** 수배 길이 더하는 습격 몫: 수배 칸이면 WANTED.rate, 19장 길은 곡식 자루를 싣고 갔으면 +SACKS.keptRate */
export function wantedRate(save: SaveData, n: MapNode): number {
  if (!n.wanted) return 0;
  const kept = n.chapter === SACKS.chapter && save.journey.unlocks.includes(SACKS.kept);
  return WANTED.rate + (kept ? SACKS.keptRate : 0);
}

/** 수배 길 습격 가운데 자플랜 수색조 몫: 19장 길은 곡식 자루를 돌려줬으면 절반(바닷가 마을이 숨겨 준다) */
export function wantedShare(save: SaveData, n: MapNode): number {
  const returned = n.chapter === SACKS.chapter && save.journey.unlocks.includes(SACKS.returned);
  return WANTED.share * (returned ? SACKS.returnedCut : 1);
}

/** 곡식 자루를 아직 고르지 않았다(통과로 짐칸을 이긴 뒤 — 지도가 묻는다) */
export function sacksPending(save: SaveData): boolean {
  const u = save.journey.unlocks;
  return u.includes(SACKS.pending) && !u.includes(SACKS.returned) && !u.includes(SACKS.kept);
}

/** 곡식 자루를 돌려주거나(give) 싣고 간다. 한 번만 고른다. */
export function chooseSacks(save: SaveData, give: boolean): Result {
  if (!sacksPending(save)) return fail('고를 자루가 없다');
  const j = save.journey;
  j.unlocks = j.unlocks.filter((k) => k !== SACKS.pending);
  if (give) {
    j.unlocks.push(SACKS.returned);
    log(save, '징발 곡식 자루를 주인들에게 돌려주었다');
    return {
      ok: true,
      note: `「이건 내 자루요. 기운 데가 내 손이오.」 — 바닷가 마을이 일행을 숨겨 준다: 상점 ${Math.round(SACKS.discount * 10)}할 싸고 식량 값이 제값, 19장 길의 수배 습격 절반`,
    };
  }
  j.unlocks.push(SACKS.kept);
  j.food += SACKS.food;
  earn(save, SACKS.money, '징발 곡식을 팔았다');
  return {
    ok: true,
    note: `식량 +${SACKS.food} · ${formatMoney(SACKS.money)} — 「쏘지 마라! 군량이다! 장부에서 빠진다!」 경비대가 쫓는다: 19장 길의 수배 습격 ${sacksKeptText(save)}`,
  };
}

/** 싣고 간 곡식 자루의 값 — 수배 습격이 느는 만큼(확률 숫자는 니카가 출전해 있을 때만) */
export function sacksKeptText(save: SaveData): string {
  return inFront(save, 'nika') ? `+${Math.round(SACKS.keptRate * 10)}할` : '늘어난다';
}

/** 아르베인 관문 통행세: 닭을 모두 낸다. 닭이 없으면 식량, 그것도 없으면 돈, 그것도 없으면 그냥 간다. 알릴 글을 돌려준다. */
export function payToll(save: SaveData): string {
  const j = save.journey;
  const hens = j.hens ?? 0;
  if (hens > 0) {
    j.hens = 0;
    log(save, `아르베인 관문 통행세 — 닭 ${hens}`);
    return `통행세 — 「그럼 닭 모이나 주고 가」: 니카가 닭 ${hens}마리를 할머니의 닭 무리에 넣었다(닭 금고의 끝 — 「…이자는 그동안 솥에 다 들어갔어요」)`;
  }
  if (j.food >= TOLL.food) {
    j.food -= TOLL.food;
    log(save, `아르베인 관문 통행세 — 식량 ${TOLL.food}`);
    return `통행세 — 「세 내」: 닭이 없어 식량 ${TOLL.food}을 냈다`;
  }
  if (j.money >= TOLL.money) {
    j.money -= TOLL.money;
    log(save, '아르베인 관문 통행세', -TOLL.money);
    return `통행세 — 「세 내」: 닭도 식량도 없어 ${josa(formatMoney(TOLL.money), '을')} 냈다`;
  }
  return '통행세 — 주머니엔 주사위뿐이다. 「됐어. 그냥 가」';
}

/** 짐승만 나오는 싸움인가 */
export function beastPack(encounterId: string): boolean {
  const ids = GAME_DATA.encounters[encounterId]?.enemies ?? [];
  return ids.length > 0 && ids.every((id) => GAME_DATA.enemies[id]?.kind === 'beast');
}

/** 숲의 분노가 더하는 습격 몫(분노 단계 × 1할) */
export function wrathBonus(save: SaveData): number {
  return wrathStage(save.journey.favor) * FOREST.rate;
}

/** 이 싸움에서 짐승을 쓰러뜨리면 사냥으로 치는가: 고슈가 일행에 있고(멀리 있지 않고), 짐승만 나온 야생 습격·의뢰(이야기 전투는 아니다) */
export function huntCounts(save: SaveData, encounterId: string, story?: string): boolean {
  return !story && isJoined(save, 'gosh') && !isAway(save, 'gosh') && beastPack(encounterId);
}

/** 숲의 호의가 before 에서 지금 값으로 바뀐 뒤의 소식. 숲의 손님 단계 아래로 내려가면 고슈의 장착에서도 뺀다. */
export function favorNotes(save: SaveData, before: number): string[] {
  const after = save.journey.favor;
  const [s0, s1] = [favorStage(before), favorStage(after)];
  const [w0, w1] = [wrathStage(before), wrathStage(after)];
  const notes: string[] = [];
  if (s1 > s0) notes.push(`숲의 호의가 ${s1}단계가 되었다`);
  if (s1 < s0) notes.push(s1 ? `숲의 호의가 ${s1}단계로 내려갔다` : '숲의 호의가 다했다');
  if (w1 > w0) notes.push(`숲이 성났다 — 분노 ${w1}단계(습격 +${w1}할)`);
  if (w1 < w0) notes.push(w1 ? `숲의 분노가 가라앉았다 — 분노 ${w1}단계` : '숲의 분노가 풀렸다');
  if (s0 >= GUEST_FAVOR_STAGE && s1 < GUEST_FAVOR_STAGE && isJoined(save, 'gosh')) {
    refreshEquipped(save, 'gosh');
    notes.push(`숲의 손님이 오지 않는다 — 호의 ${GUEST_FAVOR_STAGE}단계부터`);
  }
  return notes;
}

/** 산안개의 길잡이: 출전한 고슈(냄새로 길을 읽는다) → 유안(부적 종이 1장 — 바람의 길잡이) → 없음 */
export function fogGuide(save: SaveData): 'gosh' | 'yuan' | null {
  if (inFront(save, 'gosh')) return 'gosh';
  if (isJoined(save, 'yuan') && !isAway(save, 'yuan') && resourceOf(save, 'yuan', 'paper') >= FOG.paper) return 'yuan';
  return null;
}

export type Arrival =
  | { kind: 'town'; town: string }
  | { kind: 'story'; encounter: string }
  | { kind: 'quest'; quest: string; encounter: string }
  | { kind: 'wild'; encounter: string; ambush: boolean }
  | { kind: 'quiet' };

/** 마을과 마을 안 칸(뒷골목·부두 등) 사이는 걸음·식량이 들지 않는다. */
export function isLocalMove(from: string, to: string): boolean {
  const a = node(from);
  const b = node(to);
  const inside = (n: MapNode) => !!n.inTown || n.type === 'town';
  return inside(a) && inside(b) && (!!a.inTown || !!b.inTown);
}

/**
 * 한 칸 이동: 식량 1, 걸음 1. 식량이 없으면 굶주린 채 간다. 마을 안 이동은 공짜다.
 * 하루 걸음을 다 쓰면 강행군 한 칸(전원 피로 +1)까지만, 그다음은 야영·여관에서 쉬어야 걷는다.
 */
export function moveTo(
  save: SaveData,
  to: string,
  rng: Rng,
): Result & { arrival?: Arrival; forced?: boolean; local?: boolean; lost?: boolean } {
  const j = save.journey;
  if (!neighbors(save).includes(to)) return fail('바로 갈 수 없는 곳이다');
  const local = isLocalMove(j.node, to);
  const left = stepsLeft(save);
  if (!local && !left.normal && !left.forced) return fail('지쳐서 더 걸을 수 없다 — 야영하거나 여관에서 하루 쉬어야 한다');
  const forced = !local && !left.normal;
  if (forced) {
    for (const id of Object.keys(save.members)) save.members[id].fatigue = Math.min(BODY.maxFatigue, save.members[id].fatigue + 1);
    log(save, '강행군 — 전원 피로 +1');
  }
  if (!local) {
    j.steps += 1;
    // 한 칸 걸었다 — 동료마다 다시 한 번 제조할 수 있다
    j.crafted = [];
    // 호송 의뢰(세 끼): 수송대가 끼니를 댄다
    if (convoyActive(save)) {
      /* 식량이 들지 않는다 */
    } else if (j.food > 0) j.food -= 1;
    else log(save, '식량이 없다 — 굶주린 채 걷는다');
  }
  // 산안개: 길잡이 없이 들어가면 절반은 길을 잃고 떠난 칸으로 돌아온다(걸음·식량은 든다).
  let fogNote: string | undefined;
  if (!local && node(to).fog) {
    const guide = fogGuide(save);
    if (guide === 'yuan') {
      save.members.yuan.resources.paper = resourceOf(save, 'yuan', 'paper') - FOG.paper;
      log(save, `산안개 — 유안의 바람의 길잡이(부적 종이 -${FOG.paper})`);
      fogNote = `유안 「「바람의 길잡이」!」 — 바람이 안개를 두 사람 폭으로 갈랐다 (부적 종이 -${FOG.paper})`;
    } else if (guide === 'gosh') {
      fogNote = '고슈가 코를 들었다 — 안개 속에서도 길을 읽는다';
    } else if (rng() < FOG.lost) {
      log(save, `산안개 — 길을 잃었다(${node(to).name})`);
      refreshForecast(save, rng);
      return {
        ok: true,
        forced,
        local,
        lost: true,
        note: `산안개 — 돌담을 따라 걸었는데 산을 한 바퀴 돌아 ${josa(node(j.node).name, '으로')} 되돌아왔다(걸음·식량은 들었다)`,
      };
    }
  }
  const encounter = j.forecast[to] ?? null;
  j.prevNode = j.node;
  j.node = to;
  const n = node(to);
  let arrival: Arrival = { kind: 'quiet' };
  // 전멸하면 실려 갈 곳: 마지막 마을, 마을에 들르기 전이면 마지막 야영지(지나온 프롤로그 칸은 안 된다)
  if (n.type === 'camp' || !nodeOpen(save, j.lastTown)) j.lastTown = to;
  if (n.type === 'town' && n.town) {
    j.lastTown = to;
    arrival = { kind: 'town', town: n.town };
  } else if (n.story && !j.cleared.includes(to)) {
    arrival = { kind: 'story', encounter: n.story };
  } else {
    const quest = questAt(save, to);
    if (quest) arrival = { kind: 'quest', quest, encounter: WORLD.quests[quest].encounter! };
    else if (encounter) arrival = { kind: 'wild', encounter, ambush: !goshScents(save) };
  }
  refreshForecast(save, rng);
  return { ok: true, arrival, forced, local, ...(fogNote ? { note: fogNote } : {}) };
}

/** 이야기 전투에서 물러난다(식량 없이 왔던 곳으로). */
export function retreat(save: SaveData, rng: Rng): void {
  const j = save.journey;
  const back = j.prevNode;
  j.prevNode = j.node;
  j.node = back;
  refreshForecast(save, rng);
}

/**
 * 습격 전 회유(고슈가 출전 중일 때): 무리 전체를 전투 없이 돌려보낸다.
 * 우두머리가 있으면 우두머리, 없으면 가장 어려운 짐승 기준. 먹이를 내밀면(식량 1) +3할.
 */
export function prePacifyChance(save: SaveData, encounterId: string, bait: boolean): number {
  const enemies = GAME_DATA.encounters[encounterId].enemies.map((id) => GAME_DATA.enemies[id]);
  if (!enemies.length || enemies.some((e) => e.kind !== 'beast' || e.noPacify)) return 0;
  const leader = enemies.find((e) => e.leader);
  const pick = leader ? [leader] : enemies;
  const each = pick.map(
    (e) =>
      PACIFY.base -
      (e.hungry ? PACIFY.hungry : 0) -
      (e.leader ? PACIFY.leader : 0) +
      favorStage(save.journey.favor) * PACIFY.perFavor +
      (bait ? PACIFY.bait : 0),
  );
  return Math.min(PACIFY.max, Math.max(PACIFY.min, Math.min(...each)));
}

export function prePacify(
  save: SaveData,
  encounterId: string,
  bait: boolean,
  rng: Rng,
  /** 확률이 5할 미만일 때 길들이기 미니게임의 결과. 주지 않으면 확률대로. */
  tamed?: boolean,
): Result & { success?: boolean; levelUps?: LevelUp[]; exp?: number } {
  if (!goshScents(save)) return fail('고슈가 출전해야 한다');
  const chance = prePacifyChance(save, encounterId, bait);
  if (chance <= 0) return fail('회유할 수 없는 상대다');
  if (bait) {
    if (save.journey.food < 1) return fail('내밀 식량이 없다');
    save.journey.food -= 1;
  }
  save.members.gosh.erosion = Math.min(100, save.members.gosh.erosion + 10);
  const decided = canTame(chance) ? tamed : undefined;
  if (!(decided ?? rng() < chance)) return { ok: true, success: false };
  const enc = GAME_DATA.encounters[encounterId];
  // 돌려보낸 무리는 이 칸의 지역 레벨이었다 — 동료마다 레벨 차에 맞춰 경험치 6할을 받는다.
  const area = nodeLevel(save.journey.node);
  const enemies = enc.enemies.map((defId) => ({
    defId,
    level: enemyLevelFor(enc, GAME_DATA.enemies[defId], area),
    away: 'pacified',
    ko: false,
  }));
  const front = save.formation.slice(0, MAX_FRONT);
  const lines = joinedIds(save).map((id) => ({ id, hp: 1, bench: !front.includes(id) }) as SettlementLine);
  const expBy = memberExp(save, lines, enemies);
  const levelUps = Object.entries(expBy).flatMap(([id, n]) => grantExp(save, [id], n));
  const exp = Math.max(0, ...front.map((id) => expBy[id] ?? 0));
  const before = save.journey.favor;
  save.journey.favor += enc.enemies.length;
  log(save, `회유: ${enc.name} — 전투 없이 돌려보냈다`);
  return { ok: true, success: true, levelUps, exp, note: favorNotes(save, before).join(' · ') || undefined };
}

// ───────── 전투 정산 ─────────

export interface BattleSummary {
  encounter: string;
  outcome: Outcome;
  lines: SettlementLine[];
  /** 적 레벨 그대로의 경험치(레벨 차 보정 전, 이겼을 때만) */
  exp: number;
  enemies: FoughtEnemy[];
  food: number;
  items: Record<string, number>;
  captured: string[];
  backfires: Record<string, number>;
  /** 이 전투에서 부른 요괴들(다음 전투에는 못 부른다) */
  summoned: string[];
  /** 도둑(추심대)에게 빼앗기고 돌려받지 못한 돈 */
  moneyLost?: number;
  /** 훔친 것을 들고 달아난 적이 가져간 식량·물건(이미 food·items에서 빠져 있다 — 알림용) */
  carriedOff?: { food: number; items: string[] };
  /** 켈리가 강화·폭발로 부순 정도(마을 안이면 배상금) */
  wreck?: number;
  /** 동료마다 강화(눈금 술법)를 쓴 횟수(지금은 안 써) */
  gaugeUses?: Record<string, number>;
  /** 동료마다 쓴 부적 종이(유안 — 많이 쓰면 전투 뒤 무언가를 잃는다) */
  paper?: Record<string, number>;
  /** 지키는 수레가 잃은 몫(0~1) — 호송: 1할마다 수레 하나 */
  escortLost?: number;
  /** 잠들지 않는 눈이 일행 전원에게 걸렸다(오자) — 출전 동료 피로 +1 */
  sleepless?: boolean;
}

/** 유안이 크게 쓴 날 잃는 것(원작 — 붓 · 신발 끈 · 삯). 장부 유안 칸에 적힌다. */
export const YUAN_LOSS: Array<{ what: string; paper?: number; fatigue?: number; barley?: number; money?: number; food?: number }> = [
  { what: '붓', paper: 1 },
  { what: '신발 끈', fatigue: 1 },
  { what: '삯 주머니', barley: 2, money: 10 },
  { what: '건빵', food: 1 },
];

/** 유안이 무언가를 잃는다(부적 종이를 많이 쓴 전투 뒤). 잃은 것을 글로 돌려준다. */
function yuanLoses(save: SaveData, rng: Rng): string {
  const j = save.journey;
  const l = YUAN_LOSS[Math.floor(rng() * YUAN_LOSS.length)];
  const y = save.members.yuan;
  let cost = '';
  if (l.paper) {
    y.resources.paper = Math.max(0, resourceOf(save, 'yuan', 'paper') - l.paper);
    cost = `부적 종이 -${l.paper}`;
  } else if (l.fatigue) {
    y.fatigue = Math.min(BODY.maxFatigue, y.fatigue + l.fatigue);
    cost = `유안 피로 +${l.fatigue}`;
  } else if (l.barley && j.barley >= l.barley) {
    j.barley -= l.barley;
    cost = `보리 -${l.barley}되`;
  } else if (l.money && j.money > 0) {
    const m = Math.min(j.money, l.money);
    j.money -= m;
    cost = `돈 -${formatMoney(m)}`;
  } else if (l.food && j.food > 0) {
    j.food -= l.food;
    cost = `식량 -${l.food}`;
  }
  j.lost.push(l.what);
  if (j.lost.length > 12) j.lost.splice(0, j.lost.length - 12);
  log(save, `유안이 ${josa(l.what, '을')} 잃었다`);
  return `유안이 ${josa(l.what, '을')} 잃었다 — 「…대가입니다」${cost ? ` (${cost})` : ''}`;
}

export interface BattleContext {
  mode: 'journey' | 'test';
  quest?: string;
  /** 이야기 전투의 노드 */
  story?: string;
  ambush?: boolean;
  /** 비 오는 날 방수 먹임을 하나 썼다 */
  waterproof?: boolean;
  /** 이 전투를 벌인 칸(마을 안이면 배상금) */
  node?: string;
}

export interface BattleReport {
  levelUps: LevelUp[];
  expGainers: string[];
  benchGainers: string[];
  /** 동료마다 받은 경험치(제 레벨과 적 레벨 차에 따라 다르다. 대기석은 절반) */
  expBy: Record<string, number>;
  loot: { money: number; food: number; items: Record<string, number> };
  notes: string[];
  wiped: boolean;
  /** 이야기 전투를 이겨 장이 넘어갔다 */
  chapter?: number;
  /** 장터 감고에게 쫓겨났다(부순 좌판 값을 다 못 냈다) — 지도가 `expel.<마을>` 장면을 보여 준다 */
  expelled?: boolean;
}

/** 이 칸이 속한 마을(마을 칸이면 그 마을, 마을 안 칸이면 이어진 마을) */
export function townOfNode(nodeId: string): string | undefined {
  const n = WORLD.map.nodes[nodeId];
  if (!n) return undefined;
  if (n.town) return n.town;
  return n.links.map((id) => WORLD.map.nodes[id]?.town).find((t): t is string => !!t);
}

/** 쓰러뜨려 물건을 남기는 적인가 — 늪에 빠진 징발대는 장비를 버리고 물러난다(쓰러뜨린 것과 같다). 회유 · 도주 · 계약한 적은 남기지 않는다. */
const leftBehind = (e: BattleSummary['enemies'][number]) => e.away === 'sunk' || (!e.away && e.ko);

/**
 * 쓰러뜨린 적이 남긴 것(회유·도주·계약한 적은 남기지 않는다): 고기(식량)와 물건. 전투로는 돈을 주지 않는다 —
 * 사람·쇠틀 적이 남긴 물건(녹슨 날붙이·톱니 등)은 시장에 판다(2026-11-28, 후반에 돈이 남아돌지 않게). money 는 늘 0.
 */
export function battleLoot(s: BattleSummary): BattleReport['loot'] {
  const loot = { money: 0, food: 0, items: {} as Record<string, number> };
  for (const e of s.enemies) {
    if (!leftBehind(e)) continue;
    const l = GAME_DATA.enemies[e.defId]?.loot;
    if (!l) continue;
    loot.food += l.food ?? 0;
    for (const [id, n] of Object.entries(l.items ?? {})) loot.items[id] = (loot.items[id] ?? 0) + n;
  }
  return loot;
}

/**
 * 전리품 확률(쓰러뜨린 사람 적): 무장은 고철이, 술사는 빈 계약지가 잘 나온다. 사람 우두머리는 둘 다 하나씩 꼭 남긴다.
 * 고철은 시약 정제(바르트) · 쇠 테 손질(켈리), 빈 계약지는 종이 뜨기(유안) · 계약(오벨)에 쓴다.
 */
export const DROPS: Record<string, { scrap: number; contract: number }> = {
  armed: { scrap: 0.5, contract: 0.2 },
  caster: { scrap: 0.15, contract: 0.4 },
};

/** 전멸하고 깨어나면 술법 자원이 적어도 이만큼은 있다(구해 준 사람이 손봐 준다 — 바닥난 채 다시 지는 악순환을 막는다) */
export const RESCUE = { staff: 30, reagent: 3, paper: 3, offering: 3 } as const;

/** 전멸 뒤: 모자란 자원을 RESCUE 까지 채우고 채운 것을 글로 돌려준다(없으면 빈 글) */
function rescueKit(save: SaveData): string {
  const got: string[] = [];
  const floor = (id: string, resource: keyof typeof RESCUE, label: string) => {
    if (!isJoined(save, id)) return;
    const now = resourceOf(save, id, resource);
    if (now >= RESCUE[resource]) return;
    save.members[id].resources[resource] = RESCUE[resource];
    got.push(`${label} +${RESCUE[resource] - now}`);
  };
  floor('kelly', 'staff', '지팡이');
  floor('bart', 'reagent', '시약');
  floor('yuan', 'paper', '부적 종이');
  floor('rin', 'offering', '예물');
  return got.join(', ');
}

/** 확률로 남긴 것(고철 · 빈 계약지). 빈 계약지는 오벨이나 유안이 있을 때만 줍는다(쓸 사람이 없으면 줍지 않는다). */
export function battleDrops(save: SaveData, s: BattleSummary, rng: Rng): Record<string, number> {
  const got: Record<string, number> = {};
  const papers = isJoined(save, 'obel') || isJoined(save, 'yuan');
  for (const e of s.enemies) {
    if (!leftBehind(e)) continue;
    const def = GAME_DATA.enemies[e.defId];
    const odds = def && DROPS[def.kind];
    if (!odds) continue;
    // 사람 우두머리(이끄는 자 · 보스 · 휘장을 단 자)는 고철 · 빈 계약지를 꼭 남긴다
    const sure = !!(def.leader || def.boss || def.loot?.items?.brassBadge);
    for (const id of ['scrap', 'contract'] as const) {
      if (id === 'contract' && !papers) continue;
      if (sure || rng() < odds[id]) got[id] = (got[id] ?? 0) + 1;
    }
  }
  return got;
}

/**
 * 전투가 끝난 뒤: 경험치·레벨업, 몸에 남는 것(혹·침식·외상), 그리고 여정이면
 * HP·자원·피로·식량·가방·전리품·계약·숲의 호의·의뢰·이야기 진행. 지면 마을로 실려 간다.
 */
/** 적 도감(설계서 20.6): 싸운 적은 만남 +1, 쓰러뜨린 적은 쓰러뜨림 +1 */
export function recordBestiary(save: SaveData, enemies: FoughtEnemy[]): void {
  for (const e of enemies) {
    if (!GAME_DATA.enemies[e.defId]) continue;
    const b = (save.journey.bestiary[e.defId] ??= { seen: 0, defeated: 0 });
    b.seen += 1;
    if (e.ko) b.defeated += 1;
  }
}

export function applyBattle(save: SaveData, s: BattleSummary, ctx: BattleContext, rng: Rng = Math.random): BattleReport {
  // 패주(쇠 테 — 지는 전투)는 살아서 진 것: 경험치는 이긴 것처럼, 전리품은 없다.
  const routed = s.outcome === 'routed';
  const won = s.outcome === 'win' || routed;
  const shares = expShares(s.lines, s.exp);
  // 동료마다 제 레벨로 셈한다 — 지나온 곳의 쉬운 적은 레벨이 높은 동료에게 경험치를 조금만 준다.
  const expBy = won ? memberExp(save, s.lines, s.enemies) : {};
  const levelUps = Object.entries(expBy).flatMap(([id, n]) => (n > 0 ? grantExp(save, [id], n) : []));
  carryOver(save, s.lines, s.summoned);
  recordBestiary(save, s.enemies);
  const report: BattleReport = {
    levelUps,
    expGainers: won ? shares.full : [],
    benchGainers: won ? shares.half : [],
    expBy,
    loot: { money: 0, food: 0, items: {} },
    notes: [],
    wiped: false,
  };
  if (ctx.mode !== 'journey') return report;

  const j = save.journey;
  const enc = GAME_DATA.encounters[s.encounter];
  if (ctx.waterproof) j.items.waterproof = Math.max(0, (j.items.waterproof ?? 0) - 1);
  // 전투가 끝난 몸으로 되돌린다. 이번 전투로 레벨이 올랐다면 오른 HP만큼 더한다.
  const hpGain: Record<string, number> = {};
  for (const u of levelUps) hpGain[u.id] = (hpGain[u.id] ?? 0) + u.gains.hp;
  for (const l of s.lines) {
    const m = save.members[l.id];
    m.hp = Math.max(1, l.hp + (l.hp > 0 ? (hpGain[l.id] ?? 0) : 0));
    m.resources = { ...l.resources };
    m.fatigue = Math.min(5, m.fatigue + l.fatigue);
  }
  j.food = s.food;
  for (const [id, n] of Object.entries(s.items)) j.items[id] = n;
  for (const [id, n] of Object.entries(s.backfires)) j.backfires[id] = (j.backfires[id] ?? 0) + n;
  for (const skill of s.captured) {
    if (!j.captured.includes(skill)) {
      j.captured.push(skill);
      report.notes.push(`오벨이 새 요괴와 계약했다 — 「${GAME_DATA.skills[skill]?.name ?? skill}」(동료·술법에서 장착)`);
    }
  }
  const pacified = s.enemies.filter((e) => e.away === 'pacified').length;
  // 사냥: 짐승만 나온 싸움에서 짐승을 쓰러뜨렸다(고슈가 일행에 있을 때 — 숲이 본다)
  const hunted = huntCounts(save, s.encounter, ctx.story) && s.enemies.some((e) => e.ko && !e.away);
  if (pacified || hunted) {
    const before = j.favor;
    j.favor = Math.max(FAVOR_FLOOR, j.favor + pacified - (hunted ? FOREST.hunt : 0));
    const forest = [hunted ? `짐승을 사냥했다 — 숲의 호의 -${FOREST.hunt}` : '', ...favorNotes(save, before)].filter((t) => t);
    if (forest.length) report.notes.push(forest.join(' · '));
  }
  if (s.moneyLost) {
    j.money = Math.max(0, j.money - s.moneyLost);
    log(save, `${enc.name} — 빼앗긴 돈`, -s.moneyLost);
    report.notes.push(`추심대에게 ${josa(formatMoney(s.moneyLost), '을')} 빼앗겼다`);
  }
  const gone = s.carriedOff;
  if (gone && (gone.food || gone.items.length)) {
    const counts: Record<string, number> = {};
    for (const id of gone.items) counts[id] = (counts[id] ?? 0) + 1;
    const what = [gone.food ? `식량 ${gone.food}` : '', ...Object.entries(counts).map(([id, n]) => `${GAME_DATA.items[id]?.name ?? id} ${n}`)]
      .filter((t) => t)
      .join(' · ');
    report.notes.push(`달아난 적이 ${josa(what, '을')} 물고 갔다 — 돌아오지 않는다`);
  }
  // 유안: 한 전투에 부적 종이를 많이 쓰면 그날 무언가를 잃는다(원작 — 크게 쓴 날 저녁).
  if ((s.paper?.yuan ?? 0) >= TALISMAN.loseAt && isJoined(save, 'yuan')) report.notes.push(yuanLoses(save, rng));
  // 잠들지 않는 눈(오자 — 일행 전원): 효과는 정확했다. 밤새 아무도 못 잤다.
  if (s.sleepless) {
    for (const l of s.lines) if (!l.bench) save.members[l.id].fatigue = Math.min(BODY.maxFatigue, save.members[l.id].fatigue + 1);
    report.notes.push('잠들지 않는 눈 — 밤새 아무도 못 잤다(출전 동료 피로 +1)');
  }
  // 여섯 번째 — 나눠 낸 값: 그 하루가 값을 낸 사람 수만큼 나뉘어 바닥에 깔린다.
  const shared = s.lines.filter((l) => l.shared);
  if (shared.length) {
    for (const l of shared) save.members[l.id].fatigue = Math.min(BODY.maxFatigue, save.members[l.id].fatigue + SIXTH.fatigue);
    report.notes.push(`나눠 낸 값 — ${shared.map((l) => GAME_DATA.characters[l.id]?.name ?? l.id).join(' · ')} 피로 +${SIXTH.fatigue}`);
  }
  // 마을 안 전투: 켈리가 부순 만큼 배상금(이기든 지든). 자릿값을 받는 마을(장터)은 다 못 내면 감고가 내보낸다.
  const here = ctx.node ? node(ctx.node) : undefined;
  let unpaidTown: string | undefined;
  if (here?.inTown && s.wreck) {
    const full = s.wreck * ECONOMY.wreckPrice;
    const claim = Math.min(j.money, full);
    if (claim > 0) {
      j.money -= claim;
      log(save, `배상금 — ${here.name}에서 부순 것`, -claim);
      report.notes.push(`배상 청구서: 켈리가 부순 것 ${s.wreck}건 — ${formatMoney(claim)}${claim < full ? ` (모자람 ${formatMoney(full - claim)})` : ''}`);
    }
    const town = townOfNode(ctx.node!);
    if (claim < full && town && WORLD.towns[town].nightFee) unpaidTown = town;
  }

  if (s.outcome === 'lose') {
    const lost = Math.floor(j.money * ECONOMY.wipeLoss);
    j.money -= lost;
    // 봉쇄된 장(10장 — 9장 칸에 돌아갈 수 없다)이면 이 장의 마지막 야영지에서 깨어난다.
    if (!nodeOpen(save, j.lastTown)) j.lastTown = wakeNode(save);
    log(save, `전멸 — ${josa(node(j.lastTown).name, '으로')} 실려 갔다 (치료비)`, -lost);
    j.node = j.lastTown;
    j.prevNode = j.lastTown;
    for (const id of Object.keys(save.members)) {
      const m = save.members[id];
      m.fatigue = 0;
      m.hp = Math.ceil(maxHpOf(save, id) / 2);
    }
    newDay(save, rng);
    refreshForecast(save, rng);
    report.wiped = true;
    report.notes.push(`전멸했다 — ${node(j.lastTown).name}에서 깨어났다. 돈 ${formatMoney(lost)}을 치료비로 잃었다.`);
    // 굶주린 채 다시 지는 악순환을 막는다: 깨어나면 먹을 것이 조금은 있다.
    if (j.food < ECONOMY.wipeFood) {
      report.notes.push(`구해 준 사람이 먹을 것을 나눠 주었다 — 식량 ${ECONOMY.wipeFood - j.food}`);
      j.food = ECONOMY.wipeFood;
    }
    // 술법이 바닥난 채 다시 지는 악순환도 막는다(야영은 지팡이 · 시약을 채우지 않는다): 깨어나면 조금은 손봐 두었다.
    const kit = rescueKit(save);
    if (kit) report.notes.push(`구해 준 사람이 손봐 주었다 — ${kit}`);
    return report;
  }
  if (s.outcome === 'failed') {
    if (enc.swamp) {
      log(save, `${enc.name} — 막지 못했다`);
      report.notes.push('징발대가 둑을 건넜다 — 막지 못했다. 다시 도전할 수 있다');
      return report;
    }
    log(save, `${enc.name} — 지키지 못했다`);
    report.notes.push(`${josa(enc.escort?.name ?? '지킬 것', '을')} 지키지 못했다 — 다시 도전할 수 있다`);
    return report;
  }
  if (s.outcome !== 'win' && !routed) {
    log(save, `${enc.name}에서 도망쳤다`);
    return report;
  }

  const loot = routed ? { money: 0, food: 0, items: {} } : battleLoot(s);
  if (!routed) for (const [id, n] of Object.entries(battleDrops(save, s, rng))) loot.items[id] = (loot.items[id] ?? 0) + n;
  report.loot = loot;
  if (loot.money) earn(save, loot.money, `${enc.name} 전리품`);
  j.food += loot.food;
  for (const [id, n] of Object.entries(loot.items)) j.items[id] = (j.items[id] ?? 0) + n;
  if (routed) {
    log(save, `${enc.name} — 패주. 살아서 졌다`);
    report.notes.push('패주 — 살아서 졌다. 얻은 것이 없다');
  } else if (!loot.money) log(save, `${enc.name}에서 이겼다`);
  // 지금은 안 써: 켈리가 강화를 쓰지 않고 이기면 걸지 않은 몸은 값을 청구하지 않는다 — 쓰면 내일이 없다.
  const holder = enc.restraint;
  if (holder && isJoined(save, holder) && s.lines.some((l) => l.id === holder && !l.bench)) {
    const m = save.members[holder];
    const name = GAME_DATA.characters[holder].name;
    if ((s.gaugeUses?.[holder] ?? 0) > 0) {
      m.fatigue = Math.min(BODY.maxFatigue, m.fatigue + 2);
      report.notes.push(`써 버리면 내일 없어 — ${name} 피로 +2`);
    } else if (m.wound) {
      report.notes.push(`지금은 안 써 — 걸지 않은 몸은 값을 청구하지 않았다(${name}의 ${josa(m.wound.name, '이')} 하루 더 아문다)`);
      const healed = m.wound.days <= 1;
      m.wound.days -= 1;
      if (healed) {
        m.wound = null;
        report.notes.push(`${name}의 상처가 아물었다`);
      }
    } else report.notes.push('지금은 안 써 — 걸지 않은 몸은 값을 청구하지 않았다');
  }

  // 호송: 수레가 받은 피해 1할마다 수레 하나를 잃는다(곡물청 수레 — 창고에서 센다)
  if (enc.carts && j.carts !== null && !routed) {
    const lost = Math.min(10 * CONVOY.perTenth, Math.floor((s.escortLost ?? 0) * 10 + 1e-9) * CONVOY.perTenth);
    if (lost) {
      j.carts = Math.max(0, j.carts - lost);
      report.notes.push(`수레 ${lost}이 부서졌다 — 남은 수레 ${j.carts}`);
    }
  }

  if (ctx.story && !j.cleared.includes(ctx.story)) {
    j.cleared.push(ctx.story);
    if (enc.escape) report.notes.push(enc.escape.note ?? '빠져나왔다 — 숲 가장자리를 따라 하류로');
    else if (!routed) report.notes.push(`이야기 전투를 이겼다 — ${josa(node(ctx.story).name, '을')} 지나갈 수 있다`);
    const eff = winEffects(save, ctx.story);
    if (eff) {
      report.notes.push(...eff.notes);
      if (eff.chapter !== undefined) report.chapter = eff.chapter;
      if (eff.claim) {
        j.money -= eff.claim;
        log(save, `배상 청구 — ${node(ctx.story).name}`, -eff.claim);
        report.notes.push(`이겼는데 마을이 부서졌다 — 배상금 ${formatMoney(eff.claim)}`);
      }
    }
  }
  if (ctx.quest && j.quests[ctx.quest]?.status === 'active') {
    const q = WORLD.quests[ctx.quest];
    let status: 'ready' | 'half' = 'ready';
    if (q.type === 'pacify') {
      const beasts = s.enemies.filter((e) => GAME_DATA.enemies[e.defId]?.kind === 'beast');
      status = beasts.every((e) => e.away === 'pacified') ? 'ready' : 'half';
    }
    j.quests[ctx.quest].status = status;
    report.notes.push(
      `의뢰 「${q.name}」 끝 — ${WORLD.towns[q.town].name} 의뢰소에 보고하자${status === 'half' ? ' (죽였으니 보수 절반)' : ''}`,
    );
  }
  // 장터: 부순 좌판 값을 다 못 내면 감고가 내보낸다(이긴 뒤 — 그날 밤 안에)
  if (unpaidTown) {
    const r = expel(save, unpaidTown, rng, '부순 좌판 값을 다 갚지 못했다');
    report.notes.push(r.note!);
    report.expelled = true;
  }
  return report;
}
