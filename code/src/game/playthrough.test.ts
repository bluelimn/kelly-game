/**
 * 처음부터 끝까지: 이야기를 따라가는 단순한 자동 플레이(가까운 길로 걷고, 배고프면 마을에서 사고, 다치면 쉬고, 전투는 단순한 판단).
 * 장이 넘어가는 길이 막히지 않는지, 초반에 굶주림·전멸의 악순환에 빠지지 않는지를 본다.
 */import { describe, expect, it } from 'vitest';
import { Battle, BOWL, NET_RELEASE, UNWRAP_SKILL } from '../battle/engine';
import { GAME_DATA } from '../battle/data';
import { mulberry32 } from '../battle/rng';
import type { Combatant, Outcome } from '../battle/types';
import { arriveEffects, beforeEffects, nodeOpen } from './chapter';
import {
  applyBattle,
  barleyTown,
  beam,
  beamDone,
  buy,
  camp,
  canPay,
  chooseSacks,
  craft,
  equipGear,
  flail,
  flailCheck,
  hire,
  hireAt,
  campHealRate,
  doShare,
  ECONOMY,
  gather,
  moveTo,
  node,
  repairStaff,
  rest,
  sell,
  sacksPending,
  sellBarley,
  shareDone,
  stall,
  stallCheck,
  stepsLeft,
  storyTravel,
  work,
  type BattleContext,
  type BattleSummary,
  type Rng,
} from './journey';
import { battleSetup, hpOf, isStarving, joinedIds, maxHpOf, newSave, resourceOf, type SaveData } from './progress';
import { endChapter, WORLD } from './world';

/** 이야기를 따라가는 길(이야기 전투 칸 순서). 장을 덧붙이면 그 장의 이야기 칸도 여기에 덧붙인다. */
const ROUTE = [
  'front_trench', 'front_breach', 'dry_creek', 'scrap_basin', 'ruins', 'tarsil', 'tarsil_alley', 'tarsil_docks', 'roen', 'mill', 'roen_granary',
  'swamp', 'wolf_ridge', 'harel_road', 'ford', 'ford_far',
  'ferry', 'border', 'old_road', 'soare', 'mora', 'ona_house', 'forest_mouth', 'great_hall',
  'upper_swamp', 'ash_creek', 'thicket', 'old_pit', 'root_hollow', 'ravine', 'rest_slope', 'ridge',
  'mist_slope', 'harlm_gate', 'harlm', 'north_tower', 'gren_hall', 'harlm_eaves',
  'stone_wall', 'bend', 'bend_night', 'gap', 'south_ridge',
  'pine_slope', 'roen_edge', 'edge_carts', 'dike_road', 'weir_mill', 'bridge_camp', 'market', 'market_wall', 'depot', 'depot_inn',
  'willow_well', 'reed_bank', 'haren_road',
  'haren_ferry', 'lower_dike', 'plank_bridge', 'confluence', 'stone_dike', 'sand_mound', 'sunken_road', 'sand_flat', 'far_willows', 'arbein_fork',
  'west_road', 'carter_camp', 'slide_gate', 'grain_barn', 'grain_gate', 'wheat_road', 'wheat_lane', 'wheat_shade', 'customs', 'customs_yard',
  'rain_ford', 'reed_hut', 'pass_road', 'pass_cart', 'plateau_road', 'plateau', 'saddle_pass', 'arbein_gate',
];

/** 굽이의 밤 앞에서 용병(호른 가르)을 사는가 — 보리가 있으면 산다(시뮬레이션에서 바꿔 본다) */
export const BOT = { hire: true };

/**
 * 13장부터는 「어느 정도 갖춘 일행」으로 싸운다(설계서 19.14): 소아레 대장간 무기 · 방어구(켈리는 방어구만 — 3~8장 의뢰 보수로 살 수 있는 만큼).
 * 사는 돈은 세지 않는다. 할름 · 곡물청 장비는 사면 더 쉬워지는 몫으로 두고 가정하지 않는다. 1~12장은 맨몸 그대로 둔다.
 */
const KIT: Record<string, string[]> = {
  kelly: ['birdQuilt'],
  bart: ['ironHarpoon', 'birdQuilt'],
  nika: ['reciterPole', 'birdQuilt'],
  obel: ['reciterPole', 'birdQuilt'],
  rin: ['reciterPole', 'birdQuilt'],
  gosh: ['ironHarpoon', 'birdQuilt'],
  yuan: ['reciterPole', 'birdQuilt'],
};

