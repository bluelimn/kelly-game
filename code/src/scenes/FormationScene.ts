import { fitScale } from '../assets';
import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { ELEMENT_NAMES, lumpPenalty } from '../battle/engine';
import type { Element, Kind } from '../battle/types';
import { COLORS, GAME_WIDTH } from '../config';
import { bodyLine, encounterPreview, hpOf, isAway, joinedIds, loadSave, MAX_FRONT, maxHpOf, memberSprite, storeSave, toggleFormation, type SaveData } from '../game/progress';
import type { BattleContext } from '../game/journey';
import { affinityBadge } from '../ui/affinity';
import { addButton } from '../ui/button';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

export interface FormationSceneData {
  /** 없으면 편성만 바꾼다(여정 화면의 「편성」) */
  encounter?: string;
  ctx?: BattleContext;
  back?: { scene: string; data?: object };
}

/**
 * 조우·편성 화면: 적의 종류와 전장 원소를 보고, 6명 중 출전할 4명을 고른다.
 * 출전하지 않은 동료는 대기석에 앉아 교대로 들어올 수 있고, 이기면 경험치를 절반 받는다.
 */
export class FormationScene extends Phaser.Scene {
  private encounterId: string | null = null;
  private ctx: BattleContext = { mode: 'test' };
  private back: { scene: string; data?: object } = { scene: 'BattleSelect' };
  private save!: SaveData;
  private layer!: Phaser.GameObjects.Container;
  private note = '';

  constructor() {
    super('Formation');
  }

  init(data: FormationSceneData): void {
    this.encounterId = data?.encounter ?? null;
    this.ctx = data?.ctx ?? { mode: 'test' };
    this.back = data?.back ?? { scene: 'BattleSelect' };
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    this.note = '';
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    const enc = this.encounterId ? GAME_DATA.encounters[this.encounterId] : null;

    if (enc) {
      addText(this, 12, 5, enc.name, { color: COLORS.accent, bold: true });
      addText(this, 12, 22, enc.desc, { size: 'small', color: COLORS.silver }).setWordWrapWidth(456, true);
      const elements = [...new Set<Element>(['earth', ...(enc.elements ?? [])])].map((e) => ELEMENT_NAMES[e]).join('·');
      const joined = (id: string) => joinedIds(this.save).includes(id);
      const rain =
        this.ctx.mode === 'journey' && this.save.journey.weather === 'rain'
          ? ` · 비: 불 약함, 물 셈${joined('obel') ? ', 오벨의 계약서가 젖는다' : ''}`
          : '';
      addText(this, 12, 62, `전장 원소: ${elements}${joined('rin') ? '  (린은 있는 원소만 빌린다)' : ''}${rain}`, { size: 'small', color: COLORS.dim });
    } else {
      addText(this, 12, 5, '편성', { color: COLORS.accent, bold: true });
      addText(this, 12, 24, '다음 전투에 나갈 4명을 고른다. 기습을 받으면 이 편성 그대로 싸운다.', { size: 'small', color: COLORS.silver });
      // 출전하면 여정에 쓸모가 있는 동료(만난 동료만 적는다)
      const perks: Array<[string, string]> = [
        ['gosh', '고슈 — 길의 냄새를 맡는다(비 오는 날은 못 맡는다)'],
        ['rin', '린 — 상점에서 깎는다'],
        ['obel', '오벨 — 의뢰 보수 +20%'],
        ['nika', '니카 — 확률을 읽는다'],
      ];
      const known = perks.filter(([id]) => joinedIds(this.save).includes(id)).map(([, text]) => text);
      if (known.length) {
        addText(this, 12, 40, `출전하면: ${known.join(' · ')}`, {
          size: 'small',
          color: COLORS.dim,
        }).setWordWrapWidth(456, true);
      }
    }

    this.layer = this.add.container(0, 0);
    // 반드시 나가야 하는 동료(쇠 테의 켈리)는 처음부터 출전에 넣어 둔다.
    for (const fid of enc?.forceFront ?? []) {
      if (this.save.formation.includes(fid) || !joinedIds(this.save).includes(fid) || isAway(this.save, fid)) continue;
      this.save.formation = [fid, ...this.save.formation].slice(0, MAX_FRONT);
      storeSave(this.save);
      this.note = `${GAME_DATA.characters[fid].name} — 이 싸움에서는 빠질 수 없다`;
    }
    this.redraw();

    const here: { scene: string; data: FormationSceneData } = {
      scene: 'Formation',
      data: { encounter: this.encounterId ?? undefined, ctx: this.ctx, back: this.back },
    };
    addButton(this, 50, 258, '돌아가기', () => this.scene.start(this.back.scene, this.back.data), { width: 80, height: 18 });
    addButton(this, 150, 258, '동료 · 술법', () => this.scene.start('Party', { back: here }), { width: 100, height: 18 });
    if (this.encounterId) {
      const id = this.encounterId;
      addButton(this, 410, 258, '이대로 시작', () => this.scene.start('Battle', { encounter: id, ctx: this.ctx }), {
        width: 110,
        height: 18,
        highlight: true,
      });
    }
  }

