import { describe, expect, it } from 'vitest';
import { GAME_DATA } from '../battle/data';
import { decodeSave, encodeSave } from './storage';
import {
  acceptQuest,
  applyBattle,
  battleLoot,
  beam,
  beamJudge,
  buy,
  camp,
  campFoodCost,
  campHint,
  craft,
  doShare,
  equipGear,
  formatMoney,
  gamble,
  gather,
  itemVisible,
  LAUNDRY,
  laundry,
  laundryJudge,
  laundryLearned,
  moveTo,
  neighbors,
  prePacify,
  prePacifyChance,
  priceOf,
  questsOfTown,
  recipesShown,
  removeLumps,
  repairStaff,
  rest,
  sell,
  SHARE_TASK,
  shareTasks,
  staffRepairInShop,
  staffRepairPrice,
  battleDrops,
  stepsLeft,
  storyTravel,
  turnIn,
  BARLEY,
  exchange,
  facilityOpen,
  flail,
  flailJudge,
  hire,
  pursuitBonus,
  PURSUIT,
  refreshForecast,
  sellPrice,
  work,
  wrathBonus,
  YUAN_LOSS,
  BOUNTY,
  bagRecipes,
  approachFolk,
  folkPrice,
  folkWayCheck,
  recordBestiary,
  sniff,
  SQUARE,
  ECONOMY as ECON,
  GRANARY,
  nightFee,
  sellBarley,
  stall,
  eatHen,
  GUIDE,
  HENS,
  REFUGEES,
  SACKS,
  TOLL,
  WANTED,
  chooseSacks,
  goshScents,
  sacksKeptText,
  sacksPending,
  wantedRate,
  wantedShare,
  type BattleSummary,
} from './journey';
import { battleSetup, FAVOR_FLOOR, gearBonus, hpOf, isAway, isJoined, isStarving, itemStatsFor, knownSkills, maxHpOf, newSave, newVeteranSave, normalize, resourceMax, resourceOf, toggleEquip, toggleFormation, woundBonus } from './progress';
import { enemyExp, SIXTH } from '../battle/engine';
import { applyEffect, arriveEffects, chapterCardKey, chapterName, doneKey, lockReason, nextGoal, nodeOpen, winEffects } from './chapter';
import { endChapter, WORLD } from './world';
import manifest from '../../../img/manifest.json';
import { halPun } from '../ui/josa';

const fixed = (v: number) => () => v;

function summary(save: ReturnType<typeof newSave>, over: Partial<BattleSummary>): BattleSummary {
  const lines = save.formation.map((id) => ({
    id,
    name: id,
    bench: false,
    hp: 30,
    maxHp: 100,
    unsettled: [],
    fatigue: 0,
    lumps: 0,
    lumpsGained: 0,
    erosion: 0,
    offeringDebt: false,
    resources: { ...GAME_DATA.characters[id].resources },
    maxResources: { ...GAME_DATA.characters[id].resources },
    cracked: false,
  }));
  return { encounter: 'm1_dogs', outcome: 'win', lines, exp: 0, enemies: [], food: save.journey.food, items: {}, captured: [], backfires: {}, summoned: [], ...over };
}

describe('돈과 상점', () => {
  it('냥·돈으로 적고, 보급품은 동료에게 바로 들어가며 가득하면 사지 않는다. 린이 출전하면 1할 싸다', () => {
    expect(formatMoney(34)).toBe('3냥 4돈');
    expect(formatMoney(30)).toBe('3냥');
    const save = newVeteranSave();
    save.members.bart.resources.reagent = 8;
    expect(buy(save, 'reagent', 'tarsil').ok).toBe(true);
    expect(resourceOf(save, 'bart', 'reagent')).toBe(9);
    save.members.rin.resources.offering = 12;
    expect(buy(save, 'offering', 'tarsil')).toMatchObject({ ok: false });

    const before = save.journey.money;
    buy(save, 'potion', 'tarsil');
    expect(save.journey.money).toBe(before - 8);
    save.formation = ['kelly', 'rin'];
    buy(save, 'dagger', 'tarsil');
    expect(save.journey.money).toBe(before - 8 - Math.round(15 * 0.9));
    expect(sell(save, 'dagger').ok).toBe(true);
  });

  it('마을 시설과 물건 목록이 맞물린다: 대장간(공방)이 있는 마을은 장비만 팔고, 파는 물건은 모두 있다', () => {
    for (const [id, t] of Object.entries(WORLD.towns)) {
      for (const item of [...t.shop, ...(t.smith ?? [])]) expect(GAME_DATA.items[item], `${id}: ${item}`).toBeDefined();
      expect(t.facilities.includes('smith'), id).toBe((t.smith ?? []).length > 0);
      for (const item of t.smith ?? []) expect(GAME_DATA.items[item].slot, `${id}: ${item}`).toBeDefined();
    }
  });

  it('걷는 마을: 시설마다 문 자리가 하나씩 거리 안에 있고, 건물(폭 약 100)이 겹치지 않으며, 거리 그림이 있다', () => {
    const images = (manifest as { images: Record<string, unknown> }).images;
    for (const [id, t] of Object.entries(WORLD.towns)) {
      const { doors, width, gate, bg } = t.street;
      expect(Object.keys(doors).sort(), id).toEqual(t.facilities.filter((f) => f !== 'square').sort());
      const xs = [gate, ...Object.values(doors)].sort((a, b) => a - b);
      expect(xs[0], id).toBeGreaterThan(0);
      expect(xs[xs.length - 1], id).toBeLessThan(width);
      for (let i = 1; i < xs.length; i++) expect(xs[i] - xs[i - 1], `${id} ${xs[i]}`).toBeGreaterThanOrEqual(110);
      expect(images[bg], bg).toBeDefined();
    }
  });

  it('장비: 켈리는 무기를 들 수 없고, 갑옷 HP는 최대 HP에 더해진다', () => {
    const save = newVeteranSave();
    save.journey.items.dagger = 1;
    save.journey.items.boneNecklace = 1;
    expect(equipGear(save, 'kelly', 'dagger').reason).toContain('지팡이');
    const max = maxHpOf(save, 'kelly');
    expect(equipGear(save, 'kelly', 'boneNecklace').ok).toBe(true);
    expect(maxHpOf(save, 'kelly')).toBe(max + 15);
  });

  it('장비 제한과 잘 맞는 동료: 린은 날붙이를 못 들고(까닭을 말한다), 구슬 팔찌는 린이 끼면 술력이 더 붙는다. 옛 저장본의 못 쓰는 장비는 가방으로 돌아간다', () => {
    const save = newVeteranSave();
    save.journey.items.dagger = 1;
    save.journey.items.beadBracelet = 2;
    expect(equipGear(save, 'rin', 'dagger').reason).toContain('사람을 겨누는');
    expect(equipGear(save, 'rin', 'beadBracelet').ok).toBe(true);
    expect(equipGear(save, 'nika', 'beadBracelet').ok).toBe(true);
    expect(gearBonus(save, 'rin').mag).toBe(2 + 3);
    expect(gearBonus(save, 'nika').mag).toBe(2);

    const old = JSON.parse(JSON.stringify(save));
    old.members.gosh.gear = { armor: 'leatherVest' };
    const loaded = normalize(old);
    expect(loaded.members.gosh.gear).toEqual({});
    expect(loaded.journey.items.leatherVest).toBe(1);
  });

  it('채집: 먹을 것은 식량이 5 이하일 때만 줍고, 고철·약초 같은 재료는 언제든 줍는다', () => {
    const save = newVeteranSave();
    save.journey.node = 'corridor_edge';
    save.journey.food = 6;
    expect(gather(save, fixed(0))).toMatchObject({ ok: false, reason: expect.stringContaining('넉넉') });
    save.journey.food = 5;
    expect(gather(save, fixed(0)).ok).toBe(true);
    expect(save.journey.food).toBe(6);

    save.journey.node = 'scrap_basin';
    save.journey.food = 8;
    const scrap = save.journey.items.scrap ?? 0;
    expect(gather(save, fixed(0))).toMatchObject({ ok: true, note: expect.stringContaining('먹을 것은 줍지 않았다') });
    expect(save.journey.food).toBe(8);
    expect(save.journey.items.scrap).toBe(scrap + 1);
  });

  it('채집: 조가비(린의 예물 재료)는 린을 만난 뒤에만 줍는다', () => {
    const save = newSave();
    save.journey.node = 'swamp';
    expect(gather(save, fixed(0))).toMatchObject({ ok: true, note: expect.not.stringContaining('조가비') });
    expect(save.journey.items.shell ?? 0).toBe(0);
    save.journey.joined.push('rin');
    save.journey.gathered = {};
    expect(gather(save, fixed(0))).toMatchObject({ ok: true, note: expect.stringContaining('조가비 1') });
    expect(save.journey.items.shell).toBe(1);
  });

  it('조합대: 시약 정제는 시약 3개가 다 들어갈 자리가 있을 때만 — 고철만 사라지는 일이 없다', () => {
    const save = newVeteranSave();
    save.journey.items.scrap = 4;
    save.members.bart.resources.reagent = 9;
    expect(craft(save, 'r_reagent')).toMatchObject({ ok: false, reason: expect.stringContaining('9/10') });
    expect(save.journey.items.scrap).toBe(4);
    save.members.bart.resources.reagent = 7;
    expect(craft(save, 'r_reagent').ok).toBe(true);
    expect(resourceOf(save, 'bart', 'reagent')).toBe(10);
    expect(save.journey.items.scrap).toBe(3);
  });

  it('여관은 전원 회복·피로·침식 0, 야영은 식량 2로 HP +25%. 의원에서 혹을 떼면 시약으로 돌아온다', () => {
    const save = newVeteranSave();
    save.members.kelly.hp = 10;
    save.members.kelly.fatigue = 2;
    save.members.gosh.erosion = 70;
    expect(rest(save, 'tarsil', fixed(0.9)).ok).toBe(true);
    expect(hpOf(save, 'kelly')).toBe(maxHpOf(save, 'kelly'));
    expect(save.members.gosh.erosion).toBe(0);
    expect(save.journey.day).toBe(2);

    save.journey.node = 'wheat';
    save.members.kelly.hp = 10;
    const food = save.journey.food;
    expect(camp(save, fixed(0.9)).ok).toBe(true);
    expect(save.journey.food).toBe(food - 2);
    expect(hpOf(save, 'kelly')).toBe(10 + Math.round(maxHpOf(save, 'kelly') * 0.25));

    save.members.bart.lumps = 2;
    save.members.bart.resources.reagent = 5;
    expect(removeLumps(save).ok).toBe(true);
    expect(save.members.bart.lumps).toBe(0);
    expect(resourceOf(save, 'bart', 'reagent')).toBe(7);

    // 의원이 없는 마을은 여관에서 의원을 부른다 — 할름은 보리, 창고 마을은 돈
    save.members.bart.lumps = 3;
    save.journey.barley = 5;
    expect(removeLumps(save, 'harlm').ok).toBe(true);
    expect([save.members.bart.lumps, save.journey.barley]).toEqual([0, 5 - 3 * WORLD.towns.harlm.innClinic!]);
    save.members.bart.lumps = 1;
    save.journey.money = 100;
    expect(removeLumps(save, 'depot').ok).toBe(true);
    expect(save.journey.money).toBe(100 - WORLD.towns.depot.innClinic!);
  });

  it('어느 마을에서든 바르트의 혹을 뗄 수 있다 — 의원이 없으면 여관에서 의원을 부른다', () => {
    const none = Object.entries(WORLD.towns)
      .filter(([, t]) => !t.facilities.includes('clinic') && !(t.innClinic && t.facilities.includes('inn')))
      .map(([id]) => id);
    expect(none).toEqual([]);
  });

  it('가방의 제조: 길에서는 한 칸 걸을 때마다 동료마다 한 번(바르트 · 켈리 · 유안 · 린). 마을 조합대에서는 몇 번이든, 방수 먹임은 조합대에서만', () => {
    const save = newVeteranSave();
    save.journey.node = 'wheat';
    save.journey.items.scrap = 4;
    save.journey.items.hide = 1;
    save.journey.items.herb = 3;
    save.members.bart.resources.reagent = 0;
    expect(bagRecipes(save)).toEqual(['r_reagent', 'r_potion', 'r_band', 'r_grip', 'r_offering']);
    expect(craft(save, 'r_reagent', { bag: true }).ok).toBe(true);
    expect([resourceOf(save, 'bart', 'reagent'), save.journey.items.scrap]).toEqual([3, 3]);
    // 바르트는 이번 걸음에 이미 만들었다 — 회복약은 한 칸 걸은 뒤에
    expect(craft(save, 'r_potion', { bag: true })).toMatchObject({ ok: false, reason: expect.stringContaining('이번 걸음') });
    // 켈리는 따로 한 번: 쇠 테 손질 +30 — 지팡이는 가득까지만 채운다
    save.members.kelly.resources.staff = 80;
    expect(craft(save, 'r_band', { bag: true }).ok).toBe(true);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(100);
    expect(craft(save, 'r_grip', { bag: true }).ok).toBe(false);
    expect(moveTo(save, neighbors(save)[0], fixed(0.99)).ok).toBe(true);
    expect(craft(save, 'r_potion', { bag: true }).ok).toBe(true);
    save.members.kelly.resources.staff = 0;
    expect(craft(save, 'r_grip', { bag: true }).ok).toBe(true);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(15);
    // 금 간 쇠 테(지팡이 최대 70): 손질도 70까지
    save.journey.unlocks.push('ringCracked');
    save.members.kelly.resources.staff = 60;
    expect(craft(save, 'r_band').ok).toBe(true);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(70);
    expect(craft(save, 'r_band').ok).toBe(false);
    save.journey.items.scrap += 1;
    // 마을 조합대에서는 몇 번이든
    save.members.bart.resources.reagent = 0;
    expect(craft(save, 'r_reagent').ok).toBe(true);
    expect(craft(save, 'r_reagent').ok).toBe(true);
    expect([resourceOf(save, 'bart', 'reagent'), save.journey.items.scrap]).toEqual([6, 0]);
    save.journey.items.scrap = 1;
    expect(craft(save, 'r_waterproof', { bag: true }).ok).toBe(false);
    expect(craft(save, 'r_waterproof').ok).toBe(true);
    // 유안: 빈 계약지 하나로 부적 종이 셋
    save.journey.joined.push('yuan');
    save.journey.items.contract = 1;
    save.members.yuan.resources.paper = 2;
    expect(bagRecipes(save)).toContain('r_paper');
    expect(craft(save, 'r_paper', { bag: true }).ok).toBe(true);
    expect([resourceOf(save, 'yuan', 'paper'), save.journey.items.contract]).toEqual([5, 0]);
    // 린: 조가비 하나로 예물 셋 — 셋이 다 들어갈 자리가 있을 때만, 한 걸음에 한 번
    save.journey.items.shell = 2;
    save.members.rin.resources.offering = 10;
    expect(craft(save, 'r_offering', { bag: true })).toMatchObject({ ok: false, reason: expect.stringContaining('10/12') });
    save.members.rin.resources.offering = 9;
    expect(craft(save, 'r_offering', { bag: true }).ok).toBe(true);
    expect([resourceOf(save, 'rin', 'offering'), save.journey.items.shell]).toEqual([12, 1]);
    save.members.rin.resources.offering = 0;
    expect(craft(save, 'r_offering', { bag: true })).toMatchObject({ ok: false, reason: expect.stringContaining('이번 걸음') });
    // 바르트를 만나기 전: 켈리 혼자서도 지팡이는 손질한다
    const alone = newSave();
    expect(bagRecipes(alone)).toEqual(['r_band', 'r_grip']);
    alone.journey.items.scrap = 2;
    expect(craft(alone, 'r_reagent', { bag: true }).ok).toBe(false);
  });

  it('사람 적은 확률로 고철 · 빈 계약지를 남기고(사람 우두머리는 꼭), 짐승은 남기지 않는다. 빈 계약지는 오벨이나 유안이 있을 때만', () => {
    const save = newVeteranSave();
    const foes = (defId: string, n = 1) => Array.from({ length: n }, () => ({ defId, level: 10, away: null, ko: true }));
    expect(battleDrops(save, summary(save, { enemies: foes('levy_soldier', 2) }), fixed(0))).toEqual({ scrap: 2, contract: 2 });
    expect(battleDrops(save, summary(save, { enemies: foes('levy_soldier', 2) }), fixed(0.99))).toEqual({});
    expect(battleDrops(save, summary(save, { enemies: foes('deserter_chief') }), fixed(0.99))).toEqual({ scrap: 1, contract: 1 });
    expect(battleDrops(save, summary(save, { enemies: foes('wild_dog', 3) }), fixed(0))).toEqual({});
    const fled = [{ defId: 'levy_soldier', level: 10, away: 'fled' as const, ko: false }];
    expect(battleDrops(save, summary(save, { enemies: fled }), fixed(0))).toEqual({});
    const alone = newSave();
    expect(battleDrops(alone, summary(alone, { enemies: foes('levy_soldier') }), fixed(0))).toEqual({ scrap: 1 });
    const report = applyBattle(save, summary(save, { encounter: 'w_levy', enemies: foes('levy_soldier') }), { mode: 'journey' }, fixed(0));
    expect(report.loot.items).toMatchObject({ scrap: 1, contract: 1 });
  });

  it('식량이 모자라면 있는 만큼만 먹고 HP +12%·침식 -12, 하나도 없으면 야영해도 HP·침식이 그대로다(하루는 지난다)', () => {
    const save = newVeteranSave();
    save.journey.node = 'wheat';
    save.journey.food = 1;
    save.members.kelly.hp = 10;
    save.members.gosh.erosion = 50;
    expect(campHint(save)).toBe('식량 1뿐이라 HP +12%');
    expect(camp(save, fixed(0.9)).note).toContain('1만 나눠 먹고');
    expect(save.journey.food).toBe(0);
    expect(hpOf(save, 'kelly')).toBe(10 + Math.round(maxHpOf(save, 'kelly') * 0.12));
    expect(save.members.gosh.erosion).toBe(38);

    const hp = hpOf(save, 'kelly');
    const day = save.journey.day;
    expect(campHint(save)).toBe('식량이 없어 회복 없음');
    expect(camp(save, fixed(0.9)).note).toContain('회복되지 않았다');
    expect(hpOf(save, 'kelly')).toBe(hp);
    expect(save.members.gosh.erosion).toBe(38);
    expect(save.journey.day).toBe(day + 1);
    expect(stepsLeft(save).normal).toBe(4);
  });

  it('도박: 셋이 같으면 집이 먹고, 하루 세 판까지', () => {
    const save = newVeteranSave();
    expect(gamble(save, 10, 'high', fixed(0.99))).toMatchObject({ ok: true, win: false, dice: [6, 6, 6] });
    gamble(save, 10, 'low', fixed(0.1));
    gamble(save, 10, 'low', fixed(0.1));
    expect(gamble(save, 10, 'low', fixed(0.1)).ok).toBe(false);
  });
});

