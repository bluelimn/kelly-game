export type Kind = 'armed' | 'caster' | 'beast' | 'yokai' | 'iron';
export type Stat = 'atk' | 'def' | 'mag' | 'spd';
export type Side = 'party' | 'enemy';
/** 린이 빌리는 원소. 흙은 어디에나 있다. */
export type Element = 'water' | 'fire' | 'wind' | 'earth';

/** 눈금(4·5·6)마다 값이 다르면 배열 [4, 5, 6], 같으면 숫자 하나. */
export type Scalable = number | number[];

export interface KindDef {
  name: string;
  desc: string;
  icon: number;
  /** 사람(무장·술사) — 린은 사람을 겨누지 않는다 */
  human?: boolean;
}

export interface StatusDef {
  name: string;
  short: string;
  desc: string;
  mods?: Partial<Record<Stat, number>>;
  /** 적의 공격을 끌어온다 — 적이 한 명을 노릴 때 이 확률로 이쪽을 노린다(true 면 7할) */
  taunt?: boolean | number;
  skipTurn?: boolean;
  damageTaken?: number;
  /** 이 상태인 쪽이 주는 피해 배율 */
  damageDealt?: number;
  /** 이 상태인 쪽의 타격이 빗나갈 확률 */
  missChance?: number;
  /** 이 상태인 쪽의 타격이 빗나갈 확률(빗나감 상태 · 상대의 피하기를 합친 것)을 이만큼 덜어 낸다 — 백로의 눈 */
  accuracy?: number;
  /** 받는 회복 배율 */
  healTaken?: number;
  /** HP 가 「??」로 보인다(열 감각 상실) */
  hideHp?: boolean;
  /** 다음 행동이 보인다(눈·부엉이) */
  reveal?: boolean;
  /** 다음 타격 한 번은 빗나가지 않는다 */
  sureHit?: boolean;
  /** 모습이 바뀐다(스프라이트 키) */
  form?: string;
  /** 말을 못 한다 — 술법을 쓸 수 없다 */
  mute?: boolean;
  /** 소리를 내지 않는다 — 뚝새가 쪼지 않는다 */
  quiet?: boolean;
  /** 조작할 수 없다 — 가까운 적을 친다(value = 남은 차례 수) */
  auto?: boolean;
  /** 도착하면 술법 하나를 잊는다(건망) */
  sealSkill?: boolean;
  /** 나눠 질 수 없는 청구서 */
  noShare?: boolean;
  /** 차례를 건너뛰게 하는 상태(넘어짐·포박 등)를 받지 않는다 — 유안의 잠들지 않는 눈 */
  steady?: boolean;
  /** 겹쳐 걸린다(최대 단계). 능력치 배율이 단계만큼 곱해진다 */
  stackable?: number;
  /** 소리가 흩어졌다 — 적은 「기술」을 쓸 수 없고, 준비하던 기술도 끊긴다 */
  silence?: boolean;
  /** silence 로 준비가 끊길 때 알릴 까닭(없으면 「소리가 흩어져서」) */
  silenceReason?: string;
  /** 이 상태인 쪽을 노린 타격이 빗나갈 확률(걸 때 정한 값이 있으면 그 값) — 니카의 빗나갈 확률 */
  evade?: number;
  /** 이 상태인 쪽의 타격이 「대박」(피해 ×2, 버팀 1 더)일 확률(걸 때 정한 값이 있으면 그 값) — 니카의 운 */
  lucky?: number;
  /** 요괴를 부를 수 없다(종이좀이 계약서를 갉았다) */
  noSummon?: boolean;
  /** 지팡이를 쓰는 술법을 쓸 수 없다(흔한 막대기 — 천에 감긴 지팡이 · 후반동). 「천 풀기」 같은 free 술법만 쓸 수 있다 */
  sealStaff?: boolean;
  /** 지팡이 술법이 막힌 까닭(없으면 「천에 감겨 있다」) */
  sealReason?: string;
  /** 지팡이 값이 드는 술법만 막는다(그물 안의 지팡이 — 경화 · 결계 · 관절 타격은 된다) */
  sealStaffCost?: boolean;
  /** 씻어 낼 수 없다(전투 내내 가는 조건) */
  noCleanse?: boolean;
  /** skipTurn 인데 줄지 않는다 — 전투 내내 차례를 쓰지 못한다(물을 잡고 있는 린) */
  pinned?: boolean;
  /** 이 상태가 있는 동안 받지 않는 상태(앓아누움 — 넘어짐) */
  resists?: string[];
  /** 결계(노엘): 받는 피해의 절반을 이 상태를 건 적이 대신 받는다 */
  ward?: boolean;
  /** 기둥(빗속 여울): 지키는 것(호위)을 노린 공격을 대신 받는다 */
  coverEscort?: boolean;
  bad?: boolean;
}

export interface BillDef {
  status: string;
  delay: Scalable;
  rounds?: Scalable;
  value?: Scalable;
  /** 도착할 때 최대 HP의 이 비율만큼 한꺼번에 깎인다(lethal 이 아니면 HP 1에서 멈춘다). */
  damagePct?: Scalable;
  /** 미뤄 둔 아픔(통각 차단 중 HP 1 아래로 넘친 피해)의 이 비율이 함께 온다. damagePct 와 큰 쪽을 쓴다. */
  debtRatio?: number;
  /** 이 청구서의 피해로는 쓰러질 수 있다 */
  lethal?: boolean;
}

/** 나중에 도착하는 일격(굴림의 바위, 린의 돌담). */
export interface StrikeDef {
  delay: number;
  label: string;
  stat: 'atk' | 'mag';
  power: number;
  /** enemies = 적 전체, iron = 쇠틀만 */
  targets: 'enemies' | 'iron';
  partyStatus?: string;
  partyStatusRounds?: number;
}

