import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import type { EncounterDef } from '../battle/types';
import { COLORS, GAME_WIDTH } from '../config';
import { encounterPreview, loadSave, type SaveData } from '../game/progress';
import { revealed } from '../game/chapter';
import { encounterNodes } from '../game/world';
import { addButton } from '../ui/button';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

/** 지금 이야기에서 지도에 드러난 곳의 전투만 시험할 수 있다(뒤에 나올 적·동료를 미리 보여 주지 않는다). */
function encounterReached(save: SaveData, encounterId: string): boolean {
  return encounterNodes(encounterId).some((n) => revealed(save, n));
}

/** 전투 고르기(시험용). 고르면 조우·편성 화면으로 간다. 한 쪽에 7개씩. */
export class BattleSelectScene extends Phaser.Scene {
  private save!: SaveData;
  private page = 0;

  constructor() {
    super('BattleSelect');
  }

  init(data: { page?: number }): void {
    this.page = data?.page ?? 0;
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(250, 0, 0, 0);
    addText(this, 12, 5, '전투 시험 — 몸·돈·가방과 상관없이 가득 찬 채로 싸운다(경험치·레벨은 남는다). 이야기에서 가 본 곳의 전투만', { size: 'small', color: COLORS.accent });

    const all = Object.entries(GAME_DATA.encounters).filter(([id]) => encounterReached(this.save, id));
    const perPage = 7;
    const pages = Math.ceil(all.length / perPage);
    this.page = Math.min(this.page, pages - 1);
    all.slice(this.page * perPage, (this.page + 1) * perPage).forEach(([id, enc], i) => this.row(id, enc, 20 + i * 33));
    addButton(this, 50, 262, '타이틀로', () => this.scene.start('Title'), { width: 80, height: 14 });
    addButton(this, 150, 262, '동료 · 술법', () => this.scene.start('Party', { back: { scene: 'BattleSelect', data: { page: this.page } } }), { width: 100, height: 14, highlight: true });
    addButton(this, 232, 262, '◀', () => this.scene.restart({ page: this.page - 1 }), { width: 26, height: 14, disabled: this.page === 0 });
    addText(this, 262, 262, `${this.page + 1}/${pages}`, { size: 'small', color: COLORS.dim, originX: 0.5, originY: 0.5 });
    addButton(this, 292, 262, '▶', () => this.scene.restart({ page: this.page + 1 }), { width: 26, height: 14, disabled: this.page >= pages - 1 });
    addText(this, GAME_WIDTH - 10, 262, '적 Lv은 그 전투가 나오는 곳의 지역 레벨', { size: 'small', color: COLORS.dim, originX: 1, originY: 0.5 });
  }

  private row(id: string, enc: EncounterDef, y: number): void {
    const x = 10;
    const bg = addPanel(this, x, y, 460, 31, 0.9).setInteractive({ useHandCursor: true });
    bg.on('pointerover', () => bg.setStrokeStyle(1, COLORS.accentHex));
    bg.on('pointerout', () => bg.setStrokeStyle(1, COLORS.border));
    bg.on('pointerup', () => this.scene.start('Formation', { encounter: id, ctx: { mode: 'test' }, back: { scene: 'BattleSelect' } }));

    const p = encounterPreview(this.save, id, true);
    addText(this, x + 8, y + 2, enc.name, { color: COLORS.text });
    const tag = enc.noEscape ? '이야기 전투 · 도주 불가 · ' : '';
    const lv = p.minLevel === p.maxLevel ? `${p.minLevel}` : `${p.minLevel}~${p.maxLevel}`;
    addText(this, x + 452, y + 4, `${tag}적 Lv${lv} · 경험치 약 ${p.partyExp}`, {
      size: 'small',
      color: enc.noEscape ? COLORS.accent : COLORS.dim,
      originX: 1,
    });

    let ex = x + 8;
    const ey = y + 18;
    const counts = new Map<string, number>();
    for (const e of enc.enemies) counts.set(e, (counts.get(e) ?? 0) + 1);
    for (const [defId, n] of counts) {
      const def = GAME_DATA.enemies[defId];
      this.add.image(ex, ey + 2, 'ui.kind', GAME_DATA.kinds[def.kind].icon).setOrigin(0);
      ex += 10;
      const t = addText(this, ex, ey, `${def.name}${n > 1 ? ` ×${n}` : ''}`, { size: 'small', color: COLORS.silver });
      ex += Math.ceil(t.width) + 10;
    }
  }
}