describe('지도와 의뢰', () => {
  it('한 칸에 식량 1. 고슈가 없으면 습격은 기습이다. 이야기 전투를 이기기 전에는 왔던 길로만 물러난다', () => {
    const save = newVeteranSave();
    save.journey.node = 'scrap_basin';
    save.journey.forecast = { ruin_path: 'm1_dogs' };
    const food = save.journey.food;
    const r = moveTo(save, 'ruin_path', fixed(0.99));
    expect(save.journey.food).toBe(food - 1);
    expect(r.arrival).toEqual({ kind: 'wild', encounter: 'm1_dogs', ambush: true });

    save.journey.node = 'roen';
    expect(moveTo(save, 'harel_road', fixed(0.99)).arrival).toEqual({ kind: 'story', encounter: 'c6_escort' });
    expect(neighbors(save)).toEqual(['roen']);
  });

  it('고슈가 출전해 있으면 습격을 미리 맡지만, 비 오는 날은 멀리 있는 것을 못 맡아 기습이다(원작 「비가 냄새를 먹었어」)', () => {
    const save = newVeteranSave();
    save.formation = ['gosh', 'kelly', 'bart', 'nika'];
    const walk = () => {
      save.journey.node = 'scrap_basin';
      save.journey.forecast = { ruin_path: 'm1_dogs' };
      return moveTo(save, 'ruin_path', fixed(0.99)).arrival;
    };
    save.journey.weather = 'clear';
    expect(walk()).toEqual({ kind: 'wild', encounter: 'm1_dogs', ambush: false });
    save.journey.weather = 'rain';
    expect(goshScents(save)).toBe(false);
    expect(walk()).toEqual({ kind: 'wild', encounter: 'm1_dogs', ambush: true });
    expect(prePacify(save, 'm1_dogs', false, fixed(0)).ok).toBe(false);
  });

  it('하루에 4칸, 다 걸으면 강행군 1칸(전원 피로 +1), 그다음은 쉬어야 걷는다. 야영하면 걸음이 다시 찬다', () => {
    const save = newVeteranSave();
    const path = ['wheat', 'roen', 'wheat', 'roen'];
    for (const to of path) expect(moveTo(save, to, fixed(0.99)).ok).toBe(true);
    expect(stepsLeft(save)).toEqual({ normal: 0, forced: 1 });
    const forced = moveTo(save, 'wheat', fixed(0.99));
    expect(forced).toMatchObject({ ok: true, forced: true });
    expect(save.members.kelly.fatigue).toBe(1);
    expect(moveTo(save, 'roen', fixed(0.99)).ok).toBe(false);
    expect(camp(save, fixed(0.99)).ok).toBe(true);
    expect(stepsLeft(save)).toEqual({ normal: 4, forced: 1 });
  });

  it('마을 안(뒷골목·부두 등)으로는 걸음·식량이 들지 않는다. 마을에서는 돈이 모자랄 때만 성 밖에서 노숙한다', () => {
    const save = newVeteranSave();
    save.journey.node = 'tarsil';
    const food = save.journey.food;
    expect(moveTo(save, 'tarsil_cellar', fixed(0.99))).toMatchObject({ ok: true, local: true });
    expect(save.journey.food).toBe(food);
    expect(save.journey.steps).toBe(0);

    save.journey.node = 'tarsil';
    expect(camp(save, fixed(0.9)).ok).toBe(false);
    save.journey.money = 0;
    expect(camp(save, fixed(0.9)).ok).toBe(true);
  });

  it('새로 시작하면 켈리 혼자 프롤로그. 이야기 전투를 이겨야 장이 넘어가고, 지나온 칸은 닫힌다. 전선을 빠져나오면 하룻밤 숨어 자서 HP가 가득 찬다', () => {
    const save = newSave();
    expect(save.journey.node).toBe('front_camp');
    expect(neighbors(save)).toEqual(['front_trench']);
    expect(nodeOpen(save, 'front_breach')).toBe(false);
    save.journey.node = 'front_trench';
    applyBattle(save, summary(save, { encounter: 'p_trench' }), { mode: 'journey', story: 'front_trench' });
    expect(nodeOpen(save, 'front_breach')).toBe(true);
    expect(hpOf(save, 'kelly')).toBe(30);
    save.journey.node = 'front_breach';
    const report = applyBattle(save, summary(save, { encounter: 'p_breach' }), { mode: 'journey', story: 'front_breach' });
    expect(report.chapter).toBe(1);
    expect(save.journey.chapter).toBe(1);
    expect(hpOf(save, 'kelly')).toBe(maxHpOf(save, 'kelly'));
    expect(report.notes).toContain('몸을 추슬렀다 — HP가 가득 찼다');
    expect(neighbors(save)).toEqual(['corridor_edge']);
    expect(nodeOpen(save, 'front_camp')).toBe(false);
  });

  it('장을 뒤에 덧붙이면(다음 이야기) 시험판을 끝낸 저장본이 새 장에서 그대로 이어진다', () => {
    // 시험판(v0.6)을 끝낸 저장본: 여울 건너편을 이겨 장 번호 7에 머물렀다 → 이제 7장 「흔한 막대기」로 이어진다.
    const trial = newVeteranSave();
    trial.journey.node = 'ford_far';
    applyBattle(trial, summary(trial, { encounter: 'm2_exo' }), { mode: 'journey', story: 'ford_far', node: 'ford_far' });
    expect(trial.journey.chapter).toBe(7);
    expect(chapterCardKey(7)).toBe('chapter.7');
    trial.journey.node = 'sylvain';
    expect(neighbors(normalize(JSON.parse(JSON.stringify(trial))))).toContain('ferry');

    // 지금 이야기의 끝(아르베인 관문)을 이긴 저장본도 뒤에 덧붙인 장에서 그대로 이어진다.
    const save = newVeteranSave();
    save.journey.chapter = 19;
    save.journey.node = 'arbein_gate';
    applyBattle(save, summary(save, { encounter: 'c19_gate' }), { mode: 'journey', story: 'arbein_gate', node: 'arbein_gate' });
    const end = endChapter();
    expect(save.journey.chapter).toBe(end);
    expect(chapterCardKey(end)).toBe(`end.${end}`);
    const stored = JSON.parse(JSON.stringify(save));

    WORLD.chapters.chapters.push({ name: '시험 장' });
    WORLD.map.nodes.test_next = { name: '시험 칸', type: 'road', x: 40, y: 1290, chapter: end, links: ['arbein_gate'] };
    WORLD.map.nodes.arbein_gate.links.push('test_next');
    try {
      const loaded = normalize(stored);
      expect(loaded.journey.chapter).toBe(end);
      expect(chapterName(end)).toBe('시험 장');
      expect(chapterCardKey(end)).toBe(`chapter.${end}`);
      expect(nodeOpen(loaded, 'test_next')).toBe(true);
      expect(neighbors(loaded)).toContain('test_next');
    } finally {
      WORLD.chapters.chapters.pop();
      delete WORLD.map.nodes.test_next;
      WORLD.map.nodes.arbein_gate.links.pop();
    }
  });

  it('동료는 이야기 칸에 닿으면 합류한다 — 일행 평균 레벨까지 따라잡고 빈 출전 칸에 들어간다', () => {
    const save = newSave();
    save.journey.chapter = 2;
    save.members.kelly.level = 5;
    save.members.kelly.exp = GAME_DATA.levels.expTable[4];
    expect(isJoined(save, 'bart')).toBe(false);
    const eff = arriveEffects(save, 'scrap_basin');
    expect(eff?.joined).toEqual(['bart']);
    expect(save.members.bart.level).toBe(5);
    expect(save.formation).toEqual(['kelly', 'bart']);
    expect(arriveEffects(save, 'scrap_basin')).toBeNull();
  });

  it('의뢰: 받고 → 이기면 보고 대기 → 오벨이 출전 중이면 보수 +20%. 회유 의뢰를 죽여서 끝내면 절반', () => {
    const save = newVeteranSave();
    expect(acceptQuest(save, 'q_boar').ok).toBe(true);
    applyBattle(save, summary(save, { encounter: 'q_boar' }), { mode: 'journey', quest: 'q_boar' });
    expect(save.journey.quests.q_boar.status).toBe('ready');
    const money = save.journey.money;
    expect(turnIn(save, 'q_boar').ok).toBe(true);
    expect(save.journey.money).toBe(money + 72);

    acceptQuest(save, 'q_wolves');
    const killed = summary(save, {
      encounter: 'm2_wolves',
      enemies: [{ defId: 'wolf_leader', level: 1, away: null, ko: true }],
    });
    applyBattle(save, killed, { mode: 'journey', quest: 'q_wolves' });
    expect(save.journey.quests.q_wolves.status).toBe('half');
  });

  it('호위 의뢰에서 수레를 지키지 못하면 의뢰는 그대로 남는다', () => {
    const save = newVeteranSave();
    acceptQuest(save, 'q_mill');
    const report = applyBattle(save, summary(save, { encounter: 'q_mill', outcome: 'failed' }), { mode: 'journey', quest: 'q_mill' });
    expect(save.journey.quests.q_mill.status).toBe('active');
    expect(report.notes.join(' ')).toContain('지키지 못했다');
  });

  it('만나지 않은 동료의 일은 보이지 않는다 — 의뢰·상점 보급품·조합법', () => {
    const save = newSave();
    save.journey.chapter = 3;
    save.journey.joined.push('bart');
    expect(questsOfTown('tarsil', save)).not.toContain('q_paper');
    expect(acceptQuest(save, 'q_paper').ok).toBe(false);
    expect(itemVisible(save, 'offering')).toBe(false);
    expect(itemVisible(save, 'shell')).toBe(false);
    expect(itemVisible(save, 'contract')).toBe(false);
    expect(itemVisible(save, 'reagent')).toBe(true);
    expect(recipesShown(save)).not.toContain('r_waterproof');
    save.journey.joined.push('obel');
    expect(questsOfTown('tarsil', save)).toContain('q_paper');
    expect(itemVisible(save, 'contract')).toBe(true);
    expect(recipesShown(save)).toContain('r_waterproof');
  });

  it('지팡이 수리(가득): 타르실·로엔 대장간 20돈, 소아레 공방 30돈. 대장간이 고치지 않는 마을(실베인 숲 공방 · 윗늪 등)은 상점의 땜장이 30돈 — 어느 마을에서든 고친다', () => {
    expect(['tarsil', 'roen', 'soare', 'sylvain', 'upper'].map(staffRepairPrice)).toEqual([20, 20, 30, 30, 30]);
    expect(Object.keys(WORLD.towns).filter(staffRepairInShop)).toEqual(['sylvain', 'upper', 'roen_edge', 'market', 'haren_ferry', 'grain_gate', 'shore_village']);
    const save = newVeteranSave();
    save.journey.money = 100;
    save.members.kelly.resources.staff = 0;
    expect(repairStaff(save, 'sylvain').ok).toBe(true);
    expect(save.journey.money).toBe(70);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(100);
  });

  it('어느 마을에서든 돈으로 채운다 — 상점마다 시약 · 부적 종이를 판다', () => {
    for (const [id, t] of Object.entries(WORLD.towns)) expect(t.shop, id).toEqual(expect.arrayContaining(['reagent', 'paper']));
  });

  it('야영은 시약 · 지팡이를 채우지 않는다(제조로 채운다). 켈리 혼자면 식량 1로 잔다', () => {
    const save = newVeteranSave();
    save.journey.node = 'wheat';
    save.members.bart.resources.reagent = 3;
    save.members.kelly.resources.staff = 40;
    camp(save, fixed(0.9));
    expect(resourceOf(save, 'bart', 'reagent')).toBe(3);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(40);

    const alone = newSave();
    alone.journey.node = 'old_well';
    alone.journey.food = 3;
    camp(alone, fixed(0.9));
    // 켈리 혼자면 야영에 식량 1(한 사람 몫), 일행이면 2
    expect(alone.journey.food).toBe(2);
    expect(campFoodCost(save)).toBe(2);
  });

  it('전멸하고 깨어나면 식량이 적어도 3은 있다 — 굶주린 채 다시 지는 악순환을 막는다', () => {
    const save = newSave();
    save.journey.food = 0;
    const report = applyBattle(save, summary(save, { outcome: 'lose' }), { mode: 'journey' });
    expect(save.journey.food).toBe(3);
    expect(report.notes.join(' ')).toContain('먹을 것');
  });

  it('전멸하고 깨어나면 린의 예물도 적어도 3은 있다', () => {
    const save = newVeteranSave();
    save.members.rin.resources.offering = 1;
    const report = applyBattle(save, summary(save, { outcome: 'lose' }), { mode: 'journey' });
    expect(resourceOf(save, 'rin', 'offering')).toBe(3);
    expect(report.notes.join(' ')).toContain('예물 +2');
  });

  it('식량이 0이면 굶주린다 — 최대 HP -20%', () => {
    const save = newVeteranSave();
    const max = maxHpOf(save, 'kelly');
    save.journey.food = 0;
    expect(maxHpOf(save, 'kelly')).toBe(Math.round(max * 0.8));
  });

  it('습격 전 회유: 우두머리가 있으면 우두머리 기준(4할 - 우두머리 2할), 먹이를 내밀면 +3할', () => {
    const save = newVeteranSave();
    expect(prePacifyChance(save, 'm2_wolves', false)).toBeCloseTo(0.2);
    expect(prePacifyChance(save, 'm2_wolves', true)).toBeCloseTo(0.5);
    expect(prePacifyChance(save, 'm1_bandits', true)).toBe(0);
  });

  it('습격 전 길들이기: 5할 미만이면 미니게임 결과대로(먹이를 내밀어 5할이 되면 계산대로)', () => {
    const save = newVeteranSave();
    save.formation = ['gosh', 'kelly'];
    expect(prePacify(save, 'm2_wolves', false, fixed(0.99), true)).toMatchObject({ ok: true, success: true });
    expect(prePacify(save, 'm2_wolves', false, fixed(0), false)).toMatchObject({ ok: true, success: false });
    expect(prePacify(save, 'm2_wolves', true, fixed(0.99), true)).toMatchObject({ ok: true, success: false });
  });
});