export interface SkillEffect {
  /** unwrap = 천에 감긴 지팡이를 푼다(흔한 막대기 전투에서만 생기는 「천 풀기」) · flee = 확정으로 도망친다(유안의 바람의 길잡이) ·
   * barricade = 지키는 수레에 상태(status)를 걸고 적 전체 버팀을 깎는다(짐수레 뒤집기) · release = 동료 하나의 상태(status)를 풀어 준다(그물 풀기) ·
   * sweep = 우두머리 말고 모두 물로 돌려보낸다(판자 깨기) · tally = 셈(tally)을 amount 만큼 올리고 only 의 적에게 상태를 건다(2그램) ·
   * bowl = 굶은 적 하나를 먹여 돌려보낸다(보리 한 바가지) · finish = 아무것도 하지 않는다 — 끝내는 술법으로만 듣는다(접촉 폭발 · 짐칸 뒤집기 · 문 닫기) */
  type: 'damage' | 'status' | 'heal' | 'barrier' | 'resupply' | 'pacify' | 'scheduled' | 'field' | 'ironEat' | 'unwrap' | 'call' | 'bank' | 'flee' | 'barricade' | 'release' | 'sweep' | 'tally' | 'bowl' | 'finish';
  /** damage: 쓰러뜨리지 않는다(HP 1에서 멈춘다 — 겨눈 손 「…빗나갔습니다」) */
  nonLethal?: boolean;
  /** tally: 올리는 수 */
  amount?: number;
  /** tally: 상태를 거는 적(적 id) */
  only?: string[];
  stat?: 'atk' | 'mag';
  power?: Scalable;
  hits?: number;
  breakAny?: number;
  priorityNext?: boolean;
  status?: string;
  statusRounds?: Scalable;
  statusValue?: Scalable;
  explodePower?: number;
  receiverStatus?: string;
  /** 무너진 적에게 추가로 곱하는 피해 */
  vsBrokenBonus?: number;
  /** 이 종류의 적에게는 위력 · 버팀을 바꾸고 방어를 무시한다(관절 타격 — 쇠) */
  vsKind?: { kind: Kind; power?: number; ignoreDef?: boolean; breakAny?: number };
  /** 조준 불능: [적, 동료, 허공] 확률 */
  scatter?: number[];
  /** 결계가 엉뚱한 적 자리에 설 확률과 그때 거는 상태 */
  misplaceChance?: number;
  misplaceStatus?: string;
  /** 이 종류의 적에게만 듣는다 */
  onlyKind?: Kind;
  /** 보급: 대상 동료가 가진 자원만 이만큼 채운다(지팡이 내구도, 예물 수 등) */
  amounts?: Record<string, number>;
  lump?: number;
  /** 상태가 걸릴 확률(없으면 확정). ▼불리한 종류에는 반만 든다 */
  chance?: Scalable;
  /** 살아 있는 적이 하나 늘 때마다 더하는 확률 */
  chancePerFoe?: number;
  /** ▲유리한 종류에 상태가 걸리면 버팀을 이만큼 깎는다 */
  breakStrong?: number;
  /** 저주가 되돌아올 확률(되돌아오면 시전자가 같은 상태를 받는다) */
  backfire?: number;
  /** 되돌아올 때 같은 상태 대신 받는 상태(빗나갈 확률 → 니카가 넘어짐) */
  backfireStatus?: string;
  /** heal: 술력 대신 대상 최대 HP의 이 비율만큼 채운다 */
  hpPct?: number;
  /** heal: 나쁜 상태를 이만큼 씻는다(최근에 걸린 것부터) */
  cleanse?: number;
  /** damage: 대상을 고르지 않고 살아 있는 적에게 무작위로 이만큼 친다(숲의 손님) */
  randomHits?: number;
  /** 이 종류에는 상태 하나를 더 건다 */
  kindExtra?: { kind: Kind; status: string; rounds?: number; value?: number };
  /** 적에게 걸린 좋은 상태를 걷어 낸다 */
  dispelGood?: boolean;
  /** 이 종류의 적이 이 확률로 겁먹고 달아난다 */
  scare?: { kind: Kind; chance: number };
  /** 시전자에게 즉시 거는 상태(눈 → 시력 흐림) */
  selfStatus?: { status: string; rounds?: number; value?: number };
  /** 적 전체에 함께 거는 상태(부엉이 → 다음 행동 공개) */
  alsoFoes?: { status: string; rounds: number };
  /** scheduled: 지금 거는 준비 상태(엎드림·인사) */
  prep?: { who: 'allies' | 'self'; status: string; value?: number; rounds?: number };
  strike?: StrikeDef;
  /** field: 전장에 머무는 것(뚝새) */
  field?: string;
  fieldRounds?: number;
}

export interface SkillCost {
  staff?: Scalable;
  reagent?: number;
  hpPct?: number;
  /** 린의 예물. 모자라면 외상 — 다음 전투 첫 라운드에 정령이 삐친다 */
  offering?: number;
  food?: number;
  /** 고슈의 침식(늘어난다) */
  erosion?: number;
  /** 유안의 부적 종이. 모자라면 쓸 수 없다 */
  paper?: number;
}

/**
 * 유안의 부적: 오자 확률(misfire)로 이름과 다른 것(alt)이 나온다 — 유안은 쓴 대로 읽고, 부적은 쓰인 대로 발동한다.
 * alt.target: randomAlly = 출전 동료 하나(무작위). sleepless = 전투가 끝나면 출전 동료 전원 피로 +1(잠들지 않는 눈).
 */
export interface TalismanDef {
  misfire: number;
  alt?: { name: string; target: SkillDef['target'] | 'randomAlly'; effect: SkillEffect; sleepless?: boolean };
}

