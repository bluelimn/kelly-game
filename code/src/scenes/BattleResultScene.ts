import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { EROSION, lumpPenalty } from '../battle/engine';
import type { Outcome, SettlementLine } from '../battle/types';
import { COLORS, GAME_WIDTH } from '../config';
import { formatMoney, type BattleContext, type BattleReport } from '../game/journey';
import { expToNext, loadSave, type LevelUp } from '../game/progress';
import { addButton } from '../ui/button';
import { goJourney, journeyTarget } from '../ui/journey';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';
import { playSfx } from '../audio';

export interface BattleResultData {
  encounter: string;
  outcome: Outcome;
  rounds: number;
  lines: SettlementLine[];
  exp: number;
  /** 동료마다 받은 경험치(레벨 차 보정, 대기석 절반) */
  expBy: Record<string, number>;
  expGainers: string[];
  benchGainers: string[];
  levelUps: LevelUp[];
  pacified: number;
  fled: number;
  ctx?: BattleContext;
  loot?: BattleReport['loot'];
  notes?: string[];
  wiped?: boolean;
}

const TITLES: Record<Outcome, [string, string]> = {
  win: ['승리', COLORS.accent],
  lose: ['패배', COLORS.bad],
  fled: ['도주', COLORS.silver],
  failed: ['지키지 못했다', COLORS.bad],
  routed: ['패주 — 살아서 졌다', COLORS.bad],
};

const STAT_NAMES: Record<string, string> = { hp: 'HP', atk: '공격', def: '방어', mag: '술력', spd: '속도' };

/** 전투 결과: 정산(도착하지 않은 청구서는 피로가 된다)과 성장(경험치·레벨업). 대기석은 한 줄로 모은다. */
export class BattleResultScene extends Phaser.Scene {
  constructor() {
    super('BattleResult');
  }

  create(data: BattleResultData): void {
    fitCamera(this);
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(300, 0, 0, 0);
    const enc = GAME_DATA.encounters[data.encounter];
    const [title, color] =
      data.outcome === 'failed' && enc?.swamp
        ? ['막지 못했다', COLORS.bad]
        : data.outcome === 'win' && enc?.escape
          ? ['빠져나왔다', COLORS.accent]
          : TITLES[data.outcome];
    addText(this, GAME_WIDTH / 2, 4, title, { size: 'title', color, originX: 0.5 });
    if (data.levelUps.length) this.time.delayedCall(600, () => playSfx('levelup'));
    const away = [data.pacified ? `회유 ${data.pacified}(경험치 6할)` : '', data.fled ? `달아남 ${data.fled}(경험치 없음)` : '']
      .filter((s) => s)
      .join(' · ');
    const gained = data.outcome === 'win' || data.outcome === 'routed';
    const expNote = gained ? ` · 적 경험치 ${data.exp}${away ? ` — ${away}` : ''} · 레벨이 적보다 높으면 덜 받는다` : ' · 이기지 못해 경험치 없음';
    addText(this, GAME_WIDTH / 2, 32, `${GAME_DATA.encounters[data.encounter].name} · ${data.rounds}라운드${expNote}`, {
      size: 'small',
      color: COLORS.dim,
      originX: 0.5,
    });

    const save = loadSave();
    const journey = data.ctx?.mode === 'journey';
    // 여정에서는 전리품·의뢰 소식을 적을 자리를 만들려고 줄을 조금 좁힌다.
    const step = journey ? 40 : 47;
    const front = data.lines.filter((l) => !l.bench);
    front.forEach((l, i) => {
      const up = data.levelUps.find((u) => u.id === l.id);
      this.line(l, 44 + i * step, data, data.expGainers.includes(l.id), up, expToNext(save.members[l.id]), journey);
    });
    const benchY = 44 + front.length * step;
    this.benchLine(data, benchY);

    if (journey) {
      const news: string[] = [];
      const loot = data.loot;
      if (loot && (loot.money || loot.food || Object.keys(loot.items).length)) {
        const items = Object.entries(loot.items).map(([id, n]) => `${GAME_DATA.items[id]?.name ?? id} ${n}`);
        news.push(`전리품: ${[loot.money ? formatMoney(loot.money) : '', loot.food ? `식량 ${loot.food}` : '', ...items].filter((s) => s).join(' · ')}`);
      }
      news.push(...(data.notes ?? []));
      if (data.outcome === 'fled') news.push('도망쳤다 — 몸 상태는 그대로 남는다');
      // 소식이 많으면(쇠 테 — 장 넘김 · 상처 · 쇠 테) 한 문단으로 작게 — 줄이 단추에 닿을 때도
      const many = news.length > 3;
      const color = data.wiped ? COLORS.bad : COLORS.accent;
      const text = addText(this, 16, benchY + 15, news.join(many ? ' · ' : '\n'), { size: many ? 'tiny' : 'small', color }).setWordWrapWidth(450, true);
      if (!many && text.y + text.height > 250) {
        text.destroy();
        addText(this, 16, benchY + 15, news.join(' · '), { size: 'tiny', color }).setWordWrapWidth(450, true);
      }

      addButton(this, 400, 260, data.wiped ? '마을에서 깨어난다' : '계속', () => goJourney(this), { width: 120, height: 16, highlight: true });
      addButton(this, 70, 260, '동료 · 술법', () => this.scene.start('Party', { back: journeyTarget() }), { width: 96, height: 16 });
      addButton(this, 175, 260, '가방', () => this.scene.start('Bag', { back: journeyTarget() }), { width: 80, height: 16 });
      return;
    }

    const test = { mode: 'test' as const };
    addButton(this, 70, 260, '다시 싸우기', () => this.scene.start('Battle', { encounter: data.encounter, ctx: test }), { width: 96, height: 16 });
    addButton(this, 175, 260, '편성 바꾸기', () => this.scene.start('Formation', { encounter: data.encounter, ctx: test }), {
      width: 96,
      height: 16,
    });
    addButton(this, 280, 260, '동료 · 술법', () => this.scene.start('Party', { back: { scene: 'BattleSelect' } }), {
      width: 96,
      height: 16,
      highlight: true,
    });
    addButton(this, 375, 260, '전투 고르기', () => this.scene.start('BattleSelect'), { width: 80, height: 16 });
    addButton(this, 448, 260, '타이틀', () => this.scene.start('Title'), { width: 50, height: 16 });
  }