describe('전투 정산(여정)', () => {
  it('전투로는 돈을 주지 않는다 — 사람·쇠틀 적은 팔 물건을 남긴다(돈은 시장에서)', () => {
    const save = newVeteranSave();
    const money = save.journey.money;
    const report = applyBattle(
      save,
      summary(save, { encounter: 'm1_bandits', enemies: [{ defId: 'ruin_bandit', level: 5, away: null, ko: true }, { defId: 'bandit_boss', level: 6, away: null, ko: true }] }),
      { mode: 'journey' },
      fixed(0.99),
    );
    expect(report.loot.money).toBe(0);
    expect(save.journey.money).toBe(money);
    // 사람 우두머리(도적 두목)는 고철 · 빈 계약지를 꼭 남긴다
    expect(report.loot.items).toEqual({ rustyBlade: 1, brassBadge: 1, scrap: 1, contract: 1 });
    expect(Object.values(GAME_DATA.enemies).every((e) => !(e.loot && 'money' in e.loot))).toBe(true);
  });

  it('HP·자원·피로가 이어지고, 쓰러졌던 동료는 HP 1로 일어난다. 쓰러뜨린 짐승은 고기·가죽을 남긴다(숲의 호의는 회유 +1 · 사냥 -1)', () => {
    const save = newVeteranSave();
    const s = summary(save, {
      enemies: [
        { defId: 'wild_dog', level: 1, away: null, ko: true },
        { defId: 'wild_dog', level: 1, away: 'pacified', ko: false },
      ],
    });
    s.lines[0].hp = 0;
    s.lines[1].fatigue = 1;
    s.lines[0].resources = { staff: 40 };
    const food = save.journey.food;
    const report = applyBattle(save, s, { mode: 'journey' });
    expect(save.members.kelly.hp).toBe(1);
    expect(save.members.kelly.resources.staff).toBe(40);
    expect(save.members[s.lines[1].id].fatigue).toBe(1);
    expect(report.loot).toEqual({ money: 0, food: 1, items: { hide: 1 } });
    expect(save.journey.food).toBe(food + 1);
    expect(save.journey.favor).toBe(0);
  });

  it('전투 중에 레벨이 오르면 오른 최대 HP만큼 지금 HP도 오른다', () => {
    const save = newVeteranSave();
    const s = summary(save, { enemies: [{ defId: 'bandit_boss', level: 2, away: null, ko: true }] });
    const report = applyBattle(save, s, { mode: 'journey' });
    const up = report.levelUps.find((u) => u.id === s.lines[0].id)!;
    expect(up.gains.hp).toBeGreaterThan(0);
    expect(save.members[up.id].hp).toBe(30 + up.gains.hp);
  });

  it('경험치는 동료마다 제 레벨로 셈한다 — 적보다 레벨이 높으면 덜 받고, 대기석은 그 절반', () => {
    const save = newVeteranSave();
    save.formation = ['kelly', 'bart'];
    save.members.bart.level = 6;
    save.members.bart.exp = GAME_DATA.levels.expTable[5];
    const dogs = [
      { defId: 'wild_dog', level: 3, away: null, ko: true },
      { defId: 'wild_dog', level: 3, away: null, ko: true },
    ];
    const s = summary(save, { enemies: dogs });
    s.lines.push({ ...s.lines[0], id: 'nika', bench: true });
    const report = applyBattle(save, s, { mode: 'test' });
    const base = 2 * enemyExp(GAME_DATA.enemies.wild_dog, 3);
    expect(report.expBy.kelly).toBe(Math.round(base * 1.2));
    expect(report.expBy.bart).toBe(Math.round(base * 0.35));
    expect(report.expBy.nika).toBe(Math.round(Math.round(base * 1.2) * 0.5));
  });

  it('적 레벨은 일행 레벨이 아니라 싸우는 곳(지역 레벨)으로 정한다', () => {
    const save = newVeteranSave();
    save.journey.node = 'ruin_path';
    save.members.kelly.level = 12;
    expect(battleSetup(save, { encounter: 'm1_dogs' }).opts.areaLevel).toBe(3);
    save.journey.node = 'south_mud';
    expect(battleSetup(save, { encounter: 'm1_dogs' }).opts.areaLevel).toBe(8);
    expect(battleSetup(save, { encounter: 'w_dog1', fresh: true }).opts.areaLevel).toBe(2);
  });

  it('전멸하면 마지막 마을로 실려 가 돈의 1할을 잃고 HP 절반으로 깨어난다', () => {
    const save = newVeteranSave();
    save.journey.node = 'ruins';
    save.journey.money = 200;
    const report = applyBattle(save, summary(save, { outcome: 'lose' }), { mode: 'journey' });
    expect(report.wiped).toBe(true);
    expect(save.journey.node).toBe('roen');
    expect(save.journey.money).toBe(180);
    expect(hpOf(save, 'kelly')).toBe(Math.ceil(maxHpOf(save, 'kelly') / 2));
  });

  it('도둑에게 빼앗긴 돈은 잃고, 들고 달아난 식량을 알려 주며, 마을 안에서 켈리가 부순 만큼 배상금을 낸다', () => {
    const save = newVeteranSave();
    save.journey.money = 100;
    const r = applyBattle(save, summary(save, { encounter: 'q_rats', moneyLost: 15, wreck: 3, carriedOff: { food: 4, items: [] } }), { mode: 'journey', node: 'tarsil_warehouse' });
    expect(save.journey.money).toBe(100 - 15 - 3 * 6);
    expect(r.notes).toContain('달아난 적이 식량 4를 물고 갔다 — 돌아오지 않는다');
    save.journey.money = 100;
    applyBattle(save, summary(save, { wreck: 3 }), { mode: 'journey', node: 'wheat' });
    expect(save.journey.money).toBe(100);
  });

  it('이야기 전투를 이기면 배상 청구(가진 돈의 3할)를 내고 다음 장으로 넘어간다', () => {
    const save = newVeteranSave();
    save.journey.chapter = 4;
    save.journey.cleared = save.journey.cleared.filter((n) => n !== 'roen_granary');
    save.journey.seen = save.journey.seen.filter((k) => !k.includes('roen_granary'));
    save.journey.money = 100;
    const report = applyBattle(save, summary(save, { encounter: 'c4_collectors' }), { mode: 'journey', story: 'roen_granary', node: 'roen_granary' });
    expect(report.chapter).toBe(5);
    expect(save.journey.money).toBe(70);
  });
});

