import { fitScale } from '../assets';
import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_WIDTH } from '../config';
import { formatMoney } from '../game/journey';
import { favorStage, hpOf, inFront, isJoined, joinedIds, loadSave, luckStage, maxHpOf, resourceOf, wrathStage } from '../game/progress';
import { chapterName } from '../game/chapter';
import { STORY } from '../game/story';
import { WORLD } from '../game/world';
import { addButton } from '../ui/button';
import { playLines } from '../ui/dialogue';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

/**
 * 장부(니카가 적는다): 돈이 들고 난 기록 + 동료의 몸 상태 + 여정 기록(의뢰·호의·계약·되돌아온 저주).
 */
export class LedgerScene extends Phaser.Scene {
  private back: { scene: string; data?: object } = { scene: 'Map' };
  private page = 0;
  /** 지도 · 마을 아래 「도감」 단추로 왔으면 도감부터 연다 */
  private openBestiary = false;

  constructor() {
    super('Ledger');
  }

  init(data: { back?: { scene: string; data?: object }; page?: number; bestiary?: boolean }): void {
    this.back = data?.back ?? { scene: 'Map' };
    this.page = data?.page ?? 0;
    this.openBestiary = !!data?.bestiary;
  }

  create(): void {
    fitCamera(this);
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    const save = loadSave();
    const j = save.journey;
    addText(this, 12, 6, `장부 — ${save.name}`, { color: COLORS.accent, bold: true });
    addText(this, GAME_WIDTH - 12, 9, inFront(save, 'nika') ? '니카: 「한 돈도 안 빠뜨렸어요.」' : isJoined(save, 'nika') ? '(니카가 적어 둔 것)' : '(켈리가 적어 둔 것)', {
      size: 'small',
      color: COLORS.dim,
      originX: 1,
    });

    // 동료 몸 상태
    addPanel(this, 8, 24, 464, 100, 0.9);
    const head = ['동료', 'Lv', 'HP', '피로', '자원', '몸에 남은 것', '되돌아온 저주'];
    const cols = [14, 62, 88, 148, 182, 300, 410];
    head.forEach((h, i) => addText(this, cols[i], 28, h, { size: 'small', color: COLORS.dim }));
    const ids = joinedIds(save);
    // 동료가 일곱 이상이면 줄 사이를 좁혀 표 안에 넣는다.
    const rowH = Math.min(13, Math.floor(80 / ids.length));
    ids.forEach((id, r) => {
      const m = save.members[id];
      const def = GAME_DATA.characters[id];
      const y = 42 + r * rowH;
      const res = Object.entries(def.resources)
        .map(([k, max]) => `${({ staff: '지팡이', reagent: '시약', offering: '예물', paper: '종이' } as Record<string, string>)[k] ?? k} ${resourceOf(save, id, k)}/${max}`)
        .join(' ');
      const marks = [
        m.lumps ? `혹 ${m.lumps}` : '',
        def.erodes ? `침식 ${m.erosion}` : '',
        m.offeringDebt ? '예물 외상' : '',
        m.wound ? `${m.wound.name} ${m.wound.days}일` : '',
        save.journey.away.includes(id) ? save.journey.wolf || '멀리' : '',
        // 장부 유안 칸 = 「잃은 것」(최근 셋)
        id === 'yuan' && j.lost.length ? `잃은 것 ${j.lost.slice(-3).join('·')}${j.lost.length > 3 ? ` 외 ${j.lost.length - 3}` : ''}` : '',
      ]
        .filter((s) => s)
        .join(' · ');
      const cells = [def.name, `${m.level}`, `${hpOf(save, id)}/${maxHpOf(save, id)}`, m.fatigue ? `${m.fatigue}` : '-', res || '-', marks || '-', `${j.backfires[id] ?? 0}`];
      cells.forEach((c, i) => addText(this, cols[i], y, c, { size: 'small', color: i === 3 && m.fatigue ? COLORS.bad : COLORS.text }));
    });

    // 여정 기록
    const stage = favorStage(j.favor);
    const wrath = wrathStage(j.favor);
    const facts = [
      `${chapterName(j.chapter)} · ${j.day}일째 · 돈 ${formatMoney(j.money)}${j.barley || j.chapter >= 11 ? ` · 보리 ${j.barley}되` : ''} · 식량 ${j.food}`,
      `끝낸 의뢰 ${j.done.length} · 이긴 이야기 전투 ${j.cleared.length}${isJoined(save, 'nika') ? ` · 니카의 판 경험 ${j.gambleWins}판(단계 ${luckStage(save)})` : ''}`,
      [
        isJoined(save, 'gosh') ? (wrath ? `숲의 분노 ${wrath}단계(호의 ${j.favor} · 습격 +${wrath}할)` : `숲의 호의 ${j.favor}(단계 ${stage})`) : '',
        isJoined(save, 'obel') ? `계약 요괴 ${j.captured.map((s) => GAME_DATA.skills[s]?.name ?? s).join(', ') || '없음'}` : '',
      ]
        .filter((s) => s)
        .join(' · '),
    ];
    facts.forEach((f, i) => addText(this, 14, 128 + i * 12, f, { size: 'small', color: COLORS.silver }));
    const active = Object.entries(j.quests).map(([q, st]) => `${WORLD.quests[q].name}(${{ active: '진행', ready: '보고', half: '보고·절반' }[st.status]})`);
    addText(this, 250, 128, `받은 의뢰: ${active.join(', ') || '없음'}`, { size: 'small', color: COLORS.silver }).setWordWrapWidth(220, true);

    // 돈 기록(최근 것부터)
    const entries = [...j.ledger].reverse();
    const perPage = 6;
    const pages = Math.max(1, Math.ceil(entries.length / perPage));
    addPanel(this, 8, 166, 464, 82, 0.9);
    entries.slice(this.page * perPage, (this.page + 1) * perPage).forEach((e, i) => {
      const y = 170 + i * 12;
      addText(this, 14, y, `${e.day}일`, { size: 'small', color: COLORS.dim });
      addText(this, 46, y, e.text, { size: 'small' });
      if (e.amount) addText(this, 464, y, `${e.amount > 0 ? '+' : ''}${formatMoney(e.amount)}`, { size: 'small', color: e.amount > 0 ? COLORS.good : COLORS.bad, originX: 1 });
    });

    addButton(this, 50, 258, '돌아가기', () => this.scene.start(this.back.scene, this.back.data), { width: 80, height: 18 });
    // 적 도감(설계서 20.6): 만난 적만 — 아직 없어도 열린다
    const met = Object.keys(GAME_DATA.enemies).filter((id) => j.bestiary[id]?.seen);
    addButton(this, 150, 258, `도감 ${met.length}/${Object.keys(GAME_DATA.enemies).length}`, () => this.showBestiary(0, met[0]), {
      width: 84,
      height: 16,
      size: 'small',
    });
    // 막간(국가 이야기): 본 것만 다시 본다
    const seenInterludes = WORLD.chapters.interludes.filter((it) => j.seen.includes(`interlude.${it.id}`));
    addButton(this, 430, 258, `막간 ${seenInterludes.length}`, () => this.showInterludes(), {
      width: 72,
      height: 16,
      size: 'small',
      disabled: !seenInterludes.length,
      onDisabledTap: () => undefined,
    });
    if (pages > 1) {
      addText(this, 300, 258, `${this.page + 1}/${pages}`, { size: 'small', color: COLORS.dim, originX: 0.5, originY: 0.5 });
      addButton(this, 260, 258, '◀ 최근', () => this.turn(-1, pages), { width: 52, height: 16, size: 'small', disabled: this.page === 0 });
      addButton(this, 340, 258, '이전 ▶', () => this.turn(1, pages), { width: 52, height: 16, size: 'small', disabled: this.page >= pages - 1 });
    }
    if (this.openBestiary) this.showBestiary(0, met[0]);
  }

