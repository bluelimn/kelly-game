import { describe, expect, it } from 'vitest';
import { GAME_DATA } from '../battle/data';
import type { SettlementLine } from '../battle/types';
import { battleSetup, bodyLine, carryOver, expShares, grantExp, joinMember, knownSkills, luckStage, newSave, newVeteranSave, normalize, partySetup, skillList, toggleEquip, toggleFormation } from './progress';

describe('경험치와 레벨', () => {
  it('바르트를 만나기 전 켈리는 「폭파」 하나뿐 — 레벨이 올라도 새 술법을 익히지 않는다. 바르트를 만나면 강화 술법으로 바뀐다', () => {
    const save = newSave();
    expect(knownSkills(save, 'kelly')).toEqual(['kelly_breach']);
    expect(save.members.kelly.equipped).toEqual(['kelly_breach']);
    expect(skillList(save, 'kelly')).toEqual([['kelly_breach', null]]);
    const ups = grantExp(save, ['kelly'], GAME_DATA.levels.expTable[2]);
    expect(ups[0]).toMatchObject({ to: 3, newSkills: [], autoEquipped: [] });

    joinMember(save, 'bart');
    expect(save.members.kelly.equipped).not.toContain('kelly_breach');
    expect(save.members.kelly.equipped).toEqual(expect.arrayContaining(['kelly_speed', 'kelly_strength']));
    expect(skillList(save, 'kelly').map(([s]) => s)).not.toContain('kelly_breach');
    expect(toggleEquip(save, 'kelly', 'kelly_breach')).toEqual({ ok: false, reason: '이제는 터뜨리지 않는다' });
  });

  it('경험치가 쌓이면 레벨이 오르고, 빈 칸이 있으면 새 술법을 자동 장착한다', () => {
    const save = newVeteranSave();
    const ups = grantExp(save, ['kelly'], GAME_DATA.levels.expTable[1]);
    expect(ups).toEqual([
      expect.objectContaining({ id: 'kelly', from: 1, to: 2, newSkills: ['kelly_harden'], autoEquipped: ['kelly_harden'] }),
    ]);
    expect(save.members.kelly.equipped).toContain('kelly_harden');
    expect(ups[0].gains.hp).toBe(GAME_DATA.characters.kelly.growth.hp);
  });

  it('장착 칸이 가득하면 새 술법은 익히기만 하고, 하나를 빼야 바꿔 낄 수 있다', () => {
    const save = newVeteranSave();
    const ups = grantExp(save, ['kelly'], GAME_DATA.levels.expTable[2]);
    expect(ups[0]).toMatchObject({ to: 3, autoEquipped: ['kelly_harden'] });
    expect(ups[0].newSkills).toContain('kelly_weight');
    expect(save.members.kelly.equipped).not.toContain('kelly_weight');

    expect(toggleEquip(save, 'kelly', 'kelly_weight').ok).toBe(false);
    expect(toggleEquip(save, 'kelly', 'kelly_speed').ok).toBe(true);
    expect(toggleEquip(save, 'kelly', 'kelly_weight').ok).toBe(true);
    expect(toggleEquip(save, 'kelly', 'kelly_blast')).toEqual({ ok: false, reason: '이야기에서 배운다(6장)' });
    save.journey.unlocks.push('blast');
    expect(knownSkills(save, 'kelly')).toContain('kelly_blast');
  });

  it('니카는 도박장에서 이긴 판이 5판이면 판돈 올리기를 레벨보다 먼저 익힌다', () => {
    const save = newVeteranSave();
    expect(knownSkills(save, 'nika')).not.toContain('nika_raise');
    save.journey.gambleWins = 5;
    expect(luckStage(save)).toBe(1);
    expect(knownSkills(save, 'nika')).toContain('nika_raise');
  });

  it('저장본의 모르는 술법과 익히지 않은 술법은 불러올 때 빠진다', () => {
    const save = normalize({ version: 4, journey: { chapter: 6, joined: ['kelly', 'bart'] }, members: { kelly: { exp: 0, equipped: ['kelly_speed', 'kelly_blast', 'nope'] } } });
    expect(save.members.kelly.equipped).toEqual(['kelly_speed']);
    expect(save.members.bart.level).toBe(1);
  });
});