describe('저장', () => {
  it('저장 코드로 옮기면 그대로 돌아오고, 한 글자만 바뀌어도 거절한다', () => {
    const save = newSave('시험 일행');
    save.journey.money = 1234;
    const code = encodeSave(save);
    expect(normalize(decodeSave(code))).toMatchObject({ name: '시험 일행', journey: { money: 1234 } });
    expect(decodeSave(code.slice(0, -1) + (code.endsWith('a') ? 'b' : 'a'))).toBeNull();
  });

  it('장이 없던 옛 저장본(M3까지)은 「최종장 직전까지 온 일행」으로 로엔에서 이어지고, 모두 적어도 Lv8이다', () => {
    const old = { version: 1, members: { kelly: { exp: 70, equipped: ['kelly_speed'], lumps: 0 }, bart: { exp: 2000 } }, formation: ['kelly'] };
    const save = normalize(old);
    expect(save.members.kelly.level).toBe(8);
    expect(save.members.kelly.exp).toBe(GAME_DATA.levels.expTable[7]);
    expect(save.members.kelly.equipped).toContain('kelly_speed');
    expect(save.members.nika.level).toBe(8);
    // 옛 경험치 표의 끝(Lv12)은 새 표의 Lv12로 옮겨진다(상한이 15로 올라도 옛 저장본이 레벨을 거저 얻지는 않는다).
    expect(save.members.bart.level).toBe(12);
    expect(normalize({ version: 3, journey: { chapter: 2 }, members: { kelly: { exp: 95 } } }).members.kelly.exp).toBe(75 + 30);
    expect(normalize({ version: 4, journey: { chapter: 2 }, members: { kelly: { exp: 95 } } }).members.kelly.exp).toBe(95);
    expect(save.journey.node).toBe('roen');
    expect(save.journey.chapter).toBe(6);
    // 그 장까지 합류하는 여섯(유안은 11장에서 만난다)
    expect(save.journey.joined).toEqual(['kelly', 'bart', 'nika', 'obel', 'rin', 'gosh']);
    expect(save.journey.cleared).toContain('roen_granary');
    expect(save.journey.seen).toContain('prologue');
    expect(save.formation).toEqual(['kelly']);
  });

  it('새 저장본(장이 있는 것)은 불러와도 장·합류가 그대로다', () => {
    const save = newSave();
    save.journey.chapter = 3;
    save.journey.joined.push('bart');
    const again = normalize(JSON.parse(JSON.stringify(save)));
    expect(again.journey.chapter).toBe(3);
    expect(again.journey.joined).toEqual(['kelly', 'bart']);
    expect(again.journey.node).toBe('front_camp');
  });
});

describe('7·8장 — 접경의 몫·빨래터·어귀', () => {
  /** 8장까지 온 일행(여섯이 모두 합류) */
  const sylvanSave = (chapter = 7, node = 'border') => {
    const save = newVeteranSave();
    Object.assign(save.journey, { chapter, node, prevNode: node });
    save.journey.cleared.push('harel_road', 'ford', 'ford_far', 'ferry');
    return save;
  };

  it('몫: 마치기 전에는 옛길 늪이 막혀 있다. 마치면 값(고철·피로·침식, 니카 몫을 진 동료 피로 +1)을 내고 죽이 걸쭉해진다', () => {
    const save = sylvanSave();
    save.journey.items.scrap = 2;
    save.journey.food = 3;
    save.members.kelly.hp = 10;
    expect(nodeOpen(save, 'old_road')).toBe(false);
    expect(lockReason(save, 'old_road')).toContain('접경 둔덕');
    expect(shareTasks(save).map((t) => t.id)).toEqual(['kelly', 'bart', 'nika', 'obel', 'rin', 'gosh']);
    expect(doShare(save, 'nika').ok).toBe(false);

    const r = doShare(save, 'bart');
    expect(r.ok).toBe(true);
    expect(save.journey.items.scrap).toBe(1);
    expect(save.members.bart.fatigue).toBe(1);
    expect(save.members.rin.fatigue).toBe(1);
    expect(save.members.obel.fatigue).toBe(1);
    expect(save.members.gosh.erosion).toBe(SHARE_TASK.goshErosion);
    expect(save.members.kelly.fatigue).toBe(0);
    expect(save.journey.food).toBe(3 + SHARE_TASK.food);
    expect(save.members.kelly.hp).toBe(10 + Math.ceil(maxHpOf(save, 'kelly') * SHARE_TASK.heal));
    expect(save.journey.unlocks).toContain('grassLine');
    expect(nodeOpen(save, 'old_road')).toBe(true);
    expect(doShare(save, 'rin').ok).toBe(false);
  });

  it('소문 「풀 고를 줄 안대」: 7장부터의 칸에서 켈리가 출전해 있으면 먹을 것을 하나 더 고른다', () => {
    const collect = (grass: boolean, front: string[]) => {
      const save = sylvanSave();
      save.journey.food = 0;
      save.formation = front;
      if (grass) save.journey.unlocks.push('grassLine');
      gather(save, fixed(0));
      return save.journey.food;
    };
    const base = collect(false, ['kelly']);
    expect(collect(true, ['kelly'])).toBe(base + 1);
    expect(collect(true, ['bart'])).toBe(base);
  });

  it('빨래터: 1~3은 깨끗이, 4는 반쪽, 5~6은 방망이. 셋 다 깨끗이면 22돈, 방망이가 갈라지면 거기서 끝나고 3돈을 낸다. 하루 한 번', () => {
    expect([1, 3, 3.5, 4, 4.2, 6].map(laundryJudge)).toEqual(['clean', 'clean', 'torn', 'torn', 'snap', 'snap']);
    const save = sylvanSave(8, 'soare');
    save.journey.money = 100;
    expect(laundry(save, ['clean', 'clean', 'clean'])).toMatchObject({ ok: true, earned: LAUNDRY.pay * 3 + LAUNDRY.allBonus });
    expect(save.journey.money).toBe(122);
    expect(laundry(save, ['clean', 'clean', 'clean']).ok).toBe(false);

    save.journey.day += 1;
    expect(laundry(save, ['clean', 'snap', 'clean'])).toMatchObject({ ok: true, earned: LAUNDRY.pay - LAUNDRY.paddle });
    expect(save.journey.laundryClean).toBe(4);
    save.journey.day += 1;
    expect(laundry(save, ['torn', 'torn', 'clean']).earned).toBe(LAUNDRY.pay);

    expect(laundryLearned(save)).toBe(false);
    save.journey.laundryClean = LAUNDRY.learnAt;
    expect(laundryLearned(save)).toBe(true);
  });

  it('국자: 오나네 마루에 닿으면 받는다(켈리가 끼면 ★). 어귀에서는 식량 없이 야영하고 「어귀의 말」을 배운다', () => {
    const save = sylvanSave(8, 'ona_house');
    expect(arriveEffects(save, 'ona_house')?.notes.join()).toContain('늪오리나무 국자');
    expect(save.journey.items.alderLadle).toBe(1);
    expect(itemStatsFor('alderLadle', 'kelly')).toMatchObject({ hp: 12, atk: 3, def: 3 });
    expect(itemStatsFor('alderLadle', 'rin')).toEqual({ hp: 12 });
    expect(GAME_DATA.items.alderLadle.sell).toBeUndefined();
    // 큰 마루는 어귀를 본 뒤에 열린다(할 일이 없는 칸은 닿으면 마친 것)
    save.journey.node = 'soare';
    expect(nodeOpen(save, 'great_hall')).toBe(false);

    save.journey.node = 'forest_mouth';
    save.journey.food = 4;
    expect(campFoodCost(save)).toBe(0);
    expect(camp(save, fixed(0.9)).ok).toBe(true);
    expect(save.journey.food).toBe(4);
    arriveEffects(save, 'forest_mouth');
    expect(battleSetup(save).opts.shareBear).toBe(true);
    save.journey.node = 'soare';
    expect(nodeOpen(save, 'great_hall')).toBe(true);
  });

  it('늪에 빠진 징발대는 장비를 버리고 간다(전리품), 달아난 적은 남기지 않는다', () => {
    const save = sylvanSave(8, 'mora');
    const loot = battleLoot(
      summary(save, {
        encounter: 'c8_mora',
        enemies: [
          { defId: 'levy_soldier', level: 14, away: 'sunk', ko: false },
          { defId: 'levy_crossbow', level: 14, away: 'fled', ko: false },
        ],
      }),
    );
    expect(loot.items).toEqual({ rustyBlade: 1 });
  });

  it('시험판 에필로그(end.7)를 본 저장본은 막간 「막대기」(ep6)를 본 것으로 친다', () => {
    const save = newVeteranSave();
    save.journey.seen.push('end.7');
    expect(normalize(JSON.parse(JSON.stringify(save))).journey.seen).toContain('interlude.ep6');
  });

  it('여울 건너편을 이기면 피란민과 함께 실베인 마을로 옮겨 하루가 지나고(한 번만), 다음 목적지는 나루터 → 접경 둔덕 → 옛길 늪', () => {
    const save = newVeteranSave();
    save.journey.node = 'ford_far';
    applyBattle(save, summary(save, { encounter: 'm2_exo' }), { mode: 'journey', story: 'ford_far', node: 'ford_far' });
    const day = save.journey.day;
    expect(nextGoal(save)).toBe('ferry');
    expect(storyTravel(save, fixed(0.9))?.to).toBe('sylvain');
    expect(save.journey).toMatchObject({ node: 'sylvain', lastTown: 'sylvain', day: day + 1, steps: 0 });
    expect(storyTravel(save, fixed(0.9))).toBeNull();
    expect(neighbors(save)).toContain('ferry');

    save.journey.cleared.push('ferry');
    expect(nextGoal(save)).toBe('border');
    save.journey.seen.push('done.border');
    expect(nextGoal(save)).toBe('old_road');

    // 이미 7장 칸까지 걸어간 저장본(옮기기가 생기기 전)은 옮기지 않는다
    const walked = sylvanSave(7, 'border');
    walked.journey.seen.push('arrive.ferry');
    expect(storyTravel(walked, fixed(0.9))).toBeNull();
    expect(walked.journey.node).toBe('border');

    // 이야기 끝이면 다음 목적지가 없다
    walked.journey.chapter = endChapter();
    expect(nextGoal(walked)).toBeNull();
  });
});

