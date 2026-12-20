import { describe, expect, it } from 'vitest';
import { GAME_DATA } from '../battle/data';
import { josa } from '../ui/josa';
import manifest from '../../../img/manifest.json';
import { memberSprite, newSave, newVeteranSave, normalize, partySetup, walkSprite } from './progress';
import { BGM_KEYS } from '../audio/music';
import { BGM, campfireReady, CUT, CUT_NONE, EXPRESSIONS, takeCampfire, parseSpeaker, portraitKey, speakerName, STORY, takeBanter, takeScene, type StoryData } from './story';
import { WORLD, endChapter } from './world';

const fixed = (v: number) => () => v;

describe('조사', () => {
  it('받침과 숫자의 읽는 소리에 따라 조사를 고른다', () => {
    expect(josa('바르트', '이')).toBe('바르트가');
    expect(josa('「폭파」', '을')).toBe('「폭파」를');
    expect(josa('식량 1', '을')).toBe('식량 1을');
    expect(josa('식량 2', '을')).toBe('식량 2를');
    expect(josa('3', '으로')).toBe('3으로');
    expect(josa('8', '으로')).toBe('8로');
  });
});

describe('여정 이야기', () => {
  it('장면은 한 번만 나오고, 본 것은 저장된다. 아직 만나지 않은 동료의 대사는 빠진다', () => {
    const save = newSave();
    expect(takeScene(save, 'arrive.corridor_edge')).not.toBeNull();
    expect(takeScene(save, 'arrive.corridor_edge')).toBeNull();
    expect(takeScene(save, '없는.장면')).toBeNull();
    expect(normalize(JSON.parse(JSON.stringify(save))).journey.seen).toContain('arrive.corridor_edge');

    const lines = takeScene(save, 'arrive.cart_site')!;
    expect(lines.some(([who]) => parseSpeaker(who).id === 'obel')).toBe(false);
    expect(lines.some(([who]) => parseSpeaker(who).id === 'bart')).toBe(false);
  });

  it('초상화 표정: "kelly:smile" 처럼 붙이고, 안 붙이면 「!」가 있으면 놀람·아니면 보통. 가브릴은 동료가 아니어도 초상화가 있다', () => {
    expect(parseSpeaker('kelly:smile')).toEqual({ id: 'kelly', expr: 1 });
    expect(parseSpeaker('bart', '그건 어제 내가—!')).toEqual({ id: 'bart', expr: 3 });
    expect(parseSpeaker('bart:angry', '그건!')).toEqual({ id: 'bart', expr: 2 });
    expect(parseSpeaker('rin', '응.')).toEqual({ id: 'rin', expr: 0 });
    expect(speakerName('nika:smile')).toBe('니카');
    expect(portraitKey('가브릴')).toBe('portrait.gavril');
    expect(portraitKey('문지기')).toBeNull();
    const save = newSave();
    expect(takeScene(save, 't', { scenes: { t: [['bart:smile', '…'], ['kelly', '…']] }, banter: [] })).toEqual([['kelly', '…']]);
    // 모든 동료에게 초상화와 마을 거리에서 걷는 그림이 있다
    const images = (manifest as { images: Record<string, unknown> }).images;
    for (const id of Object.keys(GAME_DATA.characters)) expect(images[`portrait.${id}`], id).toBeDefined();
    for (const id of Object.keys(GAME_DATA.characters)) expect(images[walkSprite(save, id)], id).toBeDefined();
    // 동료가 아닌데 초상화가 있는 사람(7·8장 실베인 사람들 포함)
    for (const name of ['가브릴', '비앙카', '오나', '하벨', '모라의 외는 이', '숲지기', '잉가', '레크', '그렌', '호른', '망루 노인', '남색 코트', '중개인', '보른', '케이', '헤델', '위그', '징발관', '정보부 사자', '분필 사내', '장터 감고']) {
      expect(images[portraitKey(name)!], name).toBeDefined();
    }
  });

  it('막간: 새 저장본은 지나온 막간이 없고, 막간이 생기기 전의 저장본은 이미 지나간 막간을 본 것으로 친다(뒤늦게 나오지 않는다)', () => {
    expect(portraitKey('비앙카')).toBe('portrait.bianca');
    const fresh = normalize(JSON.parse(JSON.stringify(newSave())));
    expect(fresh.journey.seen.filter((k) => k.startsWith('interlude.'))).toEqual([]);
    expect(takeScene(fresh, 'interlude.ch8')?.[0]).toEqual([CUT, 'cut.int_ch8']);

    const old = JSON.parse(JSON.stringify(newSave()));
    old.journey.chapter = 4;
    old.journey.cleared = ['front_trench', 'front_breach', 'dry_creek', 'ruins', 'tarsil_alley', 'tarsil_docks'];
    old.journey.seen = ['prologue', 'arrive.tarsil'];
    const loaded = normalize(old);
    for (const k of ['interlude.ch8', 'interlude.ch12', 'interlude.ch16', 'interlude.ch21']) expect(loaded.journey.seen, k).toContain(k);
    expect(loaded.journey.seen).not.toContain('interlude.ch25');
    // 한 번 옮긴 저장본은 다시 옮기지 않는다 — 앞으로 지나는 막간은 제때 나온다
    loaded.journey.cleared.push('roen_granary');
    expect(normalize(JSON.parse(JSON.stringify(loaded))).journey.seen).not.toContain('interlude.ch25');
  });

  it('여울 건너편을 이긴 뒤 켈리는 난민이 정해 준 옷(짝이 안 맞는 옷)으로 그려진다', () => {
    const images = (manifest as { images: Record<string, unknown> }).images;
    const save = newVeteranSave();
    expect(memberSprite(save, 'kelly')).toBe(GAME_DATA.characters.kelly.sprite);
    expect(portraitKey('kelly', save)).toBe('portrait.kelly');
    save.journey.cleared.push('ford_far');
    expect(memberSprite(save, 'kelly')).toBe('party.kelly_free.battle');
    expect(partySetup(save, ['kelly', 'bart']).map((p) => p.sprite)).toEqual(['party.kelly_free.battle', undefined]);
    expect(portraitKey('kelly', save)).toBe('portrait.kelly_free');
    expect(portraitKey('bart', save)).toBe('portrait.bart');
    expect(walkSprite(save, 'kelly')).toBe('party.kelly_free.walk');
    for (const key of ['party.kelly_free.battle', 'portrait.kelly_free', 'party.kelly_free.walk']) expect(images[key], key).toBeDefined();
  });

  it('잡담: 조건에 맞는 것 중 안 본 것부터 고르고, 다 보면 다시 돈다. 만나지 않은 동료가 말하는 잡담은 나오지 않는다', () => {
    const story: StoryData = {
      scenes: {},
      banter: [
        { id: 'a', lines: [['kelly', '…']] },
        { id: 'rain', when: { weather: 'rain' }, lines: [['rin', '비']] },
        { id: 'b', lines: [['bart', '1그램']] },
      ],
    };
    const save = newVeteranSave();
    save.journey.weather = 'clear';
    const first = takeBanter(save, fixed(0), story);
    const second = takeBanter(save, fixed(0), story);
    expect([first, second]).toEqual([[['kelly', '…']], [['bart', '1그램']]]);
    expect(takeBanter(save, fixed(0), story)).toEqual([['kelly', '…']]);
    save.journey.weather = 'rain';
    expect(takeBanter(save, fixed(0), story)).toEqual([['rin', '비']]);

    const alone = newSave();
    alone.journey.weather = 'clear';
    for (let i = 0; i < 4; i++) expect(takeBanter(alone, fixed(0), story)).toEqual([['kelly', '…']]);
  });

  it('옛 저장본: 최종장 직전까지 온 일행은 프롤로그와 지난 장면을 본 것으로 친다', () => {
    expect(normalize({ version: 2, journey: { day: 3 } }).journey.seen).toEqual(expect.arrayContaining(['prologue', 'arrive.roen', 'story.ruins.after']));
    expect(newSave().journey.seen.filter((k) => k in STORY.scenes)).toEqual([]);
  });

  it('대사 데이터: 칸·이야기 전투·의뢰·시설·장마다 장면이 있고, 열쇠와 말하는 사람이 올바르다', () => {
    const nodes = WORLD.map.nodes;
    const keys = new Set(['prologue']);
    for (let c = 1; c < endChapter(); c++) keys.add(`chapter.${c}`);
    keys.add(`end.${endChapter()}`);
    for (const [id, n] of Object.entries(nodes)) {
      if (id !== WORLD.map.start) keys.add(`arrive.${id}`);
      if (n.story) keys.add(`story.${id}.before`).add(`story.${id}.after`);
      // 들보 받치기(구덩이): 다 받쳤을 때 · 어긋났을 때 · 포위
      if (n.beam) keys.add(`story.${id}.saved`).add(`story.${id}.helped`).add(`story.${id}.surround`);
      // 용병 고르기(굽이의 밤): 산다고 하면 나오는 대화
      if (n.hire) keys.add(`story.${id}.hire`);
      // 곡식 자루(통과로 짐칸): 돌려줄 때 · 싣고 갈 때
      if (n.onWin?.unlock?.includes('sacksChoice')) keys.add('sacks.return').add('sacks.keep');
      // 접경의 몫: 켈리의 「때리는 거요?」, 니카의 몫을 진 동료마다 한 마디, 걸쭉해진 죽
      if (n.task === 'share') {
        keys.add('share.kelly.hit').add('share.done');
        // 몫 칸의 장까지 합류하는 동료만(유안은 11장에서 만난다)
        const joinAt = (c: string) => Object.values(nodes).find((m) => [m.onArrive, m.onBefore, m.onWin].some((e) => e?.join?.includes(c)))?.chapter ?? 0;
        for (const c of Object.keys(GAME_DATA.characters)) if (c !== 'nika' && joinAt(c) <= (n.chapter ?? 0)) keys.add(`share.cover.${c}`);
      }
    }
    for (const [id, q] of Object.entries(WORLD.quests)) {
      keys.add(`quest.${id}.accept`).add(`quest.${id}.report`);
      if (q.encounter) keys.add(`quest.${id}.battle`);
    }
    for (const [id, t] of Object.entries(WORLD.towns)) {
      // 광장(마을 사람)은 첫 장면이 없다 — 마을 사람마다 한 마디가 있다
      for (const f of t.facilities) if (f !== 'square') keys.add(`facility.${id}.${f}`);
      // 자릿값을 받는 마을(장터): 쫓겨날 때의 장면
      if (t.nightFee) keys.add(`expel.${id}`);
    }
    // 막간: 목록에 있는 것마다 장면이 있고, 지도의 칸 하나가 그 막간을 부른다
    const called = Object.values(nodes).flatMap((n) => [n.onArrive?.interlude, n.onWin?.interlude, n.onBefore?.interlude].filter((x): x is string => !!x));
    expect([...called].sort()).toEqual(WORLD.chapters.interludes.map((it) => it.id).sort());
    for (const it of WORLD.chapters.interludes) keys.add(`interlude.${it.id}`);

    expect([...keys].filter((k) => !STORY.scenes[k])).toEqual([]);
    expect(Object.keys(STORY.scenes).filter((k) => !keys.has(k))).toEqual([]);

    const all = [...Object.values(STORY.scenes), ...STORY.banter.map((b) => b.lines)];
    const images = (manifest as { images: Record<string, unknown> }).images;
    for (const lines of all) {
      expect(lines.length).toBeGreaterThan(0);
      for (const [who, text] of lines) {
        expect(typeof who).toBe('string');
        expect(text.trim().length).toBeGreaterThan(0);
        // 컷 지시는 manifest 에 있는 그림 키(또는 none)
        if (who === CUT) expect(text === CUT_NONE || text in images, text).toBe(true);
        // 음악 지시는 있는 곡
        if (who === BGM) expect(BGM_KEYS as readonly string[], text).toContain(text);
        // 소문자 영문이면 동료 id여야 하고, 표정 꼬리는 정해진 것만(오타 방지)
        const [id, tag] = who.split(':');
        if (/^[a-z_]+$/.test(id)) expect(GAME_DATA.characters[id], who).toBeDefined();
        if (tag !== undefined) expect(EXPRESSIONS as readonly string[], who).toContain(tag);
      }
    }
    for (const b of STORY.banter) expect(b.lines.some(([who]) => who === CUT)).toBe(false);
    const ids = STORY.banter.map((b) => b.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const b of STORY.banter) {
      for (const n of [...(b.when?.cleared ?? []), ...(b.when?.notCleared ?? [])]) expect(nodes[n]?.story).toBeDefined();
    }
  });
});

