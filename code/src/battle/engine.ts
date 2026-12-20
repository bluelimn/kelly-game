import { GAME_DATA } from './data';
import { defaultEquip, statsAt } from './growth';
import { pick, weightedPick, type Rng } from './rng';
import { josa } from '../ui/josa';
import type {
  Affinity,
  BattleEvent,
  BattleOptions,
  Bill,
  BillDef,
  Combatant,
  Command,
  Element,
  EncounterDef,
  EnemyAction,
  EnemyDef,
  EscortDef,
  GameData,
  GuestDef,
  MeasureMode,
  OrderPreview,
  Outcome,
  PartyMemberSetup,
  Scalable,
  SettlementLine,
  SkillDef,
  SkillEffect,
  Side,
  Stat,
  StatusDef,
  StatusInst,
  Step,
  StrikeDef,
  TalismanDef,
} from './types';

export const GAUGE_LEVELS = [4, 5, 6] as const;
const PERMANENT = 99;

/** 바르트의 계량: 「급히」가 정확하면 위력이 오르고, 어긋나면 위력이 떨어지고 몸이 값을 낸다. */
export const MEASURE = {
  carefulMul: 1.0,
  exactMul: 1.3,
  failMul: 0.7,
  surplusHpPct: 0.08,
  deficitHpPct: 0.15,
  /** [정확, 남음] 누적 확률 — 나머지는 모자람 */
  normal: [0.7, 0.9],
  shaky: [0.5, 0.8],
} as const;

/** 도주: 기본 5할, 우리 편 평균 속도가 적보다 1 빠를 때마다 +3%, 실패할 때마다 +15%(적이 지친다). 2할~9할. */
export const FLEE = { base: 0.5, perSpd: 0.03, perFail: 0.15, min: 0.2, max: 0.9 } as const;

/** 바르트의 혹: 하나에 속도 -1, 최대 -5. 전투가 끝나도 남는다(마을 의원에서 뗀다). */
export const LUMP = { spdPer: 1, maxPenalty: 5 } as const;

/** 니카의 운: 대박이면 피해 ×2, 버팀을 1 더 깎는다. 운·빗나갈 확률은 판돈을 받아도 9할 5푼까지. */
export const LUCK = { mul: 2, breakExtra: 1, max: 0.95 } as const;

/** 운이 기운다: 한 전투에서 되돌아옴이 있는 술법을 쓸 때마다 다음 되돌아옴 +1할(최대 +3할, 판돈으로 두 배가 되지 않는다). */
export const BACKFIRE_DRIFT = { step: 0.1, max: 0.3 } as const;

/** 유안의 부적: 바르트가 출전해 있으면 오자 -1할(최소 5푼). 한 전투에 종이를 loseAt 장 넘게 쓰면 전투 뒤 무언가를 잃는다. */
export const TALISMAN = { partner: 'bart', partnerCut: 0.1, min: 0.05, loseAt: 3 } as const;
type TalismanTarget = NonNullable<TalismanDef['alt']>['target'];

/** 회유: 기본 4할 + 깎인 HP 비율 × 4할 + 먹이 3할 + 숲의 호의 단계 × 5% − 굶주림 2할 − 우두머리 2할 (5%~95%). */
export const PACIFY = {
  base: 0.4,
  perMissingHp: 0.4,
  bait: 0.3,
  perFavor: 0.05,
  hungry: 0.2,
  leader: 0.2,
  min: 0.05,
  max: 0.95,
  /** 회유한 짐승의 경험치 비율 */
  expRatio: 0.6,
  /** 확률이 이보다 낮으면 길들이기 미니게임(숨 맞추기)으로 정할 수 있다. 이상이면 계산대로. */
  tameBelow: 0.5,
} as const;

/** 이 회유 확률이면 길들이기 미니게임을 할 수 있는가 */
export function canTame(chance: number): boolean {
  return chance > 0 && chance < PACIFY.tameBelow;
}

/** 나눠 지기: 총량 80% — HP형은 각자 40%, 기간형은 둘 다 절반(올림), 차례 건너뛰기형은 둘 다 「휘청」. */
export const SHARE = { hpRatio: 0.4, refuseHpRatio: 0.25, refuseBills: 2, skipStatus: 'reeling' } as const;

/** 어귀의 말(숲지기): 줄지는 않고 견딜 만해진다 — 받는 쪽 몫이 1라운드 늦게 오고, HP 15% · 청구서 3장 넘게일 때만 거절한다. */
export const SHARE_BEAR = { refuseHpRatio: 0.15, refuseBills: 3, partnerDelay: 1 } as const;

/** 흔한 막대기: 첫 타격 버팀 2, 부러지면 적 전원 겁먹음 3R, 우두머리가 아닌 적은 3할 확률로 달아난다. */
export const STICK = { breakHit: 2, fearRounds: 3, fleeChance: 0.3 } as const;
const STICK_USER = 'kelly';
export const UNWRAP_SKILL = 'kelly_unwrap';
/** 그물 풀기 — 그물을 던지는 적이 있는 전투에서 동료 모두가 갖는다(그물에 걸린 동료가 있을 때만 쓴다) */
export const NET_RELEASE = 'free_net';
/** 강화 배분표(오벨): 오벨이 출전해 있으면 이 술법들의 첫 사용은 지팡이가 들지 않는다 */
export const ALLOT = { by: 'obel', user: 'kelly', skills: ['kelly_speed', 'kelly_strength'] } as const;
/** 보리 한 바가지 — 굶은 적이 있는 전투에서 동료 모두가 갖는다(식량이 있고 우두머리가 서 있지 않을 때만 쓴다) */
export const BOWL = 'free_bowl';
/** 돌려보낸 사람(물에 넣음 · 먹여 보냄)의 경험치 비율 */
export const SENT_EXP = 0.5;
/**
 * 여섯 번째(나눠 낸 값): 켈리 말고 서 있는 동료가 내는 것. 낼 것이 없으면 HP hpPct. 낸 동료는 전투가 끝나면 피로 +fatigue.
 * 니카는 빗나감을 떠안고(2R), 오벨은 수첩으로 제 입을 막는다(차례 하나).
 */
export const SIXTH: {
  hpPct: number;
  fatigue: number;
  cost: Record<string, { label: string; resource?: string; amount?: number; erosion?: number; status?: string; rounds?: number }>;
} = {
  hpPct: 0.05,
  fatigue: 1,
  cost: {
    yuan: { label: '종이 1', resource: 'paper', amount: 1 },
    bart: { label: '시약 1', resource: 'reagent', amount: 1 },
    rin: { label: '예물 1', resource: 'offering', amount: 1 },
    gosh: { label: '침식 +10', erosion: 10 },
    nika: { label: '빗나감', status: 'takesMiss', rounds: 2 },
    obel: { label: '입 막음', status: 'handOnMouth' },
  },
};
/** 노마의 줄이 함께 받는 상태(넘어짐) */
const CHAIN_STATUS = 'tripped';
/** 세 손이 붙잡으려는 사람 */
const RIVAL_TARGET = 'kelly';

/** 고슈의 침식: 80 이상이면 늑대가 1R 늦게 풀리고, 100이면 야성(조작 불가). 전투가 끝나면 10 내려간다. */
export const EROSION = { max: 100, extendAt: 80, afterBattle: 10 } as const;

/** 뚝새: 적은 행동할 때마다(쇠틀 제외), 술사·지휘·함성은 두 배로 쪼인다. 동료는 술법을 쓰면 최대 HP 12%. */
export const PECK = { power: 0.9, loud: 2, allyPct: 0.12 } as const;

/** 대기 동료가 받는 경험치 비율 */
export const BENCH_EXP = 0.5;

/** 여정에서 몸에 남는 것: 피로 1스택마다 최대 HP -10%(최대 5스택), 굶주리면 -20%에 켈리 강화 위력 ×0.7. */
export const BODY = { fatiguePct: 0.1, maxFatigue: 5, starvingPct: 0.2, starvingEnhance: 0.7 } as const;

/** 계약(포획): 무너진 요괴에게만. 기본 5할 + 깎인 HP 비율 × 4할(최대 95%). */
export const CAPTURE = { base: 0.5, perMissingHp: 0.4, max: 0.95 } as const;

/** 미룸 환: 청구서 도착을 2라운드 늦추는 대신 크기가 1.5배(이자). */
export const DELAY_PILL = { rounds: 2, interest: 1.5 } as const;

/**
 * 오벨의 요괴: 같은 요괴는 한 전투에 한 번. 정기(이 청구서)를 값으로 받는 요괴(굴림·뚝새·쇠먹이·종이좀)끼리는 한 전투에 하나 —
 * 원작 「한 장에 둘 이상 부르지 않는다, 정기가 바닥나면 오벨이 이튿날 걷지 못한다」. 서기(기억)·눈·홀림불(시력)은 따로 부를 수 있다.
 */
export const SUMMON = { drainStatus: 'drained' } as const;

/**
 * 적 레벨: 싸우는 곳의 지역 레벨(이야기 진행에 따라 정해 둔다) + 전투 보정(보스전 +1·+2) + 적 보정(우두머리 +1), 적마다 최소 레벨이 있다.
 * 동료 레벨과는 상관없다 — 레벨을 올리면 쉬워지고, 지나온 곳은 쉬운 대신 경험치가 적다.
 * 능력치는 레벨 1 수치에서 레벨마다 HP +12%, 공격 +10%, 방어 +7%, 속도 +0.6. 경험치는 레벨마다 +20%.
 */
export const ENEMY_LEVEL = { max: 28, hp: 0.12, atk: 0.1, def: 0.07, spd: 0.6, exp: 0.2 } as const;

/**
 * 레벨 차에 따른 경험치: 동료 레벨이 적보다 높으면 1레벨마다 크게 준다(+1 ×0.8, +2 ×0.55, +3 ×0.35, +4 ×0.2, +5부터 ×0.1).
 * 적이 더 높으면 1레벨마다 +10%(최대 +30%).
 */
export const EXP_GAP = { over: [1, 0.8, 0.55, 0.35, 0.2, 0.1], under: 0.1, underMax: 0.3 } as const;

export function expFactor(memberLevel: number, enemyLevel: number): number {
  const diff = memberLevel - enemyLevel;
  if (diff <= 0) return 1 + Math.min(EXP_GAP.underMax, -diff * EXP_GAP.under);
  return EXP_GAP.over[Math.min(diff, EXP_GAP.over.length - 1)];
}

/** 끝난 전투의 적 하나 */
export interface FoughtEnemy {
  defId: string;
  level: number;
  away: string | null;
  ko: boolean;
}

/**
 * 이 레벨의 동료가 받는 경험치: 쓰러뜨린 적·계약한 요괴 100%, 회유해 돌려보낸 짐승 60%, 물에 넣거나 먹여 보낸 사람 50%, 달아난 적 0.
 * memberLevel 을 주지 않으면 레벨 차 보정 없이(적 레벨 그대로) 센다.
 */
export function expFromEnemies(enemies: FoughtEnemy[], memberLevel?: number, data: GameData = GAME_DATA): number {
  let sum = 0;
  for (const e of enemies) {
    const def = data.enemies[e.defId];
    if (!def) continue;
    const ratio =
      e.away === 'pacified'
        ? PACIFY.expRatio
        : e.away === 'sent'
          ? SENT_EXP
          : e.away === 'captured' || e.away === 'sunk' || (!e.away && e.ko)
            ? 1
            : 0;
    const gap = memberLevel === undefined ? 1 : expFactor(memberLevel, e.level);
    sum += enemyExp(def, e.level) * ratio * gap;
  }
  return Math.round(sum);
}

export function averageLevel(levels: number[]): number {
  if (!levels.length) return 1;
  return Math.max(1, Math.round(levels.reduce((s, l) => s + l, 0) / levels.length));
}

/** baseLevel = 싸우는 곳의 지역 레벨 */
export function enemyLevelFor(enc: EncounterDef, def: EnemyDef, baseLevel: number): number {
  const lv = baseLevel + (enc.levelOffset ?? 0) + (def.levelBonus ?? 0);
  return Math.min(ENEMY_LEVEL.max, Math.max(def.minLevel ?? 1, lv, 1));
}

export function enemyStatsAt(def: EnemyDef, level: number): { hp: number; atk: number; def: number; spd: number } {
  const n = Math.max(0, level - 1);
  return {
    hp: Math.round(def.hp * (1 + ENEMY_LEVEL.hp * n)),
    atk: Math.round(def.atk * (1 + ENEMY_LEVEL.atk * n)),
    def: Math.round(def.def * (1 + ENEMY_LEVEL.def * n)),
    spd: def.spd + Math.floor(ENEMY_LEVEL.spd * n),
  };
}

export function enemyExp(def: EnemyDef, level: number): number {
  return Math.round(def.exp * (1 + ENEMY_LEVEL.exp * Math.max(0, level - 1)));
}

/** 편성 화면용 미리보기: 이 지역 레벨에서 적이 몇 레벨로 나오고, 다 쓰러뜨리면 경험치가 얼마인가(memberLevel 을 주면 레벨 차 보정). */
export function encounterOutlook(
  enc: EncounterDef,
  baseLevel: number,
  data: GameData = GAME_DATA,
  memberLevel?: number,
): { levels: number[]; exp: number } {
  const levels = enc.enemies.map((id) => enemyLevelFor(enc, data.enemies[id], baseLevel));
  const exp = expFromEnemies(
    enc.enemies.map((defId, i) => ({ defId, level: levels[i], away: null, ko: true })),
    memberLevel,
    data,
  );
  return { levels, exp };
}

export const ELEMENT_NAMES: Record<Element, string> = { water: '물', fire: '불', wind: '바람', earth: '흙' };

/** 눈금에 맞는 값을 꺼낸다. 배열이면 [4, 5, 6] 순서. */
export function scaleValue(v: Scalable | undefined, gauge: number | undefined, fallback: number): number {
  if (v === undefined) return fallback;
  if (typeof v === 'number') return v;
  const i = gauge === undefined ? 0 : gauge - GAUGE_LEVELS[0];
  return v[Math.max(0, Math.min(v.length - 1, i))];
}

export function lumpPenalty(lumps: number): number {
  return Math.min(LUMP.maxPenalty, Math.max(0, lumps) * LUMP.spdPer);
}

export interface UseCheck {
  ok: boolean;
  reason?: string;
}

type SkillCommand = Extract<Command, { type: 'skill' }>;
type FlagKey = { [K in keyof StatusDef]-?: StatusDef[K] extends boolean | undefined ? K : never }[keyof StatusDef];

/**
 * 전투 규칙 전체. 화면과 분리되어 있어, 일어난 일을 BattleEvent 목록으로 돌려줄 뿐이다.
 * 흐름: step() 을 반복 호출 → 'playerTurn' 이면 submit() 으로 명령 → 'end' 면 settle().
 * setup 을 주지 않으면 조우에 적힌 동료(없으면 켈리)가 레벨 1·기본 장착으로 나간다.
 */
export class Battle {
  round = 0;
  outcome: Outcome | null = null;
  /** 출전(앞줄). 교대하면 자리가 바뀐다. */
  readonly party: Combatant[];
  /** 대기석 */
  readonly bench: Combatant[];
  readonly enemies: Combatant[];
  /** 이번 전투에서 부른 요괴(부른 순서) */
  readonly summoned: string[] = [];
  /** 일행의 식량(전투 중 먹이 내밀기에 쓴다) */
  food: number;
  /** 가방에서 전투에 쓸 수 있는 도구(쓰면 준다) */
  readonly items: Record<string, number>;
  /** 계약에 성공해 오벨이 새로 얻은 술법 */
  readonly captured: string[] = [];
  /** 장부에 남길 기록(wreck = 켈리가 강화·폭발로 부순 정도 — 마을 안이면 배상금) */
  readonly stats = {
    backfires: {} as Record<string, number>,
    wreck: 0,
    gaugeUses: {} as Record<string, number>,
    /** 동료마다 쓴 부적 종이(유안 — 많이 쓰면 전투 뒤 무언가를 잃는다) */
    paper: {} as Record<string, number>,
    /** 잠들지 않는 눈이 일행 전원에게 걸렸다(오자) — 전투 뒤 출전 동료 피로 +1 */
    sleepless: false,
  };
  readonly starving: boolean;
  readonly weather: 'clear' | 'rain';
  /** 동료가 아닌 우리 편: 동행(가브릴)과 지켜야 하는 것(수레) */
  readonly allies: Combatant[] = [];
  /** 일행의 돈(추심대가 빼앗는다) */
  money: number;
  readonly startMoney: number;
  private readonly contractsDry: boolean;
  private readonly lockedSkills: Set<string>;
  private readonly lockReason: string;
  private readonly allot: boolean;
  /** 배분표로 이미 지팡이 없이 쓴 강화 */
  private readonly allotUsed = new Set<string>();
  private readonly luckStage: number;
  private readonly shareBear: boolean;

  private queue: string[] = [];
  private roundOpen = false;
  private current: string | null = null;
  private pending: Combatant | null = null;
  private deferred: Array<{ actor: string; cmd: SkillCommand }> = [];
  private priority = new Set<string>();
  private billSeq = 0;
  private fleeFails = 0;
  private sharedRound = 0;
  private readonly startLumps = new Map<string, number>();
  /** 운이 기운다: 이 전투에서 쌓인 되돌아옴(동료별) */
  private readonly drift = new Map<string, number>();
  private readonly lastSummons: readonly string[];
  private readonly favor: number;
  private readonly fields = new Map<string, { until: number; power: number; from: string }>();
  private strikes: Array<{ round: number; from: string; def: StrikeDef; value: number; skill?: string }> = [];
  /** 빠져나가기(기록에 없는): 서기가 적는 동안 — 이 라운드가 끝나면 빠져나간다 */
  private escapeNow = false;
  /** 지는 전투(쇠 테): 0 싸움 → 1 방패(지팡이를 떨궜다) → 2 패주 */
  private routStage: 0 | 1 | 2 = 0;
  /** 고슈가 숲으로 끌고 간 적(돌아온다) */
  private lured: string[] = [];
  /** 우두머리가 쓰러지거나 묶여 남은 적이 무기를 내려놓았다 */
  private surrendered = false;
  /** 술법마다 잠긴 까닭(조우의 lock — 없으면 lockReason) */
  private readonly lockReasons = new Map<string, string>();
  /** 끝내는 술법이 들었다(이 라운드가 끝나면 물러간다) / 이미 물러갔다 */
  private finishArmed = false;
  private finishDone = false;
  /** 한 번에 둘: 앞에 선 적(올라온 것을 한 번만 알린다) */
  private readonly fronted = new Set<string>();
  /** 지금 행동하는 적의 기술(반응으로 꺾이는 칼) */
  private acting: EnemyAction | null = null;
  /** 셈(2그램 — 잰 통) */
  tally = 0;
  /** 노마의 줄이 포개지는 중(되풀이하지 않게) */
  private chaining = false;
  /** 한 전투에 한 번 쓰는 술법(여섯 번째) — 이미 쓴 것 */
  private readonly usedOnce = new Set<string>();
  /** 여섯 번째의 값을 나눠 낸 동료(전투가 끝나면 피로 +1) */
  private readonly sharedBy = new Set<string>();
  /** 결계(노엘): 감싼 쪽 id → 결계를 세운 쪽 id */
  private readonly wardBy = new Map<string, string>();