describe('몸에 남는 것과 편성', () => {
  const line = (id: string, extra: Partial<SettlementLine>) =>
    ({ id, hp: 50, bench: false, lumps: 0, erosion: 0, offeringDebt: false, ...extra }) as SettlementLine;

  it('혹은 그대로, 침식은 10 내려가고, 외상과 지난 전투에 부른 요괴들은 다음 전투로 넘어간다(옛 저장본의 요괴 하나도 읽는다)', () => {
    const save = newSave();
    carryOver(save, [line('bart', { lumps: 2 }), line('gosh', { erosion: 55 }), line('rin', { offeringDebt: true })], ['seogi', 'gulim']);
    expect(partySetup(save, ['bart'])[0].lumps).toBe(2);
    const again = normalize(JSON.parse(JSON.stringify(save)));
    expect(again.members.gosh.erosion).toBe(45);
    expect(again.members.rin.offeringDebt).toBe(true);
    expect(again.lastSummons).toEqual(['seogi', 'gulim']);
    expect(battleSetup(again).opts.lastSummons).toEqual(['seogi', 'gulim']);
    expect(normalize({ ...JSON.parse(JSON.stringify(save)), lastSummons: undefined, lastSummon: 'eye' }).lastSummons).toEqual(['eye']);
    expect(normalize({ members: { bart: { exp: 0, equipped: [] } } }).members.bart.lumps).toBe(0);
  });

  it('동료 화면의 몸 상태 한 줄: 지팡이(0이면 금) · 시약과 혹 · 예물과 외상 · 침식 · 쉬는 요괴 · 판 경험', () => {
    const save = newVeteranSave();
    save.members.kelly.resources.staff = 0;
    save.members.bart.resources.reagent = 4;
    save.members.bart.lumps = 2;
    save.members.rin.offeringDebt = true;
    save.members.gosh.erosion = 85;
    save.lastSummons = ['gulim'];
    save.journey.gambleWins = 3;
    const v = (id: string) => bodyLine(save, id);
    expect(v('kelly')).toEqual({ label: '지팡이', value: '0/100 · 금', bad: true });
    expect(v('bart')).toEqual({ label: '시약', value: '4/10 · 혹 2', bad: false });
    expect(v('rin')).toMatchObject({ value: '12/12 · 외상', bad: true });
    expect(v('gosh')).toEqual({ label: '침식', value: '85/100', bad: true });
    expect(v('obel')).toMatchObject({ label: '쉬는 요괴', value: '굴림' });
    expect(v('nika')?.value).toBe('3판(단계 0)');
  });

  it('출전은 4명까지, 나머지는 대기석. 이기면 대기 동료는 경험치 절반, 쓰러진 동료는 없다', () => {
    const save = newVeteranSave();
    expect(toggleFormation(save, 'rin')).toEqual({ ok: false, reason: '출전은 4명까지 — 한 명을 먼저 뺀다' });
    toggleFormation(save, 'obel');
    toggleFormation(save, 'gosh');
    const { front, opts } = battleSetup(save);
    expect(front.map((m) => m.id)).toEqual(['kelly', 'bart', 'nika', 'gosh']);
    expect(opts.bench?.map((m) => m.id)).toEqual(['obel', 'rin']);

    const shares = expShares([line('kelly', {}), line('bart', { hp: 0 }), line('obel', { bench: true })], 31);
    expect(shares).toEqual({ full: ['kelly'], half: ['obel'], halfExp: 16 });
  });

  it('아직 만나지 않은 동료는 출전·대기석에 들지 않는다', () => {
    const save = newSave();
    expect(toggleFormation(save, 'bart')).toEqual({ ok: false, reason: '아직 만나지 않았다' });
    const { front, opts } = battleSetup(save);
    expect(front.map((m) => m.id)).toEqual(['kelly']);
    expect(opts.bench).toEqual([]);
  });
});