describe('9·10장 — 청구서', () => {
  it('쇠 테(패주): 경험치는 받고 전리품은 없다. 10장 · 고슈는 늑대로 멀리 · 쇠 테 갈라짐(지팡이 70) · 상처 · 린 예물 -2 · 바위 밑으로 옮긴다', () => {
    const save = newVeteranSave();
    Object.assign(save.journey, { chapter: 9, node: 'root_hollow', prevNode: 'old_pit', items: {} });
    save.formation = ['kelly', 'bart', 'nika', 'rin'];
    const r = applyBattle(
      save,
      summary(save, { encounter: 'c9_root', outcome: 'routed', enemies: [{ defId: 'survey_exo', level: 15, away: null, ko: true }] }),
      { mode: 'journey', story: 'root_hollow', node: 'root_hollow' },
    );
    expect(r.loot).toEqual({ money: 0, food: 0, items: {} });
    expect(Object.values(r.expBy).some((n) => n > 0)).toBe(true);
    expect(save.journey.cleared).toContain('root_hollow');
    expect(save.journey.chapter).toBe(10);
    expect(isAway(save, 'gosh')).toBe(true);
    expect(save.members.gosh.erosion).toBe(100);
    expect(toggleFormation(save, 'gosh').ok).toBe(false);
    expect(battleSetup(save).opts.bench?.map((m) => m.id)).not.toContain('gosh');
    expect(resourceMax(save, 'kelly', 'staff')).toBe(70);
    expect(battleSetup(save).front.find((m) => m.id === 'kelly')?.maxResources).toEqual({ staff: 70 });
    expect(save.members.bart.wound).toMatchObject({ name: '옆구리', days: 4 });
    expect(woundBonus(save, 'bart').hp).toBeLessThan(0);
    expect(save.members.rin.resources.offering).toBe(GAME_DATA.characters.rin.resources.offering - 2);
    expect(storyTravel(save, fixed(0.9))?.to).toBe('rock_shelter');
    expect(save.journey.lastTown).toBe('rock_shelter');
    // 9장 칸은 막힌다 — 마을로 가면 마을이 값을 낸다
    expect(nodeOpen(save, 'root_hollow')).toBe(false);
    expect(lockReason(save, 'upper_swamp')).toContain('조사대');
  });

  it('상처는 하루씩 아문다. 린의 손은 아무는 날 「나중에」 피로 +2. 비탈 쉼터에서는 하루 더. 멀리 있는 늑대가 토끼를 두고 간다', () => {
    const save = newVeteranSave();
    Object.assign(save.journey, { chapter: 10, node: 'rock_shelter', away: ['gosh'], food: 10 });
    save.members.rin.wound = { name: '손', days: 2, later: { fatigue: 2, note: '그거 나중에 와' } };
    save.members.kelly.wound = { name: '팔', days: 3, atk: -0.3, mag: -0.3 };
    expect(woundBonus(save, 'kelly').atk).toBeLessThan(0);
    expect(camp(save, fixed(0.9)).note).toContain('토끼');
    expect(save.journey.food).toBe(10 - 2 + 1);
    expect(save.members.rin.wound?.days).toBe(1);
    camp(save, fixed(0.9));
    expect(save.members.rin.wound).toBeNull();
    expect(save.members.rin.fatigue).toBe(2);
    save.journey.node = 'rest_slope';
    save.members.kelly.wound = { name: '팔', days: 3, atk: -0.3, mag: -0.3 };
    camp(save, fixed(0.9));
    expect(save.members.kelly.wound?.days).toBe(1);
  });

  it('지금은 안 써: 켈리가 강화를 쓰지 않고 이기면 팔이 하루 더 아물고, 쓰면 피로 +2', () => {
    const run = (gaugeUses: Record<string, number>) => {
      const save = newVeteranSave();
      Object.assign(save.journey, { chapter: 10, node: 'ravine' });
      save.formation = ['kelly', 'bart', 'nika', 'obel'];
      save.members.kelly.wound = { name: '팔', days: 3, atk: -0.3 };
      applyBattle(save, summary(save, { encounter: 'c10_ravine', gaugeUses }), { mode: 'journey', story: 'ravine', node: 'ravine' });
      return save.members.kelly;
    };
    expect(run({}).wound?.days).toBe(2);
    const used = run({ kelly: 2 });
    expect(used.wound?.days).toBe(3);
    expect(used.fatigue).toBe(2);
  });

  it('들보 받치기: 켈리의 눈금(4~6)에서 맞고, 받치기는 4~5만. 어긋날 때마다 켈리 HP -15%. 한 번만', () => {
    expect([3, 3.5, 6].map((l) => beamJudge(0, l))).toEqual([false, true, true]);
    expect([4.5, 5, 5.2].map((l) => beamJudge(2, l))).toEqual([true, true, false]);
    const save = newVeteranSave();
    const max = maxHpOf(save, 'kelly');
    expect(beam(save, 'old_pit', [true, true, true])).toMatchObject({ ok: true, saved: true });
    expect(hpOf(save, 'kelly')).toBe(max);
    expect(beam(save, 'old_pit', [false, false, false]).ok).toBe(false);
    const other = newVeteranSave();
    expect(beam(other, 'old_pit', [true, false, false]).saved).toBe(false);
    expect(hpOf(other, 'kelly')).toBe(max - Math.round(max * 0.15 * 2));
  });

  it('10장에서 전멸하면 막힌 마을 대신 바위 밑에서 깨어난다', () => {
    const save = newVeteranSave();
    Object.assign(save.journey, { chapter: 10, node: 'mountain_path', lastTown: 'upper_swamp' });
    applyBattle(save, summary(save, { encounter: 'w_patrol', outcome: 'lose' }), { mode: 'journey', node: 'mountain_path' });
    expect(save.journey.node).toBe('rock_shelter');
  });
});

describe('11·12장 — 할름과 드란', () => {
  /** 11장 할름에 막 닿은 일행(유안 합류) */
  const harlmSave = () => {
    const save = newVeteranSave();
    save.journey.chapter = 11;
    save.journey.joined.push('yuan');
    save.journey.node = 'harlm';
    save.journey.money = 100;
    return save;
  };

  it('할름은 보리로 산다: 값은 원래 값 ÷ 6(최소 1되), 판 값도 보리. 돈은 그대로 남고 할름에서는 못 쓴다', () => {
    const save = harlmSave();
    expect(priceOf(save, 'dranSpear', 'harlm')).toBe(25);
    expect(priceOf(save, 'food', 'harlm')).toBe(1);
    expect(buy(save, 'food', 'harlm')).toMatchObject({ ok: false, reason: expect.stringContaining('보리') });
    save.journey.barley = 30;
    expect(buy(save, 'dranSpear', 'harlm').ok).toBe(true);
    expect(save.journey.barley).toBe(5);
    expect(save.journey.money).toBe(100);
    save.journey.items.fang = 1;
    expect(sellPrice('fang', 'harlm')).toBe(3);
    expect(sell(save, 'fang', 'harlm').ok).toBe(true);
    expect(save.journey.barley).toBe(8);
    expect(save.journey.money).toBe(100);
    expect(rest(save, 'harlm', fixed(0.9)).ok).toBe(true);
    expect(save.journey.barley).toBe(8 - WORLD.towns.harlm.innPrice);
  });

  it('계단밭 일은 하루에 보리 6되. 도리깨는 1~2 살살 · 3~4 방아 · 5~6 끈 — 하루 한 번. 중개인은 두 장의 계약서 뒤에 열리고 10돈에 1되', () => {
    const save = harlmSave();
    const day = save.journey.day;
    expect(work(save, 'harlm', fixed(0.9)).ok).toBe(true);
    expect(save.journey.barley).toBe(BARLEY.field);
    expect(save.journey.day).toBe(day + 1);
    expect([1, 2, 3, 4, 5, 6].map(flailJudge)).toEqual(['soft', 'soft', 'meal', 'meal', 'snap', 'snap']);
    expect(flail(save, ['soft', 'soft', 'soft'])).toMatchObject({ ok: true, earned: 8 });
    expect(flail(save, ['soft'])).toMatchObject({ ok: false });
    expect(facilityOpen(save, 'harlm', 'broker')).toBe(false);
    expect(exchange(save, 'harlm', 1)).toMatchObject({ ok: false });
    applyEffect(save, WORLD.map.nodes.harlm_eaves.onArrive);
    expect(save.journey.chapter).toBe(12);
    expect(save.journey.barley).toBe(BARLEY.field + 8 + 40);
    expect(exchange(save, 'harlm', 5).ok).toBe(true);
    expect(save.journey.money).toBe(50);
  });

  it('산안개: 길잡이 없이 들어가면 절반은 길을 잃고 떠난 칸으로 돌아온다. 유안은 부적 종이 1장, 출전한 고슈는 공짜로 길을 읽는다', () => {
    const lost = newVeteranSave();
    lost.journey.chapter = 11;
    lost.journey.node = 'ridge';
    lost.journey.away = ['gosh'];
    lost.formation = ['kelly', 'bart', 'nika', 'obel'];
    const r = moveTo(lost, 'mist_stairs', fixed(0.1));
    expect(r).toMatchObject({ ok: true, lost: true });
    expect(lost.journey.node).toBe('ridge');
    expect(lost.journey.steps).toBe(1);

    const guided = harlmSave();
    guided.journey.node = 'ridge';
    guided.journey.away = ['gosh'];
    guided.formation = ['kelly', 'bart', 'nika', 'obel'];
    const g = moveTo(guided, 'mist_stairs', fixed(0.1));
    expect(g.lost).toBeUndefined();
    expect(guided.journey.node).toBe('mist_stairs');
    expect(resourceOf(guided, 'yuan', 'paper')).toBe(9);

    const nose = harlmSave();
    nose.journey.node = 'ridge';
    nose.formation = ['kelly', 'gosh'];
    expect(moveTo(nose, 'mist_stairs', fixed(0.1)).lost).toBeUndefined();
    expect(resourceOf(nose, 'yuan', 'paper')).toBe(10);
  });

  it('추적대: 북쪽 망루를 이긴 날부터 순찰 길의 습격이 하루 +6%(최대 +30%), 절반은 추적대. 틈을 이기면(통행 허가) 끝난다', () => {
    const save = harlmSave();
    expect(pursuitBonus(save)).toBe(0);
    applyEffect(save, WORLD.map.nodes.north_tower.onWin);
    expect(save.journey.pursuitDay).toBe(save.journey.day);
    save.journey.day += 3;
    expect(pursuitBonus(save)).toBeCloseTo(0.18);
    save.journey.day += 10;
    expect(pursuitBonus(save)).toBeCloseTo(PURSUIT.max);
    refreshForecast(save, fixed(0.2));
    expect(save.journey.forecast.terraces).toBe(PURSUIT.encounter);
    save.journey.unlocks.push('passage');
    expect(pursuitBonus(save)).toBe(0);
  });

  it('용병: 보리 40되로 호른 가르를 사면 굽이의 밤과 틈 두 싸움에 동행한다. 보리가 모자라면 못 산다', () => {
    const save = harlmSave();
    save.journey.chapter = 12;
    save.journey.barley = 39;
    expect(hire(save, 'bend_night')).toMatchObject({ ok: false });
    expect(battleSetup(save, { encounter: 'c12_night' }).opts.guest).toBeUndefined();
    save.journey.barley = 45;
    expect(hire(save, 'bend_night').ok).toBe(true);
    expect(save.journey.barley).toBe(5);
    expect(battleSetup(save, { encounter: 'c12_night' }).opts.guest?.id).toBe('horn');
    expect(battleSetup(save, { encounter: 'c12_gap' }).opts.guest?.id).toBe('horn');
    expect(battleSetup(save, { encounter: 'c12_gap', fresh: true }).opts.guest).toBeUndefined();
  });

  it('이야기: 그렌의 산채(은실 테 — 지팡이 100 · 혹 +1), 잉가네 돌담(사흘 — 고슈가 돌아온다), 틈(니카 앓음 · 통행 허가)', () => {
    const save = harlmSave();
    save.journey.unlocks.push('ringCracked');
    save.journey.away = ['gosh'];
    save.members.gosh.erosion = 100;
    save.formation = ['kelly', 'bart', 'nika'];
    save.members.kelly.resources.staff = 60;
    const lumps = save.members.bart.lumps;
    expect(resourceMax(save, 'kelly', 'staff')).toBe(70);
    applyEffect(save, WORLD.map.nodes.gren_hall.onArrive);
    expect(resourceMax(save, 'kelly', 'staff')).toBe(100);
    expect(resourceOf(save, 'kelly', 'staff')).toBe(90);
    expect(save.members.bart.lumps).toBe(lumps + 1);

    const day = save.journey.day;
    applyEffect(save, WORLD.map.nodes.stone_wall.onArrive, fixed(0.9));
    expect(save.journey.day).toBe(day + 3);
    expect(isAway(save, 'gosh')).toBe(false);
    expect(save.formation).toContain('gosh');
    expect(save.members.gosh.erosion).toBe(40);
    expect(save.journey.wolf).toBe('');

    save.journey.chapter = 12;
    applyBattle(save, summary(save, { encounter: 'c12_gap' }), { mode: 'journey', story: 'gap', node: 'gap' });
    expect(save.members.nika.wound?.name).toBe('앓음');
    expect(save.journey.unlocks).toContain('passage');
    expect(winEffects(save, 'gap')).toBeNull();
  });

  it('유안: 한 전투에 부적 종이를 3장 넘게 쓰면 무언가를 잃는다(장부 유안 칸). 잠들지 않는 눈 오자면 출전 동료 피로 +1', () => {
    const save = harlmSave();
    save.formation = ['kelly', 'yuan'];
    save.journey.barley = 10;
    const r = applyBattle(save, summary(save, { encounter: 'w_ibex', paper: { yuan: 3 }, sleepless: true }), { mode: 'journey', node: 'terraces' }, fixed(0));
    expect(save.journey.lost).toEqual([YUAN_LOSS[0].what]);
    expect(r.notes.some((n) => n.includes('잃었다'))).toBe(true);
    expect(save.members.kelly.fatigue).toBe(1);
    const quiet = harlmSave();
    quiet.formation = ['kelly', 'yuan'];
    applyBattle(quiet, summary(quiet, { encounter: 'w_ibex', paper: { yuan: 2 } }), { mode: 'journey', node: 'terraces' }, fixed(0));
    expect(quiet.journey.lost).toEqual([]);
  });
});