  private redraw(): void {
    this.layer.removeAll(true);
    const L = this.layer;
    const enc = this.encounterId ? GAME_DATA.encounters[this.encounterId] : null;
    const kinds = new Set<Kind>(enc ? enc.enemies.map((e) => GAME_DATA.enemies[e].kind) : []);
    if (enc) this.drawEnemies(this.encounterId!);
    L.add(
      addText(this, 12, 77, `출전 ${this.save.formation.length}/${MAX_FRONT} — 누르면 넣고 뺀다. 나머지는 대기석(교대 가능, 이기면 경험치 절반)`, {
        size: 'small',
        color: COLORS.accent,
      }),
    );
    const journey = this.ctx.mode === 'journey' || !this.encounterId;

    const ids = joinedIds(this.save);
    // 동료가 일곱 이상이면(뒤에 합류할 동료) 카드를 좁혀 한 줄에 다 넣는다.
    const step = Math.min(78, Math.floor((GAME_WIDTH - 12) / ids.length));
    const cardW = step - 4;
    const narrow = cardW < 70;
    const noteSize = narrow ? 'tiny' : 'small';
    ids.forEach((id, i) => {
      const def = GAME_DATA.characters[id];
      const m = this.save.members[id];
      const slot = this.save.formation.indexOf(id);
      const x = 8 + i * step;
      const cx = x + cardW / 2;
      const y = 92;
      const card = addPanel(this, x, y, cardW, 142, slot >= 0 ? 0.95 : 0.6).setInteractive({ useHandCursor: true });
      card.setStrokeStyle(1, slot >= 0 ? COLORS.accentHex : COLORS.border);
      card.on('pointerup', () => this.toggle(id));
      L.add(card);
      const away = isAway(this.save, id);
      L.add(
        addText(this, cx, y + 4, away ? '멀리' : slot >= 0 ? `출전 ${slot + 1}` : '대기', {
          size: 'small',
          color: slot >= 0 ? COLORS.accent : COLORS.dim,
          originX: 0.5,
        }),
      );
      const look = memberSprite(this.save, id);
      const sprite = fitScale(this.add.sprite(cx, y + 66, look), narrow ? 1.25 : 1.5).setOrigin(0.5, 1);
      if (this.anims.exists(`${look}.idle`)) sprite.play(`${look}.idle`);
      if (slot < 0) sprite.setAlpha(away ? 0.25 : 0.55);
      L.add(sprite);
      L.add(addText(this, cx, y + 70, `${def.name} Lv${m.level}`, { size: noteSize, originX: 0.5, bold: true }));
      // 여정에서는 지금 몸 그대로 나간다(전투 시험은 가득 찬 채로).
      if (journey) {
        const hp = hpOf(this.save, id);
        const max = maxHpOf(this.save, id);
        L.add(addText(this, cx, y + 83, `HP ${hp}/${max}${m.fatigue ? ` 피로${m.fatigue}` : ''}`, { size: 'tiny', color: hp < max / 3 || m.fatigue ? COLORS.bad : COLORS.silver, originX: 0.5 }));
      }
      const badge = affinityBadge(id, kinds);
      const by = journey ? y + 95 : y + 84;
      L.add(addText(this, cx, by, badge.label, { size: noteSize, color: badge.color, originX: 0.5 }));

      const notes: Array<[string, string]> = [];
      // 동료마다 몸 상태(지팡이·시약·예물·침식·쉬는 요괴·늑대) — 카드가 좁아 최대치·혹·상처는 따로 짧게
      const body = bodyLine(this.save, id);
      const w = m.wound;
      if (w) notes.push([`${w.name} ${w.days}일`, COLORS.bad]);
      if (body && !def.oddsReader && !(body.label === '쉬는 요괴' && body.value === '없음') && !(body.label === '상처')) {
        const label = body.label === '쉬는 요괴' ? '쉼 ' : body.label === '늑대' ? '' : `${body.label} `;
        const value = body.value.split(' · ')[0].replace(/\/\d+/, '');
        notes.push([`${label}${value}${m.offeringDebt ? ' 외상' : ''}`, body.bad && !w ? COLORS.bad : COLORS.silver]);
      }
      if (lumpPenalty(m.lumps) > 0) notes.push([`혹 · 속도 −${lumpPenalty(m.lumps)}`, COLORS.bad]);
      if (def.noHumans) notes.push(['사람은 안 겨눈다', COLORS.dim]);
      if (def.oddsReader) notes.push(['확률이 보인다', COLORS.dim]);
      notes.slice(0, 3).forEach(([text, color], k) => {
        L.add(addText(this, cx, by + 13 + k * 10.5, text, { size: noteSize, color, originX: 0.5 }));
      });
    });

    if (this.note) L.add(addText(this, GAME_WIDTH / 2, 238, this.note, { size: 'small', color: COLORS.bad, originX: 0.5 }));
  }