export interface SkillDef {
  owner?: string;
  name: string;
  desc: string;
  /** 큰 기술 — 쓰면 초상화 컷인이 뜬다(전투 화면 연출만) */
  cutin?: boolean;
  /** otherAlly = 자신을 뺀 동료, allAllies = 출전 동료 전체 */
  target: 'enemy' | 'allEnemies' | 'self' | 'ally' | 'otherAlly' | 'allAllies' | 'none';
  /** 이 종류의 적만 고를 수 있다 */
  targetKind?: Kind;
  /** 사람(무장·술사)만 고를 수 있다(오벨의 조항) */
  humansOnly?: boolean;
  gauge?: boolean;
  measure?: boolean;
  effect: SkillEffect;
  cost?: SkillCost;
  bill?: BillDef;
  /** 청구서가 여럿일 때(김·안개: 갈증 + 뜨거움) */
  bills?: BillDef[];
  /** 니카의 저주 — 판돈 올리기의 영향을 받는다 */
  curse?: boolean;
  /** 니카의 확률 버프 — 판돈 올리기를 받으면 확률(상태 값)·기간이 두 배 */
  luck?: boolean;
  /**
   * 오벨의 요괴. 같은 요괴는 한 전투에 한 번, 정기를 값으로 받는 요괴(청구 drained)끼리는 한 전투에 하나,
   * 지난 전투에 부른 요괴는 이번 전투에 못 부른다.
   */
  summon?: string;
  /** 린: 이 원소가 전장에 있어야 빌릴 수 있다 */
  elements?: Element[];
  /** 지팡이 술법을 막는 상태(천에 감김 · 후반동)에서도 쓸 수 있다 — 천 풀기 · 보고 · 다시 줍기 */
  free?: boolean;
  /** 유안의 부적(오자) */
  talisman?: TalismanDef;
  /** 이 동료가 출전해 서 있으면 값이 이것으로 바뀐다(판자 깨기 — 린의 바람이 옮겨 준다) */
  cheaperWith?: { member: string; cost: SkillCost };
  /** 한 번에 둘(좁은 길)에서는 우리 편도 하나씩 이 확률로 같은 상태를 받는다(넘어져라 — 길이 좁아서) */
  narrowSplash?: number;
  /** 이 동료가 출전해 서 있어야 쓸 수 있다(여섯 번째 · 겨눈 손 — 문을 여는 유안) */
  needsFront?: string[];
  /** 한 전투에 한 번 */
  once?: boolean;
  /** 나눠 낸 값(여섯 번째): 서 있는 다른 동료가 저마다 값을 하나씩 낸다 — 전투가 끝나면 피로 +1 */
  share?: boolean;
}

export interface CharacterDef {
  name: string;
  hp: number;
  atk: number;
  def: number;
  mag: number;
  spd: number;
  /** 레벨이 하나 오를 때마다 더하는 능력치(소수는 누적 후 버림) */
  growth: Record<'hp' | Stat, number>;
  strongVs: Kind[];
  weakVs: Kind[];
  detonates?: boolean;
  /** 원래 조용하다 — 뚝새가 쪼지 않는다(켈리) */
  quiet?: boolean;
  /** 사람(무장·술사)을 겨누지 않는다(린) */
  noHumans?: boolean;
  /** 출전 중이면 확률이 「N할」로 보인다(니카) */
  oddsReader?: boolean;
  /** 침식 게이지가 있다(고슈) */
  erodes?: boolean;
  /** 못 쓰는 장비(아이템의 notFor)를 끼려 할 때의 까닭 */
  gearRefusal?: string;
  sprite: string;
  /** 술법 → 익히는 레벨 */
  learn: Record<string, number>;
  /** 레벨 → 장착 칸 수 */
  slots: Record<string, number>;
  resources: Record<string, number>;
}

/** 전투에 나가는 동료의 레벨과 장착한 술법 */
export interface PartyMemberSetup {
  id: string;
  level: number;
  equipped: string[];
  /** 전투 전부터 붙어 있던 혹(바르트) */
  lumps?: number;
  /** 침식(고슈) */
  erosion?: number;
  /** 지난 전투의 외상(린) — 첫 라운드에 정령이 삐친다 */
  offeringDebt?: boolean;
  /** 지금 HP(없으면 가득). 여정에서는 전투 사이에 이어진다 */
  hp?: number;
  /** 지금 자원(지팡이·시약·예물). 없으면 가득 */
  resources?: Record<string, number>;
  /** 피로(도착하지 않은 청구서가 쌓인 것) — 1스택마다 최대 HP -10%(최대 5) */
  fatigue?: number;
  /** 장비가 더해 주는 능력치 */
  bonus?: Partial<Record<'hp' | Stat, number>>;
  /** 자원 최대치를 바꾼다(쇠 테가 갈라진 지팡이 — 70) */
  maxResources?: Record<string, number>;
  /** 이야기로 옷이 바뀌었을 때의 전투 그림(없으면 동료 정의의 그림) */
  sprite?: string;
}

export type Weather = 'clear' | 'rain';

export interface BattleOptions {
  /** 대기 동료(교대로 들어올 수 있다) */
  bench?: PartyMemberSetup[];
  /** 지난 전투에 부른 요괴들(이번 전투에는 못 부른다) */
  lastSummons?: string[];
  /** 숲의 호의 단계(회유 +5%/단계) */
  favor?: number;
  /** 일행의 식량(먹이 내밀기에 쓴다). 없으면 3 */
  food?: number;
  /** 식량이 바닥났다 — 켈리는 강화를 못 쓰고 전원 최대 HP -20% */
  starving?: boolean;
  /** 전투에서 쓸 수 있는 도구(가방) */
  items?: Record<string, number>;
  /** 비가 오면 불 원소가 없고 물이 있다. 오벨의 계약서가 젖는다 */
  weather?: Weather;
  /** 방수 먹임을 발라 계약서가 젖지 않았다 */
  contractsDry?: boolean;
  /** 일행의 돈(추심대가 빼앗는다). 없으면 0 */
  money?: number;
  /** 아직 배우지 않은 전투 장치 — 'share' 나눠 지기 · 또는 이 전투에서 쓸 수 없는 술법 id(계약 제2조 — 폭발 · 폭파) */
  locked?: string[];
  /** 술법이 잠긴 까닭(locked 의 술법 id 를 고르면 보인다) */
  lockReason?: string;
  /** 강화 배분표(오벨): 오벨이 출전해 있으면 켈리의 첫 속도 · 첫 근력 강화는 지팡이가 들지 않는다 */
  allot?: boolean;
  /** 니카의 판 경험 단계(2단계부터 판돈을 올려도 되돌아올 확률이 늘지 않는다) */
  luckStage?: number;
  /** 싸우는 곳의 지역 레벨 — 적 레벨은 이것으로 정한다 */
  areaLevel?: number;
  /** 숲지기에게 들은 「어귀의 말」 — 나눠 진 몫이 1라운드 늦게 오고, 동료가 덜 거절한다 */
  shareBear?: boolean;
  /** 이 전투에 함께하는 동행(산 용병 — 호른 가르). 조우의 guest 보다 앞선다 */
  guest?: GuestDef;
}

