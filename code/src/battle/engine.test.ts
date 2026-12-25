import { describe, expect, it } from 'vitest';
import { Battle, encounterOutlook, enemyExp, enemyStatsAt, expFactor, expFromEnemies } from './engine';
import { GAME_DATA } from './data';
import { learnedSkills, slotsAt } from './growth';
import { mulberry32 } from './rng';
import type { BattleEvent, Command, EncounterDef } from './types';
import { WORLD } from '../game/world';
import manifest from '../../../img/manifest.json';

const fixed = (v: number) => () => v;

function encounter(enemies: string[], party: string[]): EncounterDef {
  return { name: '시험', desc: '', bg: '', enemies, party };
}

/** 플레이어 차례가 올 때까지 진행하고, 그동안의 이벤트를 모은다. */
function untilPlayer(b: Battle, sink: BattleEvent[] = []): BattleEvent[] {
  for (let guard = 0; guard < 200; guard++) {
    const s = b.step();
    if (s.kind === 'playerTurn' || s.kind === 'end') return sink;
    sink.push(...s.events);
  }
  throw new Error('진행이 멈췄다');
}

function act(b: Battle, cmd: Command, sink: BattleEvent[] = []): BattleEvent[] {
  untilPlayer(b, sink);
  sink.push(...b.submit(cmd));
  return sink;
}

/** 다른 동료는 방어만 하며 이 동료의 차례까지 진행하고, 그동안의 이벤트를 돌려준다. */
function turnOf(b: Battle, id: string): BattleEvent[] {
  const sink: BattleEvent[] = [];
  for (let guard = 0; guard < 200; guard++) {
    const s = b.step();
    if (s.kind === 'end') throw new Error('전투가 끝났다');
    if (s.kind === 'events') {
      sink.push(...s.events);
      continue;
    }
    if (s.actor.id === id) return sink;
    sink.push(...b.submit({ type: 'guard' }));
  }
  throw new Error('차례가 오지 않는다');
}

const lv = (id: string, level: number, equipped: string[]) => ({ id, level, equipped });

describe('켈리의 눈금', () => {
  it('1~3 눈금은 「배운 적 없음」으로 막힌다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5));
    expect(b.gaugeCheck(3)).toEqual({ ok: false, reason: '배운 적 없음' });
    expect(b.gaugeCheck(4).ok).toBe(true);
    untilPlayer(b);
    expect(() => b.submit({ type: 'skill', skill: 'kelly_strength', gauge: 2, target: 'e0' })).toThrow('배운 적 없음');
  });
});

describe('버팀과 무너짐, 청구서', () => {
  it('속도 강화로 버팀을 다 깎으면 무너져 다음 라운드를 쉬고, 그 뒤 회복한다. 청구서는 2라운드 뒤 도착한다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5));
    const r1 = act(b, { type: 'skill', skill: 'kelly_speed', gauge: 4, target: 'e0' });
    expect(r1).toContainEqual({ t: 'broken', who: 'e0' });
    expect(r1).toContainEqual({ t: 'billIssue', who: 'kelly', status: 'breathless', inRounds: 2 });
    expect(b.byId('kelly').resources.staff).toBe(90);

    const r2 = act(b, { type: 'guard' });
    const rest: BattleEvent[] = [];
    untilPlayer(b, rest);
    const round2 = [...r2, ...rest];
    expect(round2).toContainEqual({ t: 'skip', who: 'e0', reason: 'broken' });
    expect(round2).toContainEqual({ t: 'breakRestore', who: 'e0' });
    expect(round2).toContainEqual({ t: 'billArrive', who: 'kelly', status: 'breathless' });
    expect(b.round).toBe(3);
    expect(b.byId('e0').breakPts).toBe(GAME_DATA.enemies.wild_dog.break);
  });

  it('도착하지 않은 청구서는 전투가 끝날 때 피로로 정산된다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5));
    act(b, { type: 'skill', skill: 'kelly_speed', gauge: 4, target: 'e0' });
    act(b, { type: 'attack', target: 'e0' });
    expect(b.outcome).toBe('win');
    const kelly = b.settle().find((l) => l.id === 'kelly');
    expect(kelly?.unsettled).toEqual(['breathless']);
    expect(kelly?.fatigue).toBe(1);
  });
});

describe('상성', () => {
  it('바르트는 쇠틀에 ▲(버팀을 깎는다), 짐승에 ▼(피해 70%)', () => {
    const b = new Battle(encounter(['crossbow_cart', 'wild_dog'], ['bart']), fixed(0.5));
    const vsIron = act(b, { type: 'attack', target: 'e0' });
    const hitIron = vsIron.find((e) => e.t === 'damage' && e.who === 'e0');
    expect(hitIron).toMatchObject({ aff: 'strong', breakPts: GAME_DATA.enemies.crossbow_cart.break - 1 });

    const vsBeast = act(b, { type: 'attack', target: 'e1' });
    const hitBeast = vsBeast.find((e) => e.t === 'damage' && e.who === 'e1');
    expect(hitBeast).toMatchObject({ aff: 'weak', breakPts: GAME_DATA.enemies.wild_dog.break });
  });
});

describe('바르트의 계량', () => {
  it('「달아서」는 라운드 끝으로 미뤄지고 값이 없다', () => {
    const b = new Battle(encounter(['crossbow_cart'], ['bart']), fixed(0.5));
    untilPlayer(b);
    const now = b.submit({ type: 'skill', skill: 'bart_corrode', measure: 'careful', target: 'e0' });
    expect(now).toEqual([{ t: 'deferred', who: 'bart', name: '관절 녹이기' }]);

    const later = untilPlayer(b);
    const order = later.map((e) => e.t);
    expect(order.indexOf('measure')).toBeLessThan(order.indexOf('round'));
    expect(later).toContainEqual({ t: 'measure', who: 'bart', result: 'careful', mult: 1 });
    expect(b.byId('bart').lumps).toBe(0);
  });

  it('「급히」가 정확하면 「달아서」보다 세게 들어간다', () => {
    const damageOn = (measure: 'careful' | 'hasty') => {
      const b = new Battle(encounter(['crossbow_cart'], ['bart']), fixed(0.5));
      const ev = act(b, { type: 'skill', skill: 'bart_corrode', measure, target: 'e0' });
      untilPlayer(b, ev);
      const hit = ev.find((e) => e.t === 'damage' && e.who === 'e0');
      return hit && hit.t === 'damage' ? hit.amount : 0;
    };
    expect(damageOn('hasty')).toBeGreaterThan(damageOn('careful'));
  });

  it('「급히」에서 저울이 기울면 위력이 떨어지고, 혹이 붙고 HP가 깎인다', () => {
    const b = new Battle(encounter(['crossbow_cart'], ['bart']), fixed(0.75));
    const hpBefore = b.byId('bart').hp;
    const ev = act(b, { type: 'skill', skill: 'bart_corrode', measure: 'hasty', target: 'e0' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'measure', who: 'bart', result: 'surplus', mult: 0.7 }));
    expect(b.byId('bart').lumps).toBe(1);
    expect(b.byId('bart').hp).toBeLessThan(hpBefore);
  });

  it('혹 하나에 속도 -1, 최대 -5. 전투 전부터 있던 혹과 이번에 붙은 혹을 따로 정산한다', () => {
    const withLumps = (lumps: number) =>
      new Battle(encounter(['crossbow_cart'], ['bart']), fixed(0.75), GAME_DATA, [
        { id: 'bart', level: 1, equipped: ['bart_corrode'], lumps },
      ]);
    const base = GAME_DATA.characters.bart.spd;
    const b = withLumps(2);
    expect(b.effStat(b.byId('bart'), 'spd')).toBe(base - 2);
    const heavy = withLumps(9);
    expect(heavy.effStat(heavy.byId('bart'), 'spd')).toBe(base - 5);

    act(b, { type: 'skill', skill: 'bart_corrode', measure: 'hasty', target: 'e0' });
    expect(b.effStat(b.byId('bart'), 'spd')).toBe(base - 3);
    expect(b.settle()[0]).toMatchObject({ lumps: 3, lumpsGained: 1 });
  });
});

describe('변성 보급', () => {
  it('자기 자신이나 채울 것이 없는 동료에게는 쓸 수 없고, 값도 치르지 않는다', () => {
    const solo = new Battle(encounter(['wild_dog'], ['bart']), fixed(0.5), GAME_DATA, [
      { id: 'bart', level: 4, equipped: ['bart_patch'] },
    ]);
    expect(solo.skillCheck(solo.byId('bart'), 'bart_patch').ok).toBe(false);

    const b = new Battle(encounter(['crossbow_cart'], ['kelly', 'bart']), fixed(0.5), GAME_DATA, [
      { id: 'kelly', level: 1, equipped: ['kelly_speed'] },
      { id: 'bart', level: 4, equipped: ['bart_patch'] },
    ]);
    turnOf(b, 'bart');
    const bart = b.byId('bart');
    expect(b.skillCheck(bart, 'bart_patch').ok).toBe(false);

    const kellyC = b.byId('kelly');
    kellyC.resources.staff = 0;
    kellyC.cracked = true;
    expect(b.allyTargets(bart, 'bart_patch').map((c) => c.id)).toEqual(['kelly']);
    expect(() => b.submit({ type: 'skill', skill: 'bart_patch', target: 'bart' })).toThrow('쓸 수 없다');
    expect(bart.resources.reagent).toBe(GAME_DATA.characters.bart.resources.reagent);

    const ev = b.submit({ type: 'skill', skill: 'bart_patch', target: 'kelly' });
    expect(ev).toContainEqual({
      t: 'resupply',
      who: 'bart',
      target: 'kelly',
      gains: [{ resource: 'staff', amount: 30, left: 30 }],
      lumps: 1,
    });
    expect(kellyC.cracked).toBe(false);
    expect(bart.resources.reagent).toBe(GAME_DATA.characters.bart.resources.reagent - 2);
  });
});

describe('켈리의 새 술법', () => {
  const kelly = (level: number, equipped: string[]) => [{ id: 'kelly', level, equipped }];

  it('순간 결계가 엉뚱한 자리에 서면 그 적이 갇혀 차례를 건너뛴다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.3), GAME_DATA, kelly(4, ['kelly_barrier']));
    const ev = act(b, { type: 'skill', skill: 'kelly_barrier', target: 'kelly' });
    expect(ev).toContainEqual({ t: 'misplace', who: 'kelly', target: 'e0' });
    expect(b.byId('e0').breakPts).toBe(GAME_DATA.enemies.wild_dog.break - 1);
    expect(untilPlayer(b)).toContainEqual({ t: 'skip', who: 'e0', reason: 'status', status: 'bound' });
  });

  it('통각 차단 중에는 HP 1에서 버티며 넘친 피해를 쌓고, 끝나면 그 절반이 한꺼번에 와서 쓰러질 수 있다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, kelly(6, ['kelly_painblock']));
    act(b, { type: 'skill', skill: 'kelly_painblock', gauge: 4 });
    b.byId('kelly').hp = 3;
    const later = act(b, { type: 'guard' });
    untilPlayer(b, later);

    const endures = later.flatMap((e) => (e.t === 'endure' ? [e] : []));
    expect(endures.length).toBeGreaterThan(0);
    const debt = endures.reduce((sum, e) => sum + e.stored, 0);
    const maxHp = b.byId('kelly').maxHp;
    expect(later).toContainEqual({ t: 'billArrive', who: 'kelly', status: 'aftershock' });
    expect(later).toContainEqual({
      t: 'billHurt',
      who: 'kelly',
      amount: Math.max(Math.round(maxHp * 0.1), Math.round(debt * 0.5)),
      hp: 0,
      debt,
    });
    expect(later).toContainEqual({ t: 'ko', who: 'kelly' });
    expect(b.outcome).toBe('lose');
  });

  it('통각 차단 중에는 HP가 넉넉해도 맞을 때마다 HP 1만 줄고, 받은 피해는 고스란히 미룬 아픔이 되어 끝날 때 절반이 온다', () => {
    const b = new Battle(encounter(['wild_dog', 'wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, kelly(6, ['kelly_painblock']));
    act(b, { type: 'skill', skill: 'kelly_painblock', gauge: 4 });
    const k = b.byId('kelly');
    const start = k.hp;
    const ev: BattleEvent[] = [];
    for (let i = 0; i < 3 && !ev.some((e) => e.t === 'billArrive'); i++) act(b, { type: 'guard' }, ev);
    const arrive = ev.findIndex((e) => e.t === 'billArrive');
    expect(arrive).toBeGreaterThan(0);
    const before = ev.slice(0, arrive);
    const hits = before.flatMap((e) => (e.t === 'damage' && e.who === 'kelly' ? [e.amount] : []));
    expect(hits.length).toBeGreaterThan(0);
    const endures = before.flatMap((e) => (e.t === 'endure' ? [e] : []));
    expect(endures.map((e) => e.stored)).toEqual(hits);
    expect(endures.every((e) => e.taken === 1)).toBe(true);
    const debt = hits.reduce((s, n) => s + n, 0);
    const pain = Math.max(Math.round(k.maxHp * 0.1), Math.round(debt * 0.5));
    expect(ev).toContainEqual({ t: 'billHurt', who: 'kelly', amount: pain, hp: start - hits.length - pain, debt });
  });

  it('폭발은 조준이 안 되어 동료에게 갈 수도 있다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.75), GAME_DATA, kelly(8, ['kelly_blast']));
    const ev = act(b, { type: 'skill', skill: 'kelly_blast' });
    expect(ev).toContainEqual({ t: 'scatter', who: 'kelly', outcome: 'ally', target: 'kelly' });
  });

  it('레벨이 오르면 능력치가 오른 채로 전투에 나간다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, kelly(5, ['kelly_speed']));
    expect(b.byId('kelly').maxHp).toBe(GAME_DATA.characters.kelly.hp + 4 * GAME_DATA.characters.kelly.growth.hp);
    expect(b.byId('kelly').skills).toEqual(['kelly_speed']);
  });
});

describe('도주', () => {
  it('확률에 못 미치면 실패하고 차례만 쓴다. 실패할수록 다음 확률이 오른다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.6));
    const before = b.fleeChance();
    const ev = act(b, { type: 'flee' });
    expect(ev).toContainEqual({ t: 'flee', who: 'kelly', ok: false, chance: before });
    expect(b.outcome).toBeNull();
    expect(b.fleeChance()).toBeGreaterThan(before);
  });

  it('확률 안에 들면 도망친다', () => {
    const b = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.1));
    act(b, { type: 'flee' });
    expect(b.outcome).toBe('fled');
  });

  it('이야기 전투에서는 도주할 수 없다', () => {
    const b = new Battle({ ...encounter(['wild_dog'], ['kelly']), noEscape: true }, fixed(0.1));
    expect(b.fleeCheck().ok).toBe(false);
    untilPlayer(b);
    expect(() => b.submit({ type: 'flee' })).toThrow('도주할 수 없다');
  });
});