  constructor(
    readonly encounter: EncounterDef,
    private readonly rng: Rng,
    readonly data: GameData = GAME_DATA,
    setup?: PartyMemberSetup[],
    opts: BattleOptions = {},
  ) {
    const members =
      setup ??
      (encounter.party ?? ['kelly']).map((id) => ({ id, level: 1, equipped: defaultEquip(data.characters[id], 1) }));
    this.starving = !!opts.starving;
    this.weather = encounter.weather ?? opts.weather ?? 'clear';
    this.contractsDry = !!opts.contractsDry;
    this.lockedSkills = new Set(opts.locked ?? []);
    this.lockReason = opts.lockReason ?? '이 전투에서는 쓸 수 없다';
    for (const id of encounter.lock?.skills ?? []) {
      this.lockedSkills.add(id);
      this.lockReasons.set(id, encounter.lock!.reason);
    }
    this.allot = !!opts.allot;
    this.luckStage = opts.luckStage ?? 0;
    this.shareBear = !!opts.shareBear;
    this.money = Math.max(0, opts.money ?? 0);
    this.startMoney = this.money;
    this.food = Math.max(0, opts.food ?? 3);
    this.items = { ...(opts.items ?? {}) };
    this.party = members.map((m) => this.makePartyMember(m));
    this.bench = (opts.bench ?? []).map((m) => this.makePartyMember(m));
    for (const p of this.members) this.startLumps.set(p.id, p.lumps);
    this.lastSummons = [...(opts.lastSummons ?? [])];
    this.favor = opts.favor ?? 0;
    const total: Record<string, number> = {};
    for (const id of encounter.enemies) total[id] = (total[id] ?? 0) + 1;
    const seen: Record<string, number> = {};
    // 적 레벨은 지역 레벨로 정한다(지역 레벨을 주지 않은 시험 전투만 출전 동료 평균을 쓴다).
    const baseLevel = opts.areaLevel ?? averageLevel(this.party.map((p) => p.level));
    this.enemies = encounter.enemies.map((defId, i) => {
      seen[defId] = (seen[defId] ?? 0) + 1;
      const suffix = total[defId] > 1 ? ` ${String.fromCharCode(64 + seen[defId])}` : '';
      return this.makeEnemy(defId, i, suffix, enemyLevelFor(encounter, data.enemies[defId], baseLevel));
    });
    const guest = opts.guest ?? encounter.guest;
    if (guest) this.allies.push(this.makeGuest(guest, baseLevel));
    if (encounter.escort) this.allies.push(this.makeEscort(encounter.escort));
    // 제 종이(마지막 관문): 적 전체가 첫 차례를 망설인다
    if (encounter.enemyStatus && data.statuses[encounter.enemyStatus]) {
      for (const e of this.enemies) e.statuses.push({ id: encounter.enemyStatus, rounds: PERMANENT, value: 1 });
    }
    // 흔한 막대기: 지팡이를 천에 감고, 손에는 개암나무 가지. 대기석의 켈리도 같은 차림이다.
    if (encounter.stick) {
      for (const p of this.members.filter((m) => m.defId === STICK_USER)) {
        p.statuses.push({ id: 'wrapped', rounds: PERMANENT }, { id: 'stick', rounds: PERMANENT });
        p.skills = [UNWRAP_SKILL, ...p.skills];
      }
    }
    // 옛길 늪: 무게 순서대로 빠진 채 시작한다(출전 동료만). 후반동처럼 bench 이면 대기석에도.
    for (const p of this.members) {
      const s = encounter.partyStatus?.[p.defId];
      if (s && (s.bench || this.party.includes(p))) p.statuses.push({ id: s.status, rounds: s.rounds });
    }
    // 이 전투에서만 쓰는 술법(후반동의 켈리 「보고」)
    for (const p of this.members) {
      const add = encounter.grant?.[p.defId]?.filter((s) => !p.skills.includes(s));
      if (add?.length) p.skills = [...add, ...p.skills];
    }
    // 그물을 던지는 적이 있으면 누구나 「그물 풀기」를 갖는다(걸린 동료가 있을 때만 쓴다).
    const nets = this.enemies.some((e) => e.actions.some((a) => a.status === 'netted'));
    if (nets && data.skills[NET_RELEASE]) for (const p of this.members) if (!p.skills.includes(NET_RELEASE)) p.skills = [...p.skills, NET_RELEASE];
    // 굶은 적이 있으면 누구나 「보리 한 바가지」를 갖는다(식량이 있고 우두머리가 서 있지 않을 때만 쓴다).
    const hungry = this.enemies.some((e) => data.enemies[e.defId]?.starving);
    if (hungry && data.skills[BOWL]) for (const p of this.members) if (!p.skills.includes(BOWL)) p.skills = [...p.skills, BOWL];
    for (const e of this.enemies) if (!this.waiting(e)) this.fronted.add(e.id);
  }

  // ───────── 조회 ─────────

  /** 앞줄 동료·우리 편(동행·수레)과 적 */
  get combatants(): Combatant[] {
    return [...this.party, ...this.allies, ...this.enemies];
  }

  /** 출전 + 대기 동료 */
  get members(): Combatant[] {
    return [...this.party, ...this.bench];
  }

  /** 지켜야 하는 것(목표형 전투) */
  get escort(): Combatant | undefined {
    return this.allies.find((c) => c.objective);
  }

  /** 지금까지 빼앗긴 돈(돌려받은 것은 뺀다) */
  get moneyLost(): number {
    return Math.max(0, this.startMoney - this.money);
  }

  /** 훔친 것을 들고 달아난 적이 가져간 식량·물건(돈은 moneyLost) */
  get carriedOff(): { food: number; items: string[] } {
    const out = { food: 0, items: [] as string[] };
    for (const e of this.enemies) {
      if (e.away !== 'fled' || !e.loot) continue;
      out.food += e.loot.food;
      out.items.push(...e.loot.items);
    }
    return out;
  }

  get pendingActor(): Combatant | null {
    return this.pending;
  }

  /** 전장에 있는 원소(흙은 늘 있다). 비가 오면 불이 꺼지고 물이 생긴다. 잿빛 땅에서는 물이 대답하지 않는다. */
  get elements(): Element[] {
    const set = new Set<Element>(['earth', ...(this.encounter.elements ?? [])]);
    if (this.weather === 'rain') {
      set.delete('fire');
      set.add('water');
    }
    if (this.encounter.ashen) set.delete('water');
    return [...set];
  }

  /** 지는 전투(쇠 테)에서 켈리가 지팡이를 떨궜다 — 명령판에 「다시 줍기」만 남는다 */
  get shieldRaised(): boolean {
    return this.routStage === 1;
  }

  /** 비에 젖은 계약서로는 요괴를 부를 수 없다(방수 먹임을 발랐으면 괜찮다). */
  get contractsWet(): boolean {
    return this.weather === 'rain' && !this.contractsDry;
  }

  /** 니카가 출전 중이면 확률이 「N할」로 보인다 */
  get oddsVisible(): boolean {
    return this.living('party').some((c) => this.data.characters[c.defId]?.oddsReader);
  }

  byId(id: string): Combatant {
    const c = this.byIdOrNull(id);
    if (!c) throw new Error(`없는 전투원: ${id}`);
    return c;
  }

  isActive(c: Combatant): boolean {
    return c.hp > 0 && !c.away;
  }

  /** 살아 있는 쪽. 우리 편에는 동행·수레도 든다(적이 노린다). */
  living(side: Side): Combatant[] {
    return (side === 'party' ? [...this.party, ...this.allies] : this.enemies).filter((c) => this.isActive(c));
  }

  /** 살아 있는 출전 동료(동행·수레 빼고) */
  livingMembers(): Combatant[] {
    return this.party.filter((c) => this.isActive(c));
  }

  livingBench(): Combatant[] {
    return this.bench.filter((c) => c.hp > 0 && !c.away);
  }

  isBroken(c: Combatant): boolean {
    return c.brokenUntil > 0 && c.brokenUntil >= this.round;
  }

  isHuman(c: Combatant): boolean {
    return !!(c.kind && this.data.kinds[c.kind]?.human);
  }

  findStatus(c: Combatant, id: string): StatusInst | undefined {
    return c.statuses.find((s) => s.id === id);
  }

  hasFlag(c: Combatant, flag: FlagKey): boolean {
    return c.statuses.some((s) => this.data.statuses[s.id]?.[flag]);
  }

  /** 한 번에 둘(좁은 길): 앞의 n 뒤에서 기다리는 적 — 노릴 수 없고 차례가 오지 않는다 */
  waiting(e: Combatant): boolean {
    const n = this.encounter.narrow;
    if (!n || e.side !== 'enemy' || !this.isActive(e) || e.objective) return false;
    return this.enemies.filter((x) => this.isActive(x) && !x.objective).indexOf(e) >= n;
  }

  /** 끝내는 술법이 들어 이 라운드가 끝나면 남은 적이 물러간다 */
  get finishing(): boolean {
    return this.finishArmed && !this.finishDone;
  }

  fieldActive(id: string): boolean {
    const f = this.fields.get(id);
    return !!f && this.round <= f.until;
  }

  /** 전장에 머무는 것(뚝새)과 그 마지막 라운드 */
  activeFields(): Array<{ id: string; until: number }> {
    return [...this.fields].filter(([id]) => this.fieldActive(id)).map(([id, f]) => ({ id, until: f.until }));
  }

  effStat(c: Combatant, stat: Stat): number {
    let v = c.base[stat];
    for (const s of c.statuses) {
      const def = this.data.statuses[s.id];
      const mod = def?.mods?.[stat] ?? 1;
      v *= def?.stackable ? Math.pow(mod, s.stacks ?? 1) : mod;
    }
    if (stat === 'spd' && c.lumps > 0) v = Math.max(1, v - lumpPenalty(c.lumps));
    return v;
  }

  affinity(att: Combatant, tgt: Combatant): Affinity {
    if (att.side !== 'party' || !tgt.kind) return null;
    if (att.strongVs.includes(tgt.kind)) return 'strong';
    if (att.weakVs.includes(tgt.kind)) return 'weak';
    return null;
  }

  gaugeCheck(gauge: number): UseCheck {
    if ((GAUGE_LEVELS as readonly number[]).includes(gauge)) return { ok: true };
    if (gauge >= 1 && gauge <= 3) return { ok: false, reason: '배운 적 없음' };
    return { ok: false, reason: '없는 눈금' };
  }

  attackCheck(actor: Combatant): UseCheck {
    if (this.findStatus(actor, 'dropped')) return { ok: false, reason: '지팡이를 떨궜다 — 「다시 줍기」뿐' };
    if (this.enemyTargets(actor, 'attack').length) return { ok: true };
    return { ok: false, reason: `${josa(actor.name, '은')} 사람을 겨누지 않는다 — 칠 수 있는 적이 없다` };
  }

  skillCheck(actor: Combatant, skillId: string): UseCheck {
    if (skillId === 'attack') return this.attackCheck(actor);
    const sk = this.data.skills[skillId];
    if (!sk || !actor.skills.includes(skillId)) return { ok: false, reason: '모르는 기술' };
    if (sk.effect.type === 'unwrap' && !this.findStatus(actor, 'wrapped')) return { ok: false, reason: '지팡이는 이미 풀었다' };
    if (sk.effect.type === 'bank' && this.routStage !== 1) return { ok: false, reason: '아직 지팡이를 쥐고 있다' };
    if (sk.effect.type !== 'unwrap' && !sk.free && this.hasFlag(actor, 'sealStaff')) {
      const seal = actor.statuses.map((s) => this.data.statuses[s.id]).find((d) => d?.sealStaff);
      return { ok: false, reason: seal?.sealReason ?? '지팡이가 천에 감겨 있다 — 먼저 「천 풀기」' };
    }
    if (sk.cost?.staff !== undefined && this.hasFlag(actor, 'sealStaffCost')) {
      const seal = actor.statuses.map((s) => this.data.statuses[s.id]).find((d) => d?.sealStaffCost);
      return { ok: false, reason: seal?.sealReason ?? '지팡이를 쓸 수 없다' };
    }
    if (this.lockedSkills.has(skillId)) return { ok: false, reason: this.lockReasons.get(skillId) ?? this.lockReason };
    const fin = this.encounter.finisher;
    if (fin?.skill === skillId) {
      if (this.finishArmed) return { ok: false, reason: '이미 했다 — 이 라운드가 끝나면 물러간다' };
      const early =
        (fin.allyBelow !== undefined && this.living('party').some((p) => !p.objective && p.hp > 0 && p.hp / p.maxHp < fin.allyBelow!)) ||
        (!!fin.withStatus && !!this.findStatus(actor, fin.withStatus));
      if (this.round < fin.from && !early) {
        const why = fin.allyBelow !== undefined ? ` — 동료가 HP ${Math.round(fin.allyBelow * 10)}할 아래면 바로` : fin.withStatus ? ' — 그물에 걸렸으면 바로' : '';
        return { ok: false, reason: `${fin.from}라운드부터 쓸 수 있다${why}` };
      }
    }
    if (sk.once && this.usedOnce.has(skillId)) return { ok: false, reason: '한 전투에 한 번 — 이미 썼다' };
    for (const need of sk.needsFront ?? []) {
      if (!this.party.some((p) => p.defId === need && this.isActive(p) && p.hp > 0)) {
        return { ok: false, reason: `${josa(this.data.characters[need]?.name ?? need, '이')} 출전해 서 있어야 한다 — 문을 열 사람이 없다` };
      }
    }
    if (sk.effect.type === 'bowl') {
      const greedy = this.living('enemy').find((e) => this.data.enemies[e.defId]?.greedy);
      if (greedy) return { ok: false, reason: `「전부다.」 — ${josa(greedy.name, '이')} 서 있는 동안은 아무도 받지 않는다` };
      if (!this.enemyTargets(actor, skillId).length) return { ok: false, reason: '굶은 사람이 없다' };
    }
    if (sk.effect.type === 'sweep' && !this.living('enemy').some((e) => !this.data.enemies[e.defId]?.boss)) {
      return { ok: false, reason: '판자 위에 아무도 없다' };
    }
    if (sk.effect.type === 'release' && !this.allyCandidates(actor, sk).length) return { ok: false, reason: '그물에 걸린 동료가 없다' };
    if (sk.effect.type === 'barricade' && !(this.escort && this.isActive(this.escort))) return { ok: false, reason: '지킬 수레가 없다' };
    if (actor.sealed.includes(skillId)) return { ok: false, reason: '건망 — 무엇을 하려 했는지 잊었다' };
    if (this.hasFlag(actor, 'mute')) {
      const form = actor.statuses.map((s) => this.data.statuses[s.id]).find((d) => d?.mute);
      return { ok: false, reason: `${josa(form?.name ?? '짐승', '은')} 말을 못 한다 — 술법을 쓸 수 없다` };
    }
    const reagent = sk.cost?.reagent ?? 0;
    if (reagent > (actor.resources.reagent ?? 0)) return { ok: false, reason: '시약이 모자라다' };
    if ((sk.cost?.paper ?? 0) > (actor.resources.paper ?? 0)) return { ok: false, reason: '부적 종이가 모자라다 — 마을에서 산다' };
    if (sk.effect.type === 'flee' && this.encounter.noEscape && this.encounter.escape?.skill !== skillId) {
      return { ok: false, reason: '도망칠 수 없는 싸움이다 — 길을 낼 데가 없다' };
    }
    if (sk.cost?.food && sk.cost.food > this.food) return { ok: false, reason: '내밀 먹이(식량)가 없다' };
    const missing = (sk.elements ?? []).filter((e) => !this.elements.includes(e));
    if (missing.length) {
      return { ok: false, reason: `이 전장에는 ${missing.map((e) => ELEMENT_NAMES[e]).join('·')}이 없다 — 있는 것만 빌린다` };
    }
    if (sk.summon && fin?.skill !== skillId) {
      const block = this.summonBlock(actor, sk);
      if (block) return { ok: false, reason: block };
    }
    if (sk.target === 'otherAlly' && this.allyCandidates(actor, sk).length === 0) {
      return {
        ok: false,
        reason: sk.effect.type === 'resupply' ? '채워 줄 동료가 없다 — 다른 동료의 지팡이·예물이 이미 가득하다' : '대상이 될 동료가 없다',
      };
    }
    if (sk.target === 'enemy' && this.enemyTargets(actor, skillId).length === 0) {
      if (sk.effect.type === 'pacify') return { ok: false, reason: '돌려보낼 수 있는 짐승이 없다' };
      if (sk.targetKind) return { ok: false, reason: `${this.data.kinds[sk.targetKind].name}이 없다` };
      if (sk.humansOnly) return { ok: false, reason: '조항을 들을 사람(무장·술사)이 없다 — 짐승·요괴·쇠틀은 계약서를 읽지 않는다' };
      return { ok: false, reason: '칠 수 있는 적이 없다' };
    }
    return { ok: true };
  }

  /** 정기를 값으로 받는 요괴인가(굴림·뚝새·쇠먹이·종이좀) */
  private drains(sk: SkillDef): boolean {
    return sk.bill?.status === SUMMON.drainStatus;
  }

  /** 이 요괴를 지금 부를 수 없는 까닭(부를 수 있으면 null) */
  private summonBlock(actor: Combatant, sk: SkillDef): string | null {
    const id = sk.summon!;
    if (this.summoned.includes(id)) return '이 전투에 이미 부른 요괴다 — 같은 요괴는 한 번만 부른다';
    if (this.drains(sk) && this.summoned.some((s) => this.drains(this.summonSkill(s)))) {
      return '정기를 받는 요괴(굴림·뚝새·쇠먹이·종이좀)는 한 전투에 하나만 — 더 부르면 오벨이 걷지 못한다';
    }
    if (this.lastSummons.includes(id)) return '지난 전투에 부른 요괴다 — 두 전투 연달아 부를 수 없다';
    if (this.contractsWet) return '비에 계약서가 젖었다 — 방수 먹임이 있어야 부를 수 있다';
    const stop = actor.statuses.map((s) => this.data.statuses[s.id]).find((d) => d?.noSummon);
    if (stop) return stop.desc;
    return null;
  }

  private summonSkill(summon: string): SkillDef {
    return Object.values(this.data.skills).find((s) => s.summon === summon)!;
  }

  /** 적 하나를 고르는 명령의 대상 후보(공격은 'attack'). */
  enemyTargets(actor: Combatant, skillId: string): Combatant[] {
    const sk = this.data.skills[skillId];
    let foes = this.living('enemy');
    if (sk?.targetKind) foes = foes.filter((e) => e.kind === sk.targetKind);
    if (sk?.humansOnly) foes = foes.filter((e) => this.isHuman(e));
    if (sk?.effect.type === 'pacify') foes = foes.filter((e) => !e.noPacify);
    if (actor.noHumans && sk?.effect.type === 'damage') foes = foes.filter((e) => !this.isHuman(e));
    if (sk?.effect.type === 'bowl') foes = foes.filter((e) => this.data.enemies[e.defId]?.starving);
    return foes.filter((e) => !this.waiting(e));
  }