describe('숲의 호의 — 사냥과 숲의 분노', () => {
  const dog = (away: 'fled' | null = null) => ({ defId: 'wild_dog', level: 5, away, ko: !away });

  it('사냥: 짐승만 나온 야생 습격·의뢰에서 짐승을 쓰러뜨리면 전투 하나에 호의 -1. 이야기 전투 · 사람이 섞인 싸움 · 달아난 짐승 · 고슈가 멀리 있을 때는 세지 않는다', () => {
    const save = newVeteranSave();
    expect(isJoined(save, 'gosh')).toBe(true);
    save.journey.favor = 5;
    const r = applyBattle(save, summary(save, { encounter: 'w_dogs2', enemies: [dog(), dog()] }), { mode: 'journey' });
    expect(save.journey.favor).toBe(4);
    expect(r.notes.join(' · ')).toContain('짐승을 사냥했다 — 숲의 호의 -1');
    applyBattle(save, summary(save, { encounter: 'c1_hunger', enemies: [dog()] }), { mode: 'journey', story: 'dry_creek' });
    applyBattle(save, summary(save, { encounter: 'w_patrol', enemies: [{ defId: 'hound', level: 5, away: null, ko: true }] }), { mode: 'journey' });
    applyBattle(save, summary(save, { encounter: 'w_dogs2', enemies: [dog('fled')] }), { mode: 'journey' });
    save.journey.away = ['gosh'];
    applyBattle(save, summary(save, { encounter: 'w_dogs2', enemies: [dog()] }), { mode: 'journey' });
    expect(save.journey.favor).toBe(4);
  });

  it('단계가 내려가면 그 효과도 꺼진다 — 3단계 아래면 숲의 손님을 못 쓰고 장착에서도 빠진다', () => {
    const save = newVeteranSave();
    save.journey.favor = 6;
    expect(knownSkills(save, 'gosh')).toContain('gosh_guest');
    save.members.gosh.equipped = ['gosh_guest', ...save.members.gosh.equipped.filter((s) => s !== 'gosh_guest')];
    const r = applyBattle(save, summary(save, { encounter: 'w_dog1', enemies: [dog()] }), { mode: 'journey' });
    expect(r.notes).toContain('짐승을 사냥했다 — 숲의 호의 -1 · 숲의 호의가 2단계로 내려갔다 · 숲의 손님이 오지 않는다 — 호의 3단계부터');
    expect(knownSkills(save, 'gosh')).not.toContain('gosh_guest');
    expect(save.members.gosh.equipped).not.toContain('gosh_guest');
  });

  it('숲의 분노: 호의 -3이면 1단계(습격 +1할), -6에서 멈춘다(2단계 +2할). 분노가 더한 몫의 습격은 짐승이고, 회유하면 풀린다', () => {
    const save = newVeteranSave();
    save.journey.chapter = 12;
    save.journey.node = 'harlm';
    save.journey.seen.push('done.stone_wall');
    save.journey.favor = -2;
    // 분노 없음: 0.35는 3할 밖 — 습격 없음
    refreshForecast(save, fixed(0.35));
    expect(save.journey.forecast.gorge_road).toBeNull();
    const r = applyBattle(save, summary(save, { encounter: 'w_dog1', enemies: [dog()] }), { mode: 'journey' });
    expect(save.journey.favor).toBe(-3);
    expect(r.notes.join(' · ')).toContain('숲이 성났다 — 분노 1단계(습격 +1할)');
    expect(wrathBonus(save)).toBeCloseTo(0.1);
    // 골짜기 아랫길(탈영병 · 산양): 분노 몫은 짐승(산양)
    refreshForecast(save, fixed(0.35));
    expect(save.journey.forecast.gorge_road).toBe('w_ibex');
    save.journey.favor = FAVOR_FLOOR;
    applyBattle(save, summary(save, { encounter: 'w_dog1', enemies: [dog()] }), { mode: 'journey' });
    expect(save.journey.favor).toBe(FAVOR_FLOOR);
    expect(wrathBonus(save)).toBeCloseTo(0.2);
    // 회유 3마리 → -3: 분노 1단계로 가라앉는다
    const calm = applyBattle(save, summary(save, { encounter: 'w_dogs2', enemies: [1, 2, 3].map(() => ({ defId: 'wild_dog', level: 5, away: 'pacified' as const, ko: false })) }), { mode: 'journey' });
    expect(save.journey.favor).toBe(-3);
    expect(calm.notes.join(' · ')).toContain('숲의 분노가 가라앉았다 — 분노 1단계');
  });
});