describe('교대와 나눠 지기', () => {
  it('교대: 나간 동료는 청구서를 들고 대기석으로 가고(거기서도 도착한다), 들어온 동료는 다음 라운드부터 움직인다', () => {
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [lv('kelly', 1, ['kelly_speed'])], {
      bench: [lv('bart', 1, ['bart_salve'])],
    });
    act(b, { type: 'skill', skill: 'kelly_speed', gauge: 4, target: 'e0' });
    const r2 = act(b, { type: 'swap', out: 'kelly', in: 'bart' });
    expect(r2).toContainEqual({ t: 'swap', out: 'kelly', in: 'bart', slot: 0 });
    expect(b.party.map((c) => c.id)).toEqual(['bart']);
    expect(b.bench.map((c) => c.id)).toEqual(['kelly']);

    const later = untilPlayer(b);
    expect(b.pendingActor?.id).toBe('bart');
    expect(b.round).toBe(3);
    expect(later).toContainEqual({ t: 'billArrive', who: 'kelly', status: 'breathless' });
  });

  it('나눠 지기: 기간형은 둘 다 절반(올림). 행동을 쓰지 않고 라운드에 한 번. 다친 동료는 거절한다', () => {
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [
      lv('kelly', 1, ['kelly_speed']),
      lv('bart', 1, ['bart_salve']),
    ]);
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_speed', gauge: 6, target: 'e0' });
    turnOf(b, 'kelly');
    const kelly = b.byId('kelly');
    const bart = b.byId('bart');
    const uid = kelly.bills[0].uid;

    bart.hp = 10;
    expect(b.shareBill(uid, 'bart')).toEqual([
      { t: 'share', from: 'kelly', to: 'bart', status: 'breathless', ok: false, reason: expect.stringContaining('안 돼요') },
    ]);
    bart.hp = 100;
    expect(b.shareBill(uid, 'bart')[0]).toMatchObject({ ok: true });
    expect(kelly.bills[0]).toMatchObject({ status: 'breathless', rounds: 2, shared: true });
    expect(bart.bills[0]).toMatchObject({ status: 'breathless', rounds: 2, arriveRound: kelly.bills[0].arriveRound });
    expect(b.shareCheck(kelly).ok).toBe(false);
    expect(b.pendingActor?.id).toBe('kelly');
  });
});

describe('동료 넷의 술법', () => {
  it('회유: 우두머리가 돌아가면 무리 전체가 따라간다. 경험치는 6할, 침식 +10', () => {
    const b = new Battle(encounter(['wolf', 'wolf_leader', 'wolf'], []), fixed(0.01), GAME_DATA, [lv('gosh', 1, ['gosh_pacify'])]);
    turnOf(b, 'gosh');
    expect(b.pacifyChance(b.byId('e1'))).toBeCloseTo(0.2);
    const ev = b.submit({ type: 'skill', skill: 'gosh_pacify', target: 'e1' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'pacify', target: 'e1', ok: true }));
    expect(ev.filter((e) => e.t === 'leave')).toHaveLength(3);
    expect(b.outcome).toBe('win');
    const { wolf, wolf_leader } = GAME_DATA.enemies;
    // 고슈 Lv1 → 늑대 Lv1, 우두머리 Lv2(우두머리 +1)
    expect(b.expEarned()).toBe(Math.round(enemyExp(wolf, 1) * 0.6) * 2 + Math.round(enemyExp(wolf_leader, 2) * 0.6));
    expect(b.byId('gosh').erosion).toBe(10);
  });

  it('니카의 저주: 적 전체를 넘어뜨리고(무장▲ 버팀 -1), 되돌아오면 니카도 넘어진다', () => {
    const b = new Battle(encounter(['ruin_bandit', 'ruin_bandit'], []), fixed(0.1), GAME_DATA, [lv('nika', 1, ['nika_trip'])]);
    turnOf(b, 'nika');
    const ev = b.submit({ type: 'skill', skill: 'nika_trip' });
    expect(ev.filter((e) => e.t === 'statusOn' && e.status === 'tripped' && e.who !== 'nika')).toHaveLength(2);
    expect(ev).toContainEqual({ t: 'backfire', who: 'nika', status: 'tripped' });
    expect(b.byId('e0').breakPts).toBe(GAME_DATA.enemies.ruin_bandit.break - 1);
  });

  it('오벨의 요괴: 같은 요괴는 한 번, 정기 요괴(굴림·뚝새·쇠먹이·종이좀)끼리는 하나, 서기·눈은 따로 부른다. 지난 전투에 부른 요괴는 못 부른다', () => {
    const b = new Battle(encounter(['wisp', 'wisp'], []), fixed(0.5), GAME_DATA, [lv('obel', 9, ['obel_seogi', 'obel_eye', 'obel_gulim', 'obel_ttuksae'])], {
      lastSummons: ['eye'],
    });
    turnOf(b, 'obel');
    const obel = b.byId('obel');
    expect(b.skillCheck(obel, 'obel_eye').reason).toContain('연달아');
    b.submit({ type: 'skill', skill: 'obel_seogi', target: 'e0' });
    expect(b.byId('e0').statuses).toContainEqual(expect.objectContaining({ id: 'grabbed', value: 2 }));
    turnOf(b, 'obel');
    expect(b.skillCheck(obel, 'obel_seogi').reason).toContain('이미 부른');
    expect(b.skillCheck(obel, 'obel_gulim').ok).toBe(true);
    b.submit({ type: 'skill', skill: 'obel_gulim' });
    expect(b.skillCheck(obel, 'obel_ttuksae').reason).toContain('정기');
    expect(b.summoned).toEqual(['seogi', 'gulim']);
  });

  it('근거를 제시하십시오: 사람 적만 — 2R 기술 봉인·준비 끊기·공격 -30%, 오벨은 다음 라운드까지 요괴를 못 부른다', () => {
    const beasts = new Battle(encounter(['wild_dog'], []), fixed(0.5), GAME_DATA, [lv('obel', 1, ['obel_clause'])]);
    turnOf(beasts, 'obel');
    expect(beasts.skillCheck(beasts.byId('obel'), 'obel_clause').reason).toContain('사람');

    const b = new Battle(encounter(['zaflan_crossbow', 'wild_dog'], []), fixed(0.5), GAME_DATA, [lv('obel', 1, ['obel_clause', 'obel_seogi'])]);
    turnOf(b, 'obel');
    const obel = b.byId('obel');
    expect(b.enemyTargets(obel, 'obel_clause').map((c) => c.id)).toEqual(['e0']);
    const before = b.effStat(b.byId('e0'), 'atk');
    b.submit({ type: 'skill', skill: 'obel_clause', target: 'e0' });
    expect(b.byId('e0').statuses).toContainEqual(expect.objectContaining({ id: 'cited', rounds: 2 }));
    expect(b.effStat(b.byId('e0'), 'atk')).toBeLessThan(before);
    expect(b.skillCheck(obel, 'obel_seogi').reason).toContain('목이 쉬었다');
  });

  it('굴림: 동료가 모두 엎드리고, 다음 라운드 시작에 적 전체를 친다', () => {
    const b = new Battle(encounter(['wild_dog', 'wild_dog'], []), fixed(0.5), GAME_DATA, [
      lv('obel', 6, ['obel_gulim']),
      lv('kelly', 1, ['kelly_speed']),
    ]);
    turnOf(b, 'obel');
    const ev = b.submit({ type: 'skill', skill: 'obel_gulim' });
    expect(ev.flatMap((e) => (e.t === 'statusOn' && e.status === 'prone' ? [e.who] : []))).toEqual(['obel', 'kelly']);
    const later = untilPlayer(b);
    expect(later).toContainEqual({ t: 'skip', who: 'kelly', reason: 'status', status: 'prone' });
    expect(later).toContainEqual({ t: 'strike', who: 'obel', label: '굴림이 바위를 굴린다' });
    expect(later.filter((e) => e.t === 'damage' && e.from === 'obel')).toHaveLength(2);
  });

  it('뚝새: 행동하는 적(술사는 두 배)과 술법을 쓰는 동료를 쫀다. 켈리는 원래 조용하다', () => {
    const b = new Battle(encounter(['battle_mage'], []), fixed(0.5), GAME_DATA, [
      lv('kelly', 2, ['kelly_harden']),
      lv('obel', 8, ['obel_ttuksae']),
      lv('nika', 1, ['nika_stumble']),
    ]);
    turnOf(b, 'obel');
    b.submit({ type: 'skill', skill: 'obel_ttuksae' });
    const k = [...turnOf(b, 'kelly'), ...b.submit({ type: 'skill', skill: 'kelly_harden', gauge: 4 })];
    expect(k.some((e) => e.t === 'peck' && e.who === 'kelly')).toBe(false);
    expect(turnOf(b, 'nika')).toContainEqual(expect.objectContaining({ t: 'peck', who: 'e0' }));
    expect(b.submit({ type: 'skill', skill: 'nika_stumble', target: 'e0' })).toContainEqual(
      expect.objectContaining({ t: 'peck', who: 'nika' }),
    );
  });

  it('린: 사람을 겨누지 않고, 전장에 없는 원소는 빌릴 수 없다. 김·안개는 술사의 버팀만 -2', () => {
    const enemies = ['ruin_bandit', 'battle_mage'];
    const wet = new Battle({ ...encounter(enemies, []), elements: ['water'] }, fixed(0.5), GAME_DATA, [lv('rin', 1, ['rin_divert', 'rin_mist'])]);
    turnOf(wet, 'rin');
    const rin = wet.byId('rin');
    expect(wet.attackCheck(rin).ok).toBe(false);
    expect(wet.skillCheck(rin, 'rin_mist').reason).toContain('불');
    expect(wet.skillCheck(rin, 'rin_divert').ok).toBe(true);

    const steam = new Battle({ ...encounter(enemies, []), elements: ['water', 'fire'] }, fixed(0.5), GAME_DATA, [
      lv('rin', 1, ['rin_mist']),
    ]);
    turnOf(steam, 'rin');
    const ev = steam.submit({ type: 'skill', skill: 'rin_mist' });
    expect(ev.filter((e) => e.t === 'chip')).toEqual([{ t: 'chip', who: 'e1', breakPts: GAME_DATA.enemies.battle_mage.break - 2 }]);
  });

  it('고슈: 침식이 100이 되면 야성 — 다음 차례는 조작할 수 없다. 80 이상이면 늑대가 1R 늦게 풀린다', () => {
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [
      { ...lv('gosh', 1, ['gosh_wolf']), erosion: 80 },
    ]);
    turnOf(b, 'gosh');
    const ev = b.submit({ type: 'skill', skill: 'gosh_wolf' });
    expect(ev).toContainEqual({ t: 'feral', who: 'gosh' });
    expect(b.findStatus(b.byId('gosh'), 'wolfForm')?.rounds).toBe(4);
    expect(untilPlayer(b)).toContainEqual(expect.objectContaining({ t: 'act', who: 'gosh', name: expect.stringContaining('야성') }));
  });

  it('고슈의 백로 되기(3R): 말을 못 하고, 노린 공격을 3할 피하고, 빗나갈 확률이 절반, 한 명을 노리는 적의 공격이 절반은 고슈에게', () => {
    const b = new Battle(encounter(['ruin_bandit'], []), fixed(0.3), GAME_DATA, [
      lv('kelly', 11, []),
      lv('bart', 11, []),
      lv('gosh', 11, ['gosh_egret', 'gosh_pacify']),
    ]);
    turnOf(b, 'gosh');
    b.submit({ type: 'skill', skill: 'gosh_egret' });
    const gosh = b.byId('gosh');
    expect(b.findStatus(gosh, 'egretForm')?.rounds).toBe(3);
    expect(b.skillCheck(gosh, 'gosh_pacify')).toEqual({ ok: false, reason: '백로는 말을 못 한다 — 술법을 쓸 수 없다' });
    expect(b.evadeChance(gosh)).toBeCloseTo(0.3);
    expect(b.accuracyOf(gosh)).toBeCloseTo(0.5);
    const pickOf = (x: Battle) => (x as unknown as { pickPartyTarget(): { id: string } }).pickPartyTarget().id;
    expect(pickOf(b)).toBe('gosh');
    // 끌기(5할)를 넘긴 굴림은 평소처럼 고른다
    const late = new Battle(encounter(['ruin_bandit'], []), fixed(0.6), GAME_DATA, [lv('kelly', 11, []), lv('bart', 11, []), lv('gosh', 11, ['gosh_egret'])]);
    turnOf(late, 'gosh');
    late.submit({ type: 'skill', skill: 'gosh_egret' });
    expect(pickOf(late)).not.toBe('gosh');
  });
});