function kitUp(save: SaveData): void {
  const j = save.journey;
  if (j.chapter < 13) return;
  for (const id of joinedIds(save)) {
    for (const item of KIT[id] ?? []) {
      if (save.members[id].gear[GAME_DATA.items[item].slot!] === item) continue;
      j.items[item] = (j.items[item] ?? 0) + 1;
      if (!equipGear(save, id, item).ok) throw new Error(`장비를 못 낀다: ${id} ${item}`);
    }
  }
}

function act(b: Battle, actor: Combatant): void {
  const foes = b.living('enemy');
  const weakest = foes.reduce((a, c) => (c.hp < a.hp ? c : a));
  const hurt = b.livingMembers().filter((m) => m.hp / m.maxHp < 0.35);
  const tryCmd = (cmd: Parameters<Battle['submit']>[0]) => {
    try {
      b.submit(cmd);
      return true;
    } catch {
      return false;
    }
  };
  // 쇠 테: 지팡이를 떨궜으면 다시 줍고 둑을 친다. 기록에 없는: 쇠뇌가 장전하면 「보고」.
  if (b.skillCheck(actor, 'kelly_bank').ok && tryCmd({ type: 'skill', skill: 'kelly_bank' })) return;
  if (b.skillCheck(actor, 'kelly_call').ok && foes.some((e) => e.charged) && tryCmd({ type: 'skill', skill: 'kelly_call' })) return;
  // 흔한 막대기: 막대기로 한 번 쳐서 소문을 낸 뒤 천을 푼다.
  if (b.skillCheck(actor, UNWRAP_SKILL).ok && !b.findStatus(actor, 'stick') && tryCmd({ type: 'skill', skill: UNWRAP_SKILL })) return;
  // 그물에 걸린 동료(켈리)가 있으면 풀어 준다. 방앗간: 수레가 다치기 시작하면 짐수레를 뒤집는다.
  if (b.skillCheck(actor, NET_RELEASE).ok) {
    const netted = b.allyTargets(actor, NET_RELEASE)[0];
    if (netted && tryCmd({ type: 'skill', skill: NET_RELEASE, target: netted.id })) return;
  }
  const cart = b.escort;
  if (cart && cart.hp < cart.maxHp * 0.8 && !b.findStatus(cart, 'barricade') && b.skillCheck(actor, 'kelly_cart').ok && tryCmd({ type: 'skill', skill: 'kelly_cart' })) return;
  // 빗속 여울: 문서 뭉치가 다치기 시작하면 켈리가 기둥이 된다.
  if (cart && cart.hp < cart.maxHp * 0.85 && !b.findStatus(actor, 'pillar') && b.skillCheck(actor, 'kelly_pillar').ok && tryCmd({ type: 'skill', skill: 'kelly_pillar' })) return;
  // 15 · 16장: 끝내는 술법(판자 깨기 · 굴림 · 쇠먹이)과 2그램은 쓸 수 있으면 쓴다. 물을 잡은 린은 켈리가 경화로 감싼다.
  const fin = b.encounter.finisher?.skill;
  if (fin && b.skillCheck(actor, fin).ok && tryCmd({ type: 'skill', skill: fin })) return;
  const tally = b.encounter.tally?.skill;
  if (tally && b.skillCheck(actor, tally).ok && tryCmd({ type: 'skill', skill: tally, measure: 'hasty' })) return;
  if (b.encounter.mustStand && !b.findStatus(actor, 'hardened') && b.skillCheck(actor, 'kelly_harden').ok && tryCmd({ type: 'skill', skill: 'kelly_harden', gauge: 4 })) return;
  // 굶은 사람에게는 식량이 넉넉하면 보리 한 바가지
  if (b.food >= 6 && b.skillCheck(actor, BOWL).ok) {
    const t = b.enemyTargets(actor, BOWL)[0];
    if (t && tryCmd({ type: 'skill', skill: BOWL, target: t.id })) return;
  }
  if (hurt.length && b.itemCheck(actor, 'potion').ok && tryCmd({ type: 'item', item: 'potion', target: hurt[0].id })) return;
  for (const sk of actor.skills) {
    const d = GAME_DATA.skills[sk];
    if (d.effect.type !== 'heal' || !hurt.length || !b.skillCheck(actor, sk).ok) continue;
    const t = b.allyTargets(actor, sk).find((x) => hurt.includes(x));
    if (t && tryCmd({ type: 'skill', skill: sk, target: t.id, ...(d.measure ? { measure: 'careful' as const } : {}) })) return;
  }
  if (actor.skills.includes('kelly_breach') && foes.length >= 2 && b.skillCheck(actor, 'kelly_breach').ok && tryCmd({ type: 'skill', skill: 'kelly_breach' })) return;
  const dmg = actor.skills.find((k) => {
    const d = GAME_DATA.skills[k];
    return d.target === 'enemy' && (d.effect.type === 'damage' || d.effect.power !== undefined) && b.skillCheck(actor, k).ok && b.enemyTargets(actor, k).length > 0;
  });
  if (dmg) {
    const d = GAME_DATA.skills[dmg];
    const ts = b.enemyTargets(actor, dmg);
    const t = ts.includes(weakest) ? weakest : ts[0];
    if (tryCmd({ type: 'skill', skill: dmg, target: t.id, ...(d.gauge ? { gauge: 4 } : {}), ...(d.measure ? { measure: 'careful' as const } : {}) })) return;
  }
  const at = b.enemyTargets(actor, 'attack');
  if (at.length && tryCmd({ type: 'attack', target: (at.includes(weakest) ? weakest : at[0]).id })) return;
  tryCmd({ type: 'guard' });
}