/** 가방의 물건: 소모품·재료·보급·장비 */
export interface ItemDef {
  name: string;
  desc: string;
  /** 사는 값(돈). 0이면 팔지 않는다 */
  price: number;
  /** 파는 값(돈) */
  sell?: number;
  kind: 'consumable' | 'material' | 'supply' | 'equipment';
  /** 전투에서 「도구」로 쓴다 */
  battle?: { effect: 'heal' | 'delay' | 'capture'; power?: number; user?: string };
  /** 보급: 사면 바로 동료의 자원으로 들어간다(시약 → 바르트, 예물 → 린, 식량 → 일행) */
  supply?: { member?: string; resource: string; amount: number };
  slot?: 'weapon' | 'armor' | 'accessory';
  stats?: Partial<Record<'hp' | Stat, number>>;
  /** 이 동료는 장착할 수 없다(이유는 동료 정의의 gearRefusal) */
  notFor?: string[];
  /** 잘 맞는 동료: 그 동료가 끼면 stats 에 더해 붙는 능력치(★) */
  fits?: Record<string, Partial<Record<'hp' | Stat, number>>>;
  /** 이 동료를 만나야 보이고 줍는다(조가비 — 린의 예물 재료) */
  joined?: string;
}

export interface EnemyAction {
  name: string;
  /**
   * attack 기본 / buffAllies 적 전체 강화 / selfBuff 자기 강화 / debuff 동료 약화 / guard 방어 / charge 다음 차례의 큰 기술 준비 /
   * steal 훔치기(도구·식량·돈·계약서) / escape 훔친 것을 들고 달아나기
   */
  type?: 'attack' | 'buffAllies' | 'selfBuff' | 'debuff' | 'guard' | 'charge' | 'steal' | 'escape' | 'ward';
  /** ward: 결계를 세워 줄 자기 편(적 정의 id — 노엘이 위그에게) */
  ally?: string;
  power?: number;
  /** weakest = HP 비율이 가장 낮은 동료 */
  target?: 'one' | 'all' | 'weakest';
  /** 이 동료만 노린다(그물 — 「막대기를 든 사람」 켈리). 그 동료가 없거나 이미 그 상태면 이 행동은 고르지 않는다 */
  targetId?: string;
  status?: string;
  rounds?: number;
  weight: number;
  /** 「기술」(울부짖기 같은 것) — 쓰면 화면에 크게 알린다. 소리가 흩어지면(소리 흩기) 쓸 수 없다. */
  skill?: boolean;
  /** 화면에 알릴 때의 설명 */
  desc?: string;
  /** 이 조건일 때만 고른다 */
  when?: ActionWhen;
  /** charge: 다음 차례에 쓰는 기술 */
  then?: EnemyAction;
  /** steal: 무엇을 훔치나(contract = 빈 계약지를 먹는다, 없으면 오벨의 계약서를 갉는다) */
  steal?: 'item' | 'food' | 'money' | 'contract';
  /** steal: 훔치는 양(식량 개수, 돈) */
  amount?: number;
  /** 켈리가 반응으로 흘리면 되치는 대신 이 적에게 이 상태를 건다(제25조 — 칼이 꺾인다) */
  reactBreak?: string;
  /** 함성(호루라기 · 고함) — 뚝새가 두 배로 쫀다 */
  shout?: boolean;
}

export interface ActionWhen {
  /** 자기 HP 비율이 이 값보다 낮을 때 */
  hpBelow?: number;
  /** 살아 있는 적(자기 편)이 이만큼 이상일 때 */
  alliesAtLeast?: number;
  /** 살아 있는 출전 동료가 이만큼 이상일 때 */
  partyAtLeast?: number;
  /** 이 라운드부터 */
  roundFrom?: number;
  /** 훔친 것을 들고 있을 때(true) / 아직 아무것도 못 훔쳤을 때(false) */
  hasLoot?: boolean;
  /** 자기에게 이 상태가 없을 때(꺾인 칼로는 제25조를 다시 못 쓴다) */
  selfLacks?: string;
  /** 이 동료가 출전해 서 있지 않을 때(「사호. 세워라」 — 켈리가 손목을 잡는다) */
  absent?: string;
}

export interface EnemyDef {
  name: string;
  short?: string;
  kind: Kind;
  /** 레벨 1 기준 경험치·능력치. 실제 레벨은 출전 동료 평균에 맞춘다. */
  exp: number;
  hp: number;
  atk: number;
  def: number;
  spd: number;
  break: number;
  sprite: string;
  /** 이보다 낮은 레벨로는 나오지 않는다 */
  minLevel?: number;
  /** 동료 평균보다 이만큼 높게 나온다(우두머리 +1 등) */
  levelBonus?: number;
  /** 보스 */
  boss?: boolean;
  /** 연료: 이만큼 행동하면 연료가 떨어져 철관이 된다(외골격) */
  fuel?: number;
  /** 무리의 우두머리 — 회유하면 무리 전체가 돌아간다(회유 -20%) */
  leader?: boolean;
  /** 굶주렸다(회유 -20%) */
  hungry?: boolean;
  /** 회유할 수 없다 */
  noPacify?: boolean;
  /** 쓰러뜨리면 남기는 것: 고기(식량)와 물건(재료·팔 것). 전투로는 돈을 주지 않는다. */
  loot?: { food?: number; items?: Record<string, number> };
  /** 무너진 이 요괴와 계약하면(빈 계약지) 오벨이 이 술법을 얻는다 */
  capture?: string;
  /** 전투를 시작할 때부터 걸려 있는 상태(까마귀·이삭 할미의 날램 등) */
  startStatus?: Array<{ status: string; value?: number }>;
  /** 버팀만 있는 것(저울 수레): HP 피해를 받지 않고, 칠 때마다 버팀이 적어도 1 깎인다. 행동하지 않는다(stopOnBreak 이면 행동한다). */
  breakOnly?: boolean;
  /** 버팀이 다 빠지면 멈춘다(조사대 외골격 — 멈춘 쇠). ▲ 상성으로 치면 버팀 2칸 */
  stopOnBreak?: boolean;
  /** 궁지: HP가 절반 아래면 주는 피해가 이만큼(굶은 탈영병 — 「…배고파」) */
  desperate?: number;
  /** 굶었다 — 「보리 한 바가지」를 내밀면 받아 들고 물러난다 */
  starving?: boolean;
  /** 「전부다.」 — 이 적이 서 있는 동안은 아무도 한 바가지를 받지 않는다 */
  greedy?: boolean;
  /** 줄(노마 삼형제): 같은 줄의 하나가 넘어지면 줄 전체가 넘어진다(큰 것부터 차례로 포개진다) */
  chain?: string;
  /** 무리(세 손 — 노마 · 회수조 · 학원): 켈리를 노린 공격을 다른 무리가 막는다 */
  faction?: string;
  /** HP 비율이 이 값보다 낮아지면 스스로 무릎을 꿇고 물러난다(학원 쇠틀 — 「먼저 꿇을게요」) */
  kneelBelow?: number;
  actions: EnemyAction[];
}