describe('린의 버프와 니카의 확률', () => {
  const kellyAttack = (b: Battle) => {
    turnOf(b, 'kelly');
    const ev = b.submit({ type: 'attack', target: 'e0' });
    return ev.find((e): e is Extract<BattleEvent, { t: 'damage' }> => e.t === 'damage' && e.from === 'kelly')!;
  };

  it('린의 인사는 값 없이 출전 동료 전체에 기세, 흙님께 부탁하면(어디나 흙) 예물 1·무릎 저림 청구로 전체 받침', () => {
    const b = new Battle(encounter(['ruin_bandit'], []), fixed(0.5), GAME_DATA, [
      lv('kelly', 1, ['kelly_strength']),
      lv('rin', 1, ['rin_greet', 'rin_prop']),
    ]);
    turnOf(b, 'rin');
    const greet = b.submit({ type: 'skill', skill: 'rin_greet' });
    expect(greet.filter((e) => e.t === 'statusOn' && e.status === 'kindled').map((e) => (e as { who: string }).who).sort()).toEqual(['kelly', 'rin']);
    expect(greet.some((e) => e.t === 'cost' || e.t === 'billIssue')).toBe(false);

    turnOf(b, 'rin');
    expect(b.skillCheck(b.byId('rin'), 'rin_prop').ok).toBe(true);
    const prop = b.submit({ type: 'skill', skill: 'rin_prop' });
    expect(prop.filter((e) => e.t === 'statusOn' && e.status === 'propped')).toHaveLength(2);
    expect(b.byId('rin').resources.offering).toBe(11);
    expect(prop).toContainEqual(expect.objectContaining({ t: 'billIssue', who: 'rin', status: 'kneeNumb' }));
  });

  it('물 한 모금: 최대 HP의 3할을 채우고 나쁜 상태를 하나 씻는다', () => {
    const b = new Battle({ ...encounter(['ruin_bandit'], []), elements: ['water'] }, fixed(0.5), GAME_DATA, [
      lv('kelly', 1, ['kelly_strength']),
      lv('rin', 6, ['rin_sip']),
    ]);
    turnOf(b, 'rin');
    const kelly = b.byId('kelly');
    kelly.hp = 40;
    kelly.statuses.push({ id: 'jinxed', rounds: 3 });
    const ev = b.submit({ type: 'skill', skill: 'rin_sip', target: 'kelly' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'heal', who: 'kelly', amount: Math.round(kelly.maxHp * 0.3) }));
    expect(ev).toContainEqual({ t: 'statusOff', who: 'kelly', status: 'jinxed' });
  });

  it('헛디뎌라: 넘어뜨리며 피해를 주고, 넘어진 적은 일어날 때까지 받는 피해가 3할 는다', () => {
    const party = (nika: string[]) => [lv('nika', 1, nika), lv('kelly', 1, ['kelly_strength'])];
    const tripped = new Battle(encounter(['battle_mage'], []), fixed(0.5), GAME_DATA, party(['nika_stumble']));
    turnOf(tripped, 'nika');
    const ev = tripped.submit({ type: 'skill', skill: 'nika_stumble', target: 'e0' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'damage', who: 'e0', from: 'nika' }));
    expect(ev).toContainEqual(expect.objectContaining({ t: 'statusOn', who: 'e0', status: 'tripped' }));
    const hitTripped = kellyAttack(tripped);

    const plain = new Battle(encounter(['battle_mage'], []), fixed(0.5), GAME_DATA, party(['nika_stumble']));
    const hitPlain = kellyAttack(plain);
    // 피해는 반올림되므로 1 이내로 본다
    expect(Math.abs(hitTripped.amount - hitPlain.amount * 1.3)).toBeLessThanOrEqual(1);
  });

  it('운 몰아주기: 확률 안에 들면 대박 — 피해 두 배, 버팀 1 더', () => {
    const party = [lv('nika', 1, ['nika_luck']), lv('kelly', 1, ['kelly_strength'])];
    const lucky = new Battle(encounter(['battle_mage'], []), fixed(0.1), GAME_DATA, party);
    turnOf(lucky, 'nika');
    lucky.submit({ type: 'skill', skill: 'nika_luck', target: 'kelly' });
    const big = kellyAttack(lucky);
    expect(big.lucky).toBe(true);
    expect(big.breakPts).toBe(GAME_DATA.enemies.battle_mage.break - 1);

    const normal = kellyAttack(new Battle(encounter(['battle_mage'], []), fixed(0.1), GAME_DATA, party));
    expect(normal.lucky).toBeUndefined();
    expect(Math.abs(big.amount - normal.amount * 2)).toBeLessThanOrEqual(1);
  });

  it('빗나갈 확률: 적의 공격이 확률로 빗나가고, 1할로 니카만 넘어진다', () => {
    const party = [lv('nika', 5, ['nika_evade']), lv('kelly', 1, ['kelly_strength'])];
    const b = new Battle(encounter(['wild_dog'], []), fixed(0.2), GAME_DATA, party);
    turnOf(b, 'nika');
    const cast = b.submit({ type: 'skill', skill: 'nika_evade' });
    expect(cast.filter((e) => e.t === 'statusOn' && e.status === 'evasive')).toHaveLength(2);
    expect(cast.some((e) => e.t === 'backfire')).toBe(false);
    expect(untilPlayer(b)).toContainEqual(expect.objectContaining({ t: 'miss', from: 'e0', evaded: true }));

    const unlucky = new Battle(encounter(['wild_dog'], []), fixed(0.05), GAME_DATA, party);
    turnOf(unlucky, 'nika');
    expect(unlucky.submit({ type: 'skill', skill: 'nika_evade' })).toContainEqual({ t: 'backfire', who: 'nika', status: 'tripped', luck: true });
    expect(unlucky.findStatus(unlucky.byId('nika'), 'evasive')).toBeDefined();
    expect(unlucky.findStatus(unlucky.byId('nika'), 'tripped')?.value).toBe(1);
  });

  it('운이 기운다: 니카가 되돌아옴 있는 술법을 쓸 때마다 다음 되돌아옴 +1할(최대 +3할, 술법끼리 함께 쌓인다). 운 몰아주기도 1할로 되돌아온다', () => {
    const party = [lv('nika', 1, ['nika_luck']), lv('kelly', 1, ['kelly_strength'])];
    const b = new Battle(encounter(['wild_dog'], []), fixed(0.35), GAME_DATA, party);
    const nika = b.byId('nika');
    const { nika_luck, nika_trip } = GAME_DATA.skills;
    const seen: number[] = [];
    let last: BattleEvent[] = [];
    for (let i = 0; i < 4; i++) {
      turnOf(b, 'nika');
      seen.push(b.backfireChance(nika, nika_luck));
      last = b.submit({ type: 'skill', skill: 'nika_luck', target: 'kelly' });
      if (i < 3) expect(last.some((e) => e.t === 'backfire')).toBe(false);
    }
    expect(seen.map((p) => Math.round(p * 10))).toEqual([1, 2, 3, 4]);
    expect(last).toContainEqual({ t: 'backfire', who: 'nika', status: 'tripped', luck: true });
    expect(Math.round(b.backfireChance(nika, nika_luck) * 10)).toBe(4);
    expect(Math.round(b.backfireChance(nika, nika_trip) * 10)).toBe(5);
    // 새 전투에서는 처음으로 돌아간다
    expect(new Battle(encounter(['wild_dog'], []), fixed(0.35), GAME_DATA, party).backfireChance(nika, nika_trip)).toBeCloseTo(0.2);
  });

  it('판돈 올리기는 확률 버프의 확률·기간도 두 배로 만든다', () => {
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [
      lv('nika', 10, ['nika_raise', 'nika_luck']),
      lv('kelly', 1, ['kelly_strength']),
    ]);
    turnOf(b, 'nika');
    b.submit({ type: 'skill', skill: 'nika_raise' });
    turnOf(b, 'nika');
    b.submit({ type: 'skill', skill: 'nika_luck', target: 'kelly' });
    expect(b.findStatus(b.byId('kelly'), 'lucky')).toMatchObject({ value: 0.6, rounds: 6 });
    expect(b.findStatus(b.byId('nika'), 'raised')).toBeUndefined();
  });
});

describe('적의 레벨과 행동', () => {
  it('적 레벨은 지역 레벨로 정해지고(우두머리 +1, 외골격은 최소 Lv8), 레벨만큼 능력치·경험치가 오른다. 동료 레벨과는 상관없다', () => {
    const b = new Battle(encounter(['wild_dog', 'dog_leader'], []), fixed(0.5), GAME_DATA, [lv('kelly', 11, []), lv('bart', 9, [])], { areaLevel: 5 });
    const dog = GAME_DATA.enemies.wild_dog;
    expect(b.byId('e0').level).toBe(5);
    expect(b.byId('e1').level).toBe(6);
    expect(b.byId('e0').maxHp).toBe(enemyStatsAt(dog, 5).hp);
    expect(enemyExp(dog, 5)).toBe(Math.round(dog.exp * 1.8));
    const boss = { ...encounter(['exoskeleton'], []), levelOffset: 2 };
    expect(encounterOutlook(boss, 1).levels).toEqual([8]);
    expect(encounterOutlook(boss, 10).levels).toEqual([12]);
  });

  it('전투의 boost 는 그 전투에 나온 적의 HP · 공격만 올린다(방어 · 속도 · 레벨은 그대로)', () => {
    const dog = GAME_DATA.enemies.wild_dog;
    const s = enemyStatsAt(dog, 5);
    const b = new Battle({ ...encounter(['wild_dog'], []), boost: { hp: 1.5, atk: 1.2 } }, fixed(0.5), GAME_DATA, [lv('kelly', 5, [])], { areaLevel: 5 });
    const e = b.byId('e0');
    expect([e.maxHp, e.hp, e.base.atk, e.base.def, e.base.spd, e.level]).toEqual([Math.round(s.hp * 1.5), Math.round(s.hp * 1.5), Math.round(s.atk * 1.2), s.def, s.spd, 5]);
  });

  it('경험치는 동료 레벨이 적보다 높을수록 크게 줄고(+1 ×0.8 … +5 ×0.1), 낮으면 조금 는다(최대 +30%)', () => {
    expect([0, 1, 2, 3, 4, 5, 8].map((d) => expFactor(5 + d, 5))).toEqual([1, 0.8, 0.55, 0.35, 0.2, 0.1, 0.1]);
    expect(expFactor(3, 5)).toBeCloseTo(1.2);
    expect(expFactor(1, 9)).toBeCloseTo(1.3);
    const fought = [{ defId: 'wild_dog', level: 3, away: null, ko: true }];
    expect(expFromEnemies(fought, 8)).toBe(Math.round(enemyExp(GAME_DATA.enemies.wild_dog, 3) * 0.1));
  });

  it('준비형 기술: 조준하면 다음 차례에 관통 사격(머리 위에 예고). 무너뜨리면 끊긴다', () => {
    const make = () => new Battle(encounter(['crossbow_cart'], []), fixed(0.9), GAME_DATA, [lv('kelly', 1, []), lv('bart', 1, [])]);
    const b = make();
    turnOf(b, 'kelly');
    b.submit({ type: 'guard' });
    expect(turnOf(b, 'kelly')).toContainEqual({ t: 'charge', who: 'e0', name: '관통 사격', desc: expect.any(String) });
    expect(b.byId('e0').charged?.name).toBe('관통 사격');
    b.submit({ type: 'guard' });
    expect(turnOf(b, 'kelly')).toContainEqual(
      expect.objectContaining({ t: 'act', who: 'e0', name: '관통 사격', special: expect.objectContaining({ kind: 'skill' }) }),
    );

    const c = make();
    turnOf(c, 'kelly');
    c.submit({ type: 'guard' });
    turnOf(c, 'kelly');
    c.submit({ type: 'guard' });
    c.byId('e0').breakPts = 1;
    turnOf(c, 'bart');
    expect(c.submit({ type: 'attack', target: 'e0' })).toContainEqual({ t: 'chargeLost', who: 'e0', name: '관통 사격', reason: '무너져서' });
  });

  it('소리 흩기: 적은 2라운드 동안 「기술」을 못 쓰고, 쓰려던 기술도 일반 공격으로 바뀐다', () => {
    const b = new Battle({ ...encounter(['dog_leader', 'wild_dog'], []), elements: ['wind'] }, fixed(0.9), GAME_DATA, [
      lv('rin', 8, ['rin_hush']),
    ]);
    turnOf(b, 'rin');
    expect(b.byId('e0').intent?.skill).toBe(true);
    b.submit({ type: 'skill', skill: 'rin_hush' });
    const after = untilPlayer(b);
    const acts = after.flatMap((e) => (e.t === 'act' && e.who.startsWith('e') ? [e] : []));
    expect(acts.length).toBeGreaterThan(0);
    expect(acts.some((e) => e.special?.kind === 'skill')).toBe(false);
  });

  it('HP가 낮으면 방어한다(무엇을 하는지 알린다)', () => {
    const b = new Battle(encounter(['wild_dog'], []), fixed(0.99), GAME_DATA, [lv('kelly', 1, [])]);
    b.byId('e0').hp = 5;
    const ev = turnOf(b, 'kelly');
    b.submit({ type: 'guard' });
    const rest = untilPlayer(b, ev);
    expect(rest).toContainEqual({ t: 'guard', who: 'e0' });
    expect(rest).toContainEqual(expect.objectContaining({ t: 'act', who: 'e0', special: expect.objectContaining({ kind: 'guard' }) }));
  });

  it('외골격: 연료가 떨어지면 철관이 되어 움직이지 못한다', () => {
    const b = new Battle(encounter(['exoskeleton'], []), fixed(0.5), GAME_DATA, [lv('kelly', 1, [])]);
    b.byId('e0').fuel = 1;
    const ev = turnOf(b, 'kelly');
    b.submit({ type: 'guard' });
    untilPlayer(b, ev);
    expect(ev).toContainEqual({ t: 'outOfFuel', who: 'e0' });
    expect(b.findStatus(b.byId('e0'), 'ironCoffin')).toBeDefined();
  });
});