function fight(save: SaveData, encId: string, ctx: BattleContext, rng: Rng): { outcome: Outcome; wiped: boolean } {
  const { front, opts, useWaterproof } = battleSetup(save, { encounter: encId });
  ctx.waterproof = useWaterproof;
  const b = new Battle(GAME_DATA.encounters[encId], rng, GAME_DATA, front, opts);
  let guard = 0;
  while (!b.outcome && guard++ < 4000) {
    const s = b.step();
    if (s.kind === 'playerTurn') act(b, s.actor);
  }
  if (!b.outcome) throw new Error(`전투가 끝나지 않는다: ${encId}`);
  const summary: BattleSummary = {
    encounter: encId,
    outcome: b.outcome,
    lines: b.settle(),
    exp: b.outcome === 'win' || b.outcome === 'routed' ? b.expEarned() : 0,
    enemies: b.fought(),
    food: b.food,
    items: { ...b.items },
    captured: [...b.captured],
    backfires: { ...b.stats.backfires },
    summoned: [...b.summoned],
    moneyLost: b.moneyLost,
    wreck: b.stats.wreck,
    gaugeUses: { ...b.stats.gaugeUses },
    paper: { ...b.stats.paper },
    sleepless: b.stats.sleepless,
    escortLost: b.escortLost(),
  };
  const report = applyBattle(save, summary, ctx, rng);
  return { outcome: b.outcome, wiped: report.wiped };
}

function nextHop(save: SaveData, target: string): string | null {
  const start = save.journey.node;
  const prev = new Map<string, string>([[start, start]]);
  const q = [start];
  while (q.length) {
    const cur = q.shift()!;
    if (cur === target) break;
    const n = WORLD.map.nodes[cur];
    if (cur !== start && n.story && !save.journey.cleared.includes(cur)) continue;
    for (const nb of n.links) {
      if (!prev.has(nb) && nodeOpen(save, nb)) {
        prev.set(nb, cur);
        q.push(nb);
      }
    }
  }
  if (!prev.has(target)) return null;
  let cur = target;
  while (prev.get(cur) !== start) cur = prev.get(cur)!;
  return cur;
}

/** 목표까지 걸어서 몇 칸인가(이기지 않은 이야기 칸은 지나가지 않는다) */
function hopsTo(save: SaveData, target: string): number {
  const start = save.journey.node;
  const dist = new Map<string, number>([[start, 0]]);
  const q = [start];
  while (q.length) {
    const cur = q.shift()!;
    if (cur === target) return dist.get(cur)!;
    const n = WORLD.map.nodes[cur];
    if (cur !== start && n.story && !save.journey.cleared.includes(cur)) continue;
    for (const nb of n.links) {
      if (!dist.has(nb) && nodeOpen(save, nb)) {
        dist.set(nb, dist.get(cur)! + 1);
        q.push(nb);
      }
    }
  }
  return Infinity;
}