  private line(
    l: SettlementLine,
    y: number,
    data: BattleResultData,
    gained: boolean,
    up: LevelUp | undefined,
    toNext: number | null,
    compact = false,
  ): void {
    const [r1, r2, r3, h] = compact ? [2, 14, 26, 38] : [3, 18, 31, 44];
    addPanel(this, 10, y, 460, h, 0.85);
    addText(this, 16, y + r1, l.name, { color: l.hp > 0 ? COLORS.text : COLORS.dim, bold: true });
    addText(this, 62, y + r1 + 2, `HP ${l.hp}/${l.maxHp}${l.hp <= 0 ? ' — 쓰러짐' : ''}`, { size: 'small', color: COLORS.silver });
    if (up) addText(this, 464, y + r1, `Lv${up.from} → Lv${up.to} ↑`, { color: COLORS.strong, bold: true, originX: 1 });

    const res: string[] = [];
    if ('staff' in l.resources) res.push(`지팡이 ${l.resources.staff}/${l.maxResources.staff}${l.cracked ? ' — 금이 갔다' : ''}`);
    if ('reagent' in l.resources) res.push(`시약 ${l.resources.reagent}/${l.maxResources.reagent}`);
    if ('offering' in l.resources) res.push(`예물 ${l.resources.offering}/${l.maxResources.offering}${l.offeringDebt ? ' · 외상!' : ''}`);
    if ('paper' in l.resources) res.push(`부적 종이 ${l.resources.paper}/${l.maxResources.paper}`);
    if (l.lumps > 0) res.push(`혹 ${l.lumps}${l.lumpsGained > 0 ? `(+${l.lumpsGained})` : ''} · 속도 −${lumpPenalty(l.lumps)}`);
    if (GAME_DATA.characters[l.id]?.erodes) res.push(`침식 ${l.erosion} → 쉬고 나면 ${Math.max(0, l.erosion - EROSION.afterBattle)}`);
    addText(this, 150, y + r1 + 2, res.join('   '), { size: 'small', color: l.cracked || l.offeringDebt ? COLORS.bad : COLORS.silver });

    const names = l.unsettled.map((s) => GAME_DATA.statuses[s].name);
    const bill = names.length ? `도착하지 않은 청구서: ${names.join(', ')} → 피로 +${l.fatigue}` : '도착하지 않은 청구서 없음';
    let expLine: string;
    if (data.outcome !== 'win' && data.outcome !== 'routed') expLine = '경험치 없음';
    else if (!gained) expLine = '쓰러져서 경험치를 받지 못했다';
    else {
      const got = data.expBy[l.id] ?? 0;
      const gap = got < data.exp * 0.95 ? ' (레벨이 높아 덜 받았다)' : got > data.exp * 1.05 ? ' (레벨이 낮아 더 받았다)' : '';
      expLine = `경험치 +${got}${gap}${toNext === null ? ' · 최고 레벨' : ` · 다음 레벨까지 ${toNext}`}`;
    }
    addText(this, 16, y + r2, bill, { size: 'small', color: names.length ? COLORS.accent : COLORS.good });
    addText(this, 464, y + r2, expLine, { size: 'small', color: gained ? COLORS.silver : COLORS.bad, originX: 1 });

    if (up) {
      const gains = Object.entries(up.gains)
        .filter(([, v]) => v > 0)
        .map(([k, v]) => `${STAT_NAMES[k]}+${v}`)
        .join(' ');
      addText(this, 16, y + r3, gains, { size: 'small', color: COLORS.good });
      if (up.newSkills.length) {
        const skills = up.newSkills
          .map((s) => `${GAME_DATA.skills[s].name}${up.autoEquipped.includes(s) ? '(장착됨)' : '(칸이 가득)'}`)
          .join(', ');
        addText(this, 464, y + r3, `새 술법: ${skills}`, { size: 'small', color: COLORS.strong, originX: 1 });
      }
    }
  }

  /** 대기석: 이기면 경험치 절반. 레벨이 오르면 함께 적는다. */
  private benchLine(data: BattleResultData, y: number): void {
    const bench = data.lines.filter((l) => l.bench);
    if (!bench.length) return;
    const parts = bench.map((l) => {
      const up = data.levelUps.find((u) => u.id === l.id);
      const exp = data.benchGainers.includes(l.id) ? `+${data.expBy[l.id] ?? 0}` : l.hp <= 0 ? '쓰러짐' : '0';
      return `${l.name} ${exp}${up ? ` (Lv${up.to}↑)` : ''}`;
    });
    addText(this, 16, y + 2, `대기석 — 경험치 절반: ${parts.join(' · ')}`, { size: 'small', color: COLORS.silver });
  }
}