describe('여정에서 들고 오는 것', () => {
  it('지금 HP·자원·피로·장비를 그대로 가지고 싸운다', () => {
    const b = new Battle(encounter(['wild_dog'], []), fixed(0.5), GAME_DATA, [
      { ...lv('kelly', 1, ['kelly_speed']), hp: 30, resources: { staff: 0 }, fatigue: 2, bonus: { atk: 3 } },
    ]);
    const k = b.byId('kelly');
    expect(k.maxHp).toBe(Math.round(GAME_DATA.characters.kelly.hp * 0.8));
    expect(k.hp).toBe(30);
    expect(k.cracked).toBe(true);
    expect(k.base.atk).toBe(GAME_DATA.characters.kelly.atk + 3);
  });

  it('굶주리면 켈리의 강화는 쓸 수 있지만 위력이 0.7배이고, 최대 HP가 2할 준다', () => {
    const hit = (starving: boolean) => {
      const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [lv('kelly', 1, ['kelly_strength'])], { starving });
      const ev = act(b, { type: 'skill', skill: 'kelly_strength', gauge: 4, target: 'e0' });
      return { b, dmg: ev.filter((e) => e.t === 'damage' && e.who === 'e0').reduce((s, e) => s + (e as { amount: number }).amount, 0) };
    };
    const full = hit(false);
    const hungry = hit(true);
    expect(hungry.b.byId('kelly').maxHp).toBe(Math.round(GAME_DATA.characters.kelly.hp * 0.8));
    expect(hungry.b.skillCheck(hungry.b.byId('kelly'), 'kelly_strength').ok).toBe(true);
    expect(hungry.dmg).toBeLessThan(full.dmg);
    expect(hungry.dmg).toBeGreaterThan(full.dmg * 0.5);
  });

  it('비가 오면 불이 꺼지고 물이 생기며, 방수 먹임이 없으면 요괴를 못 부른다', () => {
    const wet = new Battle({ ...encounter(['wisp'], []), elements: ['fire'] }, fixed(0.5), GAME_DATA, [lv('obel', 1, ['obel_seogi'])], {
      weather: 'rain',
    });
    expect(wet.elements).toEqual(expect.arrayContaining(['water']));
    expect(wet.elements).not.toContain('fire');
    expect(wet.skillCheck(wet.byId('obel'), 'obel_seogi').reason).toContain('젖었다');
    const dry = new Battle(encounter(['wisp'], []), fixed(0.5), GAME_DATA, [lv('obel', 1, ['obel_seogi'])], {
      weather: 'rain',
      contractsDry: true,
    });
    expect(dry.skillCheck(dry.byId('obel'), 'obel_seogi').ok).toBe(true);
  });

  it('도구: 회복약은 치료하고 치유력을 깎는다. 미룸 환은 청구서를 2R 늦추고 1.5배로 키운다', () => {
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, [lv('kelly', 1, ['kelly_speed'])], {
      items: { potion: 1, delayPill: 1 },
    });
    act(b, { type: 'skill', skill: 'kelly_speed', gauge: 4, target: 'e0' });
    const k = b.byId('kelly');
    k.hp = 60;
    const bill = k.bills[0];
    const arrive = bill.arriveRound;
    const ev = act(b, { type: 'item', item: 'delayPill', target: 'kelly', bill: bill.uid });
    expect(ev).toContainEqual({ t: 'delayBill', who: 'kelly', status: 'breathless', arriveRound: arrive + 2 });
    expect(bill.rounds).toBe(3);
    const heal = act(b, { type: 'item', item: 'potion', target: 'kelly' });
    expect(heal).toContainEqual(expect.objectContaining({ t: 'heal', who: 'kelly', amount: Math.round(k.maxHp * 0.4) }));
    expect(b.findStatus(k, 'healCut')).toBeDefined();
    expect(b.items.potion).toBe(0);
  });

  it('계약: 무너진 요괴에게 빈 계약지(오벨) — 성공하면 그 요괴의 술법을 얻는다', () => {
    const b = new Battle(encounter(['wisp', 'wisp'], []), fixed(0.1), GAME_DATA, [lv('obel', 1, ['obel_eye'])], {
      items: { contract: 1 },
    });
    turnOf(b, 'obel');
    const obel = b.byId('obel');
    expect(b.itemCheck(obel, 'contract').ok).toBe(false);
    b.byId('e0').brokenUntil = b.round + 1;
    const ev = b.submit({ type: 'item', item: 'contract', target: 'e0' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'capture', target: 'e0', ok: true, skill: 'obel_wisp' }));
    expect(b.captured).toEqual(['obel_wisp']);
    expect(b.byId('e0').away).toBe('captured');
  });
});

describe('훔치는 적·동행·지키는 전투', () => {
  it('폭파(바르트를 만나기 전 켈리): 적 전체를 치고, 켈리는 반동으로 차례를 두 번 건너뛴다', () => {
    const b = new Battle(encounter(['wild_dog', 'wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, [lv('kelly', 1, ['kelly_breach'])]);
    const ev = act(b, { type: 'skill', skill: 'kelly_breach' });
    expect(ev.filter((e) => e.t === 'damage' && e.who !== 'kelly').map((e) => (e as { who: string }).who)).toEqual(['e0', 'e1']);
    expect(ev).toContainEqual(expect.objectContaining({ t: 'statusOn', who: 'kelly', status: 'recoil' }));
    const after = untilPlayer(b);
    expect(after.filter((e) => e.t === 'skip' && e.who === 'kelly')).toHaveLength(2);
    expect(b.byId('kelly').statuses.some((s) => s.id === 'recoil')).toBe(false);
  });

  it('들쥐는 식량을 훔치고, 달아나기 전에 쓰러뜨리면 돌려받는다. 달아나면 잃는다', () => {
    const b = new Battle(encounter(['rat'], ['kelly']), fixed(0.99), GAME_DATA, undefined, { food: 3 });
    expect(untilPlayer(b)).toContainEqual(expect.objectContaining({ t: 'steal', what: 'food', amount: 1 }));
    expect(b.food).toBe(2);
    b.byId('e0').hp = 1;
    expect(b.submit({ type: 'attack', target: 'e0' })).toContainEqual(expect.objectContaining({ t: 'recover', food: 1 }));
    expect(b.food).toBe(3);

    const c = new Battle(encounter(['rat'], ['kelly']), fixed(0.99), GAME_DATA, undefined, { food: 3 });
    untilPlayer(c);
    c.byId('e0').hp = c.byId('e0').maxHp;
    c.submit({ type: 'guard' });
    untilPlayer(c);
    expect(c.byId('e0').away).toBe('fled');
    expect(c.outcome).toBe('win');
    expect(c.food).toBe(2);
    expect(c.carriedOff).toEqual({ food: 1, items: [] });
  });

  it('추심대가 빼앗은 돈은 달아나면 잃는 돈(moneyLost)으로 남는다', () => {
    const b = new Battle(encounter(['collector'], ['kelly']), fixed(0.99), GAME_DATA, undefined, { money: 100 });
    act(b, { type: 'guard' });
    untilPlayer(b);
    expect(b.moneyLost).toBe(15);
    b.byId('e0').hp = 1;
    b.submit({ type: 'attack', target: 'e0' });
    expect(b.moneyLost).toBe(0);
  });

  it('종이좀은 빈 계약지가 없으면 오벨의 계약서를 갉아 요괴를 못 부르게 한다', () => {
    const b = new Battle(encounter(['paperworm'], ['obel']), fixed(0.99), GAME_DATA, [lv('obel', 1, ['obel_seogi'])], { items: {} });
    const ev = untilPlayer(b);
    expect(ev).toContainEqual(expect.objectContaining({ t: 'steal', what: 'gnaw' }));
    expect(b.skillCheck(b.byId('obel'), 'obel_seogi').ok).toBe(false);
  });

  it('동행(가브릴)은 조작하지 않아도 싸우고, 저장·정산에 들지 않는다', () => {
    const enc = GAME_DATA.encounters.p_trench;
    const b = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 1, [])]);
    expect(b.allies.map((c) => c.name)).toEqual(['가브릴']);
    const ev: BattleEvent[] = [];
    for (let i = 0; i < 6; i++) act(b, { type: 'guard' }, ev);
    expect(ev).toContainEqual(expect.objectContaining({ t: 'act', who: 'ally_gavril' }));
    expect(b.settle().map((l) => l.id)).toEqual(['kelly']);
  });

  it('수레를 정한 라운드만큼 지키면 남은 적은 물러가고 이긴다. 수레가 부서지면 실패', () => {
    const enc = GAME_DATA.encounters.q_mill;
    const b = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 12, []), lv('bart', 12, []), lv('gosh', 12, []), lv('rin', 12, [])]);
    b.escort!.maxHp = b.escort!.hp = 9999;
    const ev: BattleEvent[] = [];
    while (!b.outcome) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      else if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev).toContainEqual({ t: 'holdOut', rounds: 4 });
    expect(b.outcome).toBe('win');

    // 적이 수레를 노릴 확률(focus 4할)보다 작은 값만 나오게 하면 늘 수레를 친다.
    const f = new Battle(enc, fixed(0.1), GAME_DATA, [lv('kelly', 1, [])]);
    f.escort!.hp = 1;
    while (!f.outcome) {
      const s = f.step();
      if (s.kind === 'playerTurn') f.submit({ type: 'guard' });
    }
    expect(f.outcome).toBe('failed');
  });
});

describe('7·8장의 전투 규칙', () => {
  const ferryParty = () => [lv('kelly', 10, ['kelly_speed', 'kelly_strength']), lv('bart', 10, [])];

  it('흔한 막대기: 지팡이가 감긴 켈리는 강화를 못 쓰고, 막대기로 치면 버팀 2 — 그 자리에서 부러지며 소문이 난다(겁먹음, 우두머리 아닌 적은 3할로 달아남)', () => {
    const b = new Battle(GAME_DATA.encounters.c7_ferry, fixed(0.1), GAME_DATA, ferryParty(), { areaLevel: 10 });
    turnOf(b, 'kelly');
    const kelly = b.byId('kelly');
    expect(kelly.skills[0]).toBe('kelly_unwrap');
    expect(b.skillCheck(kelly, 'kelly_speed')).toMatchObject({ ok: false, reason: expect.stringContaining('천 풀기') });
    const before = b.byId('e0').breakPts;
    const ev = b.submit({ type: 'attack', target: 'e1' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'damage', who: 'e1', breakPts: GAME_DATA.enemies.hook_boatman.break - 2 }));
    expect(ev).toContainEqual({ t: 'stickSnap', who: 'kelly', rumor: true });
    expect(b.findStatus(kelly, 'bareHands')).toBeDefined();
    // 무작위 0.1 < 3할 — 건달 셋은 달아나고 우두머리(갈고리 사공)는 겁먹은 채 남는다.
    expect(ev.filter((e) => e.t === 'leave' && e.reason === 'fled')).toHaveLength(3);
    expect(b.living('enemy').map((e) => e.defId)).toEqual(['hook_boatman']);
    expect(b.findStatus(b.byId('e1'), 'feared')).toBeDefined();
    expect(before).toBe(GAME_DATA.enemies.ferry_thug.break);

    turnOf(b, 'kelly');
    expect(b.submit({ type: 'skill', skill: 'kelly_unwrap' })).toContainEqual({ t: 'unwrap', who: 'kelly' });
    expect(kelly.skills).not.toContain('kelly_unwrap');
    expect(b.findStatus(kelly, 'bareHands')).toBeUndefined();
    expect(b.skillCheck(kelly, 'kelly_speed').ok).toBe(true);
  });

  it('흔한 막대기: 처음부터 천을 풀면 소문 없이 그냥 싸운다', () => {
    const b = new Battle(GAME_DATA.encounters.c7_ferry, fixed(0.1), GAME_DATA, ferryParty(), { areaLevel: 10 });
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_unwrap' });
    turnOf(b, 'kelly');
    const ev = b.submit({ type: 'attack', target: 'e0' });
    expect(ev.some((e) => e.t === 'stickSnap')).toBe(false);
    expect(b.living('enemy')).toHaveLength(4);
  });

  it('옛길 늪: 무게 순서대로 빠진 채 시작한다(빠짐 — 속도 절반), 린은 빠지지 않는다', () => {
    const b = new Battle(GAME_DATA.encounters.c7_oldroad, fixed(0.5), GAME_DATA, [lv('bart', 10, []), lv('obel', 10, []), lv('rin', 10, [])]);
    expect(b.findStatus(b.byId('bart'), 'stuck')?.rounds).toBe(3);
    expect(b.findStatus(b.byId('obel'), 'stuck')?.rounds).toBe(2);
    expect(b.findStatus(b.byId('rin'), 'stuck')).toBeUndefined();
    expect(b.effStat(b.byId('bart'), 'spd')).toBeCloseTo(b.byId('bart').base.spd * 0.5);
  });

  const moraParty = (gosh = false) => [
    lv('kelly', 12, ['kelly_weight']),
    lv('rin', 12, []),
    lv(gosh ? 'gosh' : 'nika', 12, []),
    lv('bart', 12, []),
  ];

  it('모라: 무너진 사람은 늪에 빠져 물러난다(쓰러뜨린 것처럼 경험치). 중량 찍기는 버팀을 하나 더 깎는다', () => {
    const b = new Battle(GAME_DATA.encounters.c8_mora, fixed(0.5), GAME_DATA, moraParty(), { areaLevel: 12 });
    turnOf(b, 'kelly');
    const soldier = b.byId('e0');
    soldier.breakPts = 2;
    const ev = b.submit({ type: 'skill', skill: 'kelly_weight', gauge: 4, target: 'e0' });
    expect(ev).toContainEqual({ t: 'leave', who: 'e0', reason: 'sunk' });
    expect(soldier.away).toBe('sunk');
    expect(expFromEnemies(b.fought().filter((e) => e.defId === 'levy_soldier'))).toBeGreaterThan(0);
  });

  it('모라: 저울 수레는 HP가 줄지 않고 칠 때마다 버팀이 깎인다. 저울이 가라앉으면 남은 징발대가 물러가고 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c8_mora, fixed(0.5), GAME_DATA, moraParty(), { areaLevel: 12 });
    turnOf(b, 'kelly');
    const scale = b.enemies.find((e) => e.defId === 'scale_cart')!;
    const hp = scale.hp;
    const ev = b.submit({ type: 'attack', target: scale.id });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'damage', who: scale.id, amount: 0, breakPts: scale.breakMax - 1 }));
    expect(scale.hp).toBe(hp);
    turnOf(b, 'kelly');
    // 라운드가 열릴 때 소대장이 받친 뒤에 낮춘다.
    scale.breakPts = 1;
    const end = b.submit({ type: 'attack', target: scale.id });
    expect(end).toContainEqual({ t: 'leave', who: scale.id, reason: 'sunk' });
    expect(b.outcome).toBe('win');
  });

  it('모라: 소대장이 서 있으면 저울이 버팀을 되찾는다. 발밑은 3라운드마다(고슈가 있으면 라운드마다) 버팀을 갉는다', () => {
    const b = new Battle(GAME_DATA.encounters.c8_mora, fixed(0.5), GAME_DATA, moraParty(), { areaLevel: 12 });
    for (const p of b.party) p.maxHp = p.hp = 99999;
    const scale = b.enemies.find((e) => e.defId === 'scale_cart')!;
    const ev: BattleEvent[] = [];
    turnOf(b, 'kelly');
    scale.breakPts = 3;
    b.submit({ type: 'guard' });
    ev.push(...turnOf(b, 'kelly'));
    expect(ev).toContainEqual(expect.objectContaining({ t: 'propScale', scale: scale.id, breakPts: 5 }));
    b.submit({ type: 'guard' });
    ev.push(...turnOf(b, 'kelly'));
    expect(ev.some((e) => e.t === 'footing')).toBe(false);
    b.submit({ type: 'guard' });
    ev.push(...turnOf(b, 'kelly'));
    expect(ev).toContainEqual(expect.objectContaining({ t: 'footing' }));

    const g = new Battle(GAME_DATA.encounters.c8_mora, fixed(0.5), GAME_DATA, moraParty(true), { areaLevel: 12 });
    turnOf(g, 'kelly');
    g.submit({ type: 'guard' });
    expect(turnOf(g, 'kelly')).toContainEqual(expect.objectContaining({ t: 'footing' }));
  });

  it('모라: 8라운드가 지나도록 저울이 남아 있으면 둑을 건넌다 — 막지 못했다(실패)', () => {
    const b = new Battle(GAME_DATA.encounters.c8_mora, fixed(0.5), GAME_DATA, moraParty(), { areaLevel: 12 });
    for (const p of b.party) p.maxHp = p.hp = 99999;
    while (!b.outcome) {
      const s = b.step();
      if (s.kind === 'playerTurn') b.submit({ type: 'guard' });
    }
    expect(b.outcome).toBe('failed');
    expect(b.round).toBe(GAME_DATA.encounters.c8_mora.swamp!.rounds);
  });

  it('어귀의 말: 나눠 진 몫은 받는 쪽에 1라운드 늦게 오고, HP 15%·청구서 넷 넘게일 때만 거절한다(총량은 그대로)', () => {
    const setup = [lv('kelly', 1, ['kelly_speed']), lv('bart', 1, ['bart_salve'])];
    const b = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, setup, { shareBear: true });
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_speed', gauge: 6, target: 'e0' });
    turnOf(b, 'kelly');
    const kelly = b.byId('kelly');
    const bart = b.byId('bart');
    bart.hp = Math.round(bart.maxHp * 0.2);
    expect(b.shareRefusal(bart)).toBeNull();
    b.shareBill(kelly.bills[0].uid, 'bart');
    expect(kelly.bills[0]).toMatchObject({ rounds: 2, shared: true });
    expect(bart.bills[0]).toMatchObject({ rounds: 2, arriveRound: kelly.bills[0].arriveRound + 1 });

    const plain = new Battle(encounter(['crossbow_cart'], []), fixed(0.5), GAME_DATA, setup);
    const p = plain.byId('bart');
    p.hp = Math.round(p.maxHp * 0.2);
    expect(plain.shareRefusal(p)).toContain('안 돼요');
  });
});