  /** 동료에게 거는 술법의 대상 후보. 보급은 채울 것이 있는 동료만. */
  allyTargets(actor: Combatant, skillId: string): Combatant[] {
    return this.allyCandidates(actor, this.data.skills[skillId]);
  }

  fleeCheck(): UseCheck {
    if (this.encounter.noEscape) return { ok: false, reason: '물러설 수 없는 싸움이다 — 도주할 수 없다' };
    return { ok: true };
  }

  fleeChance(): number {
    const avg = (cs: Combatant[]) => cs.reduce((s, c) => s + this.effStat(c, 'spd'), 0) / Math.max(1, cs.length);
    const diff = avg(this.livingMembers()) - avg(this.living('enemy'));
    const chance = FLEE.base + diff * FLEE.perSpd + this.fleeFails * FLEE.perFail;
    return Math.min(FLEE.max, Math.max(FLEE.min, chance));
  }

  swapCheck(actor?: Combatant): UseCheck {
    if (this.encounter.solo) return { ok: false, reason: '결투다 — 증인은 끼어들 수 없다' };
    if (this.livingBench().length === 0) return { ok: false, reason: '대기 중인 동료가 없다' };
    if (actor && this.swapOuts(actor).length === 0) return { ok: false, reason: '이 싸움에서는 빠질 수 없다' };
    return { ok: true };
  }

  /** 교대로 내보낼 수 있는 출전 동료: 자기 자신, 또는 쓰러진 동료. 반드시 나가야 하는 동료(쇠 테의 켈리)는 내보낼 수 없다. */
  swapOuts(actor: Combatant): Combatant[] {
    const forced = this.encounter.forceFront ?? [];
    return [actor, ...this.party.filter((c) => c.hp <= 0 && c !== actor)].filter((c) => !forced.includes(c.defId) && c.away !== 'gone');
  }

  /** 전투에서 쓸 수 있는 도구 목록(가방에 있는 것). */
  battleItems(): string[] {
    return Object.keys(this.items).filter((id) => this.items[id] > 0 && this.data.items[id]?.battle);
  }

  itemCheck(actor: Combatant, itemId: string): UseCheck {
    const def = this.data.items[itemId];
    if (!def?.battle || (this.items[itemId] ?? 0) <= 0) return { ok: false, reason: '가방에 없다' };
    if (def.battle.user && def.battle.user !== actor.defId) {
      return { ok: false, reason: `${this.data.characters[def.battle.user]?.name ?? '다른 동료'}만 쓸 수 있다` };
    }
    if (!this.itemTargets(itemId).length) {
      const why = { heal: '치료할 동료가 없다', delay: '늦출 청구서가 없다', capture: '계약할 수 있는(무너진) 요괴가 없다' };
      return { ok: false, reason: why[def.battle.effect] };
    }
    return { ok: true };
  }

  /** 도구를 쓸 대상: 회복약 = 살아 있는 동료, 미룸 환 = 청구서가 있는 동료, 빈 계약지 = 무너진 계약 가능 요괴. */
  itemTargets(itemId: string): Combatant[] {
    const effect = this.data.items[itemId]?.battle?.effect;
    if (effect === 'heal') return this.living('party').filter((c) => !c.objective && c.hp < c.maxHp);
    if (effect === 'delay') return this.livingMembers().filter((c) => c.bills.length > 0);
    if (effect === 'capture') {
      return this.living('enemy').filter((e) => this.isBroken(e) && this.data.enemies[e.defId]?.capture);
    }
    return [];
  }

  captureChance(target: Combatant): number {
    return Math.min(CAPTURE.max, CAPTURE.base + (1 - target.hp / target.maxHp) * CAPTURE.perMissingHp);
  }

  pacifyChance(target: Combatant): number {
    const lost = 1 - target.hp / target.maxHp;
    const p =
      PACIFY.base +
      lost * PACIFY.perMissingHp +
      (this.findStatus(target, 'baited') ? PACIFY.bait : 0) +
      this.favor * PACIFY.perFavor -
      (target.hungry ? PACIFY.hungry : 0) -
      (target.leader ? PACIFY.leader : 0);
    return Math.min(PACIFY.max, Math.max(PACIFY.min, p));
  }

  /** 나눠 질 수 있는 청구서(이미 나눈 것, 미룬 아픔처럼 나눌 수 없는 것은 뺀다) */
  shareableBills(c: Combatant): Bill[] {
    return c.bills.filter((b) => !b.shared && b.debtRatio === undefined && !this.data.statuses[b.status]?.noShare);
  }

  shareCheck(actor: Combatant): UseCheck {
    if (this.lockedSkills.has('share')) return { ok: false, reason: '아직 「나눠 지기」를 모른다' };
    if (this.sharedRound === this.round) return { ok: false, reason: '나눠 지기는 라운드에 한 번' };
    if (!this.shareableBills(actor).length) return { ok: false, reason: '나눠 질 청구서가 없다' };
    if (this.livingMembers().length < 2) return { ok: false, reason: '나눌 동료가 없다' };
    return { ok: true };
  }

  /** 동료가 거절하는 이유(받아 주면 null). 원작의 기준 — 동의가 있는가, 거절할 수 있는가. */
  shareRefusal(partner: Combatant): string | null {
    const rule = this.shareBear ? SHARE_BEAR : SHARE;
    if (partner.hp < partner.maxHp * rule.refuseHpRatio) return '…지금은 안 돼요. (몸이 버티지 못한다)';
    if (partner.bills.length > rule.refuseBills) {
      return `…지금은 안 돼요. (청구서를 이미 ${rule.refuseBills === 2 ? '셋' : '넷'} 넘게 안고 있다)`;
    }
    return null;
  }

  orderPreview(): OrderPreview {
    const nextRound = this.round + 1;
    const spdNext = (c: Combatant): number => {
      let v = c.base.spd;
      for (const s of c.statuses) {
        const lasts = s.rounds > 1 || s.id === 'stiff' || s.id === 'guard';
        if (lasts) v *= this.data.statuses[s.id]?.mods?.spd ?? 1;
      }
      for (const b of c.bills) if (b.arriveRound === nextRound) v *= this.data.statuses[b.status]?.mods?.spd ?? 1;
      return c.lumps > 0 ? Math.max(1, v - lumpPenalty(c.lumps)) : v;
    };
    return {
      current: this.current,
      now: this.queue.filter((id) => this.isActive(this.byId(id))),
      next: this.orderFor(nextRound, this.priority, spdNext),
      nextBills: this.living('party').flatMap((p) =>
        p.bills.filter((b) => b.arriveRound === nextRound).map((b) => ({ who: p.id, status: b.status })),
      ),
    };
  }

  /** 전투가 끝났을 때 도착하지 않은 청구서는 피로로 정산된다(값은 사라지지 않는다). */
  settle(): SettlementLine[] {
    return this.members.map((p) => ({
      id: p.id,
      name: p.name,
      bench: this.bench.includes(p),
      hp: p.hp,
      maxHp: p.maxHp,
      unsettled: p.bills.map((b) => b.status),
      fatigue: p.bills.length,
      lumps: p.lumps,
      lumpsGained: p.lumps - (this.startLumps.get(p.id) ?? 0),
      erosion: p.erosion,
      offeringDebt: p.offeringDebt,
      resources: { ...p.resources },
      maxResources: { ...p.maxResources },
      cracked: p.cracked,
      ...(this.sharedBy.has(p.id) ? { shared: true } : {}),
    }));
  }

  /** 이번 전투에서 얻은 경험치(적 레벨 그대로, 레벨 차 보정 전): 쓰러뜨린 적 100%, 회유해 돌려보낸 짐승 60%, 달아난 적 0. */
  expEarned(): number {
    return expFromEnemies(this.fought(), undefined, this.data);
  }

  /** 끝난 전투의 적(정산·경험치 계산용). 멈춘 쇠(조사대 외골격)는 쓰러뜨린 것으로 친다. */
  fought(): FoughtEnemy[] {
    return this.enemies.map((e) => ({ defId: e.defId, level: e.level, away: e.away, ko: e.hp <= 0 || !!this.findStatus(e, 'stopped') }));
  }

  // ───────── 진행 ─────────

  step(): Step {
    if (this.outcome) return { kind: 'end', outcome: this.outcome };
    if (this.pending) return { kind: 'playerTurn', actor: this.pending };

    const ev: BattleEvent[] = [];
    if (!this.roundOpen) {
      this.openRound(ev);
      return { kind: 'events', events: ev };
    }
    const id = this.queue.shift();
    if (id === undefined) {
      this.closeRound(ev);
      return { kind: 'events', events: ev };
    }

    const c = this.byId(id);
    this.current = id;
    const ally = this.allies.includes(c);
    if (!this.isActive(c) || (c.side === 'party' && !this.party.includes(c) && !ally)) return { kind: 'events', events: ev };
    if (this.waiting(c)) return { kind: 'events', events: ev };

    this.removeStatus(c, 'guard', ev);
    if (this.isBroken(c)) {
      ev.push({ t: 'skip', who: id, reason: 'broken' });
      return { kind: 'events', events: ev };
    }
    const stiff = c.statuses.find((s) => this.data.statuses[s.id]?.skipTurn);
    if (stiff) {
      // 물을 잡고 있는 린처럼 줄지 않는 것(pinned)은 전투 내내 차례를 쓰지 못한다
      const pinned = !!this.data.statuses[stiff.id]?.pinned;
      if (!pinned) stiff.value = (stiff.value ?? 1) - 1;
      ev.push({ t: 'skip', who: id, reason: 'status', status: stiff.id });
      if (!pinned && (stiff.value ?? 0) <= 0) this.removeStatus(c, stiff.id, ev);
      return { kind: 'events', events: ev };
    }
    if (c.side === 'party') {
      if (c.guest) {
        this.guestTurn(c, ev);
        this.checkOutcome(ev);
        return { kind: 'events', events: ev };
      }
      const feral = c.statuses.find((s) => this.data.statuses[s.id]?.auto);
      if (feral) {
        this.feralTurn(c, feral, ev);
        this.checkOutcome(ev);
        return { kind: 'events', events: ev };
      }
      this.pending = c;
      return { kind: 'playerTurn', actor: c };
    }
    this.enemyTurn(c, ev);
    this.checkOutcome(ev);
    return { kind: 'events', events: ev };
  }

  submit(cmd: Command): BattleEvent[] {
    const actor = this.pending;
    if (!actor) throw new Error('지금은 명령을 받을 차례가 아니다');
    const check = this.validate(actor, cmd);
    if (!check.ok) throw new Error(check.reason);
    this.pending = null;

    const ev: BattleEvent[] = [];
    switch (cmd.type) {
      case 'attack':
        this.useSkill(actor, 'attack', undefined, cmd.target, ev);
        break;
      case 'guard':
        ev.push({ t: 'guard', who: actor.id });
        this.addStatus(actor, 'guard', PERMANENT, undefined, ev);
        break;
      case 'flee': {
        const chance = this.fleeChance();
        if (this.rng() < chance) {
          ev.push({ t: 'flee', who: actor.id, ok: true, chance });
          this.outcome = 'fled';
          ev.push({ t: 'end', outcome: 'fled' });
          return ev;
        }
        this.fleeFails += 1;
        ev.push({ t: 'flee', who: actor.id, ok: false, chance });
        break;
      }
      case 'swap':
        this.swap(this.byId(cmd.out), this.byId(cmd.in), ev);
        break;
      case 'item':
        this.useItem(actor, cmd, ev);
        break;
      case 'skill': {
        const sk = this.data.skills[cmd.skill];
        // 저울 없이(쇠 테의 바르트): 「달아서」를 골라도 급히 쓴다.
        const unweighed = sk.measure && cmd.measure === 'careful' && this.encounter.noScale === actor.defId;
        if (unweighed) ev.push({ t: 'noScale', who: actor.id });
        if (sk.measure && cmd.measure === 'careful' && !unweighed) {
          this.deferred.push({ actor: actor.id, cmd });
          ev.push({ t: 'deferred', who: actor.id, name: sk.name });
        } else {
          this.useSkill(actor, cmd.skill, cmd.gauge, cmd.target, ev, unweighed ? 'hasty' : (cmd.measure ?? 'hasty'));
        }
        break;
      }
    }
    this.checkOutcome(ev);
    return ev;
  }

  /**
   * 나눠 지기: 지금 차례인 동료의 청구서 하나를 다른 출전 동료와 나눈다. 행동을 쓰지 않는다(라운드에 한 번).
   * 동료가 거절하면 아무것도 바뀌지 않고, 이번 라운드에 다시 물을 수 있다.
   */
  shareBill(billUid: number, toId: string): BattleEvent[] {
    const actor = this.pending;
    if (!actor) throw new Error('지금은 나눠 질 수 없다');
    const check = this.shareCheck(actor);
    if (!check.ok) throw new Error(check.reason);
    const bill = this.shareableBills(actor).find((b) => b.uid === billUid);
    if (!bill) throw new Error('나눌 수 없는 청구서');
    const partner = this.livingMembers().find((c) => c.id === toId && c !== actor);
    if (!partner) throw new Error('나눌 동료가 없다');

    const status = bill.status;
    const refusal = this.shareRefusal(partner);
    if (refusal) return [{ t: 'share', from: actor.id, to: partner.id, status, ok: false, reason: refusal }];

    const def = this.data.statuses[bill.status];
    if (bill.damagePct !== undefined) bill.damagePct *= SHARE.hpRatio;
    if (def?.skipTurn) {
      bill.rounds = Math.max(1, bill.value ?? 1);
      bill.value = undefined;
      bill.status = SHARE.skipStatus;
    } else if (bill.rounds < PERMANENT) {
      bill.rounds = Math.ceil(bill.rounds / 2);
    }
    bill.shared = true;
    // 어귀의 말: 줄지는 않는다 — 받는 쪽 몫만 한 라운드 늦게 와서 둘이 한꺼번에 무너지지 않는다.
    const delay = this.shareBear ? SHARE_BEAR.partnerDelay : 0;
    partner.bills.push({ ...bill, uid: ++this.billSeq, arriveRound: bill.arriveRound + delay });
    this.sharedRound = this.round;
    return [{ t: 'share', from: actor.id, to: partner.id, status, ok: true }];
  }

  // ───────── 내부 ─────────

  private validate(actor: Combatant, cmd: Command): UseCheck {
    switch (cmd.type) {
      case 'flee':
        return this.fleeCheck();
      case 'guard':
        return { ok: true };
      case 'attack': {
        const a = this.attackCheck(actor);
        if (!a.ok) return a;
        if (!this.enemyTargets(actor, 'attack').some((c) => c.id === cmd.target)) {
          return { ok: false, reason: `${josa(actor.name, '은')} 그 대상을 칠 수 없다` };
        }
        return { ok: true };
      }
      case 'swap': {
        const s = this.swapCheck();
        if (!s.ok) return s;
        if (!this.swapOuts(actor).some((c) => c.id === cmd.out)) return { ok: false, reason: '내보낼 수 없는 동료' };
        if (!this.livingBench().some((c) => c.id === cmd.in)) return { ok: false, reason: '들어올 수 없는 동료' };
        return { ok: true };
      }
      case 'item': {
        const s = this.itemCheck(actor, cmd.item);
        if (!s.ok) return s;
        const target = this.itemTargets(cmd.item).find((c) => c.id === cmd.target);
        if (!target) return { ok: false, reason: '그 대상에게는 쓸 수 없다' };
        if (this.data.items[cmd.item].battle?.effect === 'delay' && !target.bills.some((b) => b.uid === cmd.bill)) {
          return { ok: false, reason: '늦출 청구서를 고르세요' };
        }
        return { ok: true };
      }
      case 'skill': {
        const s = this.skillCheck(actor, cmd.skill);
        if (!s.ok) return s;
        const sk = this.data.skills[cmd.skill];
        if ((sk.target === 'ally' || sk.target === 'otherAlly') && cmd.target !== undefined) {
          if (!this.allyCandidates(actor, sk).some((c) => c.id === cmd.target)) {
            return { ok: false, reason: `${this.byIdOrNull(cmd.target)?.name ?? '그 대상'}에게는 쓸 수 없다` };
          }
        }
        if (sk.target === 'enemy' && cmd.target !== undefined) {
          if (!this.enemyTargets(actor, cmd.skill).some((c) => c.id === cmd.target)) {
            return { ok: false, reason: `${this.byIdOrNull(cmd.target)?.name ?? '그 대상'}에게는 쓸 수 없다` };
          }
        }
        if (sk.gauge) {
          if (cmd.gauge === undefined) return { ok: false, reason: '눈금을 고르세요' };
          return this.gaugeCheck(cmd.gauge);
        }
        return { ok: true };
      }
    }
  }

  private byIdOrNull(id: string): Combatant | null {
    return [...this.party, ...this.bench, ...this.allies, ...this.enemies].find((x) => x.id === id) ?? null;
  }

  private openRound(ev: BattleEvent[]): void {
    this.round += 1;
    this.roundOpen = true;
    ev.push({ t: 'round', round: this.round });

    for (const e of this.enemies) {
      if (this.isActive(e) && e.brokenUntil > 0 && this.round > e.brokenUntil && !this.findStatus(e, 'stopped')) {
        e.brokenUntil = 0;
        e.breakPts = e.breakMax;
        ev.push({ t: 'breakRestore', who: e.id });
      }
    }
    const due = this.strikes.filter((s) => s.round <= this.round);
    this.strikes = this.strikes.filter((s) => s.round > this.round);
    for (const s of due) this.resolveStrike(s, ev);

    for (const p of this.members) {
      if (p.hp <= 0) continue;
      const bills = p.bills.filter((b) => b.arriveRound <= this.round);
      p.bills = p.bills.filter((b) => b.arriveRound > this.round);
      for (const b of bills) {
        ev.push({ t: 'billArrive', who: p.id, status: b.status });
        if (this.billDamage(p, b, ev)) break;
        if (this.data.statuses[b.status]?.sealSkill) this.sealSkill(p, ev);
        this.addStatus(p, b.status, b.rounds, b.value, ev);
      }
    }
    this.checkOutcome(ev);
    if (this.outcome) return;
    this.lureReturn(ev);
    this.swampRoundStart(ev);
    for (const e of this.living('enemy')) if (!e.objective && !this.waiting(e)) e.intent = this.chooseAction(e);
    this.queue = this.orderFor(this.round, this.priority);
    this.priority = new Set();
  }