describe('13·14장 — 로엔 북부', () => {
  /** 13장 들머리 마을에 막 닿은 일행(유안까지 일곱) */
  const roenSave = () => {
    const save = newVeteranSave();
    save.journey.chapter = 13;
    save.journey.joined.push('yuan');
    save.journey.node = 'roen_edge';
    save.journey.money = 100;
    return save;
  };

  it('호송 의뢰 — 세 끼: 걷고 야영해도 식량이 줄지 않고 굶주리지 않는다. 그동안 이야기 전투에서는 폭발이 잠긴다(제2조). 창고에 닿으면 끝나고 남은 수레마다 사례', () => {
    const save = roenSave();
    applyEffect(save, WORLD.map.nodes.edge_carts.onWin);
    save.journey.cleared.push('edge_carts');
    expect(save.journey.carts).toBe(30);
    save.journey.food = 0;
    expect(isStarving(save)).toBe(false);
    expect(moveTo(save, 'dike_road', fixed(0.99)).ok).toBe(true);
    expect(save.journey.food).toBe(0);
    expect(campFoodCost(save)).toBe(0);
    const story = battleSetup(save, { encounter: 'c13_convoy' }).opts;
    expect(story.locked).toEqual(expect.arrayContaining(['kelly_blast', 'kelly_breach']));
    expect(story.lockReason).toContain('제2조');
    expect(battleSetup(save, { encounter: 'w_levy' }).opts.locked).not.toContain('kelly_blast');

    save.journey.carts = 25;
    const money = save.journey.money;
    const eff = arriveEffects(save, 'depot');
    expect(save.journey.money).toBe(money + 25 * 4);
    expect(eff?.notes.join(' · ')).toContain('수레 25');
    expect(isStarving(save)).toBe(true);
    expect(battleSetup(save, { encounter: 'c14_names' }).opts.locked).not.toContain('kelly_blast');
  });

  it('수레: 둑길에서 수레가 받은 피해 1할마다 하나를 잃고, 기병이 맨 뒤 셋을 빼앗는다. 방앗간을 이기면 되찾고 14장', () => {
    const save = roenSave();
    applyEffect(save, WORLD.map.nodes.edge_carts.onWin);
    applyEffect(save, WORLD.map.nodes.dike_road.onBefore);
    applyBattle(save, summary(save, { encounter: 'c13_convoy', escortLost: 0.25 }), { mode: 'journey', story: 'dike_road', node: 'dike_road' });
    expect(save.journey.carts).toBe(30 - 2 - 3);
    expect(save.journey.unlocks).toContain('allot');
    expect(battleSetup(save, { encounter: 'c13_mill' }).opts.allot).toBe(true);
    applyBattle(save, summary(save, { encounter: 'c13_mill' }), { mode: 'journey', story: 'weir_mill', node: 'weir_mill' });
    expect(save.journey.carts).toBe(28);
    expect(save.journey.chapter).toBe(14);
  });

  it('장날 좌판: 셋까지 앉혀 하루 번다(니카는 셈 +1할). 하루가 지난다. 장터 벽 전에는 자릿값이 없다', () => {
    const save = roenSave();
    save.journey.chapter = 14;
    save.journey.node = 'market';
    save.journey.money = 0;
    const day = save.journey.day;
    const r = stall(save, 'market', ['kelly', 'obel', 'yuan', 'gosh'], fixed(0.9));
    expect(r.ok).toBe(true);
    expect(r.earned).toBe(Math.round((20 + 15 + 18) * 1.1));
    expect(save.journey.money).toBe(r.earned);
    expect(save.journey.day).toBe(day + 1);
    expect(save.journey.stallDay).toBe(day);
    const oops = stall(save, 'market', ['yuan'], fixed(0.1));
    expect(oops.earned).toBe(0);
    expect(oops.note).toContain('옆 가게');
  });

  it('쫓겨남: 장터 벽을 이긴 뒤에는 자릿값 — 못 내면 가진 돈을 다 내고 장터 남쪽 둑으로, 장터 마을은 닫힌다', () => {
    const save = roenSave();
    save.journey.chapter = 14;
    save.journey.node = 'market';
    save.journey.money = 25;
    expect(nightFee(save, 'market')).toBe(0);
    save.journey.cleared.push('market_wall');
    expect(nightFee(save, 'market')).toBe(10);
    const r = rest(save, 'market', fixed(0.9));
    expect(r).toMatchObject({ ok: true, expelled: true });
    expect(save.journey.money).toBe(0);
    expect(save.journey.node).toBe('levee_camp');
    expect(nodeOpen(save, 'market')).toBe(false);
    expect(lockReason(save, 'market')).toContain('감고');
    expect(nodeOpen(save, 'depot')).toBe(true);
  });

  it('장터 벽: 부순 좌판 값을 다 못 내면 이겨도 감고가 내보낸다', () => {
    const save = roenSave();
    save.journey.chapter = 14;
    save.journey.node = 'market_wall';
    save.journey.money = 20;
    const report = applyBattle(save, summary(save, { encounter: 'c14_names', wreck: 10 }), { mode: 'journey', story: 'market_wall', node: 'market_wall' });
    expect(report.expelled).toBe(true);
    expect(save.journey.cleared).toContain('market_wall');
    expect(save.journey.node).toBe('levee_camp');
    expect(save.journey.unlocks).toContain('expelled');
    const paid = roenSave();
    paid.journey.chapter = 14;
    paid.journey.node = 'market_wall';
    paid.journey.money = 200;
    expect(applyBattle(paid, summary(paid, { encounter: 'c14_names', wreck: 10 }), { mode: 'journey', story: 'market_wall', node: 'market_wall' }).expelled).toBeUndefined();
    expect(paid.journey.money).toBe(200 - 10 * ECON.wreckPrice);
  });

  it('곡물청 창고: 남은 보리를 1되에 5돈으로 산다', () => {
    const save = roenSave();
    save.journey.barley = 7;
    expect(sellBarley(save, 'roen_edge', 2).ok).toBe(true);
    expect(sellBarley(save, 'roen_edge').ok).toBe(true);
    expect(save.journey.barley).toBe(0);
    expect(save.journey.money).toBe(100 + 7 * GRANARY.rate);
    expect(sellBarley(save, 'roen_edge')).toMatchObject({ ok: false });
  });

  it('현상금(두 방 뒤): 현상금 길의 습격 +1할, 그 절반은 현상금 사냥꾼', () => {
    const save = roenSave();
    save.journey.chapter = 14;
    save.journey.node = 'depot';
    save.journey.cleared.push('market_wall', 'depot_inn');
    refreshForecast(save, fixed(0.35));
    expect(save.journey.forecast.haren_fields).toBeNull();
    applyEffect(save, WORLD.map.nodes.depot_inn.onWin);
    refreshForecast(save, fixed(0.35));
    expect(save.journey.forecast.haren_fields).toBe(BOUNTY.encounter);
  });

  it('반응 · 관절 타격은 이야기로 익힌다(장터 벽 · 여관 뒷골목 앞)', () => {
    const save = roenSave();
    expect(knownSkills(save, 'kelly')).not.toContain('kelly_react');
    expect(toggleEquip(save, 'kelly', 'kelly_react')).toMatchObject({ ok: false, reason: '이야기에서 배운다(14장 장터 벽)' });
    applyEffect(save, WORLD.map.nodes.market_wall.onBefore);
    applyEffect(save, WORLD.map.nodes.depot_inn.onBefore);
    expect(knownSkills(save, 'kelly')).toEqual(expect.arrayContaining(['kelly_react', 'kelly_joint']));
  });
});


describe('업그레이드 — 도감 · 광장', () => {
  it('도감: 싸운 적은 만남, 쓰러뜨린 적은 쓰러뜨림이 는다. 옛 저장본은 이긴 이야기 전투의 적이 채워진다(지는 전투는 만남만)', () => {
    const save = newVeteranSave();
    recordBestiary(save, [
      { defId: 'wolf', level: 5, away: null, ko: true },
      { defId: 'wolf', level: 5, away: 'pacified', ko: false },
      { defId: 'nobody', level: 5, away: null, ko: true },
    ]);
    expect(save.journey.bestiary).toEqual({ wolf: { seen: 2, defeated: 1 } });
    expect(normalize({ version: 3, journey: { chapter: 3 } }).journey.bestiary).toEqual({});
    const loaded = normalize(JSON.parse(JSON.stringify(save))).journey.bestiary;
    // 이미 적힌 늑대는 그대로, 이긴 늑대 능선의 우두머리는 채워진다
    expect(loaded.wolf).toEqual({ seen: 2, defeated: 1 });
    expect(loaded.wolf_leader).toEqual({ seen: 1, defeated: 1 });
    const pit = normalize({ ...JSON.parse(JSON.stringify(save)), journey: { ...save.journey, chapter: 10, cleared: [...save.journey.cleared, 'root_hollow'] } });
    expect(pit.journey.bestiary.survey_exo?.defeated).toBe(0);
  });

  it('광장: 계약(값 · 린의 인사 3할) · 확률(빗나가면 오늘 퇴짜) · 힘(Lv 모자라면 HP −15%) · 한 사람에 한 번 · 고슈의 냄새', () => {
    const save = newVeteranSave();
    save.journey.money = 1000;
    const kid = WORLD.towns.tarsil.folk!.find((f) => f.id === 'washer_kid')!;
    const elder = WORLD.towns.tarsil.folk!.find((f) => f.id === 'dock_elder')!;
    // 인사 → 계약 값 3할 깎임, 인사는 한 번만
    expect(approachFolk(save, 'tarsil', 'dock_elder', 'greet', fixed(0.5)).hint).toBe(elder.hint);
    expect(folkWayCheck(save, 'tarsil', 'dock_elder', 'greet').ok).toBe(false);
    expect(folkPrice(save, 'tarsil', elder)).toBe(Math.round(elder.price * (1 - SQUARE.greetDiscount)));
    // 확률: 빗나가면 그 사람은 오늘 더 상대해 주지 않는다 — 다음 날 다시
    expect(approachFolk(save, 'tarsil', 'dock_elder', 'odds', fixed(0.99)).got).toBeUndefined();
    expect(folkWayCheck(save, 'tarsil', 'dock_elder', 'contract').ok).toBe(false);
    save.journey.day += 1;
    const money = save.journey.money;
    const plumes = save.journey.items.egretPlume ?? 0;
    expect(approachFolk(save, 'tarsil', 'dock_elder', 'contract', fixed(0.5)).got).toBe(true);
    expect(save.journey.money).toBe(money - folkPrice(save, 'tarsil', elder));
    expect(save.journey.items.egretPlume).toBe(plumes + 1);
    expect(folkWayCheck(save, 'tarsil', 'dock_elder', 'odds').ok).toBe(false);
    // 힘: 켈리 Lv이 모자라면 지고 HP −15%
    save.members.kelly.level = kid.strength - 1;
    const hp = hpOf(save, 'kelly');
    expect(approachFolk(save, 'tarsil', 'washer_kid', 'strength', fixed(0.5)).got).toBeUndefined();
    expect(hpOf(save, 'kelly')).toBe(hp - Math.round(maxHpOf(save, 'kelly') * SQUARE.strengthLoss));
    save.journey.day += 1;
    save.members.kelly.level = kid.strength;
    expect(approachFolk(save, 'tarsil', 'washer_kid', 'strength', fixed(0.5)).got).toBe(true);
    // 고슈의 냄새: 한 번만, 고슈가 멀리 있으면 못 한다
    save.journey.away = ['gosh'];
    expect(sniff(save, 'tarsil').ok).toBe(false);
    save.journey.away = [];
    expect(sniff(save, 'tarsil').ok).toBe(true);
    expect(sniff(save, 'tarsil').ok).toBe(false);
  });

  it('광장 데이터: 모든 마을에 마을 사람 둘과 숨은 물건, 물건은 있는 것이고 방수 먹임은 없다', () => {
    for (const [id, t] of Object.entries(WORLD.towns)) {
      expect(t.facilities, id).toContain('square');
      expect(t.folk?.length, id).toBe(2);
      for (const f of [...t.folk!.map((x) => x.items), t.hidden!.items]) {
        for (const it of Object.keys(f)) {
          expect(GAME_DATA.items[it], `${id} ${it}`).toBeDefined();
          expect(it, id).not.toBe('waterproof');
        }
      }
      for (const f of t.folk!) expect(f.odds > 0 && f.odds < 1 && f.strength > 0 && f.price > 0, `${id} ${f.id}`).toBe(true);
    }
  });

  it('확률 숫자는 니카가 출전해 있을 때만 — 광장의 확률 보기 · 곡식 자루', () => {
    const save = newVeteranSave();
    const elder = WORLD.towns.tarsil.folk!.find((f) => f.id === 'dock_elder')!;
    save.formation = ['kelly', 'bart', 'obel', 'rin'];
    expect(approachFolk(save, 'tarsil', 'dock_elder', 'odds', fixed(0.99)).note).not.toMatch(/\d(할|푼)/);
    expect(sacksKeptText(save)).not.toMatch(/\d할/);
    save.journey.day += 1;
    save.formation = ['nika', 'kelly', 'bart', 'obel'];
    expect(approachFolk(save, 'tarsil', 'dock_elder', 'odds', fixed(0.99)).note).toContain(halPun(elder.odds));
    expect(sacksKeptText(save)).toBe(`+${Math.round(SACKS.keptRate * 10)}할`);
  });
});