describe('9·10장의 전투 규칙', () => {
  const tough = (b: Battle) => {
    for (const p of b.members) p.maxHp = p.hp = 99999;
  };

  it('잿빛: 비가 와도 물이 없다. 앓는 짐승은 회유되지 않고, 물리면 멈춘 상처 — 회복이 0', () => {
    const b = new Battle(GAME_DATA.encounters.w_sick_boar, fixed(0.5), GAME_DATA, [lv('gosh', 12, ['gosh_pacify']), lv('bart', 12, ['bart_salve'])], {
      weather: 'rain',
      areaLevel: 14,
    });
    expect(b.elements).not.toContain('water');
    tough(b);
    turnOf(b, 'gosh');
    expect(b.enemyTargets(b.byId('gosh'), 'gosh_pacify')).toEqual([]);
    expect(b.skillCheck(b.byId('gosh'), 'gosh_pacify').ok).toBe(false);
    const bart = b.byId('bart');
    bart.hp = 5000;
    bart.statuses.push({ id: 'stagnant', rounds: 3 });
    b.submit({ type: 'guard' });
    turnOf(b, 'bart');
    const ev = b.submit({ type: 'skill', skill: 'bart_salve', target: 'bart', measure: 'hasty' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'heal', who: 'bart', amount: 0 }));
  });

  it('기록에 없는: 켈리는 후반동(지팡이 술법 막힘)이지만 「보고」는 쓴다. 적은 켈리를 노리지 않고, 5라운드를 버티면 빠져나간다', () => {
    const b = new Battle(GAME_DATA.encounters.c9_pit, fixed(0.3), GAME_DATA, [lv('kelly', 14, ['kelly_speed']), lv('bart', 14, [])], { areaLevel: 15 });
    tough(b);
    const kelly = b.byId('kelly');
    const ev = turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_speed')).toMatchObject({ ok: false, reason: expect.stringContaining('후반동') });
    expect(b.submit({ type: 'skill', skill: 'kelly_call' })).toContainEqual(expect.objectContaining({ t: 'statusOn', who: 'bart', status: 'braced' }));
    while (!b.outcome) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev.some((e) => e.t === 'damage' && e.who === 'kelly')).toBe(false);
    expect(ev).toContainEqual({ t: 'escape', by: 'rounds' });
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(5);
  });

  it('기록에 없는: 오벨이 서기를 부르면 그 라운드에 조사대가 행동을 잃고, 라운드가 끝나면 빠져나간다', () => {
    const b = new Battle(GAME_DATA.encounters.c9_pit, fixed(0.3), GAME_DATA, [lv('obel', 14, ['obel_seogi']), lv('kelly', 14, [])], { areaLevel: 15 });
    tough(b);
    turnOf(b, 'obel');
    expect(b.submit({ type: 'skill', skill: 'obel_seogi', target: 'e1' })).toContainEqual({ t: 'scribe', who: 'obel', skill: 'obel_seogi' });
    const ev: BattleEvent[] = [];
    while (!b.outcome) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev.some((e) => e.t === 'act' && e.who.startsWith('e'))).toBe(false);
    expect(ev).toContainEqual({ t: 'escape', by: 'scribe' });
    expect(b.round).toBe(1);
  });

  it('쇠 테: 1라운드가 끝나면 고슈가 쇠뇌병 둘을 끌고 숲으로(돌아오지 않는다 — 쇠뇌병은 4라운드에), 바르트는 저울 없이', () => {
    const b = new Battle(
      GAME_DATA.encounters.c9_root,
      fixed(0.5),
      GAME_DATA,
      [lv('kelly', 14, []), lv('bart', 14, ['bart_corrode'])],
      { areaLevel: 15, bench: [lv('gosh', 14, [])] },
    );
    tough(b);
    turnOf(b, 'bart');
    const careful = b.submit({ type: 'skill', skill: 'bart_corrode', target: 'e1', measure: 'careful' });
    expect(careful).toContainEqual({ t: 'noScale', who: 'bart' });
    expect(careful.some((e) => e.t === 'deferred')).toBe(false);
    const ev: BattleEvent[] = [];
    for (let guard = 0; guard < 100 && b.round < 4; guard++) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev).toContainEqual({ t: 'lure', who: 'gosh', enemies: ['e0', 'e3'], back: 4 });
    expect(b.byId('gosh').away).toBe('gone');
    expect(b.livingBench()).toEqual([]);
    expect(ev).toContainEqual({ t: 'return', who: ['e0', 'e3'] });
  });

  it('쇠 테: 외골격은 버팀만 — 다 빠지면 멈추고(쓰러뜨린 것처럼), 방패 → 켈리는 「다시 줍기」뿐 → 패주', () => {
    const b = new Battle(GAME_DATA.encounters.c9_root, fixed(0.5), GAME_DATA, [lv('kelly', 14, []), lv('bart', 14, [])], { areaLevel: 15 });
    tough(b);
    turnOf(b, 'bart');
    const exo = b.byId('e1');
    const hp = exo.hp;
    exo.breakPts = 2;
    const ev = b.submit({ type: 'attack', target: 'e1' });
    expect(exo.hp).toBe(hp);
    expect(ev).toContainEqual({ t: 'stopped', who: 'e1' });
    expect(ev).toContainEqual({ t: 'shield', who: 'kelly', by: 'stopped' });
    expect(b.fought().find((e) => e.defId === 'survey_exo')?.ko).toBe(true);
    turnOf(b, 'kelly');
    const kelly = b.byId('kelly');
    expect(kelly.skills).toEqual(['kelly_bank']);
    expect(b.attackCheck(kelly).ok).toBe(false);
    expect(b.swapCheck(kelly).ok).toBe(false);
    expect(b.submit({ type: 'skill', skill: 'kelly_bank' })).toContainEqual({ t: 'bank', who: 'kelly' });
    expect(b.outcome).toBe('routed');
  });

  it('쇠 테: 버티기만 해도 4라운드가 끝나면 방패로 넘어간다 — 이길 수 없다', () => {
    const b = new Battle(GAME_DATA.encounters.c9_root, fixed(0.5), GAME_DATA, [lv('kelly', 14, []), lv('rin', 14, [])], { areaLevel: 15 });
    tough(b);
    const ev: BattleEvent[] = [];
    for (let guard = 0; guard < 200 && !b.shieldRaised; guard++) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev).toContainEqual({ t: 'shield', who: 'kelly', by: 'rounds' });
    expect(b.round).toBe(GAME_DATA.encounters.c9_root.rout!.rounds);
  });

  it('지금은 안 써: 3라운드가 끝나면 늑대 울음 — 사냥개는 끌려가고 사람은 물러가서 이긴다. 켈리의 강화 횟수를 센다', () => {
    const b = new Battle(GAME_DATA.encounters.c10_ravine, fixed(0.5), GAME_DATA, [lv('kelly', 15, ['kelly_speed']), lv('bart', 15, [])], { areaLevel: 16 });
    tough(b);
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_speed', gauge: 4, target: 'e1' });
    const ev: BattleEvent[] = [];
    while (!b.outcome) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev).toContainEqual({ t: 'howl', beasts: ['e0', 'e3'] });
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(3);
    expect(b.enemies.filter((e) => e.defId === 'hound').every((e) => e.away === 'lured')).toBe(true);
    expect(b.stats.gaugeUses.kelly).toBe(1);
  });
});

describe('11·12장의 전투 규칙', () => {
  const tough = (b: Battle) => {
    for (const p of b.members) p.maxHp = p.hp = 99999;
  };
  const runOut = (b: Battle, until = 50): BattleEvent[] => {
    const ev: BattleEvent[] = [];
    while (!b.outcome && b.round < until) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    return ev;
  };

  it('유안의 부적: 오자면 이름과 다른 것이 나온다(쇠비늘의 벽이 적 쪽에). 바르트가 출전해 있으면 오자 1할 덜. 종이를 쓴 만큼 센다', () => {
    const solo = new Battle(encounter(['wild_dog', 'wild_dog'], []), fixed(0.15), GAME_DATA, [lv('yuan', 16, ['yuan_wall']), lv('kelly', 16, [])]);
    turnOf(solo, 'yuan');
    expect(solo.misfireChance(solo.byId('yuan'), GAME_DATA.skills.yuan_wall)).toBeCloseTo(0.2);
    expect(solo.submit({ type: 'skill', skill: 'yuan_wall' })).toContainEqual({ t: 'misfire', who: 'yuan', name: '쇠비늘의 벽', alt: '반대쪽에 선 벽' });
    expect(solo.enemies.every((e) => solo.findStatus(e, 'scaleWall'))).toBe(true);
    expect(solo.findStatus(solo.byId('kelly'), 'scaleWall')).toBeUndefined();
    expect(solo.stats.paper.yuan).toBe(1);

    const pair = new Battle(encounter(['wild_dog', 'wild_dog'], []), fixed(0.15), GAME_DATA, [lv('yuan', 16, ['yuan_wall']), lv('bart', 16, [])]);
    turnOf(pair, 'yuan');
    expect(pair.misfireChance(pair.byId('yuan'), GAME_DATA.skills.yuan_wall)).toBeCloseTo(0.1);
    expect(pair.submit({ type: 'skill', skill: 'yuan_wall' }).some((e) => e.t === 'misfire')).toBe(false);
    expect(pair.findStatus(pair.byId('bart'), 'scaleWall')).toBeDefined();
  });

  it('잠들지 않는 눈: 오자면 일행 전원에게 걸리고(전투 뒤 피로), 걸린 동료는 넘어짐 같은 차례 건너뛰기를 받지 않는다', () => {
    const b = new Battle(encounter(['ruin_bandit', 'ruin_bandit'], []), fixed(0.1), GAME_DATA, [lv('yuan', 16, ['yuan_eye']), lv('nika', 16, ['nika_trip'])]);
    turnOf(b, 'yuan');
    b.submit({ type: 'skill', skill: 'yuan_eye', target: 'yuan' });
    expect(b.findStatus(b.byId('nika'), 'wakeful')).toBeDefined();
    expect(b.stats.sleepless).toBe(true);
    turnOf(b, 'nika');
    const ev = b.submit({ type: 'skill', skill: 'nika_trip' });
    expect(ev).toContainEqual({ t: 'backfire', who: 'nika', status: 'tripped' });
    expect(ev).toContainEqual({ t: 'resist', who: 'nika', status: 'tripped' });
    expect(b.findStatus(b.byId('nika'), 'tripped')).toBeUndefined();
  });

  it('외길의 문: 켈리의 폭발이 동료 쪽으로 튀면 문으로 빨려 들어가 사라진다', () => {
    const b = new Battle(encounter(['wild_dog'], []), fixed(0.75), GAME_DATA, [lv('kelly', 8, ['kelly_blast']), lv('yuan', 8, ['yuan_door'])]);
    turnOf(b, 'yuan');
    expect(b.submit({ type: 'skill', skill: 'yuan_door' })).toContainEqual(expect.objectContaining({ t: 'fieldOn', field: 'gate' }));
    turnOf(b, 'kelly');
    const yuanHp = b.byId('yuan').hp;
    const ev = b.submit({ type: 'skill', skill: 'kelly_blast' });
    expect(ev).toContainEqual({ t: 'gate', who: 'kelly' });
    expect(ev.some((e) => e.t === 'scatter' || e.t === 'damage')).toBe(false);
    expect(b.byId('yuan').hp).toBe(yuanHp);
  });

  it('바람의 길잡이: 한패구나(빠져나가는 전투)에서는 그 라운드가 끝나면 빠져나가고, 도망칠 수 있는 전투에서는 확정으로 도망친다', () => {
    const mist = new Battle(GAME_DATA.encounters.c11_mist, fixed(0.5), GAME_DATA, [lv('kelly', 16, []), lv('yuan', 16, ['yuan_wind'])], { areaLevel: 16 });
    tough(mist);
    turnOf(mist, 'yuan');
    expect(mist.submit({ type: 'skill', skill: 'yuan_wind' })).toContainEqual({ t: 'scribe', who: 'yuan', skill: 'yuan_wind' });
    runOut(mist);
    expect(mist.outcome).toBe('win');
    expect(mist.round).toBe(1);

    const wild = new Battle(GAME_DATA.encounters.w_ibex, fixed(0.5), GAME_DATA, [lv('yuan', 16, ['yuan_wind'])], { areaLevel: 16 });
    turnOf(wild, 'yuan');
    wild.submit({ type: 'skill', skill: 'yuan_wind' });
    expect(wild.outcome).toBe('fled');
    const tower = new Battle(GAME_DATA.encounters.c11_tower, fixed(0.5), GAME_DATA, [lv('yuan', 16, ['yuan_wind'])], { areaLevel: 17 });
    expect(tower.skillCheck(tower.byId('yuan'), 'yuan_wind').ok).toBe(false);
  });

  it('계약서(북쪽 망루): 4라운드가 끝나면 레크 「계약서.」 — 추적대가 물러가 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c11_tower, fixed(0.5), GAME_DATA, [lv('kelly', 16, []), lv('bart', 16, [])], { areaLevel: 17 });
    tough(b);
    const ev = runOut(b);
    expect(ev).toContainEqual({ t: 'withdraw', by: 'lek' });
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(4);
  });

  it('쓸만하네(틈): 남색 코트가 쓰러지면 남은 탈영병이 무기를 내려놓는다. 린이 일행에 있으면 7라운드가 끝날 때 돌담이 대답한다', () => {
    const enc = GAME_DATA.encounters.c12_gap;
    const leader = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 18, [])], { areaLevel: 18 });
    tough(leader);
    const coat = leader.enemies.find((e) => e.defId === 'navy_coat')!;
    coat.hp = 1;
    turnOf(leader, 'kelly');
    const ev = leader.submit({ type: 'attack', target: coat.id });
    expect(ev).toContainEqual({ t: 'surrender', who: coat.id });
    expect(leader.outcome).toBe('win');

    const wall = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 18, []), lv('gosh', 18, [])], { areaLevel: 18, bench: [lv('rin', 18, [])] });
    tough(wall);
    expect(runOut(wall)).toContainEqual({ t: 'withdraw', by: 'wall' });
    expect(wall.outcome).toBe('win');
    expect(wall.round).toBe(enc.withdraw!.rounds);

    const noRin = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 18, []), lv('gosh', 18, [])], { areaLevel: 18 });
    tough(noRin);
    expect(runOut(noRin, enc.withdraw!.rounds + 1).some((e) => e.t === 'withdraw')).toBe(false);
  });

  it('산 용병(호른 가르)은 동행으로 함께 싸우고, 틈막이로 적의 공격을 끌어온다', () => {
    const enc = GAME_DATA.encounters.c12_night;
    const b = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 17, [])], { areaLevel: 18, guest: enc.hire!.guest });
    const horn = b.allies.find((a) => a.defId === 'horn')!;
    expect(horn.guest).toBe(true);
    expect(b.findStatus(horn, 'holdGap')).toBeDefined();
    expect(new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 17, [])], { areaLevel: 18 }).allies).toEqual([]);
  });
});