  /** 청구서에 딸린 피해. 미뤄 둔 아픔은 이때 한꺼번에 오고, 다시 차단할 수 없다. 쓰러졌으면 true. */
  private billDamage(p: Combatant, b: Bill, ev: BattleEvent[]): boolean {
    let amount = b.damagePct ? Math.max(1, Math.round(p.maxHp * b.damagePct)) : 0;
    let debt: number | undefined;
    if (b.debtRatio !== undefined) {
      debt = p.painDebt;
      amount = Math.max(amount, Math.round(p.painDebt * b.debtRatio));
      p.painDebt = 0;
    }
    if (amount <= 0) return false;
    p.hp = b.lethal ? Math.max(0, p.hp - amount) : Math.max(1, p.hp - amount);
    ev.push({ t: 'billHurt', who: p.id, amount, hp: p.hp, debt });
    if (p.hp > 0) return false;
    this.knockOut(p, ev);
    return true;
  }

  private closeRound(ev: BattleEvent[]): void {
    const deferred = this.deferred;
    this.deferred = [];
    for (const d of deferred) {
      if (this.outcome) break;
      const actor = this.byId(d.actor);
      if (!this.isActive(actor) || !this.party.includes(actor)) {
        ev.push({ t: 'fizzle', who: actor.id, name: this.data.skills[d.cmd.skill].name });
        continue;
      }
      this.current = actor.id;
      this.useSkill(actor, d.cmd.skill, d.cmd.gauge, d.cmd.target, ev, 'careful');
      this.checkOutcome(ev);
    }
    this.current = null;
    if (!this.outcome) {
      for (const c of [...this.members, ...this.allies, ...this.enemies]) {
        if (!this.isActive(c)) continue;
        for (const s of [...c.statuses]) {
          if (s.rounds >= PERMANENT) continue;
          s.rounds -= 1;
          if (s.rounds <= 0) this.removeStatus(c, s.id, ev);
        }
      }
      for (const [id, f] of this.fields) {
        if (f.until <= this.round) {
          this.fields.delete(id);
          ev.push({ t: 'fieldOff', field: id });
        }
      }
      this.checkHoldOut(ev);
      this.swampRoundEnd(ev);
      this.lureRoundEnd(ev);
      this.howlRoundEnd(ev);
      this.withdrawRoundEnd(ev);
      this.cowedRoundEnd(ev);
      this.routRoundEnd(ev);
      this.escapeRoundEnd(ev);
      this.tallyRoundEnd(ev);
      this.finishRoundEnd(ev);
    }
    this.roundOpen = false;
  }

  private armFinish(skill: string, ev: BattleEvent[]): void {
    if (this.finishArmed) return;
    this.finishArmed = true;
    ev.push({ t: 'finishSet', skill });
  }

  /** 끝내는 술법(판자 깨기 · 굴림 · 쇠먹이): 든 라운드가 끝나면 남은 적이 모두 물러간다(이긴다). */
  private finishRoundEnd(ev: BattleEvent[]): void {
    const fin = this.encounter.finisher;
    if (!fin || !this.finishArmed || this.finishDone || this.outcome) return;
    this.finishDone = true;
    ev.push({ t: 'finish', skill: fin.skill, note: fin.note });
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
    this.checkOutcome(ev);
  }

  /** 셈(2그램): 바르트가 대기석에 있으면 통 앞에서 라운드마다 잰다. */
  private tallyRoundEnd(ev: BattleEvent[]): void {
    const t = this.encounter.tally;
    if (!t || this.outcome) return;
    const by = this.bench.find((p) => p.defId === t.by && p.hp > 0 && !p.away);
    if (by) this.addTally(t.bench, 'bench', by, ev);
  }

  /** 셈이 오른다. 다 차면 건넌다 — 남은 적은 물러가고 이긴다. */
  private addTally(n: number, how: 'bench' | 'skill', who: Combatant, ev: BattleEvent[]): void {
    const t = this.encounter.tally;
    if (!t || this.outcome || n <= 0) return;
    this.tally = Math.min(t.goal, this.tally + n);
    ev.push({ t: 'tally', count: this.tally, goal: t.goal, by: how, who: who.id });
    if (this.tally < t.goal) return;
    ev.push({ t: 'tallyDone', count: this.tally, goal: t.goal });
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
    this.checkOutcome(ev);
  }

  /** 한 번에 둘: 앞이 비면 뒤의 적이 올라온다(한 번만 알린다). */
  private stepUps(ev: BattleEvent[]): void {
    if (!this.encounter.narrow) return;
    for (const e of this.enemies) {
      if (!this.isActive(e) || e.objective || this.waiting(e) || this.fronted.has(e.id)) continue;
      this.fronted.add(e.id);
      ev.push({ t: 'stepUp', who: e.id });
    }
  }

  /** 물러감(레크의 「계약서.」 · 린이 인사해 둔 돌담): 정한 라운드가 끝나면 남은 적이 모두 물러간다(이긴다). */
  private withdrawRoundEnd(ev: BattleEvent[]): void {
    const w = this.encounter.withdraw;
    if (!w || this.outcome || this.round !== w.rounds) return;
    if (w.needs && !this.members.some((m) => m.defId === w.needs)) return;
    ev.push({ t: 'withdraw', by: w.by });
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
    this.checkOutcome(ev);
  }

  /** 꼬리를 만다(두 방): 고슈가 출전해 서 있으면 정한 라운드가 끝날 때 개가 모두 물러간다. */
  private cowedRoundEnd(ev: BattleEvent[]): void {
    const c = this.encounter.cowed;
    if (!c || this.outcome || this.round !== c.round) return;
    if (!this.party.some((p) => p.defId === c.by && this.isActive(p) && p.hp > 0)) return;
    const dogs = this.living('enemy').filter((e) => e.defId === c.enemy);
    if (!dogs.length) return;
    ev.push({ t: 'cowed', by: c.by, enemies: dogs.map((d) => d.id) });
    for (const d of dogs) this.leave(d, 'fled', ev);
    this.checkOutcome(ev);
  }

  /** 우두머리(남색 코트)가 쓰러지거나 묶이면 남은 적이 무기를 내려놓는다. */
  private checkSurrender(ev: BattleEvent[]): void {
    const id = this.encounter.surrender;
    if (!id || this.surrendered) return;
    const leader = this.enemies.find((e) => e.defId === id);
    if (!leader || leader.away) return;
    if (leader.hp > 0 && !this.findStatus(leader, 'bound')) return;
    this.surrendered = true;
    ev.push({ t: 'surrender', who: leader.id });
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
  }

  /** 고슈 「…내가」(쇠 테): 1라운드가 끝나면 늑대가 되어 쇠뇌병을 숲으로 끌고 간다. 고슈는 돌아오지 않는다. */
  private lureRoundEnd(ev: BattleEvent[]): void {
    const lure = this.encounter.rout?.lure;
    if (!lure || this.outcome || this.round !== 1) return;
    const by = this.members.find((p) => p.defId === lure.by && p.hp > 0 && !p.away);
    if (!by) return;
    const foes = this.living('enemy')
      .filter((e) => e.defId === lure.enemy)
      .slice(0, lure.count);
    for (const e of foes) {
      e.away = 'lured';
      e.intent = null;
      e.charged = null;
      e.statuses = e.statuses.filter((s) => s.id !== 'charging');
    }
    this.lured = foes.map((e) => e.id);
    by.away = 'gone';
    by.bills = [];
    by.statuses = [];
    ev.push({ t: 'lure', who: by.id, enemies: this.lured, back: lure.back });
    this.checkOutcome(ev);
  }

  /** 끌려갔던 적이 같은 덤불로 돌아온다(숲은 사람을 들이지 않았다). */
  private lureReturn(ev: BattleEvent[]): void {
    const lure = this.encounter.rout?.lure;
    if (!lure || this.round !== lure.back || !this.lured.length) return;
    const back = this.lured.map((id) => this.byId(id)).filter((e) => e.away === 'lured' && e.hp > 0);
    for (const e of back) e.away = null;
    this.lured = [];
    if (back.length) ev.push({ t: 'return', who: back.map((e) => e.id) });
  }

  /** 늑대 울음(지금은 안 써): 짐승은 모두 끌려가고, 냄새를 잃은 사람은 물러간다. */
  private howlRoundEnd(ev: BattleEvent[]): void {
    const at = this.encounter.wolfHowl;
    if (at === undefined || this.outcome || this.round !== at) return;
    const beasts = this.living('enemy').filter((e) => e.kind === 'beast');
    ev.push({ t: 'howl', beasts: beasts.map((e) => e.id) });
    for (const e of beasts) this.leave(e, 'lured', ev);
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
    this.checkOutcome(ev);
  }

  /** 지는 전투: 정한 라운드가 끝나도록 버텼으면 방패로 넘어간다. */
  private routRoundEnd(ev: BattleEvent[]): void {
    const rout = this.encounter.rout;
    if (!rout || this.outcome || this.routStage !== 0 || this.round < rout.rounds) return;
    this.raiseShield('rounds', ev);
  }

  /** 빠져나가기(기록에 없는): 라운드를 다 버텼거나 서기가 적는 동안이면 빠져나간다(이긴 것 — 남은 적은 경험치가 없다). */
  private escapeRoundEnd(ev: BattleEvent[]): void {
    const esc = this.encounter.escape;
    if (!esc || this.outcome || (!this.escapeNow && this.round < esc.rounds)) return;
    ev.push({ t: 'escape', by: this.escapeNow ? 'scribe' : 'rounds' });
    this.outcome = 'win';
    this.pending = null;
    ev.push({ t: 'end', outcome: 'win' });
  }

  /**
   * 방패(쇠 테): 지휘자 「무기를 내려놓으시오.」 — 켈리가 지팡이를 떨군다(「예. 알겠습니다.」).
   * 켈리의 명령판에는 「다시 줍기 — 둑을 친다」 하나만 남는다. 켈리가 없으면 그대로 패주.
   */
  private raiseShield(by: 'stopped' | 'rounds' | 'alone', ev: BattleEvent[]): void {
    const rout = this.encounter.rout!;
    this.routStage = 1;
    const kelly = this.members.find((p) => p.defId === this.encounter.spare && p.hp > 0 && !p.away);
    if (!kelly) {
      this.endRouted(ev);
      return;
    }
    if (!this.party.includes(kelly)) {
      const out = this.party.find((c) => c.hp <= 0 || c.away) ?? this.party[this.party.length - 1];
      this.swap(out, kelly, ev);
    }
    kelly.skills = [rout.bank];
    this.addStatus(kelly, 'dropped', PERMANENT, undefined, ev);
    ev.push({ t: 'shield', who: kelly.id, by });
  }

  private endRouted(ev: BattleEvent[]): void {
    this.routStage = 2;
    this.outcome = 'routed';
    this.pending = null;
    ev.push({ t: 'end', outcome: 'routed' });
  }

  /** 목표형: 정한 라운드를 다 버티면 남은 적은 물러가고 이긴다. */
  private checkHoldOut(ev: BattleEvent[]): void {
    const escort = this.escort;
    const def = this.encounter.escort;
    if (!escort || !def || !this.isActive(escort) || this.round < def.rounds) return;
    ev.push({ t: 'holdOut', rounds: def.rounds });
    for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
    this.checkOutcome(ev);
  }

  private orderFor(round: number, priority: Set<string>, spdOf = (c: Combatant) => this.effStat(c, 'spd')): string[] {
    const all = this.combatants;
    return all
      .filter((c) => this.isActive(c) && !c.objective && !this.waiting(c))
      .sort(
        (a, b) =>
          Number(priority.has(b.id)) - Number(priority.has(a.id)) ||
          spdOf(b) - spdOf(a) ||
          (a.side === 'party' ? 0 : 1) - (b.side === 'party' ? 0 : 1) ||
          all.indexOf(a) - all.indexOf(b),
      )
      .map((c) => c.id)
      .filter((id) => {
        const c = this.byId(id);
        return !(c.brokenUntil > 0 && c.brokenUntil >= round) || round === this.round;
      });
  }

  private useSkill(
    actor: Combatant,
    skillId: string,
    gauge: number | undefined,
    targetId: string | undefined,
    ev: BattleEvent[],
    measure?: MeasureMode,
  ): void {
    const base = this.data.skills[skillId];
    const pecked = actor.side === 'party' && skillId !== 'attack' && this.fieldActive('ttuksae');
    ev.push({ t: 'act', who: actor.id, name: base.name, skill: skillId, gauge });
    // 대상이 없으면 값을 치르기 전에 그만둔다(조준 불능 기술은 값을 치른 뒤에 착탄을 정한다).
    const aimed = base.effect.scatter ? null : this.targetsFor(actor, base, skillId, targetId);
    if (aimed && aimed.length === 0 && base.target !== 'none') {
      ev.push({ t: 'fizzle', who: actor.id, name: base.name });
      return;
    }
    let powerMul = base.measure ? this.applyMeasure(actor, measure ?? 'hasty', ev) : 1;
    if (base.summon) {
      this.summoned.push(base.summon);
      ev.push({ t: 'summon', who: actor.id, summon: base.summon });
    }
    powerMul *= this.payCosts(actor, base, gauge, ev, skillId);
    if (base.once) this.usedOnce.add(skillId);
    if (base.share) this.payShare(actor, ev);

    let sk = base;
    let eff = base.effect;
    let targets = aimed ?? this.scatterTarget(actor, eff.scatter!, ev);
    // 유안의 부적: 오자면 쓰인 대로 — 이름과 다른 것이 나온다.
    const alt = base.talisman?.alt && this.rng() < this.misfireChance(actor, base) ? base.talisman.alt : null;
    if (alt) {
      ev.push({ t: 'misfire', who: actor.id, name: base.name, alt: alt.name });
      sk = { ...base, name: alt.name, target: alt.target === 'randomAlly' ? 'ally' : alt.target, effect: alt.effect, talisman: undefined };
      eff = alt.effect;
      targets = this.misfireTargets(actor, alt.target, targets);
      if (alt.sleepless) this.stats.sleepless = true;
    }
    // 켈리의 강화·폭발은 주변을 부순다(마을 안이면 배상금).
    if (actor.detonates) this.stats.wreck += (sk.cost?.staff !== undefined ? 1 : 0) + (eff.explodePower || eff.scatter ? 2 : 0);
    switch (eff.type) {
      case 'damage': {
        const power = scaleValue(eff.power, gauge, 1) * powerMul;
        // 흔한 막대기의 첫 타격(버팀 2) / 늪의 물길(중량 찍기 등 버팀 +1)
        const stick = skillId === 'attack' && !!this.findStatus(actor, 'stick');
        const breakAny = stick ? STICK.breakHit : (eff.breakAny ?? 0) + (this.swampBonus(skillId) ? 1 : 0);
        if (eff.randomHits) {
          for (let h = 0; h < eff.randomHits; h++) {
            const foes = this.living('enemy').filter((e) => !this.waiting(e));
            if (!foes.length) break;
            this.hit(actor, pick(this.rng, foes), eff.stat ?? 'atk', power, breakAny, ev);
          }
          break;
        }
        for (const t of targets) {
          // 관절 타격: 쇠(외골격)는 이음매만 친다 — 위력 · 버팀이 바뀌고 방어를 무시한다
          const vs = eff.vsKind && t.kind === eff.vsKind.kind ? eff.vsKind : undefined;
          const p = vs?.power !== undefined ? vs.power * powerMul : power;
          const b = vs?.breakAny ?? breakAny;
          for (let h = 0; h < (eff.hits ?? 1) && t.hp > 0; h++) {
            this.hit(actor, t, eff.stat ?? 'atk', p, b, ev, { vsBrokenBonus: eff.vsBrokenBonus, ignoreDef: vs?.ignoreDef, nonLethal: eff.nonLethal });
          }
          if (eff.status && t.hp > 0) {
            const value = eff.explodePower
              ? Math.round(this.effStat(actor, 'mag') * eff.explodePower * powerMul)
              : eff.statusValue !== undefined
                ? scaleValue(eff.statusValue, gauge, 0)
                : undefined;
            this.addStatus(t, eff.status, scaleValue(eff.statusRounds, gauge, 1), value, ev);
          }
        }
        if (stick) this.snapStick(actor, ev);
        break;
      }
      case 'unwrap':
        for (const id of ['wrapped', 'stick', 'bareHands']) this.removeStatus(actor, id, ev);
        actor.skills = actor.skills.filter((s) => s !== skillId);
        ev.push({ t: 'unwrap', who: actor.id });
        break;
      case 'status':
        this.applyStatusEffect(actor, sk, eff, targets, gauge, ev);
        // 좁은 길: 길이 좁아 우리 편도 하나씩 받는다(넘어져라 — 「…저쪽만 8할이었는데요」)
        if (this.encounter.narrow && sk.narrowSplash && eff.status) {
          for (const p of this.livingMembers()) {
            if (this.rng() < sk.narrowSplash) this.addStatus(p, eff.status, scaleValue(eff.statusRounds, gauge, 1), eff.statusValue !== undefined ? scaleValue(eff.statusValue, gauge, 0) : undefined, ev);
          }
        }
        // 반응: 칼을 뽑아 든 적(제25조)이 있으면 다음 라운드 그 칼까지 기다린다
        if (eff.status === 'reacting' && this.living('enemy').some((e) => e.charged?.reactBreak)) {
          const r = this.findStatus(actor, 'reacting');
          if (r && r.rounds < PERMANENT) r.rounds += 1;
        }
        break;
      case 'heal':
        for (const t of targets) {
          this.heal(actor, t, scaleValue(eff.power, gauge, 1) * powerMul, eff.stat ?? 'mag', eff.receiverStatus, ev, eff.hpPct);
          if (eff.cleanse) this.cleanse(t, eff.cleanse, ev);
        }
        break;
      case 'barrier':
        this.raiseBarrier(actor, eff, targets[0], ev);
        break;
      case 'resupply':
        this.resupply(actor, eff, targets[0], ev);
        break;
      case 'pacify':
        this.pacify(actor, targets[0], ev);
        break;
      case 'scheduled':
        this.schedule(actor, eff, ev, skillId);
        break;
      case 'field':
        this.openField(actor, eff, ev);
        break;
      case 'ironEat':
        this.ironEat(actor, sk, eff, ev);
        break;
      case 'bank':
        ev.push({ t: 'bank', who: actor.id });
        this.endRouted(ev);
        break;
      case 'barricade':
        // 짐수레 뒤집기: 지키는 수레 앞을 막고, 적 전체 버팀을 깎는다
        for (const a of this.allies.filter((x) => x.objective && this.isActive(x))) {
          this.addStatus(a, eff.status!, scaleValue(eff.statusRounds, gauge, 1), undefined, ev);
        }
        for (const e of this.living('enemy')) this.chipBreak(e, eff.breakAny ?? 1, ev);
        break;
      case 'release':
        for (const t of targets) {
          if (!this.findStatus(t, eff.status!)) continue;
          this.removeStatus(t, eff.status!, ev);
          ev.push({ t: 'release', who: t.id, from: actor.id, status: eff.status! });
        }
        break;
      case 'sweep': {
        // 판자 깨기: 우두머리(저쪽 둑)만 빼고 판자 위의 사람은 모두 물로 — 죽지 않는다
        const off = this.living('enemy').filter((e) => !this.data.enemies[e.defId]?.boss);
        ev.push({ t: 'sweep', who: actor.id, enemies: off.map((e) => e.id) });
        for (const e of off) this.leave(e, 'sent', ev);
        break;
      }
      case 'tally':
        // 2그램: 통을 재고, 쇠뇌병은 「잠깐」에 숨을 참는다
        for (const e of this.living('enemy')) {
          if (eff.status && eff.only?.includes(e.defId)) this.addStatus(e, eff.status, scaleValue(eff.statusRounds, gauge, PERMANENT), scaleValue(eff.statusValue, gauge, 1), ev);
        }
        this.addTally(eff.amount ?? 0, 'skill', actor, ev);
        break;
      case 'bowl':
        for (const t of targets) {
          ev.push({ t: 'bowl', who: actor.id, target: t.id });
          this.leave(t, 'sent', ev);
        }
        break;
      case 'finish':
        // 접촉 폭발 · 짐칸 뒤집기 · 문 닫기: 끝내는 술법으로만 듣는다(아래 armFinish)
        break;
      case 'flee':
        // 빠져나가는 전투(한패구나)의 길잡이는 아래에서 빠져나가기로 처리한다.
        if (this.encounter.escape?.skill === skillId) break;
        ev.push({ t: 'flee', who: actor.id, ok: true, chance: 1 });
        this.outcome = 'fled';
        this.pending = null;
        ev.push({ t: 'end', outcome: 'fled' });
        return;
    }
    if (sk.gauge) this.stats.gaugeUses[actor.defId] = (this.stats.gaugeUses[actor.defId] ?? 0) + 1;
    // 끝내는 술법(판자 깨기 · 쇠먹이): 이 라운드가 끝나면 남은 적이 물러간다. 굴림은 바위가 떨어질 때.
    if (this.encounter.finisher?.skill === skillId && eff.type !== 'scheduled') this.armFinish(skillId, ev);
    // 서기 「본 것을 적어라. 끝까지」(기록에 없는) · 유안의 바람의 길잡이(한패구나): 적이 남은 행동을 잃고 이 라운드가 끝나면 빠져나간다.
    if (this.encounter.escape?.skill === skillId && !this.escapeNow) {
      this.escapeNow = true;
      ev.push({ t: 'scribe', who: actor.id, skill: skillId });
      this.queue = this.queue.filter((id) => this.byId(id).side === 'party');
      for (const e of this.living('enemy')) e.intent = null;
    }

    if (eff.selfStatus) this.addStatus(actor, eff.selfStatus.status, eff.selfStatus.rounds ?? 1, eff.selfStatus.value, ev);
    if (eff.alsoFoes) for (const e of this.living('enemy')) this.addStatus(e, eff.alsoFoes.status, eff.alsoFoes.rounds, undefined, ev);
    if (eff.priorityNext) this.priority.add(actor.id);
    for (const bill of [...(sk.bill ? [sk.bill] : []), ...(sk.bills ?? [])]) this.issueBill(actor, bill, gauge, ev);
    if (pecked && this.isActive(actor)) this.peckAlly(actor, ev);
  }