const lowHp = (save: SaveData, ratio: number) => joinedIds(save).some((id) => hpOf(save, id) < maxHpOf(save, id) * ratio);
/** 먹을 것을 줍는 곳 — 식량이 없어도 여기서 하룻밤 지내면 내일 주워 먹고 쉴 수 있다. */
const forageHere = (save: SaveData) => 'food' in (node(save.journey.node).gather ?? {});
/** 가장 가까운 먹을 것 줍는 곳(지금 갈 수 있는 곳) */
function nearestForage(save: SaveData): string | undefined {
  const start = save.journey.node;
  const seen = new Set([start]);
  const q = [start];
  while (q.length) {
    const cur = q.shift()!;
    const n = WORLD.map.nodes[cur];
    if (cur !== start && 'food' in (n.gather ?? {})) return cur;
    if (cur !== start && n.story && !save.journey.cleared.includes(cur)) continue;
    for (const nb of n.links) {
      if (!seen.has(nb) && nodeOpen(save, nb)) {
        seen.add(nb);
        q.push(nb);
      }
    }
  }
  return undefined;
}
/**
 * 제조(가방 — 한 칸 걸을 때마다 동료마다 한 번): 바르트는 시약(모자라면) 아니면 회복약, 켈리는 쇠 테(고철 — 시약 몫을 남기고) 아니면 가죽 감기,
 * 유안은 빈 계약지로 부적 종이, 린은 조가비로 예물.
 */
function craftUp(save: SaveData): void {
  const it = save.journey.items;
  const joined = joinedIds(save);
  const staff = resourceOf(save, 'kelly', 'staff');
  const reserve = joined.includes('bart') && resourceOf(save, 'bart', 'reagent') <= 7 ? 1 : 0;
  // 켈리: 지팡이가 바닥나 가면 고철부터, 아니면 가죽으로 채우고, 고철이 남으면 쇠 테
  if (staff < 40 && (it.scrap ?? 0) >= 1) craft(save, 'r_band', { bag: true });
  else if (staff <= 85 && (it.hide ?? 0) >= 1) craft(save, 'r_grip', { bag: true });
  else if (staff <= 70 && (it.scrap ?? 0) - reserve >= 1) craft(save, 'r_band', { bag: true });
  if (joined.includes('bart')) {
    if (resourceOf(save, 'bart', 'reagent') <= 7 && (it.scrap ?? 0) >= 1) craft(save, 'r_reagent', { bag: true });
    else if ((it.potion ?? 0) < 3 && (it.herb ?? 0) >= 2) craft(save, 'r_potion', { bag: true });
  }
  if (joined.includes('yuan') && resourceOf(save, 'yuan', 'paper') <= 7 && (it.contract ?? 0) >= 1) craft(save, 'r_paper', { bag: true });
  if (joined.includes('rin') && resourceOf(save, 'rin', 'offering') <= 9 && (it.shell ?? 0) >= 1) craft(save, 'r_offering', { bag: true });
}

/** 지팡이 손질에 쓸 가죽은 이만큼 남기고 판다 */
const KEEP_HIDE = 4;