describe('13·14장의 전투 규칙', () => {
  const tough = (b: Battle) => {
    for (const p of b.members) p.maxHp = p.hp = 99999;
  };
  const runOut = (b: Battle, until = 50): BattleEvent[] => {
    const ev: BattleEvent[] = [];
    while (!b.outcome && b.round < until) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    return ev;
  };

  it('반응: 켈리를 노린 첫 공격을 흘리고(피해 0) 되친다. 값은 두통(청구서)', () => {
    const b = new Battle(encounter(['levy_soldier'], []), fixed(0.1), GAME_DATA, [lv('kelly', 20, ['kelly_react'])], { areaLevel: 3 });
    tough(b);
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_react', gauge: 5 });
    expect(b.findStatus(b.byId('kelly'), 'reacting')?.value).toBe(1);
    expect(b.byId('kelly').bills.some((x) => x.status === 'headache')).toBe(true);
    const ev = untilPlayer(b);
    const foe = b.enemies[0].id;
    expect(ev).toContainEqual({ t: 'react', who: 'kelly', from: foe });
    expect(ev.some((e) => e.t === 'damage' && e.who === 'kelly')).toBe(false);
    expect(ev.some((e) => e.t === 'damage' && e.who === foe && e.from === 'kelly')).toBe(true);
    expect(b.findStatus(b.byId('kelly'), 'reacting')).toBeUndefined();
  });

  it('관절 타격: 지팡이를 쓰지 않는다(HP 4%). 쇠는 방어를 무시하고 버팀 -3, 그 밖은 버팀 -1', () => {
    const b = new Battle(encounter(['exoskeleton', 'ruin_bandit'], []), fixed(0.5), GAME_DATA, [lv('kelly', 20, ['kelly_joint'])], { areaLevel: 12 });
    tough(b);
    const [exo, bandit] = b.enemies;
    const [exoBreak, banditBreak] = [exo.breakPts, bandit.breakPts];
    turnOf(b, 'kelly');
    const staff = b.byId('kelly').resources.staff;
    const ev = b.submit({ type: 'skill', skill: 'kelly_joint', target: exo.id });
    expect(exo.breakPts).toBe(exoBreak - 3);
    expect(b.byId('kelly').resources.staff).toBe(staff);
    expect(ev).toContainEqual(expect.objectContaining({ t: 'cost', who: 'kelly', resource: 'hp' }));
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_joint', target: bandit.id });
    expect(bandit.breakPts).toBe(banditBreak - 1);
  });

  it('그물: 그물잡이는 켈리만 노린다. 걸리면 차례를 건너뛰고, 다른 동료가 「그물 풀기」로 풀어 준다(걸린 동료가 없으면 못 쓴다)', () => {
    const b = new Battle(encounter(['net_hunter'], []), fixed(0.1), GAME_DATA, [lv('kelly', 20, ['kelly_strength']), lv('bart', 20, [])], { areaLevel: 20 });
    tough(b);
    const bart = b.byId('bart');
    expect(bart.skills).toContain('free_net');
    expect(b.skillCheck(bart, 'free_net')).toMatchObject({ ok: false, reason: '그물에 걸린 동료가 없다' });
    for (let g = 0; g < 50 && !b.findStatus(b.byId('kelly'), 'netted'); g++) {
      const s = b.step();
      if (s.kind === 'playerTurn') b.submit({ type: 'guard' });
    }
    expect(b.findStatus(b.byId('kelly'), 'netted')).toBeDefined();
    expect(b.skillCheck(b.byId('kelly'), 'kelly_strength').ok).toBe(false);
    turnOf(b, 'bart');
    const ev = b.submit({ type: 'skill', skill: 'free_net', target: 'kelly' });
    expect(ev).toContainEqual({ t: 'release', who: 'kelly', from: 'bart', status: 'netted' });
    expect(b.findStatus(b.byId('kelly'), 'netted')).toBeUndefined();
  });

  it('강화 배분표: 오벨이 출전해 있으면 켈리의 첫 속도 강화는 지팡이가 들지 않는다(두 번째부터는 든다). 오벨이 없으면 처음부터 든다', () => {
    const b = new Battle(encounter(['ruin_bandit', 'ruin_bandit'], []), fixed(0.5), GAME_DATA, [lv('kelly', 20, ['kelly_speed']), lv('obel', 20, [])], { areaLevel: 5, allot: true });
    tough(b);
    const kelly = b.byId('kelly');
    const staff = kelly.resources.staff;
    expect(b.allotFree(kelly, 'kelly_speed')).toBe(true);
    turnOf(b, 'kelly');
    const ev = b.submit({ type: 'skill', skill: 'kelly_speed', gauge: 4, target: b.enemies[0].id });
    expect(ev).toContainEqual({ t: 'allot', who: 'kelly', skill: 'kelly_speed' });
    expect(kelly.resources.staff).toBe(staff);
    expect(b.allotFree(kelly, 'kelly_speed')).toBe(false);
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_speed', gauge: 4, target: b.living('enemy')[0].id });
    expect(kelly.resources.staff).toBeLessThan(staff);

    const alone = new Battle(encounter(['ruin_bandit'], []), fixed(0.5), GAME_DATA, [lv('kelly', 20, ['kelly_speed'])], { areaLevel: 5, allot: true });
    expect(alone.allotFree(alone.byId('kelly'), 'kelly_speed')).toBe(false);
  });

  it('계약 제2조: 잠긴 술법(폭발)은 까닭과 함께 쓸 수 없다', () => {
    const b = new Battle(encounter(['ruin_bandit'], []), fixed(0.5), GAME_DATA, [lv('kelly', 20, ['kelly_blast'])], {
      areaLevel: 5,
      locked: ['kelly_blast'],
      lockReason: '계약 제2조 — 막되 사람을 죽이지 않는다',
    });
    expect(b.skillCheck(b.byId('kelly'), 'kelly_blast')).toEqual({ ok: false, reason: '계약 제2조 — 막되 사람을 죽이지 않는다' });
    expect(b.locked('kelly_blast')).toBe(true);
  });

  it('부탁하러 왔소: 3라운드가 끝나면 헤델 — 인부들이 물러가 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c13_hedel, fixed(0.5), GAME_DATA, [lv('kelly', 18, [])], { areaLevel: 18 });
    tough(b);
    expect(runOut(b)).toContainEqual({ t: 'withdraw', by: 'hedel' });
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(3);
  });

  it('물리법사(방앗간): 짐수레 뒤집기 — 수레 앞을 막고(뒤집힌 짐수레) 적 전체 버팀 -1. 지킬 수레가 없으면 못 쓴다', () => {
    const b = new Battle(GAME_DATA.encounters.c13_mill, fixed(0.5), GAME_DATA, [lv('kelly', 19, [])], { areaLevel: 19 });
    tough(b);
    const kelly = b.byId('kelly');
    expect(kelly.skills).toContain('kelly_cart');
    const before = b.enemies.map((e) => e.breakPts);
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_cart' });
    expect(b.findStatus(b.escort!, 'barricade')).toBeDefined();
    expect(b.enemies.map((e) => e.breakPts)).toEqual(before.map((n) => n - 1));
    const plain = new Battle(encounter(['ruin_bandit'], []), fixed(0.5), GAME_DATA, [lv('kelly', 19, [])], { areaLevel: 5 });
    plain.byId('kelly').skills.push('kelly_cart');
    expect(plain.skillCheck(plain.byId('kelly'), 'kelly_cart')).toMatchObject({ ok: false, reason: '지킬 수레가 없다' });
  });

  it('호송: 수레가 받은 피해만큼 잃은 몫을 센다(0~1)', () => {
    const b = new Battle(GAME_DATA.encounters.c13_convoy, fixed(0.5), GAME_DATA, [lv('kelly', 19, [])], { areaLevel: 19 });
    const cart = b.escort!;
    expect(b.escortLost()).toBe(0);
    cart.hp = Math.round(cart.maxHp * 0.75);
    expect(b.escortLost()).toBeCloseTo(0.25);
  });

  it('두 방: 고슈가 출전해 있으면 1라운드가 끝날 때 개가 꼬리를 말고 물러난다', () => {
    const enc = GAME_DATA.encounters.c14_rooms;
    const withGosh = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 20, []), lv('gosh', 20, [])], { areaLevel: 20 });
    tough(withGosh);
    const ev = runOut(withGosh, 2);
    const dogs = withGosh.enemies.filter((e) => e.defId === 'hound');
    expect(ev).toContainEqual({ t: 'cowed', by: 'gosh', enemies: dogs.map((d) => d.id) });
    expect(dogs.every((d) => d.away === 'fled')).toBe(true);
    const without = new Battle(enc, fixed(0.5), GAME_DATA, [lv('kelly', 20, [])], { areaLevel: 20, bench: [lv('gosh', 20, [])] });
    tough(without);
    expect(runOut(without, 2).some((e) => e.t === 'cowed')).toBe(false);
  });

  it('표적: 지팡이는 그물 안 — 지팡이 값이 드는 술법만 막히고 경화 · 관절 타격은 된다', () => {
    const b = new Battle(GAME_DATA.encounters.c14_target, fixed(0.5), GAME_DATA, [lv('kelly', 21, ['kelly_strength', 'kelly_harden', 'kelly_joint'])], { areaLevel: 21 });
    const kelly = b.byId('kelly');
    expect(b.findStatus(kelly, 'netStaff')).toBeDefined();
    expect(b.skillCheck(kelly, 'kelly_strength')).toEqual({ ok: false, reason: '지팡이는 그물 안이다' });
    expect(b.skillCheck(kelly, 'kelly_harden').ok).toBe(true);
    expect(b.skillCheck(kelly, 'kelly_joint').ok).toBe(true);
  });
});