describe('15·16장 — 하렌 하류', () => {
  /** 15장 하렌 하류 들길에 막 닿은 일행(일곱) — 린은 출전에서 뺀다(값 할인이 없게) */
  const harenSave = () => {
    const save = newVeteranSave();
    save.journey.chapter = 15;
    save.journey.joined.push('yuan');
    save.journey.node = 'haren_road';
    save.journey.money = 500;
    save.formation = ['kelly', 'bart', 'nika', 'obel'];
    return save;
  };

  it('피란 의뢰: 나루에 닿으면 피란 행렬(하루 두 칸 · 강행군 없음) · 닭 2. 그동안 이야기 전투에서는 제2조. 모래밭을 이기면 끝나고 켈리 · 린에게 상처', () => {
    const save = harenSave();
    expect(moveTo(save, 'haren_ferry', fixed(0.99)).ok).toBe(true);
    const eff = arriveEffects(save, 'haren_ferry');
    expect(save.journey.unlocks).toContain('refugees');
    expect(save.journey.hens).toBe(2);
    expect(eff?.notes.join(' · ')).toContain('닭 2');
    save.journey.steps = 0;
    expect(stepsLeft(save)).toEqual({ normal: REFUGEES.steps, forced: 0 });
    expect(moveTo(save, 'lower_dike', fixed(0.99)).ok).toBe(true);
    expect(moveTo(save, 'haren_ferry', fixed(0.99)).ok).toBe(true);
    expect(moveTo(save, 'lower_dike', fixed(0.99)).ok).toBe(false);
    expect(battleSetup(save, { encounter: 'c15_planks' }).opts.locked).toEqual(expect.arrayContaining(['kelly_blast', 'kelly_breach']));
    expect(battleSetup(save, { encounter: 'w_otters' }).opts.locked).not.toContain('kelly_blast');

    const offering = resourceOf(save, 'rin', 'offering');
    applyBattle(save, summary(save, { encounter: 'c16_2gram' }), { mode: 'journey', story: 'sand_flat', node: 'sand_flat' });
    expect(save.journey.unlocks).toContain('refugeesDone');
    expect(save.members.kelly.wound?.name).toBe('왼 어깻죽지');
    expect(save.members.rin.wound?.name).toBe('목');
    expect(resourceOf(save, 'rin', 'offering')).toBe(offering - 1);
    save.journey.steps = 0;
    expect(stepsLeft(save).normal).toBe(ECON.stepsPerDay);
    expect(battleSetup(save, { encounter: 'c16_handover' }).opts.locked).not.toContain('kelly_blast');
  });

  it('화덕의 온기: 피란 행렬 동안 야영하면 HP +40% · 피로 -1. 닭이 있으면 야영한 새벽에 달걀(식량 +1) — 여관에서는 없다', () => {
    const save = harenSave();
    save.journey.node = 'stone_dike';
    save.journey.unlocks.push('refugees');
    save.journey.hens = 2;
    save.journey.food = 5;
    save.members.kelly.fatigue = 2;
    save.members.kelly.hp = 1;
    expect(campHint(save)).toContain('화덕의 온기');
    const max = maxHpOf(save, 'kelly');
    const r = camp(save, fixed(0.5));
    expect(r.note).toContain('달걀');
    expect(save.journey.food).toBe(5 - 2 + HENS.egg);
    expect(save.members.kelly.fatigue).toBe(1);
    expect(hpOf(save, 'kelly')).toBe(1 + Math.round(max * REFUGEES.campHeal));

    save.journey.node = 'haren_ferry';
    const food = save.journey.food;
    rest(save, 'haren_ferry', fixed(0.5));
    expect(save.journey.food).toBe(food);
  });

  it('닭 금고: 닭 잡기 — 닭 하나 → 식량 +3, 닭이 없으면 못 잡는다', () => {
    const save = harenSave();
    save.journey.hens = 1;
    const food = save.journey.food;
    expect(eatHen(save).ok).toBe(true);
    expect(save.journey.hens).toBe(0);
    expect(save.journey.food).toBe(food + HENS.eat);
    expect(eatHen(save).ok).toBe(false);
  });

  it('물길잡이: 사는 값 · 파는 값 모두 타르실 값(1.5배)', () => {
    const save = harenSave();
    expect(WORLD.towns.haren_ferry.facilities).toContain('guide');
    expect(priceOf(save, 'soundingPole', 'haren_ferry', true)).toBe(Math.round(GAME_DATA.items.soundingPole.price * GUIDE.rate));
    expect(priceOf(save, 'soundingPole', 'haren_ferry', true)).toBe(270);
    save.journey.items.hide = 2;
    expect(sellPrice('hide', 'haren_ferry', true)).toBe(Math.round(GAME_DATA.items.hide.sell! * GUIDE.rate));
    const money = save.journey.money;
    expect(sell(save, 'hide', 'haren_ferry', true).ok).toBe(true);
    expect(save.journey.money).toBe(money + sellPrice('hide', 'haren_ferry', true));
    expect(buy(save, 'soundingPole', 'haren_ferry', true).ok).toBe(true);
    expect(save.journey.items.soundingPole).toBe(1);
  });

  it('큰 행렬: 피란 행렬 동안 짐승 습격은 절반이 오지 않는다(사람 습격은 그대로)', () => {
    const save = harenSave();
    save.journey.node = 'haren_ferry';
    save.journey.seen.push(doneKey('haren_ferry'));
    refreshForecast(save, fixed(0));
    expect(save.journey.forecast.lower_dike).toBe('w_otters');
    save.journey.unlocks.push('refugees');
    refreshForecast(save, fixed(0));
    expect(save.journey.forecast.lower_dike).toBeNull();
  });
});

describe('17·18·19장 — 길이 좁아진다', () => {
  const westSave = () => {
    const save = newVeteranSave();
    save.journey.chapter = 17;
    save.journey.joined = Object.keys(GAME_DATA.characters);
    save.journey.node = 'carter_camp';
    save.journey.money = 500;
    save.formation = ['kelly', 'yuan', 'bart', 'nika'];
    return save;
  };
  const nodes = WORLD.map.nodes;

  it('산사태 관문을 이기면 켈리가 「여섯 번째」를 계속 안다', () => {
    const save = westSave();
    expect(knownSkills(save, 'kelly')).not.toContain('kelly_sixth');
    applyBattle(save, summary(save, { encounter: 'c17_slide' }), { mode: 'journey', story: 'slide_gate', node: 'slide_gate' });
    expect(save.journey.unlocks).toContain('sixth');
    expect(knownSkills(save, 'kelly')).toContain('kelly_sixth');
  });

  it('나눠 낸 값: 여섯 번째에 값을 낸 동료는 전투 뒤 피로가 더 쌓인다', () => {
    const save = westSave();
    for (const id of save.formation) save.members[id].fatigue = 0;
    const s = summary(save, { encounter: 'w_boar' });
    s.lines[0].shared = true;
    s.lines[1].shared = true;
    const r = applyBattle(save, s, { mode: 'journey', node: 'west_road' });
    expect([save.members.kelly.fatigue, save.members.yuan.fatigue, save.members.bart.fatigue]).toEqual([SIXTH.fatigue, SIXTH.fatigue, 0]);
    expect(r.notes.join(' ')).toContain('나눠 낸 값');
  });

  it('수배 길: 습격이 늘고 그 몫의 절반은 자플랜 수색조. 19장 길은 곡식 자루에 따라 달라진다', () => {
    const save = westSave();
    save.journey.seen.push(doneKey('carter_camp'));
    refreshForecast(save, fixed(0));
    expect(save.journey.forecast.west_road).toBe('w_wanted');
    expect(wantedRate(save, nodes.west_road)).toBe(WANTED.rate);
    expect(wantedRate(save, nodes.carter_camp)).toBe(0);
    save.journey.unlocks.push(SACKS.kept);
    expect(wantedRate(save, nodes.west_road)).toBe(WANTED.rate);
    expect(wantedRate(save, nodes.plateau_road)).toBeCloseTo(WANTED.rate + SACKS.keptRate);
    save.journey.unlocks = save.journey.unlocks.filter((k) => k !== SACKS.kept).concat(SACKS.returned);
    expect(wantedShare(save, nodes.west_road)).toBe(WANTED.share);
    expect(wantedShare(save, nodes.plateau_road)).toBe(WANTED.share * SACKS.returnedCut);
  });

  it('곡식 자루: 통과로 짐칸을 이기면 고를 차례가 온다 — 돌려주면 바닷가 마을이 제값에 2할 싸게, 싣고 가면 식량 · 돈. 한 번만 고른다', () => {
    const save = westSave();
    save.journey.chapter = 19;
    save.formation = ['kelly', 'obel', 'bart', 'nika'];
    const scarceFood = priceOf(save, 'food', 'shore_village');
    expect(scarceFood).toBe(GAME_DATA.items.food.price * 2);
    applyBattle(save, summary(save, { encounter: 'c19_cart' }), { mode: 'journey', story: 'pass_cart', node: 'pass_cart' });
    expect(sacksPending(save)).toBe(true);
    const give = structuredClone(save);
    expect(chooseSacks(give, true).ok).toBe(true);
    expect(sacksPending(give)).toBe(false);
    expect(priceOf(give, 'food', 'shore_village')).toBe(Math.round(GAME_DATA.items.food.price * (1 - SACKS.discount)));
    expect(chooseSacks(give, false).ok).toBe(false);

    const food = save.journey.food;
    const money = save.journey.money;
    expect(chooseSacks(save, false).ok).toBe(true);
    expect(save.journey.food).toBe(food + SACKS.food);
    expect(save.journey.money).toBe(money + SACKS.money);
    expect(priceOf(save, 'food', 'shore_village')).toBe(scarceFood);
  });

  it('통행세: 아르베인 관문에 닿으면 닭을 모두 낸다 — 닭이 없으면 식량, 그것도 없으면 돈, 그것도 없으면 그냥 간다', () => {
    const base = westSave();
    base.journey.chapter = 19;
    const at = (hens: number, food: number, money: number) => {
      const save = structuredClone(base);
      Object.assign(save.journey, { hens, food, money });
      const eff = arriveEffects(save, 'arbein_gate');
      return { save, note: eff?.notes.join(' ') ?? '' };
    };
    const a = at(3, 10, 100);
    expect([a.save.journey.hens, a.save.journey.food, a.save.journey.money]).toEqual([0, 10, 100]);
    expect(a.note).toContain('닭 3마리');
    const b = at(0, 10, 100);
    expect([b.save.journey.food, b.save.journey.money]).toEqual([10 - TOLL.food, 100]);
    const c = at(0, 1, 100);
    expect([c.save.journey.food, c.save.journey.money]).toEqual([1, 100 - TOLL.money]);
    const d = at(0, 0, 5);
    expect(d.save.journey.money).toBe(5);
    expect(d.note).toContain('그냥 가');
  });

  it('밀밭 · 세관 마당을 이기면 켈리에게 상처(갈비 · 굳은 손), 유안의 상복. 갈대 오두막에는 놋 추', () => {
    const save = westSave();
    save.journey.chapter = 18;
    applyBattle(save, summary(save, { encounter: 'c18_wheat' }), { mode: 'journey', story: 'wheat_lane', node: 'wheat_lane' });
    expect(save.members.kelly.wound?.name).toBe('왼쪽 갈비');
    save.formation = ['kelly'];
    applyBattle(save, summary(save, { encounter: 'c18_duel' }), { mode: 'journey', story: 'customs_yard', node: 'customs_yard' });
    expect(save.members.kelly.wound?.name).toBe('굳은 손');
    expect(save.journey.items.mourningRobe).toBe(1);
    arriveEffects(save, 'reed_hut');
    expect(save.journey.items.brassWeight).toBe(1);
  });
});

describe('서쪽 길 다시 잇기(설계서 20.13)', () => {
  it('14장 · 16장에는 의뢰를 주는 모든 마을과 의뢰 칸에 다시 갈 수 있다 — 둔덕 남쪽 길 · 윗늪(조사대가 물러갔다) · 모래벌을 되건넌다', () => {
    const save = newVeteranSave();
    const nodes = WORLD.map.nodes;
    save.journey.joined = Object.keys(GAME_DATA.characters);
    save.journey.cleared = Object.keys(nodes).filter((id) => nodes[id].story);
    save.journey.seen.push(...Object.keys(nodes).map((id) => doneKey(id)));
    const reach = (chapter: number, from: string) => {
      save.journey.chapter = chapter;
      const seen = new Set([from]);
      const queue = [from];
      while (queue.length) for (const to of nodes[queue.shift()!].links) if (!seen.has(to) && nodeOpen(save, to)) (seen.add(to), queue.push(to));
      return seen;
    };
    const townNode = (town: string) => Object.keys(nodes).find((id) => nodes[id].town === town)!;
    const everyQuest = (chapter: number, from: string) => {
      const r = reach(chapter, from);
      for (const [id, q] of Object.entries(WORLD.quests)) {
        if ((nodes[townNode(q.town)].chapter ?? 0) > chapter) continue;
        expect(r.has(townNode(q.town)), `${chapter}장 ${id} 마을`).toBe(true);
        if (q.node) expect(r.has(q.node), `${chapter}장 ${id} 칸`).toBe(true);
      }
      return r;
    };
    everyQuest(16, 'far_willows');
    everyQuest(19, 'saddle_pass');
    const late = everyQuest(14, 'depot');
    expect(late.has('upper_swamp')).toBe(true);
    // 이야기 전투 칸(구덩이 · 뿌리 밑)은 계속 닫혀 있고, 12장에는 윗늪도 아직 닫혀 있다
    expect(late.has('old_pit') || late.has('root_hollow')).toBe(false);
    save.journey.chapter = 12;
    expect(nodeOpen(save, 'upper_swamp')).toBe(false);
    expect(lockReason(save, 'upper_swamp')).toContain('14장');
  });
});