  private bestiaryRoot: Phaser.GameObjects.Container | null = null;

  /**
   * 적 도감: 왼쪽에 만난 적(12마리씩), 오른쪽에 고른 적. 쓰러뜨린 적은 능력치(Lv1) · 버팀 · 특기 · 전리품 · 강한 동료까지.
   */
  private showBestiary(page: number, selected?: string): void {
    this.bestiaryRoot?.destroy();
    const save = loadSave();
    const book = save.journey.bestiary;
    const met = Object.keys(GAME_DATA.enemies).filter((id) => book[id]?.seen);
    const per = 12;
    const pages = Math.max(1, Math.ceil(met.length / per));
    const root = this.add.container(0, 0).setDepth(900);
    this.bestiaryRoot = root;
    root.add(this.add.rectangle(0, 0, GAME_WIDTH, 270, 0x000000, 0.6).setOrigin(0).setInteractive());
    root.add(addPanel(this, 8, 22, 464, 228, 0.97));
    root.add(addText(this, 16, 26, `적 도감 — 만난 적 ${met.length} · 쓰러뜨린 적 ${met.filter((id) => book[id].defeated).length}`, { color: COLORS.accent }));
    met.slice(page * per, (page + 1) * per).forEach((id, i) => {
      const d = GAME_DATA.enemies[id];
      root.add(
        addButton(this, 90, 52 + i * 15, `${d.boss ? '★' : ''}${d.name}`, () => this.showBestiary(page, id), {
          width: 150,
          height: 14,
          size: 'tiny',
          align: 'left',
          right: book[id].defeated ? `${book[id].defeated}` : '-',
          highlight: id === selected,
        }),
      );
    });
    if (pages > 1) {
      root.add(addButton(this, 50, 236, '◀', () => this.showBestiary(page - 1), { width: 30, height: 14, size: 'small', disabled: page === 0 }));
      root.add(addText(this, 90, 236, `${page + 1}/${pages}`, { size: 'small', color: COLORS.dim, originX: 0.5, originY: 0.5 }));
      root.add(addButton(this, 130, 236, '▶', () => this.showBestiary(page + 1), { width: 30, height: 14, size: 'small', disabled: page >= pages - 1 }));
    }
    // 아래 「도감」 단추로 왔으면 닫으면 원래 화면(지도 · 마을)으로 돌아간다
    const close = () => {
      if (this.openBestiary) return void this.scene.start(this.back.scene, this.back.data);
      root.destroy();
      this.bestiaryRoot = null;
    };
    root.add(addButton(this, 430, 236, '닫기', close, { width: 60, height: 16, size: 'small' }));
    if (!met.length) {
      root.add(addText(this, 240, 120, '아직 만난 적이 없다 — 싸운 적이 여기에 적힌다', { color: COLORS.dim, originX: 0.5 }));
      return;
    }
    if (!selected || !book[selected]) return;

    const d = GAME_DATA.enemies[selected];
    const b = book[selected];
    const kind = GAME_DATA.kinds[d.kind];
    if (this.textures.exists(d.sprite)) root.add(fitScale(this.add.sprite(214, 120, d.sprite, 0)).setOrigin(0.5, 1));
    root.add(addText(this, 270, 48, `${d.boss ? '★ ' : ''}${d.name}`, { color: COLORS.accent, bold: true }));
    root.add(addText(this, 270, 64, `${kind?.name ?? d.kind} — ${kind?.desc ?? ''} · 만남 ${b.seen} · 쓰러뜨림 ${b.defeated}`, { size: 'small', color: COLORS.silver }).setWordWrapWidth(196, true));
    const lines: Array<[string, string]> = [];
    if (b.defeated) {
      lines.push(['능력(Lv1)', `HP ${d.hp} · 공격 ${d.atk} · 방어 ${d.def} · 속도 ${d.spd}`]);
      lines.push(['버팀', d.stopOnBreak ? `${d.break} — HP 없이 버팀만, 다 빠지면 멈춘다` : `${d.break}`]);
      const acts = (d.actions ?? []).map((a) => a.name).filter((n, i, all) => n && all.indexOf(n) === i);
      if (acts.length) lines.push(['특기', acts.join(' · ')]);
      const loot = [d.loot?.food ? `식량 ${d.loot.food}` : '', ...Object.keys(d.loot?.items ?? {}).map((it) => GAME_DATA.items[it]?.name ?? it)].filter((s) => s);
      if (loot.length) lines.push(['전리품', loot.join(' · ')]);
    } else lines.push(['', '쓰러뜨리면 능력 · 특기 · 전리품이 적힌다']);
    // 강한 동료(종류 상성 — 편성 화면의 ▲와 같다). 만난 동료만.
    const strong = joinedIds(save).filter((id) => GAME_DATA.characters[id].strongVs.includes(d.kind));
    const weak = joinedIds(save).filter((id) => GAME_DATA.characters[id].weakVs.includes(d.kind));
    lines.push(['▲ 강한 동료', strong.map((id) => GAME_DATA.characters[id].name).join(' · ') || '없음']);
    if (weak.length) lines.push(['▼ 약한 동료', weak.map((id) => GAME_DATA.characters[id].name).join(' · ')]);
    let y = 134;
    for (const [k, v] of lines) {
      if (k) root.add(addText(this, 180, y, k, { size: 'small', color: k.startsWith('▼') ? COLORS.bad : k.startsWith('▲') ? COLORS.good : COLORS.dim }));
      const t = addText(this, k ? 248 : 180, y, v, { size: 'small' }).setWordWrapWidth(k ? 218 : 286, true);
      root.add(t);
      y += Math.max(13, Math.ceil(t.height) + 2);
    }
  }