describe('15·16장의 전투 규칙', () => {
  const tough = (b: Battle) => {
    for (const p of b.members) p.maxHp = p.hp = 99999;
  };
  const runOut = (b: Battle, until = 50): BattleEvent[] => {
    const ev: BattleEvent[] = [];
    while (!b.outcome && b.round < until) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    return ev;
  };
  /** 이 동료의 차례가 round 라운드에 올 때까지 진행한다 */
  const turnAt = (b: Battle, id: string, round: number) => {
    turnOf(b, id);
    while (b.round < round) {
      b.submit({ type: 'guard' });
      turnOf(b, id);
    }
  };

  it('좁은 길: 앞의 둘만 노릴 수 있고 차례가 온다. 앞이 쓰러지면 뒤가 올라온다. 켈리의 강화는 잠긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_narrow, fixed(0.5), GAME_DATA, [lv('kelly', 22, ['kelly_strength', 'kelly_joint'])], { areaLevel: 22 });
    tough(b);
    const [front1, front2, back1, back2] = b.enemies;
    expect([back1, back2].every((e) => b.waiting(e))).toBe(true);
    const ev = turnOf(b, 'kelly');
    const kelly = b.byId('kelly');
    expect(b.enemyTargets(kelly, 'attack').map((e) => e.id)).toEqual([front1.id, front2.id]);
    expect(b.skillCheck(kelly, 'kelly_strength')).toEqual({ ok: false, reason: '기름통 옆 — 열을 걸지 않는다' });
    expect(b.skillCheck(kelly, 'kelly_joint').ok).toBe(true);
    front1.hp = 1;
    const hit = b.submit({ type: 'attack', target: front1.id });
    expect(hit).toContainEqual({ t: 'stepUp', who: back1.id });
    expect(b.waiting(back1)).toBe(false);
    expect(b.waiting(back2)).toBe(true);
    expect([...ev, ...runOut(b, 2)].some((e) => e.t === 'act' && e.who === back2.id)).toBe(false);
  });

  it('좁은 길: 굴림은 3라운드부터 — 줄 전체를 치고, 바위가 떨어진 라운드가 끝나면 수레가 모래밭으로 — 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_narrow, fixed(0.5), GAME_DATA, [lv('obel', 22, [])], { areaLevel: 22, lastSummons: ['gulim'] });
    tough(b);
    b.escort!.maxHp = b.escort!.hp = 99999;
    const obel = b.byId('obel');
    expect(obel.skills).toContain('obel_gulim');
    turnOf(b, 'obel');
    expect(b.skillCheck(obel, 'obel_gulim')).toEqual({ ok: false, reason: '3라운드부터 쓸 수 있다' });
    b.submit({ type: 'guard' });
    turnAt(b, 'obel', 3);
    b.submit({ type: 'skill', skill: 'obel_gulim' });
    const ev = runOut(b);
    expect(b.enemies.every((e) => ev.some((x) => x.t === 'damage' && x.who === e.id && x.from === 'obel'))).toBe(true);
    expect(ev.some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(4);
  });

  it('넘어져라(좁은 길): 길이 좁아 우리 편도 3할로 넘어진다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_narrow, fixed(0.1), GAME_DATA, [lv('nika', 22, ['nika_trip']), lv('kelly', 22, [])], { areaLevel: 22 });
    tough(b);
    turnOf(b, 'nika');
    const ev = b.submit({ type: 'skill', skill: 'nika_trip' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'statusOn', who: 'kelly', status: 'tripped' }));
    expect(b.enemies.slice(2).some((e) => b.findStatus(e, 'tripped'))).toBe(false);
  });

  it('2그램: 바르트가 대기석이면 라운드마다 8통 — 48통이면 건넌다. 린은 물을 잡고 있어 차례를 쓰지 못한다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_2gram, fixed(0.5), GAME_DATA, [lv('rin', 23, []), lv('kelly', 23, [])], { areaLevel: 23, bench: [lv('bart', 23, [])] });
    tough(b);
    const ev = runOut(b);
    expect(ev.filter((e) => e.t === 'tally').map((e) => (e as { count: number }).count)).toEqual([8, 16, 24, 32, 40, 48]);
    expect(ev).toContainEqual({ t: 'tallyDone', count: 48, goal: 48 });
    expect(b.outcome).toBe('win');
    expect(ev.filter((e) => e.t === 'skip' && e.who === 'rin' && e.status === 'holdWater').length).toBeGreaterThanOrEqual(5);
    expect(b.swapOuts(b.byId('rin'))).toEqual([]);
  });

  it('2그램: 출전한 바르트의 「2그램」은 10통 — 쇠뇌병이 「잠깐」에 굳는다. 린이 쓰러지면 물길이 닫혀 진다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_2gram, fixed(0.5), GAME_DATA, [lv('rin', 23, []), lv('bart', 23, [])], { areaLevel: 23 });
    tough(b);
    turnOf(b, 'bart');
    const ev = b.submit({ type: 'skill', skill: 'bart_2gram', measure: 'hasty' });
    expect(ev).toContainEqual({ t: 'tally', count: 10, goal: 48, by: 'skill', who: 'bart' });
    const xbows = b.enemies.filter((e) => e.defId === 'ford_xbow');
    expect(xbows.every((e) => b.findStatus(e, 'waitFreeze'))).toBe(true);
    expect(b.enemies.filter((e) => e.defId !== 'ford_xbow').some((e) => b.findStatus(e, 'waitFreeze'))).toBe(false);

    const c = new Battle(GAME_DATA.encounters.c16_2gram, fixed(0.5), GAME_DATA, [lv('rin', 23, []), lv('kelly', 23, [])], { areaLevel: 23 });
    c.byId('rin').hp = 1;
    c.byId('kelly').maxHp = c.byId('kelly').hp = 99999;
    const end = runOut(c);
    expect(end).toContainEqual({ t: 'mustFall', who: 'rin' });
    expect(c.outcome).toBe('failed');
  });

  it('판자 세 장: 판자 깨기는 3라운드부터 — 판자 위를 모두 물로(우두머리만 남는다), 그 라운드가 끝나면 손을 내린다. 린이 있으면 지팡이 10', () => {
    const b = new Battle(GAME_DATA.encounters.c15_planks, fixed(0.5), GAME_DATA, [lv('kelly', 21, []), lv('rin', 21, [])], { areaLevel: 21 });
    tough(b);
    const kelly = b.byId('kelly');
    turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_planks')).toEqual({ ok: false, reason: '3라운드부터 쓸 수 있다' });
    b.submit({ type: 'guard' });
    turnAt(b, 'kelly', 3);
    const staff = kelly.resources.staff;
    const ev = b.submit({ type: 'skill', skill: 'kelly_planks' });
    expect(kelly.resources.staff).toBe(staff - 10);
    expect(b.enemies.filter((e) => e.defId !== 'deserter_chief').every((e) => e.away === 'sent')).toBe(true);
    expect(b.enemies.find((e) => e.defId === 'deserter_chief')!.away).toBeNull();
    expect(ev.some((e) => e.t === 'sweep')).toBe(true);
    const end = runOut(b);
    expect(end.some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');

    const alone = new Battle(GAME_DATA.encounters.c15_planks, fixed(0.5), GAME_DATA, [lv('kelly', 21, [])], { areaLevel: 21 });
    expect(alone.costOf(GAME_DATA.skills.kelly_planks)?.staff).toBe(25);
    expect(expFromEnemies([{ defId: 'deserter', level: 21, away: 'sent', ko: false }])).toBe(Math.round(enemyExp(GAME_DATA.enemies.deserter, 21) * 0.5));
  });

  it('말뚝: 칼을 뽑아 든 집검관의 제25조를 반응으로 흘리면 되치는 대신 칼이 꺾인다(다시 뽑지 못한다)', () => {
    const b = new Battle(encounter(['inspector'], []), fixed(0.5), GAME_DATA, [lv('kelly', 22, ['kelly_react'])], { areaLevel: 22 });
    tough(b);
    const insp = b.enemies[0];
    insp.charged = GAME_DATA.enemies.inspector.actions.find((a) => a.then?.reactBreak)!.then!;
    b.byId('kelly').base.spd = 999;
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_react', gauge: 4 });
    const ev = runOut(b, 2);
    expect(ev).toContainEqual({ t: 'react', who: 'kelly', from: insp.id, broke: 'bladeBroken' });
    expect(b.findStatus(insp, 'bladeBroken')).toBeDefined();
    expect(ev.some((e) => e.t === 'damage' && e.who === insp.id)).toBe(false);
  });

  it('보리 한 바가지: 굶은 적에게 식량 1 — 받아 들고 물러난다. 우두머리(「전부다.」)가 서 있으면 안 듣는다', () => {
    const blocked = new Battle(encounter(['deserter', 'deserter_chief'], []), fixed(0.5), GAME_DATA, [lv('nika', 21, [])], { areaLevel: 21, food: 5 });
    const nika = blocked.byId('nika');
    expect(nika.skills).toContain('free_bowl');
    expect(blocked.skillCheck(nika, 'free_bowl').reason).toContain('「전부다.」');

    const b = new Battle(encounter(['deserter', 'zaflan_infantry'], []), fixed(0.5), GAME_DATA, [lv('nika', 21, [])], { areaLevel: 21, food: 5 });
    tough(b);
    turnOf(b, 'nika');
    expect(b.enemyTargets(b.byId('nika'), 'free_bowl').map((e) => e.defId)).toEqual(['deserter']);
    const ev = b.submit({ type: 'skill', skill: 'free_bowl', target: b.enemies[0].id });
    expect(ev).toContainEqual({ t: 'bowl', who: 'nika', target: b.enemies[0].id });
    expect(b.enemies[0].away).toBe('sent');
    expect(b.food).toBe(4);
  });

  it('건넨 사람들: 쇠먹이(솥부터)는 3라운드부터 — 지난 전투에 불렀어도 부른다. 무장한 적의 쇠붙이를 먹고, 그 라운드가 끝나면 이긴다. 켈리가 서 있으면 「사호. 세워라」는 없다', () => {
    const b = new Battle(GAME_DATA.encounters.c16_handover, fixed(0.5), GAME_DATA, [lv('obel', 23, []), lv('kelly', 23, [])], { areaLevel: 23, lastSummons: ['soemeogi'] });
    tough(b);
    const obel = b.byId('obel');
    turnOf(b, 'obel');
    expect(b.skillCheck(obel, 'obel_feast')).toEqual({ ok: false, reason: '3라운드부터 쓸 수 있다' });
    b.submit({ type: 'guard' });
    const mid: BattleEvent[] = [];
    turnAt(b, 'obel', 3);
    expect(b.skillCheck(obel, 'obel_feast').ok).toBe(true);
    b.submit({ type: 'skill', skill: 'obel_feast' });
    expect(b.living('enemy').filter((e) => e.kind === 'armed').every((e) => b.findStatus(e, 'disarmed'))).toBe(true);
    mid.push(...runOut(b));
    expect(mid.some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
    expect(b.enemies.some((e) => e.statuses.some((s) => s.id === 'sahoWall'))).toBe(false);
  });
});

describe('완주', () => {
  it('데이터가 부르는 그림 키(적·배경·동행·수레·동료·요괴·변신)는 모두 img/manifest.json 에 있다', () => {
    const keys = new Set(Object.keys(manifest.images));
    const need = [
      ...Object.values(GAME_DATA.enemies).map((e) => e.sprite),
      ...Object.values(GAME_DATA.encounters).flatMap((e) => [e.bg, e.guest?.sprite, e.escort?.sprite, e.hire?.guest.sprite]),
      ...Object.values(GAME_DATA.characters).map((c) => c.sprite),
      ...Object.values(GAME_DATA.skills).flatMap((s) => (s.summon ? [`summon.${s.summon}`] : [])),
      ...Object.values(GAME_DATA.statuses).flatMap((s) => (s.form ? [s.form] : [])),
    ].filter((k): k is string => !!k);
    expect(need.filter((k) => !keys.has(k))).toEqual([]);
  });
  it('2배 그림(설계서 24): 인물(동료 · 적 · 요괴 · 지킬 것) 시트는 모두 밀도 2 — 그림 높이가 칸의 2배이고 너비는 칸의 배수다', () => {
    const images = manifest.images as Record<string, { file: string; frameWidth?: number; frameHeight?: number; density?: number }>;
    const pngs = import.meta.glob<string>(['../../../img/party/*.png', '../../../img/enemy/*.png', '../../../img/summon/*.png', '../../../img/escort/*.png'], {
      eager: true,
      query: '?inline',
      import: 'default',
    });
    const u32 = (bin: string, at: number) => ((bin.charCodeAt(at) << 24) | (bin.charCodeAt(at + 1) << 16) | (bin.charCodeAt(at + 2) << 8) | bin.charCodeAt(at + 3)) >>> 0;
    const wrong: string[] = [];
    for (const [key, e] of Object.entries(images)) {
      const kind = key.split('.')[0];
      if (!e.frameWidth || !['party', 'enemy', 'summon', 'escort'].includes(kind) || key.endsWith('.stand')) continue;
      const bin = atob(pngs[`../../../img/${e.file}`].split(',')[1]);
      const [w, h] = [u32(bin, 16), u32(bin, 20)];
      if (e.density !== 2 || h !== e.frameHeight! * 2 || w % (e.frameWidth * 2) !== 0) wrong.push(`${key} ${w}x${h}`);
    }
    expect(wrong).toEqual([]);
  });
  it('2배 배경 · 컷 · 거리 · 초상화(설계서 24.5 · 24.6): 모두 밀도 2 — 전투 배경 · 컷은 960×540, 거리는 설계 폭 × 2 높이 540, 초상화는 96×96 표정 넷', () => {
    const images = manifest.images as Record<string, { file: string; density?: number }>;
    const pngs = import.meta.glob<string>(['../../../img/bg/*.png', '../../../img/cut/*.png', '../../../img/town/street_*.png', '../../../img/portrait/*.png'], {
      eager: true,
      query: '?inline',
      import: 'default',
    });
    const u32 = (bin: string, at: number) => ((bin.charCodeAt(at) << 24) | (bin.charCodeAt(at + 1) << 16) | (bin.charCodeAt(at + 2) << 8) | bin.charCodeAt(at + 3)) >>> 0;
    const streetWidth = Object.fromEntries(Object.values(WORLD.towns).map((t) => [t.street.bg, t.street.width]));
    const wrong: string[] = [];
    for (const [key, e] of Object.entries(images)) {
      const kind = key.split('.')[0];
      if (kind !== 'bg' && kind !== 'cut' && kind !== 'street' && kind !== 'portrait') continue;
      const bin = atob(pngs[`../../../img/${e.file}`].split(',')[1]);
      const d = e.density ?? 1;
      const [w, h] = kind === 'street' ? [streetWidth[key], 270] : kind === 'portrait' ? [48 * 4, 48] : [480, 270];
      if (d !== 2 || u32(bin, 16) !== w * d || u32(bin, 20) !== h * d) wrong.push(`${key} ×${d}`);
    }
    expect(wrong).toEqual([]);
  });
  it('모든 전투가 무작위 편성·명령(교대·나눠 지기 포함)으로 끝까지 진행되고 멈추지 않는다', () => {
    const roster = Object.keys(GAME_DATA.characters);
    for (const [id, enc] of Object.entries(GAME_DATA.encounters)) {
      for (let seed = 1; seed <= 25; seed++) {
        const pickRng = mulberry32(seed * 97);
        const setupOf = (pid: string) => {
          const def = GAME_DATA.characters[pid];
          const level = 1 + ((seed + pid.length) % GAME_DATA.levels.maxLevel);
          const learned = learnedSkills(def, level).sort(() => pickRng() - 0.5);
          return { id: pid, level, equipped: learned.slice(0, slotsAt(def, level)) };
        };
        const order = [...roster].sort(() => pickRng() - 0.5);
        const size = 1 + Math.floor(pickRng() * 4);
        const b = new Battle(enc, mulberry32(seed), GAME_DATA, order.slice(0, size).map(setupOf), {
          bench: order.slice(size).map(setupOf),
          lastSummons: seed % 3 === 0 ? ['seogi'] : [],
        });
        let steps = 0;
        while (!b.outcome) {
          if (++steps > 3000) throw new Error(`${id} seed ${seed}: 끝나지 않는다`);
          const s = b.step();
          if (s.kind !== 'playerTurn') continue;
          const actor = s.actor;
          if (b.shareCheck(actor).ok && pickRng() < 0.2) {
            const mates = b.livingMembers().filter((c) => c !== actor);
            b.shareBill(b.shareableBills(actor)[0].uid, mates[Math.floor(pickRng() * mates.length)].id);
          }
          const usable = actor.skills.filter((k) => b.skillCheck(actor, k).ok);
          const r = pickRng();
          if (b.swapCheck(actor).ok && r < 0.06) {
            const ins = b.livingBench();
            b.submit({ type: 'swap', out: b.swapOuts(actor)[0].id, in: ins[Math.floor(pickRng() * ins.length)].id });
          } else if (usable.length && r < 0.65) {
            const skill = usable[Math.floor(pickRng() * usable.length)];
            const sk = GAME_DATA.skills[skill];
            const pool =
              sk.target === 'enemy'
                ? b.enemyTargets(actor, skill)
                : sk.target === 'ally' || sk.target === 'otherAlly'
                  ? b.allyTargets(actor, skill)
                  : [];
            b.submit({
              type: 'skill',
              skill,
              gauge: sk.gauge ? 4 + Math.floor(pickRng() * 3) : undefined,
              measure: sk.measure ? (pickRng() < 0.5 ? 'careful' : 'hasty') : undefined,
              target: pool.length ? pool[Math.floor(pickRng() * pool.length)].id : undefined,
            });
          } else if (b.attackCheck(actor).ok) {
            const foes = b.enemyTargets(actor, 'attack');
            b.submit({ type: 'attack', target: foes[Math.floor(pickRng() * foes.length)].id });
          } else {
            b.submit({ type: 'guard' });
          }
        }
        const outcomes = enc.rout ? ['routed', 'lose'] : enc.escort || enc.swamp || enc.mustStand ? ['win', 'lose', 'failed'] : ['win', 'lose'];
        // 유안의 바람의 길잡이는 도망칠 수 있는 전투에서 확정으로 도망친다.
        if (!enc.noEscape) outcomes.push('fled');
        expect(outcomes).toContain(b.outcome);
        for (const c of [...b.members, ...b.enemies]) expect(c.hp).toBeGreaterThanOrEqual(0);
      }
    }
  });
});