  /** 즉시 치르는 값. 돌려주는 값은 위력 배율(금 간 지팡이 ×0.7). */
  private payCosts(actor: Combatant, sk: SkillDef, gauge: number | undefined, ev: BattleEvent[], skillId?: string): number {
    let mul = 1;
    const cost = this.costOf(sk);
    if (!cost) return mul;
    if (cost.staff !== undefined) {
      if (skillId && this.allotFree(actor, skillId)) {
        this.allotUsed.add(skillId);
        ev.push({ t: 'allot', who: actor.id, skill: skillId });
      } else mul *= this.payStaff(actor, scaleValue(cost.staff, gauge, 0), ev);
      // 식량은 켈리 강화의 연료 — 굶주리면 강화는 쓰되 힘이 덜 실린다.
      if (this.starving) mul *= BODY.starvingEnhance;
    }
    if (cost.reagent) this.spend(actor, 'reagent', cost.reagent, ev);
    if (cost.paper) {
      this.spend(actor, 'paper', cost.paper, ev);
      this.stats.paper[actor.defId] = (this.stats.paper[actor.defId] ?? 0) + cost.paper;
    }
    if (cost.food) {
      this.food -= cost.food;
      ev.push({ t: 'cost', who: actor.id, resource: 'food', amount: cost.food, left: this.food });
    }
    if (cost.offering) {
      const have = actor.resources.offering ?? 0;
      const pay = Math.min(have, cost.offering);
      if (pay > 0) this.spend(actor, 'offering', pay, ev);
      if (have < cost.offering) {
        actor.offeringDebt = true;
        ev.push({ t: 'offeringDebt', who: actor.id });
      }
    }
    if (cost.hpPct) {
      const amount = Math.max(1, Math.round(actor.maxHp * cost.hpPct));
      actor.hp = Math.max(1, actor.hp - amount);
      ev.push({ t: 'cost', who: actor.id, resource: 'hp', amount, left: actor.hp });
    }
    if (cost.erosion) this.addErosion(actor, cost.erosion, ev);
    return mul;
  }

  /** 이 술법의 값 — 함께 서 있으면 싸지는 동료가 있으면 그 값(판자 깨기 — 린의 바람) */
  costOf(sk: SkillDef): SkillDef['cost'] {
    const w = sk.cheaperWith;
    return w && this.party.some((p) => p.defId === w.member && this.isActive(p) && p.hp > 0) ? w.cost : sk.cost;
  }

  /**
   * 여섯 번째 — 나눠 낸 값: 서 있는 다른 동료가 저마다 하나씩 낸다(낼 것이 없으면 HP). 낸 동료는 전투가 끝나면 피로 +1.
   * 「유안이 방향을 열고, 바르트가 잉여를 받고, 린이 바람을 대고, 니카가 확률을 떠안고, 오벨이 시간을 벌고, 고슈가 길을 읽는다.」
   */
  private payShare(actor: Combatant, ev: BattleEvent[]): void {
    const paid: Array<{ who: string; what: string }> = [];
    this.sharedBy.add(actor.id);
    for (const p of this.party) {
      if (p === actor || p.objective || !this.isActive(p) || p.hp <= 0) continue;
      const c = SIXTH.cost[p.defId];
      let what: string;
      if (c?.resource && (p.resources[c.resource] ?? 0) >= c.amount!) {
        this.spend(p, c.resource, c.amount!, ev);
        if (c.resource === 'paper') this.stats.paper[p.defId] = (this.stats.paper[p.defId] ?? 0) + c.amount!;
        what = c.label;
      } else if (c?.erosion && p.erodes) {
        this.addErosion(p, c.erosion, ev);
        what = c.label;
      } else if (c?.status) {
        this.addStatus(p, c.status, c.rounds ?? PERMANENT, c.rounds ? undefined : 1, ev);
        what = c.label;
      } else {
        const amount = Math.max(1, Math.round(p.maxHp * SIXTH.hpPct));
        p.hp = Math.max(1, p.hp - amount);
        ev.push({ t: 'cost', who: p.id, resource: 'hp', amount, left: p.hp });
        what = `HP ${amount}`;
      }
      this.sharedBy.add(p.id);
      paid.push({ who: p.id, what });
    }
    ev.push({ t: 'sixthShare', who: actor.id, paid });
  }

  private spend(actor: Combatant, resource: string, amount: number, ev: BattleEvent[]): void {
    actor.resources[resource] = (actor.resources[resource] ?? 0) - amount;
    ev.push({ t: 'cost', who: actor.id, resource, amount, left: actor.resources[resource] });
  }

  /** 강화 배분표: 오벨이 출전해 서 있으면 켈리의 첫 속도 · 첫 근력 강화는 지팡이가 들지 않는다(각 한 번) */
  allotFree(actor: Combatant, skillId: string): boolean {
    if (!this.allot || actor.defId !== ALLOT.user || !(ALLOT.skills as readonly string[]).includes(skillId) || this.allotUsed.has(skillId)) return false;
    return this.party.some((p) => p.defId === ALLOT.by && this.isActive(p) && p.hp > 0);
  }

  /** 이 술법이 이 전투에서 잠겼는가(계약 제2조 — 폭발 · 폭파) */
  locked(skillId: string): boolean {
    return this.lockedSkills.has(skillId);
  }

  /** 지키는 수레가 잃은 몫(0~1) — 호송: 여정이 잃은 수레를 센다 */
  escortLost(): number {
    const e = this.escort;
    return e ? Math.min(1, Math.max(0, 1 - e.hp / e.maxHp)) : 0;
  }

  /**
   * 유안의 부적이 오자 날 확률: 부적마다 정한 값. 바르트가 출전해 있으면 획을 같이 세어 1할 덜(최소 5푼). 오자가 없는 부적은 0.
   */
  misfireChance(actor: Combatant, sk: SkillDef): number {
    const base = sk.talisman?.alt ? sk.talisman.misfire : 0;
    if (base <= 0) return 0;
    const bart = this.party.some((p) => p !== actor && p.defId === TALISMAN.partner && this.isActive(p) && p.hp > 0);
    return Math.max(TALISMAN.min, base - (bart ? TALISMAN.partnerCut : 0));
  }

  /** 오자로 나온 것의 대상: 출전 동료 전체 · 적 전체 · 동료 하나(무작위) · 그 밖은 원래 대상 */
  private misfireTargets(actor: Combatant, target: TalismanTarget, aimed: Combatant[]): Combatant[] {
    const friends = this.living(actor.side).filter((c) => !c.objective);
    switch (target) {
      case 'allAllies':
        return friends;
      case 'allEnemies':
        return this.living(actor.side === 'party' ? 'enemy' : 'party');
      case 'randomAlly':
        return friends.length ? [pick(this.rng, friends)] : [];
      case 'self':
        return [actor];
      default:
        return aimed;
    }
  }

  /**
   * 되돌아올 확률: 기본 × 판돈(두 배 — 판 경험 2단계면 그대로) + 이 전투에서 운이 기운 몫(BACKFIRE_DRIFT). 9할 5푼까지.
   * raised를 주지 않으면 지금 판돈을 받고 있는지로 본다(기술 메뉴 표시용).
   */
  backfireChance(actor: Combatant, sk: SkillDef, raised = !!(sk.curse || sk.luck) && !!this.findStatus(actor, 'raised')): number {
    const base = sk.effect.backfire ?? 0;
    if (!base) return 0;
    const bfMul = raised && this.luckStage < 2 ? 2 : 1;
    return Math.min(0.95, base * bfMul + (this.drift.get(actor.id) ?? 0));
  }

  private applyStatusEffect(
    actor: Combatant,
    sk: SkillDef,
    eff: SkillEffect,
    targets: Combatant[],
    gauge: number | undefined,
    ev: BattleEvent[],
  ): void {
    // 판돈 올리기: 다음 저주·확률 버프 하나의 확률·기간·되돌아옴이 모두 두 배가 된다.
    const raised = sk.curse || sk.luck ? this.findStatus(actor, 'raised') : undefined;
    const mul = raised ? 2 : 1;
    if (raised) this.removeStatus(actor, 'raised', ev);
    const def = eff.status ? this.data.statuses[eff.status] : undefined;
    const baseRounds = scaleValue(eff.statusRounds, gauge, 1);
    const rounds = baseRounds >= PERMANENT || def?.skipTurn ? baseRounds : baseRounds * mul;
    const baseValue = eff.statusValue !== undefined ? scaleValue(eff.statusValue, gauge, 0) : undefined;
    // 건너뛸 차례 수(넘어짐)와 확률 버프의 확률(운·빗나갈 확률)은 판돈을 받으면 두 배
    const value = baseValue !== undefined && (def?.skipTurn || sk.luck) ? baseValue * mul : baseValue;
    const foesAlive = this.living('enemy').length;

    for (const t of targets) {
      if (eff.onlyKind && t.kind !== eff.onlyKind) {
        ev.push({ t: 'fizzle', who: actor.id, name: sk.name, reason: `${t.name}에게는 듣지 않는다` });
        continue;
      }
      // 피해가 붙은 저주(헛디뎌라): 먼저 친다. 쓰러뜨렸으면 상태는 걸지 않는다.
      if (eff.power !== undefined && t.side !== actor.side) {
        this.hit(actor, t, eff.stat ?? 'mag', scaleValue(eff.power, gauge, 1), 0, ev);
        if (t.hp <= 0) continue;
      }
      if (eff.dispelGood) {
        for (const s of [...t.statuses]) if (!this.data.statuses[s.id]?.bad) this.removeStatus(t, s.id, ev);
      }
      if (eff.scare && t.kind === eff.scare.kind && this.rng() < eff.scare.chance) {
        this.leave(t, 'fled', ev);
        continue;
      }
      if (eff.kindExtra && t.kind === eff.kindExtra.kind) {
        this.addStatus(t, eff.kindExtra.status, eff.kindExtra.rounds ?? PERMANENT, eff.kindExtra.value ?? 1, ev);
      }
      if (!eff.status) continue;
      const aff = this.affinity(actor, t);
      if (eff.chance !== undefined) {
        let p = scaleValue(eff.chance, gauge, 1) + (eff.chancePerFoe ?? 0) * Math.max(0, foesAlive - 1);
        if (aff === 'weak') p *= 0.5;
        p = Math.min(0.95, p * mul);
        if (this.rng() >= p) {
          ev.push({ t: 'resist', who: t.id, status: eff.status });
          continue;
        }
      }
      let v = value;
      if (aff === 'weak' && def?.skipTurn && v !== undefined) v = Math.max(1, Math.floor(v / 2));
      let r = rounds;
      if (eff.status === 'wolfForm' && actor.erosion >= EROSION.extendAt) r += 1;
      this.addStatus(t, eff.status, r, v, ev);
      if (eff.breakStrong && aff === 'strong') this.chipBreak(t, eff.breakStrong, ev);
    }

    if (eff.backfire && eff.status) {
      const p = this.backfireChance(actor, sk, !!raised);
      this.drift.set(actor.id, Math.min(BACKFIRE_DRIFT.max, (this.drift.get(actor.id) ?? 0) + BACKFIRE_DRIFT.step));
      if (this.rng() < p) {
        // 확률 버프의 값: 운을 나눠 준 니카만 다른 상태(넘어짐)를 받는다
        const status = eff.backfireStatus ?? eff.status;
        const other = eff.backfireStatus ? this.data.statuses[status] : undefined;
        ev.push({ t: 'backfire', who: actor.id, status, ...(sk.luck ? { luck: true } : {}) });
        this.stats.backfires[actor.id] = (this.stats.backfires[actor.id] ?? 0) + 1;
        if (other) this.addStatus(actor, status, other.skipTurn ? PERMANENT : 1, other.skipTurn ? 1 : undefined, ev);
        else this.addStatus(actor, status, rounds, value, ev);
      }
    }
  }

  /** 버팀을 직접 깎는다(상태·결계로). 0이 되면 무너진다. */
  private chipBreak(t: Combatant, n: number, ev: BattleEvent[]): void {
    if (t.side !== 'enemy' || !this.isActive(t) || this.isBroken(t)) return;
    t.breakPts = Math.max(0, t.breakPts - n);
    ev.push({ t: 'chip', who: t.id, breakPts: t.breakPts });
    if (t.breakPts === 0) {
      t.brokenUntil = this.round + 1;
      ev.push({ t: 'broken', who: t.id });
      this.loseCharge(t, '무너져서', ev);
      this.onBroken(t, ev);
    }
  }

  /** 버팀만 있는 것(저울 수레) — HP 피해를 받지 않는다 */
  isBreakOnly(c: Combatant): boolean {
    return c.side === 'enemy' && !!this.data.enemies[c.defId]?.breakOnly;
  }

  /** 늪: 무너진 사람은 늪에 빠져 물러난다. 저울이 무너지면 가라앉고 남은 적이 모두 물러간다. 멈추는 쇠틀은 멈춘다. */
  private onBroken(t: Combatant, ev: BattleEvent[]): void {
    if (this.data.enemies[t.defId]?.stopOnBreak && this.isActive(t) && !this.findStatus(t, 'stopped')) {
      t.objective = true;
      t.intent = null;
      t.charged = null;
      this.addStatus(t, 'stopped', PERMANENT, undefined, ev);
      ev.push({ t: 'stopped', who: t.id });
      return;
    }
    const swamp = this.encounter.swamp;
    if (!swamp || !this.isActive(t)) return;
    if (t.defId === swamp.scale) {
      this.leave(t, 'sunk', ev);
      for (const e of this.living('enemy')) this.leave(e, 'fled', ev);
      return;
    }
    if (this.isHuman(t)) this.leave(t, 'sunk', ev);
  }

  /** 늪의 물길: 이 술법(중량 찍기 등)은 버팀을 하나 더 깎는다 */
  private swampBonus(skillId: string): boolean {
    return !!this.encounter.swamp?.bonusSkills?.includes(skillId);
  }

  /** 흔한 막대기가 첫 타격에 부러진다. 켈리를 본 적이 있으면 「막대기 든 애다!」 — 겁먹고, 몇은 달아난다. */
  private snapStick(actor: Combatant, ev: BattleEvent[]): void {
    this.removeStatus(actor, 'stick', ev);
    if (this.findStatus(actor, 'wrapped')) this.addStatus(actor, 'bareHands', PERMANENT, undefined, ev);
    const rumor = !!this.encounter.stick;
    ev.push({ t: 'stickSnap', who: actor.id, rumor });
    if (!rumor) return;
    for (const e of this.living('enemy')) {
      if (!this.isHuman(e)) continue;
      this.addStatus(e, 'feared', STICK.fearRounds, undefined, ev);
      if (!e.leader && this.rng() < STICK.fleeChance) this.leave(e, 'fled', ev);
    }
  }

  /** 늪(라운드 시작): 소대장이 서 있으면 저울을 받친다. 기한이 다가오면 알린다. */
  private swampRoundStart(ev: BattleEvent[]): void {
    const swamp = this.encounter.swamp;
    if (!swamp) return;
    const scale = this.enemies.find((e) => e.defId === swamp.scale && this.isActive(e));
    const guard = this.enemies.find((e) => e.defId === swamp.guardBy && this.isActive(e) && !this.isBroken(e));
    if (scale && guard && this.round > 1 && !this.isBroken(scale) && scale.breakPts < scale.breakMax) {
      scale.breakPts = Math.min(scale.breakMax, scale.breakPts + (swamp.guardRestore ?? 1));
      ev.push({ t: 'propScale', who: guard.id, scale: scale.id, breakPts: scale.breakPts });
    }
    if (scale) ev.push({ t: 'deadline', left: swamp.rounds - this.round + 1 });
  }