  /** 막간 다시 보기: 본 막간의 목록(2열 × 8줄, 넘치면 쪽 넘김) — 누르면 그 장면을 다시 본다(본 기록은 바뀌지 않는다). */
  private showInterludes(page = 0, prev?: Phaser.GameObjects.Container): void {
    prev?.destroy();
    const save = loadSave();
    const list = WORLD.chapters.interludes.filter((it) => save.journey.seen.includes(`interlude.${it.id}`));
    const per = 16;
    const pages = Math.max(1, Math.ceil(list.length / per));
    const root = this.add.container(0, 0).setDepth(900);
    root.add(this.add.rectangle(0, 0, GAME_WIDTH, 270, 0x000000, 0.6).setOrigin(0).setInteractive());
    root.add(addPanel(this, 20, 26, 440, 222, 0.97));
    root.add(addText(this, 32, 32, '막간 — 그 무렵, 다른 곳에서', { color: COLORS.accent }));
    list.slice(page * per, (page + 1) * per).forEach((it, i) => {
      const n = page * per + i + 1;
      const col = Math.floor(i / 8);
      root.add(
        addButton(this, 132 + col * 216, 60 + (i % 8) * 20, `${n}. ${it.title}`, () => {
          const lines = STORY.scenes[`interlude.${it.id}`];
          if (lines) void playLines(this, lines, save);
        }, { width: 204, height: 17, size: 'small', align: 'left' }),
      );
    });
    if (pages > 1) {
      root.add(addButton(this, 60, 232, '◀', () => this.showInterludes(page - 1, root), { width: 30, height: 14, size: 'small', disabled: page === 0 }));
      root.add(addText(this, 100, 232, `${page + 1}/${pages}`, { size: 'small', color: COLORS.dim, originX: 0.5, originY: 0.5 }));
      root.add(addButton(this, 140, 232, '▶', () => this.showInterludes(page + 1, root), { width: 30, height: 14, size: 'small', disabled: page >= pages - 1 }));
    }
    root.add(addButton(this, 240, 232, '닫기', () => root.destroy(), { width: 80, height: 16, size: 'small' }));
  }

  private turn(d: number, pages: number): void {
    this.scene.restart({ back: this.back, page: Math.max(0, Math.min(pages - 1, this.page + d)) });
  }
}