describe('17·18·19장의 전투 규칙', () => {
  const tough = (b: Battle) => {
    for (const p of b.members) p.maxHp = p.hp = 99999;
  };
  const hardFoes = (b: Battle) => {
    for (const e of b.enemies) e.maxHp = e.hp = 99999;
  };
  const runOut = (b: Battle, until = 50): BattleEvent[] => {
    const ev: BattleEvent[] = [];
    while (!b.outcome && b.round < until) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    return ev;
  };
  const turnAt = (b: Battle, id: string, round: number) => {
    turnOf(b, id);
    while (b.round < round) {
      b.submit({ type: 'guard' });
      turnOf(b, id);
    }
  };

  it('여섯 번째: 유안이 서 있어야 — 서 있는 동료가 저마다 값을 하나씩(종이 · 시약 · 빗나감), 동료에게 튀지 않고 한 전투에 한 번. 낸 동료는 정산에 남는다', () => {
    const alone = new Battle(encounter(['wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, [lv('kelly', 23, ['kelly_sixth'])], { areaLevel: 23 });
    turnOf(alone, 'kelly');
    expect(alone.skillCheck(alone.byId('kelly'), 'kelly_sixth').reason).toContain('유안');

    const b = new Battle(encounter(['wild_dog', 'wild_dog'], ['kelly']), fixed(0.5), GAME_DATA, [lv('kelly', 23, ['kelly_sixth']), lv('yuan', 23, []), lv('bart', 23, []), lv('nika', 23, [])], { areaLevel: 23 });
    tough(b);
    hardFoes(b);
    const kelly = b.byId('kelly');
    const yuan = b.byId('yuan');
    const bart = b.byId('bart');
    turnOf(b, 'kelly');
    const paper = yuan.resources.paper;
    const reagent = bart.resources.reagent;
    const ev = b.submit({ type: 'skill', skill: 'kelly_sixth' });
    expect(ev).toContainEqual(expect.objectContaining({ t: 'sixthShare', who: 'kelly' }));
    expect([yuan.resources.paper, bart.resources.reagent]).toEqual([paper - 1, reagent - 1]);
    expect(b.findStatus(b.byId('nika'), 'takesMiss')).toBeTruthy();
    expect(b.enemies.every((e) => ev.some((x) => x.t === 'damage' && x.who === e.id))).toBe(true);
    expect(ev.some((x) => x.t === 'damage' && b.members.some((m) => m.id === x.who))).toBe(false);
    expect(b.skillCheck(kelly, 'kelly_sixth')).toEqual({ ok: false, reason: '한 전투에 한 번 — 이미 썼다' });
    expect(b.settle().filter((l) => l.shared).map((l) => l.id).sort()).toEqual(['bart', 'kelly', 'nika', 'yuan']);
  });

  it('여섯 번째(산사태 관문): 3라운드부터 끝내는 술법 — 쓴 라운드가 끝나면 수비대가 문을 비운다', () => {
    const b = new Battle(GAME_DATA.encounters.c17_slide, fixed(0.5), GAME_DATA, [lv('kelly', 23, []), lv('yuan', 23, [])], { areaLevel: 23 });
    tough(b);
    hardFoes(b);
    const kelly = b.byId('kelly');
    expect(kelly.skills).toContain('kelly_sixth');
    turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_sixth')).toEqual({ ok: false, reason: '3라운드부터 쓸 수 있다' });
    b.submit({ type: 'guard' });
    turnAt(b, 'kelly', 3);
    b.submit({ type: 'skill', skill: 'kelly_sixth' });
    expect(runOut(b).some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
  });

  it('나눠 낸 값(곡물청 헛간): 일곱이 앓아누웠다 — 대기석도. 노마 하나가 넘어지면 셋이 다 포개지고 수비대는 그대로, 5라운드를 버티면 물러간다', () => {
    const b = new Battle(GAME_DATA.encounters.c17_barn, fixed(0.5), GAME_DATA, [lv('nika', 24, ['nika_stumble']), lv('kelly', 24, [])], { areaLevel: 24, bench: [lv('bart', 24, [])] });
    tough(b);
    hardFoes(b);
    expect(b.members.every((m) => b.findStatus(m, 'bedridden'))).toBe(true);
    turnOf(b, 'nika');
    const han = b.enemies.find((e) => e.defId === 'han_noma')!;
    const ev = b.submit({ type: 'skill', skill: 'nika_stumble', target: han.id });
    const nomas = b.enemies.filter((e) => GAME_DATA.enemies[e.defId].chain === 'noma');
    expect(ev).toContainEqual(expect.objectContaining({ t: 'chain', who: han.id }));
    expect(nomas.every((e) => b.findStatus(e, 'tripped'))).toBe(true);
    expect(b.findStatus(b.enemies.find((e) => e.defId === 'gate_guard')!, 'tripped')).toBeUndefined();
    const end = runOut(b);
    expect(end).toContainEqual({ t: 'withdraw', by: 'noma' });
    expect(b.outcome).toBe('win');
    expect(b.round).toBe(5);
  });

  it('앓아누움: 누워 있으니 넘어지지 않는다(좁은 길에서 넘어져라가 우리 편에게 튀어도)', () => {
    const b = new Battle({ ...GAME_DATA.encounters.c17_barn, narrow: 4 }, fixed(0.1), GAME_DATA, [lv('nika', 24, ['nika_trip']), lv('kelly', 24, [])], { areaLevel: 24 });
    tough(b);
    turnOf(b, 'nika');
    const ev = b.submit({ type: 'skill', skill: 'nika_trip' });
    expect(ev).toContainEqual({ t: 'resist', who: 'kelly', status: 'tripped' });
    expect(b.findStatus(b.byId('kelly'), 'tripped')).toBeUndefined();
  });

  it('겨눈 손(밀밭): 노엘의 결계가 위그를 감싸면 위그가 받는 피해의 절반을 노엘이 받는다. 동료가 3할 아래면 1라운드에도 — 쓰러뜨리지 않고 물러간다', () => {
    const b = new Battle(GAME_DATA.encounters.c18_wheat, fixed(0.5), GAME_DATA, [lv('kelly', 24, []), lv('yuan', 24, []), lv('rin', 24, [])], { areaLevel: 24 });
    tough(b);
    const wieg = b.enemies.find((e) => e.defId === 'wieg_field')!;
    const noel = b.enemies.find((e) => e.defId === 'noel')!;
    expect(b.findStatus(b.byId('rin'), 'halfBreath')).toBeTruthy();
    turnOf(b, 'kelly');
    while (!b.findStatus(wieg, 'warded')) {
      b.submit({ type: 'guard' });
      turnOf(b, 'kelly');
    }
    const noelHp = noel.hp;
    const hit = b.submit({ type: 'attack', target: wieg.id });
    const ward = hit.find((e) => e.t === 'ward');
    expect(ward).toMatchObject({ who: noel.id, for: wieg.id });
    expect(noel.hp).toBeLessThan(noelHp);

    const c = new Battle(GAME_DATA.encounters.c18_wheat, fixed(0.5), GAME_DATA, [lv('kelly', 24, []), lv('yuan', 24, []), lv('rin', 24, [])], { areaLevel: 24 });
    for (const e of c.enemies) e.hp = 3;
    const kelly = c.byId('kelly');
    turnOf(c, 'kelly');
    expect(c.skillCheck(kelly, 'kelly_aim').reason).toContain('4라운드부터');
    c.byId('rin').hp = 1;
    expect(c.skillCheck(kelly, 'kelly_aim').ok).toBe(true);
    c.submit({ type: 'skill', skill: 'kelly_aim' });
    expect(c.enemies.every((e) => e.hp >= 1)).toBe(true);
    c.byId('rin').maxHp = c.byId('rin').hp = 99999;
    kelly.maxHp = kelly.hp = 99999;
    c.byId('yuan').maxHp = c.byId('yuan').hp = 99999;
    expect(runOut(c).some((e) => e.t === 'finish')).toBe(true);
    expect(c.outcome).toBe('win');
  });

  it('두 줄(세관 마당): 켈리 혼자 — 증인과 교대할 수 없다. 접촉 폭발은 3라운드부터, 쓰면 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c18_duel, fixed(0.5), GAME_DATA, [lv('kelly', 25, [])], { areaLevel: 25, bench: [lv('bart', 25, [])] });
    tough(b);
    const kelly = b.byId('kelly');
    turnOf(b, 'kelly');
    expect(b.swapCheck(kelly)).toEqual({ ok: false, reason: '결투다 — 증인은 끼어들 수 없다' });
    expect(b.skillCheck(kelly, 'kelly_contact').reason).toContain('3라운드부터');
    b.submit({ type: 'guard' });
    turnAt(b, 'kelly', 3);
    b.submit({ type: 'skill', skill: 'kelly_contact' });
    expect(runOut(b).some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
  });

  it('열일곱째 줄(빗속 여울): 늘 비. 기둥이면 문서 뭉치를 노린 공격을 켈리가 대신 받는다. 6라운드가 끝나면 위그가 돌아선다', () => {
    const b = new Battle(GAME_DATA.encounters.c18_ford, fixed(0.1), GAME_DATA, [lv('kelly', 25, []), lv('rin', 25, [])], { areaLevel: 25 });
    tough(b);
    expect(b.weather).toBe('rain');
    turnOf(b, 'kelly');
    b.submit({ type: 'skill', skill: 'kelly_pillar' });
    const escort = b.escort!;
    const before = escort.hp;
    const ev: BattleEvent[] = [];
    while (b.round < 3 && !b.outcome) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(escort.hp).toBe(before);
    expect(ev.some((e) => e.t === 'damage' && e.who === 'kelly')).toBe(true);
    escort.maxHp = escort.hp = 99999;
    const end = runOut(b);
    expect(end).toContainEqual({ t: 'withdraw', by: 'wieg' });
    expect(b.outcome).toBe('win');
  });

  it('붙잡는 서식(통과로): 오벨에게 던진 쇠실 그물을 켈리가 대신 받는다 — 그물 속에서도 짐칸 뒤집기(그물에 걸렸으면 3라운드 전이라도)', () => {
    const b = new Battle(GAME_DATA.encounters.c19_cart, fixed(0.5), GAME_DATA, [lv('kelly', 25, []), lv('obel', 25, [])], { areaLevel: 25 });
    tough(b);
    hardFoes(b);
    const kelly = b.byId('kelly');
    const ev: BattleEvent[] = [];
    while (!b.findStatus(kelly, 'netHang') && b.round < 3) {
      const s = b.step();
      if (s.kind === 'events') ev.push(...s.events);
      if (s.kind === 'playerTurn') ev.push(...b.submit({ type: 'guard' }));
    }
    expect(ev).toContainEqual(expect.objectContaining({ t: 'intercept', who: 'kelly', from: 'obel' }));
    expect(b.findStatus(b.byId('obel'), 'netted')).toBeUndefined();
    expect(b.round).toBeLessThan(3);
    turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_strength').ok).toBe(false);
    expect(b.skillCheck(kelly, 'kelly_tip').ok).toBe(true);
    b.submit({ type: 'skill', skill: 'kelly_tip' });
    expect(runOut(b).some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
  });

  it('세 손(안장 고개): 켈리를 노린 공격은 다른 무리의 적이 막는다. 켈리 강화 잠금. 학원 쇠틀은 절반 아래면 스스로 무릎을 꿇는다', () => {
    const b = new Battle(GAME_DATA.encounters.c19_hands, fixed(0.1), GAME_DATA, [lv('kelly', 26, ['kelly_strength']), lv('obel', 26, [])], { areaLevel: 26 });
    tough(b);
    hardFoes(b);
    const kelly = b.byId('kelly');
    const ev = runOut(b, 2);
    expect(ev.some((e) => e.t === 'rivalBlock' && e.target === 'kelly')).toBe(true);
    expect(ev.some((e) => e.t === 'damage' && e.who === 'kelly')).toBe(false);
    turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_strength')).toEqual({ ok: false, reason: '손이 둘째 마디에서 멈춘다 — 쥐어지지 않는다' });
    const exo = b.enemies.find((e) => e.defId === 'kneel_exo')!;
    exo.hp = Math.floor(exo.maxHp * 0.4);
    const hit = b.submit({ type: 'attack', target: b.enemies.find((e) => e.defId === 'han_noma')!.id });
    expect(hit).toContainEqual({ t: 'kneel', who: exo.id });
    expect(exo.away).toBe('sent');
  });

  it('마지막 관문: 적은 첫 차례를 망설인다(제 종이). 켈리는 강화 없이 3라운드부터 문을 닫는다 — 이긴다', () => {
    const b = new Battle(GAME_DATA.encounters.c19_gate, fixed(0.5), GAME_DATA, [lv('kelly', 26, ['kelly_strength']), lv('rin', 26, [])], { areaLevel: 26 });
    tough(b);
    hardFoes(b);
    b.escort!.maxHp = b.escort!.hp = 99999;
    const first = runOut(b, 2);
    expect(b.enemies.every((e) => first.some((x) => x.t === 'skip' && x.who === e.id && x.status === 'hesitant'))).toBe(true);
    const kelly = b.byId('kelly');
    turnOf(b, 'kelly');
    expect(b.skillCheck(kelly, 'kelly_strength').ok).toBe(false);
    turnAt(b, 'kelly', 3);
    const staff = kelly.resources.staff;
    b.submit({ type: 'skill', skill: 'kelly_close' });
    expect(kelly.resources.staff).toBe(staff);
    expect(runOut(b).some((e) => e.t === 'finish')).toBe(true);
    expect(b.outcome).toBe('win');
  });
});