function maintain(save: SaveData, rng: Rng): void {
  const j = save.journey;
  const here = node(j.node);
  if (here.gather && j.gathered[j.node] !== j.day) gather(save, rng);
  craftUp(save);
  if (here.type === 'town' && here.town) {
    const t = here.town;
    // 팔 것(가죽·엄니·사람 적이 남긴 물건)은 시장에 판다 — 전투로는 돈을 주지 않는다. 고철·약초·조가비와 가죽 몇 장은 제조에 남긴다.
    for (const [id, n] of Object.entries(j.items)) {
      const keep = id === 'hide' ? KEEP_HIDE : 0;
      if (n > keep && GAME_DATA.items[id]?.kind === 'material' && !['herb', 'scrap', 'shell'].includes(id)) for (let k = keep; k < n; k++) sell(save, id, t);
    }
    // 보리 마을(할름): 탈곡은 하루 한 번(살살 둘 · 방아 하나로 친다), 보리가 모자라면 하루 밭일.
    if (barleyTown(t)) {
      if (flailCheck(save).ok) flail(save, ['soft', 'meal', 'soft']);
      if (j.barley < 8) work(save, t, rng);
      while (joinedIds(save).includes('yuan') && resourceOf(save, 'yuan', 'paper') < 6 && j.barley > 12 && buy(save, 'paper', t).ok);
    }
    if (resourceOf(save, 'kelly', 'staff') < 50 && canPay(save, t, barleyTown(t) ? 10 : 40)) repairStaff(save, t);
    // 로엔 북부: 남은 보리는 곡물청 창고에 판다. 장터에서 돈이 모자라면 하루 좌판을 편다(켈리 · 오벨 · 유안).
    if (WORLD.towns[t].facilities.includes('granary') && j.barley > 0) sellBarley(save, t);
    if (j.money < 60 && stallCheck(save, t).ok) stall(save, t, ['kelly', 'obel', 'yuan'], rng);
    if (node(j.node).town !== t) return;
    while (j.food < 10 && buy(save, 'food', t).ok);
    // 시약은 싸다(3돈) — 바르트가 있으면 다섯까지 채운다. 유안의 부적 종이도 여섯까지.
    while (joinedIds(save).includes('bart') && resourceOf(save, 'bart', 'reagent') < 5 && j.money >= 20 && buy(save, 'reagent', t).ok);
    while (joinedIds(save).includes('yuan') && resourceOf(save, 'yuan', 'paper') < 6 && j.money >= 30 && !barleyTown(t) && buy(save, 'paper', t).ok);
    while ((j.items.potion ?? 0) < 2 && j.money > 60 && buy(save, 'potion', t).ok);
    if (lowHp(save, 0.7) || joinedIds(save).some((id) => save.members[id].fatigue > 0)) rest(save, t, rng);
    // 굶은 채 자면 낫지 않는다 — 먹을 것이 없으면 줍는 곳에서만 하룻밤 지낸다(내일 주워 먹는다).
  } else if (lowHp(save, 0.45) && (campHealRate(save) > 0 || forageHere(save))) camp(save, rng);
}

interface Stat {
  steps: number;
  starving: number;
  wild: number;
  wildLost: number;
  storyLost: number;
  days: number;
  kellyLv: number;
  foodLow: number;
  /** 산안개에서 길을 잃은 번 */
  lost?: number;
}