/** 이야기 전투에 함께 싸우는 동행(조작할 수 없다 — 가브릴) */
export interface GuestDef {
  id: string;
  name: string;
  sprite: string;
  hp: number;
  atk: number;
  def: number;
  spd: number;
  strongVs?: Kind[];
  /** 처음부터 걸린 상태(호른 가르 — 틈막이: 적의 공격을 끌어온다) */
  startStatus?: string[];
}

/** 목표형 전투에서 지켜야 하는 것(난민 수레 등). 움직이지 않고, 쓰러지면 실패. */
export interface EscortDef {
  name: string;
  sprite: string;
  hp: number;
  def: number;
  /** 이 라운드를 다 버티면 이긴다(남은 적은 물러간다) */
  rounds: number;
  /** 적이 수레를 노릴 확률 */
  focus: number;
}

/**
 * 늪 전투(모라 늪 방어전): 사람 적은 무너지면 늪에 빠져 물러나고, 발밑이 라운드마다 버팀을 갉는다.
 * 저울(scale)이 무너지면 남은 적이 모두 물러간다. 기한(rounds)이 지나도록 저울이 남아 있으면 실패.
 */
export interface SwampDef {
  /** 이 라운드가 끝날 때까지 저울이 남아 있으면 「막지 못했다」 */
  rounds: number;
  /** 저울 수레(적 id) */
  scale: string;
  /** 이 적이 서 있는 동안 저울이 라운드마다 버팀을 되찾는다 */
  guardBy?: string;
  guardRestore?: number;
  /** 발밑: 이 라운드마다(2 = 짝수 라운드) 모든 적의 버팀이 1 빠진다. 길을 아는 동료(guide)가 출전해 있으면 every 1 */
  drainEvery: number;
  guide?: string;
  /** 물길: 이 상태가 걸리거나 이 술법에 맞으면 버팀이 하나 더 빠진다 */
  bonusStatuses?: string[];
  bonusSkills?: string[];
}