  /** 적 레벨은 싸우는 곳에 따라 정해져 있다. 받는 경험치는 출전 동료의 레벨에 따라 달라지므로 편성을 바꿀 때마다 다시 그린다. */
  private drawEnemies(encounterId: string): void {
    const L = this.layer;
    const enc = GAME_DATA.encounters[encounterId];
    const p = encounterPreview(this.save, encounterId, this.ctx.mode === 'test');
    const tag = enc.noEscape ? '이야기 전투 · 도주 불가 · ' : '';
    const gap = p.partyExp < p.exp * 0.95 ? ' — 레벨이 높아 덜 받는다' : p.partyExp > p.exp * 1.05 ? ' — 레벨이 낮아 더 받는다' : '';
    L.add(
      addText(this, GAME_WIDTH - 12, 7, `${tag}지역 Lv${p.areaLevel} · 출전 평균 Lv${p.partyLevel} · 경험치 약 ${p.partyExp}${gap}`, {
        size: 'small',
        color: enc.noEscape ? COLORS.accent : gap.includes('덜') ? COLORS.bad : COLORS.dim,
        originX: 1,
      }),
    );
    let ex = 12;
    const ey = 48;
    const label = addText(this, ex, ey, '적', { size: 'small', color: COLORS.dim });
    L.add(label);
    ex += Math.ceil(label.width) + 6;
    const groups = new Map<string, { n: number; level: number }>();
    enc.enemies.forEach((e, i) => {
      const g = groups.get(e);
      groups.set(e, { n: (g?.n ?? 0) + 1, level: p.levels[i] });
    });
    for (const [defId, g] of groups) {
      const def = GAME_DATA.enemies[defId];
      L.add(this.add.image(ex, ey + 2, 'ui.kind', GAME_DATA.kinds[def.kind].icon).setOrigin(0));
      ex += 10;
      const t = addText(this, ex, ey, `Lv${g.level} ${def.name}${g.n > 1 ? ` ×${g.n}` : ''} (${GAME_DATA.kinds[def.kind].name})`, {
        size: 'small',
        color: def.boss ? COLORS.bad : COLORS.text,
      });
      L.add(t);
      ex += Math.ceil(t.width) + 10;
    }
  }

  private toggle(id: string): void {
    const r = toggleFormation(this.save, id, this.encounterId ?? undefined);
    this.note = r.ok ? '' : (r.reason ?? '');
    if (r.ok) storeSave(this.save);
    this.redraw();
  }
}