describe('모닥불 이야기', () => {
  const fire: StoryData = {
    scenes: {},
    banter: [],
    campfire: [
      { id: 'f1', title: '하나', pair: ['kelly', 'gosh'], when: { chapter: 5 }, lines: [['gosh', '…끈.'], ['kelly', '켈리야.']] },
      { id: 'f2', title: '둘', pair: ['kelly', 'bart'], lines: [['bart', '무게는.']] },
    ],
  };

  it('쉰 날에만, 두 사람이 곁에 있을 때, 한 번만 듣는다(앞의 것부터)', () => {
    const save = newVeteranSave();
    save.journey.chapter = 5;
    expect(campfireReady(save, fire)).toBeNull();
    save.journey.fireDay = save.journey.day;
    expect(campfireReady(save, fire)?.id).toBe('f1');
    save.journey.away = ['gosh'];
    expect(campfireReady(save, fire)?.id).toBe('f2');
    save.journey.away = [];
    expect(takeCampfire(save, 'f2', fire)).toBeNull();
    expect(takeCampfire(save, 'f1', fire)).toHaveLength(2);
    expect(campfireReady(save, fire)?.id).toBe('f2');
    save.journey.day += 1;
    expect(campfireReady(save, fire)).toBeNull();
  });

  it('데이터: 짝은 동료 둘, 말하는 사람 · 조건 칸이 올바르고 지시 줄이 없다', () => {
    const list = STORY.campfire ?? [];
    expect(list.length).toBeGreaterThanOrEqual(16);
    expect(new Set(list.map((f) => f.id)).size).toBe(list.length);
    const nodes = WORLD.map.nodes;
    for (const f of list) {
      expect(f.title.length, f.id).toBeGreaterThan(0);
      expect(f.pair.length, f.id).toBe(2);
      for (const id of f.pair) expect(GAME_DATA.characters[id], f.id).toBeDefined();
      for (const n of [...(f.when?.cleared ?? []), ...(f.when?.notCleared ?? [])]) expect(nodes[n]?.story, `${f.id} ${n}`).toBeDefined();
      for (const [who, text] of f.lines) {
        expect(text.trim().length).toBeGreaterThan(0);
        expect(who.startsWith('@'), f.id).toBe(false);
        const [id, tag] = who.split(':');
        if (/^[a-z_]+$/.test(id)) expect(GAME_DATA.characters[id], `${f.id} ${who}`).toBeDefined();
        if (tag !== undefined) expect(EXPRESSIONS as readonly string[], who).toContain(tag);
      }
    }
  });
});