export interface EncounterDef {
  name: string;
  desc: string;
  bg: string;
  enemies: string[];
  /** 편성 화면의 처음 추천(저장된 편성이 없을 때) */
  party?: string[];
  /** 이야기상 중요한 전투 — 도주할 수 없다 */
  noEscape?: boolean;
  /** 전장에 있는 원소(흙은 늘 있다) */
  elements?: Element[];
  /** 적 레벨 = 싸우는 곳의 지역 레벨 + 이 값(보스전 +1·+2 등) */
  levelOffset?: number;
  /** 이 전투의 적 HP · 공격 배율(13 · 14장 — 장비를 갖춘 일행 기준으로 맞춘다. 다른 장과 함께 쓰는 적의 기본값은 그대로 둔다) */
  boost?: { hp?: number; atk?: number };
  /** 전투 곡(없으면 전투 · 보스) — 추적대 · 현상금은 chase */
  bgm?: string;
  guest?: GuestDef;
  escort?: EscortDef;
  /** 흔한 막대기: 켈리의 지팡이가 천에 감긴 채 시작한다(막대기로 치면 부러지며 소문이 난다) */
  stick?: boolean;
  /** 전투를 시작할 때 출전 동료에게 거는 상태(옛길 늪 — 무게 순서대로 빠짐) */
  partyStatus?: Record<string, { status: string; rounds: number; bench?: boolean }>;
  swamp?: SwampDef;
  /** 잿빛 땅: 물이 대답하지 않는다 — 비가 와도 전장 원소에 물이 없다 */
  ashen?: boolean;
  /** 적이 이 동료를 노리지 않는다(산 채로 데려가려는 켈리). 이 동료만 남으면 진다(쇠 테는 방패로 넘어간다) */
  spare?: string;
  /** 이 동료는 출전에서 뺄 수 없다(쇠 테의 켈리) */
  forceFront?: string[];
  /** 전투를 시작할 때 동료에게 더해 주는 술법(후반동의 켈리 「보고」) */
  grant?: Record<string, string[]>;
  /** 이 동료는 계량할 수 없다 — 「달아서」를 골라도 늘 「급히」(저울 없이) */
  noScale?: string;
  escape?: EscapeDef;
  rout?: RoutDef;
  /** 이 라운드가 끝나면 늑대 울음 — 짐승은 모두 끌려가고 냄새를 잃은 사람은 물러간다(이긴다) */
  wolfHowl?: number;
  /** 이 동료가 강화(눈금 술법)를 쓰지 않고 이기면 상처가 하루 더 아물고, 쓰면 피로 +2(지금은 안 써) */
  restraint?: string;
  /**
   * 물러감: rounds 라운드가 끝나면 남은 적이 모두 물러간다(이긴다). by = 누가 물러가게 하나(lek 「계약서.」 · wall 돌담).
   * needs 동료가 일행에 있어야(출전 · 대기 상관없이) 일어난다.
   */
  withdraw?: { rounds: number; by: string; needs?: string };
  /** 이 적(우두머리)이 쓰러지거나 묶이면 남은 적이 무기를 내려놓는다(이긴다) */
  surrender?: string;
  /** 살 수 있는 용병(굽이의 밤 · 틈 — 호른 가르): 사면 동행으로 함께 싸운다. barley = 값(보리 되) */
  hire?: { id: string; barley: number; guest: GuestDef };
  /** 수레 수를 센다(호송): 지키는 수레가 받은 피해 1할마다 수레 하나를 잃는다 — 여정이 센다 */
  carts?: boolean;
  /** 꼬리를 만다: by 동료가 출전해 서 있으면 round 라운드가 끝날 때 enemy 가 모두 물러간다(두 방 — 고슈와 개) */
  cowed?: { by: string; enemy: string; round: number };
  /** 한 번에 n(좁은 길): 살아 있는 적 가운데 앞의 n만 노릴 수 있고 차례가 온다. 앞이 쓰러지면 뒤가 올라온다 */
  narrow?: number;
  /** 이 전투에서 쓸 수 없는 술법과 그 까닭(좁은 길 — 기름통 옆에서는 열을 걸지 않는다) */
  lock?: { skills: string[]; reason: string };
  /**
   * 끝내는 술법: from 라운드부터 쓸 수 있고, 쓴(굴림은 떨어진) 라운드가 끝나면 남은 적이 모두 물러간다(이긴다).
   * allyBelow: 출전 동료가 HP 이 비율 아래면 from 전이라도(겨눈 손). withStatus: 쓰는 동료에게 이 상태가 있으면 from 전이라도(그물 속의 짐칸 뒤집기).
   */
  finisher?: { skill: string; from: number; note: string; allyBelow?: number; withStatus?: string };
  /** 이 동료 혼자 싸운다(결투 — 나머지는 대기석에서 지켜보고 교대할 수 없다) */
  solo?: string;
  /** 이 전투는 늘 이 날씨(빗속 여울) */
  weather?: Weather;
  /** 대신 받기(쇠실 그물): from 동료에게 status 를 거는 행동을 by 동료가 앞줄에 서 있으면 대신 받는다 — 받는 상태는 as */
  intercept?: { status: string; from: string; by: string; as: string };
  /** 세 손: 켈리를 노린 공격을 다른 무리(faction)의 적이 이 확률로 막는다 */
  rivals?: number;
  /** 적 전체가 이 상태로 시작한다(제 종이 — 첫 차례를 망설인다) */
  enemyStatus?: string;
  /** 셈(2그램): by 가 대기석에 있으면 라운드마다 bench 만큼, 출전하면 skill 을 쓸 때만 오른다. goal 이 차면 이긴다 */
  tally?: { name: string; goal: number; by: string; bench: number; skill: string };
  /** 이 동료가 쓰러지면 진다(물길이 닫힌다 — 다시 싸운다) */
  mustStand?: string;
  /** 쓰러진 적을 이렇게 알린다(「물에 빠졌다」 — 죽지 않는다) */
  koText?: string;
}

/** 빠져나가는 전투(기록에 없는): rounds 라운드를 버티면 빠져나간다. skill(서기)을 쓰면 그 라운드가 끝날 때 빠져나간다. */
export interface EscapeDef {
  rounds: number;
  skill?: string;
  /** 빠져나온 뒤 결과 화면의 한 줄(없으면 「빠져나왔다 — 숲 가장자리를 따라 하류로」) */
  note?: string;
}

/**
 * 지는 전투(쇠 테): stopper 가 멈추거나, rounds 라운드가 끝나거나, spare 말고 출전 동료가 모두 쓰러지면 방패 —
 * spare(켈리)가 지팡이를 떨구고 명령판에 bank(둑 치기) 하나만 남는다. 쓰면 패주(routed).
 */
export interface RoutDef {
  stopper: string;
  rounds: number;
  bank: string;
  /** 고슈 「…내가」: 1라운드가 끝나면 by(합류해 있으면 대기석에서도)가 enemy 를 count 만큼 끌고 간다 — back 라운드에 돌아온다. by 는 돌아오지 않는다 */
  lure?: { by: string; enemy: string; count: number; back: number };
}

export interface LevelsDef {
  maxLevel: number;
  /** 레벨 1부터 각 레벨에 도달하는 누적 경험치 */
  expTable: number[];
}

export interface GameData {
  kinds: Record<Kind, KindDef>;
  statuses: Record<string, StatusDef>;
  characters: Record<string, CharacterDef>;
  skills: Record<string, SkillDef>;
  enemies: Record<string, EnemyDef>;
  encounters: Record<string, EncounterDef>;
  levels: LevelsDef;
  items: Record<string, ItemDef>;
}

export interface StatusInst {
  id: string;
  rounds: number;
  value?: number;
  stacks?: number;
}

export interface Bill {
  uid: number;
  status: string;
  arriveRound: number;
  rounds: number;
  value?: number;
  damagePct?: number;
  debtRatio?: number;
  lethal?: boolean;
  /** 나눠 진 청구서(다시 나눌 수 없다) */
  shared?: boolean;
  from: string;
}