  /** 늪(라운드 끝): 발밑이 버팀을 갉는다. 기한이 지나도록 저울이 남았으면 막지 못했다. */
  private swampRoundEnd(ev: BattleEvent[]): void {
    const swamp = this.encounter.swamp;
    if (!swamp || this.outcome) return;
    const guided = !!swamp.guide && this.livingMembers().some((p) => p.defId === swamp.guide);
    const every = guided ? 1 : swamp.drainEvery;
    if (this.round % every === 0) {
      const sinking = this.living('enemy').filter((e) => !this.isBroken(e));
      if (sinking.length) ev.push({ t: 'footing', who: sinking.map((e) => e.id) });
      for (const e of sinking) this.chipBreak(e, 1, ev);
    }
    this.checkOutcome(ev);
    if (this.outcome) return;
    if (this.round >= swamp.rounds && this.enemies.some((e) => e.defId === swamp.scale && this.isActive(e))) {
      this.outcome = 'failed';
      this.pending = null;
      ev.push({ t: 'end', outcome: 'failed' });
    }
  }

  /** 준비하던 큰 기술이 끊긴다(무너짐·소리 흩어짐·연료 끊김). */
  private loseCharge(e: Combatant, reason: string, ev: BattleEvent[]): void {
    if (!e.charged) return;
    const name = e.charged.name;
    e.charged = null;
    if (e.intent?.name === name) e.intent = null;
    this.removeStatus(e, 'charging', ev);
    ev.push({ t: 'chargeLost', who: e.id, name, reason });
  }

  /** 조준 불능: 정해진 확률로 적·동료·허공 중 어디로 갈지 정한다. */
  private scatterTarget(actor: Combatant, odds: number[], ev: BattleEvent[]): Combatant[] {
    const [toEnemy, toAlly] = odds;
    const r = this.rng();
    const foes = this.living(actor.side === 'party' ? 'enemy' : 'party');
    const friends = this.living(actor.side);
    if (r < toEnemy && foes.length) {
      const t = pick(this.rng, foes);
      ev.push({ t: 'scatter', who: actor.id, outcome: 'enemy', target: t.id });
      return [t];
    }
    if (r < toEnemy + toAlly && friends.length) {
      const t = pick(this.rng, friends);
      // 유안의 외길의 문: 동료 쪽으로 튄 폭발은 문으로 빨려 들어가 사라진다(따뜻한 돌).
      if (actor.side === 'party' && this.fieldActive('gate')) {
        ev.push({ t: 'gate', who: actor.id });
        return [];
      }
      ev.push({ t: 'scatter', who: actor.id, outcome: 'ally', target: t.id });
      return [t];
    }
    ev.push({ t: 'scatter', who: actor.id, outcome: 'miss' });
    return [];
  }

  /** 순간 결계: 조준이 안 되어 일정 확률로 엉뚱한 적 자리에 선다 — 그 적이 갇힌다. */
  private raiseBarrier(actor: Combatant, eff: SkillEffect, ally: Combatant, ev: BattleEvent[]): void {
    const foes = this.living('enemy');
    if (foes.length && this.rng() < (eff.misplaceChance ?? 0)) {
      const t = pick(this.rng, foes);
      ev.push({ t: 'misplace', who: actor.id, target: t.id });
      this.addStatus(t, eff.misplaceStatus ?? 'bound', PERMANENT, 1, ev);
      this.chipBreak(t, 1, ev);
      return;
    }
    this.addStatus(ally, eff.status ?? 'barrier', scaleValue(eff.statusRounds, undefined, 1), undefined, ev);
  }

  /** 변성 보급: 시약을 변성해 다른 동료의 소모품(지팡이 내구도·예물 등)을 채운다. 금 간 지팡이도 메운다. */
  private resupply(actor: Combatant, eff: SkillEffect, target: Combatant, ev: BattleEvent[]): void {
    const gains: Array<{ resource: string; amount: number; left: number }> = [];
    for (const [res, amount] of Object.entries(eff.amounts ?? {})) {
      if (!(res in target.resources)) continue;
      const before = target.resources[res];
      target.resources[res] = Math.min(target.maxResources[res] ?? before, before + amount);
      gains.push({ resource: res, amount: target.resources[res] - before, left: target.resources[res] });
    }
    if ((target.resources.staff ?? 0) > 0) target.cracked = false;
    actor.lumps += eff.lump ?? 0;
    ev.push({ t: 'resupply', who: actor.id, target: target.id, gains, lumps: actor.lumps });
  }

  /** 회유: 짐승과 교감해 돌려보낸다. 우두머리가 돌아가면 무리 전체가 따라간다. 전투 중에는 늘 확률대로(길들이기는 지도에서 싸우기 전에만). */
  private pacify(actor: Combatant, target: Combatant, ev: BattleEvent[]): void {
    const chance = this.pacifyChance(target);
    const ok = this.rng() < chance;
    this.removeStatus(target, 'baited', ev);
    ev.push({ t: 'pacify', who: actor.id, target: target.id, chance, ok });
    if (!ok) return;
    const pack = target.leader ? this.living('enemy').filter((e) => e.kind === target.kind) : [target];
    for (const e of pack) this.leave(e, 'pacified', ev);
  }

  private leave(e: Combatant, reason: 'pacified' | 'fled' | 'captured' | 'sunk' | 'lured' | 'sent', ev: BattleEvent[]): void {
    e.away = reason;
    e.statuses = [];
    e.brokenUntil = 0;
    e.intent = null;
    e.charged = null;
    ev.push({ t: 'leave', who: e.id, reason });
    // 돌려보낸 짐승·계약한 요괴는 물고 있던 것을 내려놓고 간다(달아난 도둑은 들고 간다).
    if (reason !== 'fled') this.recoverLoot(e, ev);
    this.stepUps(ev);
  }

  /** 굴림·돌담: 지금 준비(엎드림·인사)를 걸고, 정한 라운드 시작에 일격이 온다. */
  private schedule(actor: Combatant, eff: SkillEffect, ev: BattleEvent[], skillId?: string): void {
    if (eff.prep) {
      const who = eff.prep.who === 'allies' ? this.living('party') : [actor];
      for (const p of who) this.addStatus(p, eff.prep.status, eff.prep.rounds ?? PERMANENT, eff.prep.value ?? 1, ev);
    }
    if (eff.strike) {
      const s = eff.strike;
      this.strikes.push({ round: this.round + s.delay, from: actor.id, def: s, value: this.effStat(actor, s.stat), skill: skillId });
      ev.push({ t: 'strikeSet', who: actor.id, label: s.label, inRounds: s.delay });
    }
  }

  private resolveStrike(s: { from: string; def: StrikeDef; value: number; skill?: string }, ev: BattleEvent[]): void {
    const src = this.byId(s.from);
    ev.push({ t: 'strike', who: src.id, label: s.def.label });
    // 굴림(좁은 길): 비탈이라 줄 전체를 친다 — 바위가 떨어진 라운드가 끝나면 물러간다
    if (s.skill && this.encounter.finisher?.skill === s.skill) this.armFinish(s.skill, ev);
    if (s.def.partyStatus) {
      for (const p of this.living('party')) this.addStatus(p, s.def.partyStatus, s.def.partyStatusRounds ?? 1, undefined, ev);
    }
    const targets = this.living('enemy').filter((e) => s.def.targets === 'enemies' || e.kind === 'iron');
    for (const t of targets) this.hit(src, t, s.def.stat, s.def.power, 0, ev, { noMiss: true, attackValue: s.value });
  }

  /** 뚝새: 전장에 머물며 소리 내는 것을 쫀다. */
  private openField(actor: Combatant, eff: SkillEffect, ev: BattleEvent[]): void {
    const id = eff.field ?? 'field';
    const until = this.round + (eff.fieldRounds ?? 2) - 1;
    this.fields.set(id, { until, power: this.effStat(actor, 'mag') * scaleValue(eff.power, undefined, PECK.power), from: actor.id });
    ev.push({ t: 'fieldOn', field: id, until });
  }

  private peckFoe(e: Combatant, action: EnemyAction, ev: BattleEvent[]): void {
    const f = this.fields.get('ttuksae');
    if (!f || !this.fieldActive('ttuksae') || !this.isActive(e) || e.kind === 'iron') return;
    const loud = e.kind === 'caster' || action.type === 'buffAllies' || action.shout ? PECK.loud : 1;
    const amount = Math.max(1, Math.round(f.power * loud - this.effStat(e, 'def') * 0.5));
    this.loseHp(e, amount, ev);
    ev.push({ t: 'peck', who: e.id, amount, hp: e.hp });
    if (e.hp <= 0) this.knockOut(e, ev);
  }

  /** 뚝새가 나와 있는 동안 술법을 쓰면 동료도 쪼인다. 원래 조용한 켈리와 짐승이 된 고슈는 무사하다. */
  private peckAlly(actor: Combatant, ev: BattleEvent[]): void {
    if (actor.quiet || this.hasFlag(actor, 'quiet')) return;
    const amount = Math.max(1, Math.round(actor.maxHp * PECK.allyPct));
    actor.hp = Math.max(1, actor.hp - amount);
    ev.push({ t: 'peck', who: actor.id, amount, hp: actor.hp });
  }

  /** 쇠먹이: 서 있는 쇠(멈춘 쇠·무너진 쇠틀)를 먹는다. 움직이는 쇠는 따라가지 못하고, 먹을 것이 없으면 켈리 지팡이의 쇠를 갉는다. */
  private ironEat(actor: Combatant, sk: SkillDef, eff: SkillEffect, ev: BattleEvent[]): void {
    const iron = this.living('enemy').filter((e) => e.kind === 'iron');
    const still = iron.filter((e) => this.isBroken(e) || !!this.findStatus(e, 'stopped') || e.statuses.some((s) => this.data.statuses[s.id]?.skipTurn));
    if (still.length) {
      const t = still.reduce((a, b) => (b.hp > a.hp ? b : a));
      this.hit(actor, t, eff.stat ?? 'mag', scaleValue(eff.power, undefined, 1), t.breakPts, ev, { noMiss: true });
      return;
    }
    const why = iron.length ? '움직이는 쇠는 따라가지 못한다' : '먹을 쇠가 없다';
    const staffHolder = this.living('party').find((p) => 'staff' in p.resources && p.resources.staff > 0);
    if (!staffHolder) {
      ev.push({ t: 'fizzle', who: actor.id, name: sk.name, reason: why });
      return;
    }
    const bite = Math.min(staffHolder.resources.staff, 15);
    ev.push({ t: 'fizzle', who: actor.id, name: sk.name, reason: `${why} — ${staffHolder.name}의 지팡이 쇠 테를 갉았다` });
    this.spend(staffHolder, 'staff', bite, ev);
    if (staffHolder.resources.staff === 0 && !staffHolder.cracked) {
      staffHolder.cracked = true;
      ev.push({ t: 'staffCracked', who: staffHolder.id });
    }
  }

  private allyCandidates(actor: Combatant, sk: SkillDef): Combatant[] {
    const allies = this.living(actor.side).filter((c) => !c.objective && (sk.target !== 'otherAlly' || c.id !== actor.id));
    if (sk.effect.type === 'release') return allies.filter((c) => c.id !== actor.id && this.findStatus(c, sk.effect.status!));
    if (sk.effect.type !== 'resupply') return allies;
    const amounts = sk.effect.amounts ?? {};
    return allies.filter((c) =>
      Object.keys(amounts).some((res) => res in c.resources && c.resources[res] < (c.maxResources[res] ?? 0)),
    );
  }

  private targetsFor(actor: Combatant, sk: SkillDef, skillId: string, targetId?: string): Combatant[] {
    switch (sk.target) {
      case 'self':
        return [actor];
      case 'allEnemies':
        return actor.side === 'party' ? this.living('enemy').filter((e) => !this.waiting(e)) : this.living('party');
      case 'allAllies':
        return this.living(actor.side);
      case 'enemy': {
        const list = actor.side === 'party' ? this.enemyTargets(actor, skillId) : this.living('party');
        const chosen = list.find((c) => c.id === targetId);
        if (chosen) return [chosen];
        return list.length ? [pick(this.rng, list)] : [];
      }
      case 'ally': {
        if (sk.effect.type === 'release') {
          const list = this.allyCandidates(actor, sk);
          return [list.find((c) => c.id === targetId) ?? list[0]].filter((c): c is Combatant => !!c);
        }
        const chosen = targetId ? this.byIdOrNull(targetId) : actor;
        return chosen && this.living(actor.side).includes(chosen) ? [chosen] : [];
      }
      case 'otherAlly': {
        const list = this.allyCandidates(actor, sk);
        const chosen = list.find((c) => c.id === targetId);
        return chosen ? [chosen] : list.slice(0, 1);
      }
      case 'none':
        return [];
    }
  }

  /**
   * 바르트의 계량. 돌려주는 값은 위력 배율.
   * 「달아서」: 라운드 끝에 쓰므로 늦지만 값이 없다(×1.0).
   * 「급히」: 지금 쓴다. 정확하면 ×1.3, 어긋나면 ×0.7에 몸이 값을 낸다(남음 = 혹 + HP, 모자람 = 더 큰 HP).
   * 불리한(▼) 종류의 적이 있으면 더 자주 어긋난다.
   */
  private applyMeasure(actor: Combatant, mode: MeasureMode, ev: BattleEvent[]): number {
    if (mode === 'careful') {
      ev.push({ t: 'measure', who: actor.id, result: 'careful', mult: MEASURE.carefulMul });
      return MEASURE.carefulMul;
    }
    const shaky = this.living('enemy').some((e) => e.kind && actor.weakVs.includes(e.kind));
    const [exact, surplus] = shaky ? MEASURE.shaky : MEASURE.normal;
    const r = this.rng();
    if (r < exact) {
      ev.push({ t: 'measure', who: actor.id, result: 'exact', mult: MEASURE.exactMul });
      return MEASURE.exactMul;
    }
    const isSurplus = r < surplus;
    if (isSurplus) actor.lumps += 1;
    const loss = Math.max(1, Math.round(actor.maxHp * (isSurplus ? MEASURE.surplusHpPct : MEASURE.deficitHpPct)));
    actor.hp = Math.max(1, actor.hp - loss);
    ev.push({
      t: 'measure',
      who: actor.id,
      result: isSurplus ? 'surplus' : 'deficit',
      mult: MEASURE.failMul,
      hpLoss: loss,
      hp: actor.hp,
      lumps: isSurplus ? actor.lumps : undefined,
    });
    return MEASURE.failMul;
  }

  /** 넘친 힘을 지팡이가 받는다. 모자라면 손으로 돌아온다. 이미 금 간 지팡이는 위력이 30% 준다. */
  private payStaff(actor: Combatant, cost: number, ev: BattleEvent[]): number {
    const wasCracked = actor.cracked;
    const have = actor.resources.staff ?? 0;
    if (have >= cost) {
      actor.resources.staff = have - cost;
      ev.push({ t: 'cost', who: actor.id, resource: 'staff', amount: cost, left: actor.resources.staff });
    } else {
      actor.resources.staff = 0;
      if (have > 0) ev.push({ t: 'cost', who: actor.id, resource: 'staff', amount: have, left: 0 });
      const amount = Math.max(1, Math.round((cost - have) * 0.6));
      actor.hp = Math.max(1, actor.hp - amount);
      ev.push({ t: 'overflow', who: actor.id, amount, hp: actor.hp });
    }
    if (actor.resources.staff === 0 && !actor.cracked) {
      actor.cracked = true;
      ev.push({ t: 'staffCracked', who: actor.id });
    }
    return wasCracked ? 0.7 : 1;
  }

  private hit(
    att: Combatant,
    tgt: Combatant,
    stat: Stat,
    power: number,
    breakAny: number,
    ev: BattleEvent[],
    opts: { vsBrokenBonus?: number; noMiss?: boolean; attackValue?: number; ignoreDef?: boolean; nonLethal?: boolean } = {},
  ): void {
    // 반응: 켈리를 노린 첫 공격을 흘리고 되친다(라운드에 한 번)
    const reacting = att.side === 'enemy' && tgt.side === 'party' ? this.findStatus(tgt, 'reacting') : undefined;
    if (reacting) {
      this.removeStatus(tgt, 'reacting', ev);
      // 제25조: 흘린 칼을 되치는 대신 비틀어 꺾는다(근력 — 한 뼘 남은 날)
      const broke = this.acting?.reactBreak;
      ev.push({ t: 'react', who: tgt.id, from: att.id, ...(broke ? { broke } : {}) });
      if (broke) {
        if (this.isActive(att)) this.addStatus(att, broke, PERMANENT, undefined, ev);
        return;
      }
      if (this.isActive(att) && att.hp > 0) this.hit(tgt, att, 'atk', reacting.value ?? 1, 1, ev, { noMiss: true });
      return;
    }
    if (!opts.noMiss) {
      const sure = att.statuses.find((s) => this.data.statuses[s.id]?.sureHit);
      if (sure) this.removeStatus(att, sure.id, ev);
      else {
        // 치는 쪽이 빗나갈 확률(불운·안개 등)과 맞는 쪽이 피할 확률(빗나갈 확률)을 함께 본다. 백로의 눈은 그만큼 덜어 낸다.
        const miss = this.missChance(att);
        const evade = this.evadeChance(tgt);
        const total = (1 - (1 - miss) * (1 - evade)) * (1 - this.accuracyOf(att));
        if (total > 0 && this.rng() < total) {
          ev.push({ t: 'miss', who: tgt.id, from: att.id, ...(evade > 0 ? { evaded: true } : {}) });
          return;
        }
      }
    }
    const aff = this.affinity(att, tgt);
    const affMul = aff === 'strong' ? 1.5 : aff === 'weak' ? 0.7 : 1;
    const brokenMul = this.isBroken(tgt) ? 1.5 * (opts.vsBrokenBonus ?? 1) : 1;
    const attack = opts.attackValue ?? this.effStat(att, stat);
    const raw = Math.max(1, attack * power - (opts.ignoreDef ? 0 : this.effStat(tgt, 'def') * 0.5));
    const variance = 0.9 + this.rng() * 0.2;
    const luck = this.luckyChance(att);
    const lucky = luck > 0 && this.rng() < luck;
    const barrier = this.findStatus(tgt, 'barrier');
    const amount = Math.max(
      1,
      Math.round(
        raw *
          affMul *
          brokenMul *
          (lucky ? LUCK.mul : 1) *
          this.damageDealtMul(att) *
          this.damageTakenMul(tgt) *
          (barrier ? 0.2 : 1) *
          variance,
      ),
    );
    if (barrier) this.removeStatus(tgt, 'barrier', ev);
    const breakOnly = this.isBreakOnly(tgt);
    // 겨눈 손: 쓰러뜨리지 않는다(HP 1에서 멈춘다)
    let dealt = opts.nonLethal ? Math.min(amount, Math.max(0, tgt.hp - 1)) : amount;
    // 노엘의 결계: 감싼 쪽이 받는 피해의 절반을 결계를 세운 쪽이 받는다
    const warder = breakOnly ? undefined : this.warderOf(tgt);
    if (warder && dealt > 1) {
      let half = Math.floor(dealt / 2);
      if (opts.nonLethal) half = Math.min(half, Math.max(0, warder.hp - 1));
      dealt -= half;
      this.loseHp(warder, half, ev);
      ev.push({ t: 'ward', who: warder.id, for: tgt.id, amount: half, hp: warder.hp });
      if (warder.hp <= 0) this.knockOut(warder, ev);
    }
    if (!breakOnly) this.loseHp(tgt, dealt, ev);

    let breakHit = 0;
    if (tgt.side === 'enemy' && tgt.hp > 0 && !this.isBroken(tgt)) {
      // 멈추는 쇠틀(조사대 외골격)은 ▲ 상성(바르트의 연금술)이면 버팀 2칸
      const stopper = aff === 'strong' && !!this.data.enemies[tgt.defId]?.stopOnBreak ? 2 : 0;
      breakHit = Math.max(aff === 'strong' || breakOnly ? 1 : 0, breakAny, stopper) + (lucky ? LUCK.breakExtra : 0);
      tgt.breakPts = Math.max(0, tgt.breakPts - breakHit);
    }
    ev.push({
      t: 'damage',
      who: tgt.id,
      from: att.id,
      amount: breakOnly ? 0 : dealt,
      hp: tgt.hp,
      aff,
      breakPts: tgt.breakPts,
      ...(lucky ? { lucky: true } : {}),
    });
    if (breakHit > 0 && tgt.breakPts === 0) {
      tgt.brokenUntil = this.round + 1;
      ev.push({ t: 'broken', who: tgt.id });
      this.loseCharge(tgt, '무너져서', ev);
      this.onBroken(tgt, ev);
      if (!this.isActive(tgt)) return;
    }

    const powder = tgt.hp > 0 && att.detonates && !breakOnly ? this.findStatus(tgt, 'powdered') : undefined;
    if (powder) {
      this.removeStatus(tgt, 'powdered', ev);
      const boom = Math.max(1, Math.round((powder.value ?? 10) * (this.isBroken(tgt) ? 1.5 : 1)));
      this.loseHp(tgt, boom, ev);
      ev.push({ t: 'damage', who: tgt.id, from: att.id, amount: boom, hp: tgt.hp, aff: null, breakPts: tgt.breakPts, explosion: true });
    }
    if (tgt.hp <= 0) this.knockOut(tgt, ev);
  }