function play(seed: number): { stats: Record<number, Stat>; reached: number; error?: string } {
  const rng = mulberry32(seed);
  const save = newSave();
  const stats: Record<number, Stat> = {};
  const st = () => (stats[save.journey.chapter] ??= { steps: 0, starving: 0, wild: 0, wildLost: 0, storyLost: 0, days: save.journey.day, kellyLv: save.members.kelly.level, foodLow: 99 });
  let guard = 0;
  try {
    for (const target of ROUTE) {
      for (;;) {
        if (guard++ > 4000) throw new Error(`막힘: ${target} (${save.journey.node})`);
        const j = save.journey;
        st();
        kitUp(save);
        // 곡식 자루(19장): 지도가 묻는다 — 돌려준다
        if (sacksPending(save)) chooseSacks(save, true);
        // 이긴 이야기 칸에서 옮겨졌으면(장터 — 감고에게 쫓겨남) 다음 목표로
        if (j.node !== target && node(target).story && j.cleared.includes(target)) break;
        if (j.node === target) {
          const n = node(target);
          if (n.story && !j.cleared.includes(target)) {
            beforeEffects(save, target);
            if (BOT.hire && hireAt(target)) hire(save, target);
            // 구덩이: 들보 받치기 — 받치기(세 번째)를 한 번 놓친다고 친다.
            if (n.beam && !beamDone(save, target)) beam(save, target, [true, true, false]);
            const r = fight(save, n.story, { mode: 'journey', story: target, node: target }, rng);
            if (r.outcome !== 'win' && r.outcome !== 'routed') {
              st().storyLost++;
              if (r.outcome === 'failed') camp(save, rng);
            }
            continue;
          }
          // 접경의 몫: 니카의 몫은 린이 진다(원작대로).
          if (n.task === 'share' && !shareDone(save)) doShare(save, 'rin');
          // 지도가 열릴 때처럼: 이야기가 일행을 옮긴다(여울 건너편 → 실베인 마을)
          storyTravel(save, rng);
          break;
        }
        maintain(save, rng);
        // 굶은 채 자면 낫지 않는다: 다쳤는데 여관에 못 가면 먹을 것을 줍는 곳에서 주워 먹고 쉰다.
        const herePlace = node(j.node);
        const innOk = herePlace.type === 'town' && herePlace.town && canPay(save, herePlace.town, WORLD.towns[herePlace.town].innPrice);
        let forage: string | undefined;
        if (lowHp(save, 0.7) && !innOk) {
          if (forageHere(save) && j.food <= ECONOMY.gatherFoodMax) {
            camp(save, rng);
            continue;
          }
          if (!j.food) forage = nearestForage(save);
        }
        // 식량이 떨어져 가면 가까운 마을로 가서 산다(마을이 열린 뒤).
        const towns = Object.entries(WORLD.map.nodes)
          .filter(([id, n]) => n.type === 'town' && nodeOpen(save, id))
          .map(([id]) => id);
        const afford = (t: string) => canPay(save, node(t).town, barleyTown(node(t).town) ? 4 : 30);
        // 목표가 식량으로 닿을 거리면 되돌아가지 않는다(채집으로 식량이 오르내리며 오가는 것을 막는다)
        const resupply = j.food < 4 && node(j.node).type !== 'town' && hopsTo(save, target) > j.food ? towns.find((t) => afford(t) && nextHop(save, t)) : undefined;
        // 굽이의 밤 앞: 용병을 살 보리(40되)가 모자라면 할름에서 밭일을 더 한다.
        const h = hireAt(target);
        if (BOT.hire && h && !j.hired.includes(h.id) && j.barley < h.barley + 6 && barleyTown(herePlace.town)) {
          work(save, herePlace.town!, rng);
          continue;
        }
        const goal = resupply ?? forage ?? target;
        const hop = nextHop(save, goal);
        if (!hop) throw new Error(`길이 없다: ${j.node} → ${target} (${j.chapter}장)`);
        // 이야기 전투 앞에서는 몸을 추스르고 들어간다. 다쳤으면 여관(돈이 없으면 야영). 지팡이·시약은 야영으로 차지 않는다(제조).
        const hopNode = node(hop);
        if (hop === target && hopNode.story && !j.cleared.includes(hop) && lowHp(save, 0.7)) {
          const here = node(j.node);
          const inn = here.type === 'town' && here.town && canPay(save, here.town, WORLD.towns[here.town].innPrice) ? here.town : undefined;
          if (inn && lowHp(save, 0.7)) {
            rest(save, inn, rng);
            continue;
          }
          // 먹을 것이 없으면 자도 낫지 않으니 줍는 곳이 아니면 그대로 나선다.
          if (!inn && (campHealRate(save) > 0 || forageHere(save))) {
            camp(save, rng);
            continue;
          }
        }
        if (!stepsLeft(save).normal) {
          const here = node(j.node);
          if (here.type === 'town' && here.town && canPay(save, here.town, WORLD.towns[here.town].innPrice)) rest(save, here.town, rng);
          else camp(save, rng);
          continue;
        }
        const r = moveTo(save, hop, rng);
        if (!r.ok) throw new Error(`못 간다: ${j.node} → ${hop}: ${r.reason}`);
        const s = st();
        if (!r.local) s.steps++;
        // 산안개: 길을 잃고 떠난 칸으로 돌아왔다
        if (r.lost) {
          s.lost = (s.lost ?? 0) + 1;
          continue;
        }
        if (isStarving(save)) s.starving++;
        s.foodLow = Math.min(s.foodLow, save.journey.food);
        arriveEffects(save, hop);
        const a = r.arrival!;
        if (a.kind === 'wild') {
          s.wild++;
          const f = fight(save, a.encounter, { mode: 'journey', ambush: a.ambush, node: hop }, rng);
          if (f.outcome !== 'win') s.wildLost++;
        }
      }
    }
  } catch (e) {
    return { stats, reached: save.journey.chapter, error: (e as Error).message };
  }
  for (const [c, s] of Object.entries(stats)) s.days = (stats[Number(c) + 1]?.days ?? save.journey.day) - s.days;
  return { stats, reached: save.journey.chapter };
}