export interface Combatant {
  id: string;
  side: Side;
  defId: string;
  name: string;
  /** 순서 막대에 쓰는 짧은 이름 */
  short: string;
  kind?: Kind;
  sprite: string;
  level: number;
  maxHp: number;
  hp: number;
  base: Record<Stat, number>;
  statuses: StatusInst[];
  bills: Bill[];
  strongVs: Kind[];
  weakVs: Kind[];
  detonates: boolean;
  skills: string[];
  resources: Record<string, number>;
  maxResources: Record<string, number>;
  cracked: boolean;
  lumps: number;
  /** 통각 차단 중 HP 1 아래로 넘쳐 미뤄 둔 피해 */
  painDebt: number;
  /** 침식 0~100(고슈) */
  erosion: number;
  erodes: boolean;
  quiet: boolean;
  noHumans: boolean;
  /** 건망으로 잊은 술법 */
  sealed: string[];
  /** 이번 전투에서 예물이 모자라 외상을 졌다(린) */
  offeringDebt: boolean;
  breakMax: number;
  breakPts: number;
  /** 무너진 경우, 이 라운드까지 행동하지 못한다. 0이면 무너지지 않음. */
  brokenUntil: number;
  actions: EnemyAction[];
  leader: boolean;
  hungry: boolean;
  noPacify: boolean;
  /** 적이 이번 라운드에 하려는 행동(라운드 시작에 정한다) */
  intent: EnemyAction | null;
  /** 준비해 둔 큰 기술 — 다음 차례에 쓴다(무너지거나 소리가 흩어지면 끊긴다) */
  charged: EnemyAction | null;
  /** 남은 연료(외골격). null 이면 연료가 없는 적 */
  fuel: number | null;
  /** 전장을 떠났다(회유되어 돌아감 / 겁먹고 달아남 / 계약해 오벨에게 감 / 늪에 빠져 물러남 / 돌려보냄 — 물에 넣거나 먹여 보냄) */
  away: 'pacified' | 'fled' | 'captured' | 'sunk' | 'lured' | 'gone' | 'sent' | null;
  /** 동행(가브릴) — 동료가 아니라서 조작할 수 없고 저절로 싸운다 */
  guest?: boolean;
  /** 지켜야 하는 것(수레) — 움직이지 않는다 */
  objective?: boolean;
  /** 훔쳐서 들고 있는 것(쓰러뜨리면 돌려받는다) */
  loot?: { food: number; money: number; items: string[] };
}

export type Outcome = 'win' | 'lose' | 'fled' | 'failed' | 'routed';
export type Affinity = 'strong' | 'weak' | null;
export type MeasureMode = 'careful' | 'hasty';
export type MeasureResult = 'careful' | 'exact' | 'surplus' | 'deficit';

export type Command =
  | { type: 'attack'; target: string }
  | { type: 'guard' }
  | { type: 'flee' }
  /** 교대: out = 나가는 출전 동료(자기 자신 또는 쓰러진 동료), in = 들어오는 대기 동료 */
  | { type: 'swap'; out: string; in: string }
  /** 도구: 회복약(동료), 미룸 환(동료의 청구서 bill), 빈 계약지(무너진 요괴) */
  | { type: 'item'; item: string; target: string; bill?: number }
  | { type: 'skill'; skill: string; gauge?: number; measure?: MeasureMode; target?: string };