  /** 빗나갈 확률(빗나감 상태가 여럿이면 겹쳐서). */
  missChance(c: Combatant): number {
    let hit = 1;
    for (const s of c.statuses) hit *= 1 - (this.data.statuses[s.id]?.missChance ?? 0);
    return 1 - hit;
  }

  /** 빗나갈 확률을 덜어 내는 몫(백로의 눈) — 여럿이면 가장 큰 것 */
  accuracyOf(c: Combatant): number {
    return Math.max(0, ...c.statuses.map((s) => this.data.statuses[s.id]?.accuracy ?? 0));
  }

  /** 이쪽을 노린 타격이 빗나갈 확률(니카의 빗나갈 확률). 걸 때 정한 값이 있으면 그 값. */
  evadeChance(c: Combatant): number {
    let hit = 1;
    for (const s of c.statuses) {
      const base = this.data.statuses[s.id]?.evade;
      if (base !== undefined) hit *= 1 - Math.min(LUCK.max, s.value ?? base);
    }
    return 1 - hit;
  }

  /** 이쪽의 타격이 대박일 확률(니카의 운). */
  luckyChance(c: Combatant): number {
    let p = 0;
    for (const s of c.statuses) {
      const base = this.data.statuses[s.id]?.lucky;
      if (base !== undefined) p = Math.max(p, s.value ?? base);
    }
    return Math.min(LUCK.max, p);
  }

  /** HP를 깎는다. 통각 차단(무감각) 중에는 HP 1에서 버티고, 넘친 피해는 미뤄 둔 아픔으로 쌓인다. */
  private loseHp(c: Combatant, amount: number, ev: BattleEvent[]): void {
    if (this.isBreakOnly(c)) return;
    // 통각 차단: 맞을 때마다 HP는 1만 줄고(HP 1이면 그대로) 받은 피해는 고스란히 「미룬 아픔」으로 쌓인다.
    if (amount > 0 && this.findStatus(c, 'numb')) {
      const taken = c.hp > 1 ? 1 : 0;
      c.hp -= taken;
      c.painDebt += amount;
      ev.push({ t: 'endure', who: c.id, stored: amount, debt: c.painDebt, taken });
      return;
    }
    c.hp = Math.max(0, c.hp - amount);
  }

  private heal(
    actor: Combatant,
    t: Combatant,
    power: number,
    stat: Stat,
    receiverStatus: string | undefined,
    ev: BattleEvent[],
    hpPct?: number,
  ): void {
    const cut = this.findStatus(t, 'healCut');
    let mult = Math.pow(0.7, cut?.stacks ?? 0);
    for (const s of t.statuses) mult *= this.data.statuses[s.id]?.healTaken ?? 1;
    const base = hpPct !== undefined ? t.maxHp * hpPct : this.effStat(actor, stat) * power;
    // 멈춘 상처(잿빛): 회복을 받지 못한다
    const amount = mult <= 0 ? 0 : Math.max(1, Math.round(base * mult));
    t.hp = Math.min(t.maxHp, t.hp + amount);
    ev.push({ t: 'heal', who: t.id, from: actor.id, amount, hp: t.hp });
    if (receiverStatus) this.addStatus(t, receiverStatus, PERMANENT, undefined, ev);
  }

  /** 나쁜 상태를 n개 씻는다(최근에 걸린 것부터). 아직 도착하지 않은 청구서는 씻지 못한다. */
  private cleanse(t: Combatant, n: number, ev: BattleEvent[]): void {
    const bad = t.statuses.filter((s) => this.data.statuses[s.id]?.bad && !this.data.statuses[s.id]?.noCleanse).reverse();
    for (const s of bad.slice(0, n)) this.removeStatus(t, s.id, ev);
  }

  private damageTakenMul(t: Combatant): number {
    let m = 1;
    for (const s of t.statuses) {
      const def = this.data.statuses[s.id];
      if (def?.damageTaken !== undefined) m *= def.damageTaken;
      else if (def?.taunt === true && s.value !== undefined) m *= s.value;
    }
    return m;
  }

  private damageDealtMul(att: Combatant): number {
    let m = 1;
    for (const s of att.statuses) m *= this.data.statuses[s.id]?.damageDealt ?? 1;
    // 궁지(굶은 탈영병): HP가 절반 아래면 더 세게 — 「…배고파」
    const desperate = att.side === 'enemy' ? this.data.enemies[att.defId]?.desperate : undefined;
    if (desperate && att.hp < att.maxHp / 2) m *= desperate;
    return m;
  }

  private issueBill(actor: Combatant, bill: BillDef, gauge: number | undefined, ev: BattleEvent[]): void {
    const def = this.data.statuses[bill.status];
    const delay = scaleValue(bill.delay, gauge, 1);
    actor.bills.push({
      uid: ++this.billSeq,
      status: bill.status,
      arriveRound: this.round + delay,
      rounds: scaleValue(bill.rounds, gauge, def?.skipTurn ? PERMANENT : 1),
      value: bill.value !== undefined ? scaleValue(bill.value, gauge, 1) : undefined,
      damagePct: bill.damagePct !== undefined ? scaleValue(bill.damagePct, gauge, 0) : undefined,
      debtRatio: bill.debtRatio,
      lethal: bill.lethal,
      from: actor.id,
    });
    ev.push({ t: 'billIssue', who: actor.id, status: bill.status, inRounds: delay });
  }

  /** 건망: 장착한 술법 하나를 이 전투 동안 잊는다. */
  private sealSkill(c: Combatant, ev: BattleEvent[]): void {
    const open = c.skills.filter((s) => !c.sealed.includes(s));
    if (!open.length) return;
    const skill = pick(this.rng, open);
    c.sealed.push(skill);
    ev.push({ t: 'seal', who: c.id, skill });
  }

  private addErosion(c: Combatant, n: number, ev: BattleEvent[]): void {
    if (!c.erodes) return;
    const before = c.erosion;
    c.erosion = Math.min(EROSION.max, before + n);
    ev.push({ t: 'erosion', who: c.id, value: c.erosion, delta: c.erosion - before });
    if (c.erosion >= EROSION.max && !c.statuses.some((s) => this.data.statuses[s.id]?.auto)) {
      ev.push({ t: 'feral', who: c.id });
      this.addStatus(c, 'feral', PERMANENT, 1, ev);
    }
  }

  /** 야성: 조작할 수 없다. 가장 가까운(무작위) 적을 친다. */
  private feralTurn(c: Combatant, feral: StatusInst, ev: BattleEvent[]): void {
    ev.push({ t: 'act', who: c.id, name: '야성 — 말을 듣지 않는다' });
    const foes = this.living('enemy');
    if (foes.length) this.hit(c, pick(this.rng, foes), 'atk', 1.2, 0, ev);
    feral.value = (feral.value ?? 1) - 1;
    if (feral.value <= 0) this.removeStatus(c, feral.id, ev);
  }

  /** 도구: 회복약(치료 + 받는 쪽 치유력 저하), 미룸 환(청구서 +2R, 크기 1.5배), 빈 계약지(무너진 요괴와 계약). */
  private useItem(actor: Combatant, cmd: Extract<Command, { type: 'item' }>, ev: BattleEvent[]): void {
    const def = this.data.items[cmd.item];
    const target = this.byId(cmd.target);
    this.items[cmd.item] -= 1;
    ev.push({ t: 'item', who: actor.id, item: cmd.item, target: target.id, left: this.items[cmd.item] });
    switch (def.battle!.effect) {
      case 'heal': {
        let mult = Math.pow(0.7, this.findStatus(target, 'healCut')?.stacks ?? 0);
        for (const s of target.statuses) mult *= this.data.statuses[s.id]?.healTaken ?? 1;
        const amount = Math.max(1, Math.round(target.maxHp * (def.battle!.power ?? 0.4) * mult));
        target.hp = Math.min(target.maxHp, target.hp + amount);
        ev.push({ t: 'heal', who: target.id, from: actor.id, amount, hp: target.hp });
        this.addStatus(target, 'healCut', PERMANENT, undefined, ev);
        break;
      }
      case 'delay': {
        const bill = target.bills.find((b) => b.uid === cmd.bill)!;
        bill.arriveRound += DELAY_PILL.rounds;
        if (bill.damagePct !== undefined) bill.damagePct *= DELAY_PILL.interest;
        if (bill.value !== undefined) bill.value = Math.ceil(bill.value * DELAY_PILL.interest);
        if (bill.rounds < PERMANENT) bill.rounds = Math.ceil(bill.rounds * DELAY_PILL.interest);
        ev.push({ t: 'delayBill', who: target.id, status: bill.status, arriveRound: bill.arriveRound });
        break;
      }
      case 'capture': {
        const chance = this.captureChance(target);
        const ok = this.rng() < chance;
        const skill = this.data.enemies[target.defId]?.capture;
        ev.push({ t: 'capture', who: actor.id, target: target.id, chance, ok, skill: ok ? skill : undefined });
        if (ok) {
          if (skill && !this.captured.includes(skill)) this.captured.push(skill);
          this.leave(target, 'captured', ev);
        }
        break;
      }
    }
  }

  private swap(out: Combatant, inn: Combatant, ev: BattleEvent[]): void {
    const slot = this.party.indexOf(out);
    const benchSlot = this.bench.indexOf(inn);
    this.party[slot] = inn;
    this.bench[benchSlot] = out;
    this.queue = this.queue.filter((id) => id !== out.id && id !== inn.id);
    this.removeStatus(out, 'guard', ev);
    ev.push({ t: 'swap', out: out.id, in: inn.id, slot });
  }

  private addStatus(c: Combatant, id: string, rounds: number, value: number | undefined, ev: BattleEvent[]): void {
    const def = this.data.statuses[id];
    if (!def) throw new Error(`없는 상태: ${id}`);
    // 잠들지 않는 눈: 차례를 건너뛰게 하는 것을 받지 않는다.
    if (def.skipTurn && this.hasFlag(c, 'steady')) {
      ev.push({ t: 'resist', who: c.id, status: id });
      return;
    }
    // 앓아누움: 누워 있으니 더 넘어질 데가 없다
    if (c.statuses.some((s) => this.data.statuses[s.id]?.resists?.includes(id))) {
      ev.push({ t: 'resist', who: c.id, status: id });
      return;
    }
    const existing = this.findStatus(c, id);
    if (id === 'healCut') {
      if (existing) existing.stacks = (existing.stacks ?? 1) + 1;
      else c.statuses.push({ id, rounds: PERMANENT, stacks: 1 });
    } else if (existing) {
      existing.rounds = Math.max(existing.rounds, rounds);
      if (value !== undefined) existing.value = value;
      if (def.stackable) existing.stacks = Math.min(def.stackable, (existing.stacks ?? 1) + 1);
    } else {
      c.statuses.push({ id, rounds, value, stacks: def.stackable ? 1 : undefined });
    }
    ev.push({ t: 'statusOn', who: c.id, status: id, rounds });
    // 노마의 줄: 하나가 넘어지면 줄 전체가 큰 것부터 차례로 포개진다
    const chain = c.side === 'enemy' && id === CHAIN_STATUS && !this.chaining ? this.data.enemies[c.defId]?.chain : undefined;
    if (chain) {
      const rest = this.living('enemy').filter((e) => e !== c && !this.waiting(e) && this.data.enemies[e.defId]?.chain === chain && !this.findStatus(e, id));
      if (rest.length) {
        this.chaining = true;
        ev.push({ t: 'chain', who: c.id, enemies: rest.map((e) => e.id) });
        for (const e of rest) this.addStatus(e, id, rounds, value, ev);
        this.chaining = false;
      }
    }
    // 소리가 흩어지면 적은 준비하던 기술을 놓치고, 이번 라운드에 쓰려던 기술도 못 쓴다.
    if (def.silence && c.side === 'enemy') {
      this.loseCharge(c, def.silenceReason ?? '소리가 흩어져서', ev);
      if (c.intent?.skill) c.intent = null;
    }
    // 늪의 물길: 넘어지거나 물길에 휩쓸린 적은 발밑이 하나 더 꺼진다.
    if (c.side === 'enemy' && this.encounter.swamp?.bonusStatuses?.includes(id)) this.chipBreak(c, 1, ev);
  }

  private removeStatus(c: Combatant, id: string, ev: BattleEvent[]): void {
    const before = c.statuses.length;
    c.statuses = c.statuses.filter((s) => s.id !== id);
    if (c.statuses.length !== before) ev.push({ t: 'statusOff', who: c.id, status: id });
  }

  private knockOut(c: Combatant, ev: BattleEvent[]): void {
    c.hp = 0;
    c.statuses = [];
    c.brokenUntil = 0;
    c.intent = null;
    c.charged = null;
    ev.push({ t: 'ko', who: c.id });
    if (c.side === 'enemy') {
      this.recoverLoot(c, ev);
      this.stepUps(ev);
    }
  }

  /**
   * 적의 다음 행동: 조건(HP가 낮으면 방어, 동료가 많으면 광역 등)에 맞는 것 가운데 무게대로 고른다.
   * 준비해 둔 기술이 있으면 그것을 쓴다. 소리가 흩어졌으면 「기술」은 고르지 않는다.
   */
  private chooseAction(e: Combatant): EnemyAction {
    if (e.charged) return e.charged;
    const silenced = this.hasFlag(e, 'silence');
    const usable = e.actions.filter((a) => !(silenced && a.skill) && this.whenOk(e, a));
    const basic = e.actions.filter((a) => (a.type ?? 'attack') === 'attack' && !a.skill);
    const pool = usable.length ? usable : basic.length ? basic : e.actions;
    return weightedPick(this.rng, pool);
  }

  private whenOk(e: Combatant, a: EnemyAction): boolean {
    const w = a.when ?? {};
    const allies = this.living('enemy');
    if (w.hpBelow !== undefined && e.hp / e.maxHp >= w.hpBelow) return false;
    if (w.alliesAtLeast !== undefined && allies.length < w.alliesAtLeast) return false;
    if (w.partyAtLeast !== undefined && this.living('party').length < w.partyAtLeast) return false;
    if (w.roundFrom !== undefined && this.round < w.roundFrom) return false;
    if (w.hasLoot !== undefined && this.hasLoot(e) !== w.hasLoot) return false;
    if (w.selfLacks && this.findStatus(e, w.selfLacks)) return false;
    if (w.absent && this.livingMembers().some((c) => c.defId === w.absent)) return false;
    // 정한 동료만 노리는 행동(그물): 그 동료가 서 있고, 아직 그 상태가 아닐 때만
    if (a.targetId) {
      const t = this.markedTarget(a);
      if (!t || (a.status && this.findStatus(t, a.status))) return false;
    }
    // 이미 다 걸려 있는 강화는 다시 쓰지 않는다.
    if (a.type === 'buffAllies' && a.status && allies.every((x) => this.findStatus(x, a.status!))) return false;
    if (a.type === 'selfBuff' && a.status) {
      const s = this.findStatus(e, a.status);
      const max = this.data.statuses[a.status]?.stackable ?? 1;
      if (s && (s.stacks ?? 1) >= max) return false;
    }
    return true;
  }

  private enemyTurn(e: Combatant, ev: BattleEvent[]): void {
    let action = e.intent ?? this.chooseAction(e);
    e.intent = null;
    if (action.skill && this.hasFlag(e, 'silence')) action = this.chooseAction(e);
    // 노리던 동료가 이미 그물에 걸렸거나 빠졌으면 다른 행동을 고른다
    if (action.targetId && !action.then && !this.whenOk(e, action)) action = this.chooseAction(e);
    if (e.charged === action) {
      e.charged = null;
      this.removeStatus(e, 'charging', ev);
    }
    const type = action.type ?? 'attack';
    const special =
      type === 'guard'
        ? { kind: 'guard' as const, desc: action.desc ?? '다음 차례까지 받는 피해가 절반' }
        : action.skill
          ? { kind: 'skill' as const, desc: action.desc ?? '' }
          : undefined;
    ev.push({ t: 'act', who: e.id, name: action.name, special });
    this.acting = action;
    switch (type) {
      case 'buffAllies':
        for (const a of this.living('enemy')) this.addStatus(a, action.status!, action.rounds ?? 2, undefined, ev);
        break;
      case 'selfBuff':
        this.addStatus(e, action.status!, action.rounds ?? 2, undefined, ev);
        break;
      case 'debuff':
        for (const aimed of this.enemyTargetsOf(action)) {
          const t = this.interceptFor(aimed, action, ev);
          this.addStatus(t, t === aimed ? action.status! : this.encounter.intercept!.as, action.rounds ?? 2, undefined, ev);
        }
        break;
      case 'ward': {
        // 노엘: 위그 앞에 결계 — 위그가 받는 피해의 절반을 노엘이 받는다
        const ally = this.living('enemy').find((a) => a !== e && a.defId === action.ally && !this.waiting(a));
        if (ally) {
          this.wardBy.set(ally.id, e.id);
          this.addStatus(ally, action.status ?? 'warded', action.rounds ?? 2, undefined, ev);
        } else this.addStatus(e, 'guard', PERMANENT, undefined, ev);
        break;
      }
      case 'guard':
        ev.push({ t: 'guard', who: e.id });
        this.addStatus(e, 'guard', PERMANENT, undefined, ev);
        break;
      case 'charge':
        if (action.then) {
          e.charged = action.then;
          this.addStatus(e, 'charging', PERMANENT, undefined, ev);
          ev.push({ t: 'charge', who: e.id, name: action.then.name, desc: action.then.desc ?? '' });
        }
        break;
      case 'steal':
        this.steal(e, action, ev);
        break;
      case 'escape':
        this.acting = null;
        this.leave(e, 'fled', ev);
        return;
      default:
        // 상태가 붙은 공격(앓는 짐승의 물기 — 멈춘 상처): 맞고 서 있으면 상태가 걸린다.
        for (const t of this.enemyTargetsOf(action)) {
          if (t.hp <= 0) continue;
          if (this.rivalBlocks(e, t, ev)) continue;
          this.hit(e, t, 'atk', action.power ?? 1, 0, ev);
          if (action.status && t.hp > 0) this.addStatus(t, action.status, action.rounds ?? 2, undefined, ev);
        }
    }
    this.acting = null;
    this.burnFuel(e, ev);
    this.peckFoe(e, action, ev);
  }