describe('처음부터 끝까지', () => {
  it('바르트를 만나기 전: 켈리 혼자(Lv2, HP 가득)는 「폭파」 없이 공격만 해도 마른 개울의 들개 둘을 대체로 이기고, 떠돌이 들개 하나는 HP 절반도 안 들여 이긴다', () => {
    const solo = (encId: string, nodeId: string, seed: number) => {
      const save = newSave();
      save.members.kelly.level = 2;
      save.members.kelly.exp = GAME_DATA.levels.expTable[1];
      save.journey.node = nodeId;
      const { front, opts } = battleSetup(save, { encounter: encId });
      const b = new Battle(GAME_DATA.encounters[encId], mulberry32(seed), GAME_DATA, front, opts);
      while (!b.outcome) {
        const s = b.step();
        if (s.kind !== 'playerTurn') continue;
        const foes = b.enemyTargets(s.actor, 'attack');
        b.submit({ type: 'attack', target: foes.reduce((a, c) => (c.hp < a.hp ? c : a)).id });
      }
      const k = b.byId('kelly');
      return { win: b.outcome === 'win', spent: 1 - Math.max(0, k.hp) / k.maxHp };
    };
    const seeds = Array.from({ length: 100 }, (_, i) => i + 1);
    const creek = seeds.map((s) => solo('c1_hunger', 'dry_creek', s));
    expect(creek.filter((r) => r.win).length).toBeGreaterThanOrEqual(70);
    const dog = seeds.map((s) => solo('w_dog1', 'corridor_edge', s));
    expect(dog.every((r) => r.win)).toBe(true);
    expect(dog.reduce((s, r) => s + r.spent, 0) / dog.length).toBeLessThan(0.5);
  });
  it('이야기를 따라가면 프롤로그부터 에필로그까지 막힘 없이 가고, 타르실까지(3장 전) 거의 굶주리지 않는다', () => {
    for (const seed of [1, 2, 3, 4, 5]) {
      const r = play(seed);
      expect(r.error, `#${seed}`).toBeUndefined();
      expect(r.reached, `#${seed}`).toBe(endChapter());
      const early = [0, 1, 2].reduce((s, c) => s + (r.stats[c]?.starving ?? 0), 0);
      const earlySteps = [0, 1, 2].reduce((s, c) => s + (r.stats[c]?.steps ?? 0), 0);
      expect(early, `#${seed} 초반 굶주린 걸음 ${early}/${earlySteps}`).toBeLessThanOrEqual(3);
      const earlyLosses = [0, 1, 2].reduce((s, c) => s + (r.stats[c]?.storyLost ?? 0) + (r.stats[c]?.wildLost ?? 0), 0);
      expect(earlyLosses, `#${seed} 초반 패배`).toBeLessThanOrEqual(2);
      // 바르트를 만나기 전(프롤로그·1장, 켈리 혼자)에는 한 번도 지지 않는다.
      const soloLosses = [0, 1].reduce((s, c) => s + (r.stats[c]?.storyLost ?? 0) + (r.stats[c]?.wildLost ?? 0), 0);
      expect(soloLosses, `#${seed} 바르트 전 패배`).toBe(0);
      // 전투로 돈을 벌지 않고 의뢰도 안 해도 최종장에서 굶주림 악순환에 빠지지 않는다(숲 야영지·늑대 능선 채집).
      // 굶은 채 자면 낫지 않으므로(§14.17) 먹을 것을 주우러 굶은 채 걷는 걸음이 늘었다 — 대신 지는 횟수로 악순환을 막는다.
      expect(r.stats[6]?.starving ?? 0, `#${seed} 6장 굶은 걸음`).toBeLessThanOrEqual(16);
      expect((r.stats[6]?.storyLost ?? 0) + (r.stats[6]?.wildLost ?? 0), `#${seed} 6장 패배`).toBeLessThanOrEqual(6);
      // 7·8장(실베인): 여울 건너편의 마른 생선·나루터와 접경의 채집·몫의 죽으로 버틴다.
      expect((r.stats[7]?.starving ?? 0) + (r.stats[8]?.starving ?? 0), `#${seed} 7·8장 굶은 걸음`).toBeLessThanOrEqual(8);
    }
  });
});