export type BattleEvent =
  | { t: 'round'; round: number }
  | { t: 'billArrive'; who: string; status: string }
  | { t: 'statusOn'; who: string; status: string; rounds: number }
  | { t: 'statusOff'; who: string; status: string }
  | { t: 'breakRestore'; who: string }
  | { t: 'skip'; who: string; reason: 'broken' | 'status'; status?: string }
  | {
      t: 'act';
      who: string;
      name: string;
      skill?: string;
      gauge?: number;
      /** 적의 기술·방어 — 화면에 크게 알린다 */
      special?: { kind: 'skill' | 'guard'; desc: string };
    }
  | { t: 'deferred'; who: string; name: string }
  | { t: 'fizzle'; who: string; name: string; reason?: string }
  | { t: 'measure'; who: string; result: MeasureResult; mult: number; hpLoss?: number; hp?: number; lumps?: number }
  | { t: 'cost'; who: string; resource: string; amount: number; left: number }
  | { t: 'overflow'; who: string; amount: number; hp: number }
  | { t: 'staffCracked'; who: string }
  | { t: 'scatter'; who: string; outcome: 'enemy' | 'ally' | 'miss'; target?: string }
  | { t: 'misplace'; who: string; target: string }
  | {
      t: 'resupply';
      who: string;
      target: string;
      gains: Array<{ resource: string; amount: number; left: number }>;
      lumps: number;
    }
  | { t: 'billHurt'; who: string; amount: number; hp: number; debt?: number }
  | { t: 'endure'; who: string; stored: number; debt: number; taken: number }
  | {
      t: 'damage';
      who: string;
      from: string;
      amount: number;
      hp: number;
      aff: Affinity;
      breakPts: number;
      explosion?: boolean;
      /** 니카의 운 — 대박(피해 ×2) */
      lucky?: boolean;
    }
  | { t: 'miss'; who: string; from: string; evaded?: boolean }
  | { t: 'chip'; who: string; breakPts: number }
  | { t: 'strikeSet'; who: string; label: string; inRounds: number }
  | { t: 'broken'; who: string }
  | { t: 'heal'; who: string; from: string; amount: number; hp: number }
  | { t: 'billIssue'; who: string; status: string; inRounds: number }
  | { t: 'guard'; who: string }
  | { t: 'flee'; who: string; ok: boolean; chance: number }
  | { t: 'resist'; who: string; status: string }
  | { t: 'backfire'; who: string; status: string; luck?: boolean }
  | { t: 'summon'; who: string; summon: string }
  | { t: 'strike'; who: string; label: string }
  | { t: 'fieldOn'; field: string; until: number }
  | { t: 'fieldOff'; field: string }
  | { t: 'peck'; who: string; amount: number; hp: number }
  | { t: 'pacify'; who: string; target: string; chance: number; ok: boolean }
  | { t: 'leave'; who: string; reason: 'pacified' | 'fled' | 'captured' | 'sunk' | 'lured' | 'gone' | 'sent' }
  /** 흔한 막대기가 부러졌다 — 소문이 난다(rumor = 소문이 난 적이 있으면 true) */
  | { t: 'stickSnap'; who: string; rumor: boolean }
  | { t: 'unwrap'; who: string }
  /** 늪: 발밑이 버팀을 갉았다 / 저울을 받쳤다 / 기한 */
  | { t: 'footing'; who: string[] }
  | { t: 'propScale'; who: string; scale: string; breakPts: number }
  | { t: 'deadline'; left: number }
  | { t: 'steal'; who: string; what: 'item' | 'food' | 'money' | 'contract' | 'gnaw'; item?: string; amount: number }
  | { t: 'recover'; who: string; food: number; money: number; items: string[] }
  | { t: 'holdOut'; rounds: number }
  /** 빠져나갔다(기록에 없는): 라운드를 버텼거나(rounds) 서기가 적는 동안(scribe) */
  | { t: 'escape'; by: 'rounds' | 'scribe' }
  /** 서기가 「본 것을 적어라」 — 적이 이번 라운드 남은 행동을 잃는다 */
  | { t: 'scribe'; who: string; skill?: string }
  | { t: 'misfire'; who: string; name: string; alt: string }
  | { t: 'gate'; who: string }
  | { t: 'withdraw'; by: string }
  | { t: 'surrender'; who: string }
  /** 반응: 켈리가 노린 공격을 흘리고 되쳤다(broke = 되치는 대신 그 적에게 건 상태 — 칼 꺾임) */
  | { t: 'react'; who: string; from: string; broke?: string }
  /** 한 번에 둘: 뒤에 있던 적이 앞으로 올라왔다 */
  | { t: 'stepUp'; who: string }
  /** 끝내는 술법이 듣는다 — 이 라운드가 끝나면 남은 적이 물러간다 / 물러갔다 */
  | { t: 'finishSet'; skill: string }
  | { t: 'finish'; skill: string; note: string }
  /** 셈(2그램): 통이 count 가 되었다(by bench = 대기석의 바르트가 쟀다 / skill = 출전한 바르트가 썼다) */
  | { t: 'tally'; count: number; goal: number; by: 'bench' | 'skill'; who: string }
  | { t: 'tallyDone'; count: number; goal: number }
  /** 서 있어야 하는 동료가 쓰러졌다(물길이 닫혔다) */
  | { t: 'mustFall'; who: string }
  /** 보리 한 바가지를 받아 들고 물러났다 */
  | { t: 'bowl'; who: string; target: string }
  /** 판자 깨기: 판자 위의 적이 모두 물로 */
  | { t: 'sweep'; who: string; enemies: string[] }
  /** 여섯 번째: 서 있는 동료가 값을 하나씩 나눠 냈다(what — 종이 1 · 시약 1 · 예물 1 · 침식 · 빗나감 · 입 막음 · HP) */
  | { t: 'sixthShare'; who: string; paid: Array<{ who: string; what: string }> }
  /** 노엘의 결계: 감싼 쪽(for)이 받은 피해의 절반을 결계를 세운 쪽(who)이 받았다 */
  | { t: 'ward'; who: string; for: string; amount: number; hp: number }
  /** 줄(노마): 하나가 넘어지자 줄 전체가 포개졌다 */
  | { t: 'chain'; who: string; enemies: string[] }
  /** 세 손: 다른 무리의 적(who)이 켈리를 노린 공격(from)을 막았다 */
  | { t: 'rivalBlock'; who: string; from: string; target: string }
  /** 학원 쇠틀이 스스로 무릎을 꿇었다 */
  | { t: 'kneel'; who: string }
  /** 쇠실 그물: by 가 from 을 밀고 대신 걸렸다 */
  | { t: 'intercept'; who: string; from: string; status: string }
  /** 그물 풀기 등 — 동료의 상태를 풀어 주었다 */
  | { t: 'release'; who: string; from: string; status: string }
  /** 고슈가 출전해 있어 개가 꼬리를 말고 물러났다 */
  | { t: 'cowed'; by: string; enemies: string[] }
  /** 강화 배분표: 오벨이 출전해 있어 이번 강화는 지팡이가 들지 않았다 */
  | { t: 'allot'; who: string; skill: string }
  /** 고슈 「…내가」: 늑대가 되어 적을 숲으로 끌고 간다(돌아오지 않는다) / 끌려갔던 적이 돌아왔다 */
  | { t: 'lure'; who: string; enemies: string[]; back: number }
  | { t: 'return'; who: string[] }
  /** 멈춘 쇠(조사대 외골격) */
  | { t: 'stopped'; who: string }
  /** 방패: 켈리가 지팡이를 떨군다(「예. 알겠습니다.」) / 둑을 쳤다 — 쇠 테가 갈라진다 */
  | { t: 'shield'; who: string; by: 'stopped' | 'rounds' | 'alone' }
  | { t: 'bank'; who: string }
  /** 늑대 울음: 짐승이 끌려가고 사람은 물러간다 */
  | { t: 'howl'; beasts: string[] }
  /** 저울 없이 — 「달아서」를 골랐어도 급히 쓴다 */
  | { t: 'noScale'; who: string }
  | { t: 'item'; who: string; item: string; target: string; left: number }
  | { t: 'delayBill'; who: string; status: string; arriveRound: number }
  | { t: 'capture'; who: string; target: string; chance: number; ok: boolean; skill?: string }
  | { t: 'erosion'; who: string; value: number; delta: number }
  | { t: 'feral'; who: string }
  | { t: 'seal'; who: string; skill: string }
  | { t: 'offeringDebt'; who: string }
  | { t: 'swap'; out: string; in: string; slot: number }
  | { t: 'charge'; who: string; name: string; desc: string }
  | { t: 'chargeLost'; who: string; name: string; reason: string }
  | { t: 'outOfFuel'; who: string }
  | { t: 'share'; from: string; to: string; status: string; ok: boolean; reason?: string }
  | { t: 'ko'; who: string }
  | { t: 'end'; outcome: Outcome };

export type Step =
  | { kind: 'events'; events: BattleEvent[] }
  | { kind: 'playerTurn'; actor: Combatant }
  | { kind: 'end'; outcome: Outcome };

export interface OrderPreview {
  current: string | null;
  now: string[];
  next: string[];
  nextBills: Array<{ who: string; status: string }>;
}

export interface SettlementLine {
  id: string;
  name: string;
  /** 전투가 끝났을 때 대기석에 있었다 */
  bench: boolean;
  hp: number;
  maxHp: number;
  unsettled: string[];
  fatigue: number;
  lumps: number;
  /** 이번 전투에서 새로 붙은 혹 */
  lumpsGained: number;
  erosion: number;
  offeringDebt: boolean;
  resources: Record<string, number>;
  maxResources: Record<string, number>;
  cracked: boolean;
  /** 여섯 번째의 값을 나눠 냈다(전투가 끝나면 피로 +1) */
  shared?: boolean;
}