  private hasLoot(e: Combatant): boolean {
    const l = e.loot;
    return !!l && (l.food > 0 || l.money > 0 || l.items.length > 0);
  }

  /**
   * 훔치기: 까마귀는 도구, 들쥐는 식량, 추심대는 돈(배상 청구서), 종이좀은 빈 계약지를 먹는다
   * (계약지가 없으면 오벨의 계약서를 갉아 2라운드 동안 요괴를 못 부르게 한다). 훔칠 것이 없으면 그냥 친다.
   * 훔친 것은 그 적을 쓰러뜨리면 돌려받고, 달아나면 잃는다(먹힌 계약지는 돌아오지 않는다).
   */
  private steal(e: Combatant, action: EnemyAction, ev: BattleEvent[]): void {
    const loot = (e.loot ??= { food: 0, money: 0, items: [] });
    switch (action.steal) {
      case 'item': {
        const have = this.battleItems();
        if (!have.length) break;
        const item = pick(this.rng, have);
        this.items[item] -= 1;
        loot.items.push(item);
        ev.push({ t: 'steal', who: e.id, what: 'item', item, amount: 1 });
        return;
      }
      case 'food': {
        const n = Math.min(this.food, action.amount ?? 1);
        if (n <= 0) break;
        this.food -= n;
        loot.food += n;
        ev.push({ t: 'steal', who: e.id, what: 'food', amount: n });
        return;
      }
      case 'money': {
        const n = Math.min(this.money, action.amount ?? 10);
        if (n <= 0) break;
        this.money -= n;
        loot.money += n;
        ev.push({ t: 'steal', who: e.id, what: 'money', amount: n });
        return;
      }
      case 'contract': {
        if ((this.items.contract ?? 0) > 0) {
          this.items.contract -= 1;
          ev.push({ t: 'steal', who: e.id, what: 'contract', item: 'contract', amount: 1 });
          return;
        }
        // 오벨이 아직 부를 요괴가 남아 있을 때만 계약서를 갉는다.
        const obel = this.livingMembers().find((p) =>
          p.skills.some((s) => {
            const d = this.data.skills[s];
            return !!d?.summon && !this.summonBlock(p, d);
          }),
        );
        if (!obel) break;
        ev.push({ t: 'steal', who: e.id, what: 'gnaw', amount: 0 });
        this.addStatus(obel, 'gnawed', 2, undefined, ev);
        return;
      }
    }
    for (const t of this.enemyTargetsOf({ ...action, target: 'one' })) if (t.hp > 0) this.hit(e, t, 'atk', action.power ?? 1, 0, ev);
  }

  /** 쓰러뜨린 도둑에게서 훔친 것을 돌려받는다. */
  private recoverLoot(e: Combatant, ev: BattleEvent[]): void {
    const l = e.loot;
    if (!l || !this.hasLoot(e)) return;
    this.food += l.food;
    this.money += l.money;
    for (const item of l.items) this.items[item] = (this.items[item] ?? 0) + 1;
    ev.push({ t: 'recover', who: e.id, food: l.food, money: l.money, items: [...l.items] });
    e.loot = { food: 0, money: 0, items: [] };
  }

  /** 동행(가브릴): 조작할 수 없다 — 가장 다친 적을 친다. */
  private guestTurn(c: Combatant, ev: BattleEvent[]): void {
    const foes = this.living('enemy');
    if (!foes.length) return;
    const target = foes.reduce((a, b) => (b.hp / b.maxHp < a.hp / a.maxHp ? b : a));
    ev.push({ t: 'act', who: c.id, name: '공격' });
    this.hit(c, target, 'atk', 1, 0, ev);
  }

  /** 적이 노릴 수 있는 우리 편(산 채로 데려가려는 동료는 빼고) */
  private targetable(): Combatant[] {
    const spare = this.encounter.spare;
    return this.living('party').filter((c) => c.defId !== spare);
  }

  private enemyTargetsOf(action: EnemyAction): Combatant[] {
    const alive = this.targetable();
    if (action.targetId) {
      const t = this.markedTarget(action);
      if (t) return [this.coverFor(t, action)];
    }
    if (action.target === 'all') return alive;
    if (action.target === 'weakest') {
      return alive.length ? [alive.reduce((a, b) => (b.hp / b.maxHp < a.hp / a.maxHp ? b : a))] : [];
    }
    return alive.length ? [this.pickPartyTarget()] : [];
  }

  /**
   * 정한 동료를 노린 타격(「저 계집애다」)도 끌어오는 동료(경화 · 백로)가 그 확률로 대신 받는다.
   * 상태를 거는 것(그물 · 칼등)은 그 사람만 노린다.
   */
  private coverFor(t: Combatant, action: EnemyAction): Combatant {
    if (action.status) return t;
    const guards = this.targetable().filter((c) => c !== t && !c.objective && this.pull(c) > 0);
    if (!guards.length || this.rng() >= Math.max(...guards.map((c) => this.pull(c)))) return t;
    return pick(this.rng, guards);
  }

  /** 적의 공격을 끌어오는 확률(경화 7할 · 백로 5할) */
  private pull(p: Combatant): number {
    return Math.max(
      0,
      ...p.statuses.map((s) => {
        const t = this.data.statuses[s.id]?.taunt;
        return t === true ? 0.7 : typeof t === 'number' ? t : 0;
      }),
    );
  }

  /** 정한 동료만 노리는 행동의 대상(출전해 서 있을 때만) */
  private markedTarget(action: EnemyAction): Combatant | undefined {
    return this.targetable().find((c) => c.defId === action.targetId && !c.objective);
  }

  /** 쇠실 그물: 오벨에게 던진 그물을 앞줄에 선 켈리가 밀고 대신 받는다(조우의 intercept) */
  private interceptFor(t: Combatant, action: EnemyAction, ev: BattleEvent[]): Combatant {
    const ic = this.encounter.intercept;
    if (!ic || action.status !== ic.status || t.defId !== ic.from) return t;
    const by = this.party.find((p) => p.defId === ic.by && this.isActive(p) && p.hp > 0);
    if (!by) return t;
    ev.push({ t: 'intercept', who: by.id, from: t.id, status: ic.as });
    return by;
  }

  /** 세 손: 켈리를 노린 공격을 다른 무리의 적이 막는다(「산 채로다」 「표본입니다」) */
  private rivalBlocks(att: Combatant, t: Combatant, ev: BattleEvent[]): boolean {
    const chance = this.encounter.rivals;
    if (!chance || t.defId !== RIVAL_TARGET) return false;
    const mine = this.data.enemies[att.defId]?.faction;
    const others = this.living('enemy').filter((o) => {
      const f = this.data.enemies[o.defId]?.faction;
      return o !== att && !this.waiting(o) && !!f && f !== mine;
    });
    if (!others.length || this.rng() >= chance) return false;
    ev.push({ t: 'rivalBlock', who: pick(this.rng, others).id, from: att.id, target: t.id });
    return true;
  }

  /** 이 적을 감싼 결계를 세운 적(서 있을 때만) */
  private warderOf(c: Combatant): Combatant | undefined {
    if (c.side !== 'enemy' || !c.statuses.some((s) => this.data.statuses[s.id]?.ward)) return undefined;
    const id = this.wardBy.get(c.id);
    const w = id ? this.enemies.find((e) => e.id === id) : undefined;
    return w && this.isActive(w) && w.hp > 0 ? w : undefined;
  }

  /** 외골격: 행동할 때마다 연료를 쓰고, 바닥나면 철관이 된다(움직이지 못하고 받는 피해가 커진다). */
  private burnFuel(e: Combatant, ev: BattleEvent[]): void {
    if (e.fuel === null || !this.isActive(e)) return;
    e.fuel -= 1;
    if (e.fuel > 0) return;
    e.fuel = 0;
    this.loseCharge(e, '연료가 떨어져서', ev);
    ev.push({ t: 'outOfFuel', who: e.id });
    this.addStatus(e, 'ironCoffin', PERMANENT, PERMANENT, ev);
  }

  /** 적은 「끌어오는」 상태(경화 7할 · 백로 5할)의 동료를 그 확률로 노린다. 목표형이면 수레를 정해진 확률로 노린다. */
  private pickPartyTarget(): Combatant {
    const alive = this.targetable();
    const escort = this.escort;
    if (escort && this.isActive(escort) && this.rng() < (this.encounter.escort?.focus ?? 0)) {
      // 기둥: 문서 뭉치를 노린 공격을 여울 한가운데의 켈리가 대신 받는다
      const pillar = alive.find((c) => !c.objective && c.statuses.some((s) => this.data.statuses[s.id]?.coverEscort));
      return pillar ?? escort;
    }
    const fighters = alive.filter((c) => !c.objective);
    const pool = fighters.length ? fighters : alive;
    const taunting = pool.filter((p) => this.pull(p) > 0);
    if (taunting.length && this.rng() < Math.max(...taunting.map((p) => this.pull(p)))) return pick(this.rng, taunting);
    return pick(this.rng, pool);
  }

  private checkOutcome(ev: BattleEvent[]): void {
    if (this.outcome) return;
    // 학원 쇠틀: HP가 절반 아래면 스스로 무릎을 꿇는다(「…또 무릎이면요. 먼저 꿇을게요」)
    for (const e of this.living('enemy')) {
      const k = this.data.enemies[e.defId]?.kneelBelow;
      if (k && e.hp > 0 && e.hp / e.maxHp < k) {
        ev.push({ t: 'kneel', who: e.id });
        this.leave(e, 'sent', ev);
      }
    }
    this.checkSurrender(ev);
    const escort = this.escort;
    const spare = this.encounter.spare;
    const onlySpare = !!spare && this.livingMembers().length > 0 && this.livingMembers().every((c) => c.defId === spare);
    if (this.encounter.rout) {
      // 지는 전투: 이기지 못한다 — 외골격이 멈추거나 켈리만 남으면 방패로 넘어간다.
      if (this.routStage === 0) {
        const stopped = this.enemies.some((e) => e.defId === this.encounter.rout!.stopper && !!this.findStatus(e, 'stopped'));
        if (stopped || onlySpare || this.living('enemy').every((e) => e.objective)) this.raiseShield(stopped ? 'stopped' : 'alone', ev);
      }
      if (!this.outcome && this.livingMembers().length === 0) this.outcome = 'lose';
    } else if (escort && escort.hp <= 0) this.outcome = 'failed';
    // 서 있어야 하는 동료(물을 잡고 있는 린)가 쓰러졌다 — 물길이 닫힌다
    else if (this.mustFallen()) {
      ev.push({ t: 'mustFall', who: this.mustFallen()!.id });
      this.outcome = 'failed';
    }
    // 버팀만 있는 것(저울 수레)은 혼자 남으면 버려진다 — 싸울 적이 없으면 이긴다.
    else if (this.living('enemy').every((e) => e.objective)) this.outcome = 'win';
    else if (this.livingMembers().length === 0) this.outcome = 'lose';
    // 산 채로 데려가려는 켈리만 남았다 — 붙잡힌다(진 것).
    else if (onlySpare) this.outcome = 'lose';
    if (this.outcome && this.routStage !== 2) {
      this.pending = null;
      ev.push({ t: 'end', outcome: this.outcome });
    }
  }

  private mustFallen(): Combatant | undefined {
    const id = this.encounter.mustStand;
    return id ? this.party.find((p) => p.defId === id && p.hp <= 0) : undefined;
  }

  private makePartyMember(setup: PartyMemberSetup): Combatant {
    const d = this.data.characters[setup.id];
    if (!d) throw new Error(`없는 동료: ${setup.id}`);
    const s = statsAt(d, setup.level);
    const b = setup.bonus ?? {};
    // 피로(스택당 -10%)와 굶주림(-20%)은 최대 HP를 깎는다.
    const fatigue = Math.min(BODY.maxFatigue, Math.max(0, setup.fatigue ?? 0));
    const bodyMul = (1 - fatigue * BODY.fatiguePct) * (this.starving ? 1 - BODY.starvingPct : 1);
    const maxHp = Math.max(1, Math.round((s.hp + (b.hp ?? 0)) * bodyMul));
    const hp = setup.hp === undefined ? maxHp : Math.min(maxHp, Math.max(1, setup.hp));
    const resources: Record<string, number> = {};
    const maxResources: Record<string, number> = { ...d.resources, ...(setup.maxResources ?? {}) };
    for (const [k, max] of Object.entries(maxResources)) {
      resources[k] = Math.min(max, Math.max(0, setup.resources?.[k] ?? max));
    }
    return {
      id: setup.id,
      side: 'party',
      defId: setup.id,
      name: d.name,
      short: d.name,
      sprite: setup.sprite ?? d.sprite,
      level: setup.level,
      maxHp,
      hp,
      base: {
        atk: s.atk + (b.atk ?? 0),
        def: s.def + (b.def ?? 0),
        mag: s.mag + (b.mag ?? 0),
        spd: Math.max(1, s.spd + (b.spd ?? 0)),
      },
      // 지난 전투에 예물을 외상으로 빌렸으면 정령이 삐쳐 첫 차례를 건너뛴다.
      statuses: setup.offeringDebt ? [{ id: 'sulk', rounds: PERMANENT, value: 1 }] : [],
      bills: [],
      strongVs: [...d.strongVs],
      weakVs: [...d.weakVs],
      detonates: !!d.detonates,
      skills: [...setup.equipped],
      resources,
      maxResources,
      cracked: 'staff' in resources && resources.staff === 0,
      lumps: Math.max(0, setup.lumps ?? 0),
      painDebt: 0,
      erosion: d.erodes ? Math.min(EROSION.max, Math.max(0, setup.erosion ?? 0)) : 0,
      erodes: !!d.erodes,
      quiet: !!d.quiet,
      noHumans: !!d.noHumans,
      sealed: [],
      offeringDebt: false,
      breakMax: 0,
      breakPts: 0,
      brokenUntil: 0,
      actions: [],
      leader: false,
      hungry: false,
      noPacify: false,
      intent: null,
      charged: null,
      fuel: null,
      away: null,
    };
  }

  private makeEnemy(defId: string, index: number, suffix: string, level: number): Combatant {
    const d = this.data.enemies[defId];
    if (!d) throw new Error(`없는 적: ${defId}`);
    const s = enemyStatsAt(d, level);
    const boost = this.encounter.boost;
    const hp = Math.round(s.hp * (boost?.hp ?? 1));
    const enemy: Combatant = {
      id: `e${index}`,
      side: 'enemy',
      defId,
      name: d.name + suffix,
      short: (d.short ?? d.name) + suffix.trim(),
      kind: d.kind,
      sprite: d.sprite,
      level,
      maxHp: hp,
      hp,
      base: { atk: Math.round(s.atk * (boost?.atk ?? 1)), def: s.def, mag: 0, spd: s.spd },
      statuses: [],
      bills: [],
      strongVs: [],
      weakVs: [],
      detonates: false,
      skills: [],
      resources: {},
      maxResources: {},
      cracked: false,
      lumps: 0,
      painDebt: 0,
      erosion: 0,
      erodes: false,
      quiet: false,
      noHumans: false,
      sealed: [],
      offeringDebt: false,
      breakMax: d.break,
      breakPts: d.break,
      brokenUntil: 0,
      actions: d.actions,
      leader: !!d.leader,
      hungry: !!d.hungry,
      noPacify: !!d.noPacify,
      intent: null,
      charged: null,
      fuel: d.fuel ?? null,
      away: null,
      loot: { food: 0, money: 0, items: [] },
      ...(d.breakOnly && !d.stopOnBreak ? { objective: true } : {}),
    };
    for (const s of d.startStatus ?? []) {
      const def = this.data.statuses[s.status];
      if (def) enemy.statuses.push({ id: s.status, rounds: PERMANENT, value: s.value });
    }
    return enemy;
  }

  /** 동행(가브릴): 레벨에 맞춰 조금씩 강해진다. 동료가 아니라 저장·경험치에 들지 않는다. */
  private makeGuest(g: GuestDef, level: number): Combatant {
    const grow = 1 + 0.1 * (level - 1);
    return {
      ...this.blankAlly(`ally_${g.id}`, g.name, g.sprite, level, Math.round(g.hp * grow)),
      defId: g.id,
      base: { atk: Math.round(g.atk * grow), def: Math.round(g.def * grow), mag: 0, spd: g.spd },
      strongVs: [...(g.strongVs ?? [])],
      statuses: (g.startStatus ?? []).filter((id) => this.data.statuses[id]).map((id) => ({ id, rounds: PERMANENT })),
      guest: true,
    };
  }

  /** 지켜야 하는 것(수레): 움직이지 않고, 쓰러지면 목표 실패. */
  private makeEscort(x: EscortDef): Combatant {
    return {
      ...this.blankAlly('escort', x.name, x.sprite, 1, x.hp),
      base: { atk: 0, def: x.def, mag: 0, spd: 0 },
      objective: true,
    };
  }

  private blankAlly(id: string, name: string, sprite: string, level: number, hp: number): Combatant {
    return {
      id,
      side: 'party',
      defId: id,
      name,
      short: name,
      sprite,
      level,
      maxHp: hp,
      hp,
      base: { atk: 0, def: 0, mag: 0, spd: 1 },
      statuses: [],
      bills: [],
      strongVs: [],
      weakVs: [],
      detonates: false,
      skills: [],
      resources: {},
      maxResources: {},
      cracked: false,
      lumps: 0,
      painDebt: 0,
      erosion: 0,
      erodes: false,
      quiet: true,
      noHumans: false,
      sealed: [],
      offeringDebt: false,
      breakMax: 0,
      breakPts: 0,
      brokenUntil: 0,
      actions: [],
      leader: false,
      hungry: false,
      noPacify: true,
      intent: null,
      charged: null,
      fuel: null,
      away: null,
    };
  }
}
