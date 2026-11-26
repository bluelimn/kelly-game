import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_WIDTH } from '../config';
import {
  acceptQuest,
  buy,
  camp,
  campFoodCost,
  canTurnIn,
  craft,
  ECONOMY,
  formatMoney,
  gamble,
  gambleOdds,
  itemVisible,
  priceOf,
  questsOfTown,
  recipesShown,
  removeLumps,
  repairStaff,
  rest,
  sell,
  turnIn,
  type Result,
} from '../game/journey';
import { hpOf, inFront, isJoined, joinedIds, loadSave, maxHpOf, MAX_FRONT, resourceOf, storeSave, type SaveData } from '../game/progress';
import { WORLD, type Facility } from '../game/world';
import { takeScene } from '../game/story';
import { arriveEffects } from '../game/chapter';
import { playBgm, playSfx } from '../audio';
import { addButton } from '../ui/button';
import { playLines } from '../ui/dialogue';
import { josa } from '../ui/josa';
import { drawJourneyBar, drawJourneyNav } from '../ui/journey';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

const FACILITY_NAMES: Record<Facility, string> = {
  shop: '잡화점 · 시장',
  smith: '대장간',
  clinic: '의원',
  inn: '여관',
  board: '의뢰소',
  gamble: '도박장',
  craft: '조합대(바르트)',
};

const SLOT_NAMES = { weapon: '무기', armor: '옷', accessory: '장신구' } as const;

/** 0.486 → 「4할 8푼 6리」 (니카는 리까지 센다) */
function halPunRi(p: number): string {
  const n = Math.round(p * 1000);
  const [hal, pun, ri] = [Math.floor(n / 100), Math.floor(n / 10) % 10, n % 10];
  return [hal ? `${hal}할` : '', pun ? `${pun}푼` : '', ri ? `${ri}리` : ''].filter((s) => s).join(' ') || '0할';
}

/**
 * 마을: 배경 한 장 + 시설 단추. 시설을 고르면 오른쪽 판에 상점·여관·의뢰소 등이 뜬다.
 * 들어올 때 자동 저장된다.
 */
export class TownScene extends Phaser.Scene {
  private townId = '';
  private save!: SaveData;
  private facility: Facility = 'shop';
  private layer!: Phaser.GameObjects.Container;
  private note = '';
  private shopTab: 'buy' | 'sell' = 'buy';
  private bet = 10;
  private dice: [number, number, number] | null = null;

  constructor() {
    super('Town');
  }

  init(data: { town: string; facility?: Facility }): void {
    this.townId = data.town;
    this.facility = data.facility ?? WORLD.towns[data.town].facilities[0];
    this.note = '';
    this.dice = null;
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    const town = WORLD.towns[this.townId];
    this.save.journey.node = town.node;
    this.save.journey.lastTown = town.node;
    storeSave(this.save);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    playBgm('town');
    this.add.image(0, 0, town.bg).setOrigin(0).setAlpha(0.55);
    this.add.rectangle(0, 0, GAME_WIDTH, 270, 0x0d0f1a, 0.35).setOrigin(0);
    addText(this, 10, 4, town.name, { color: COLORS.accent, bold: true });
    this.layer = this.add.container(0, 0);
    this.redraw();
    drawJourneyNav(this, { scene: 'Town', data: { town: this.townId, facility: this.facility } });
    void this.openingScenes();
  }

  /** 처음 들어오면 도착 장면(합류 등 이야기 효과를 먼저 적용), 이어서 지금 열린 시설의 첫 대사. */
  private async openingScenes(): Promise<void> {
    const nodeId = WORLD.towns[this.townId].node;
    const eff = arriveEffects(this.save, nodeId);
    if (eff) storeSave(this.save);
    await this.play(`arrive.${nodeId}`);
    if (eff?.notes.length) {
      if (eff.joined.length) playSfx('levelup');
      this.note = eff.notes.join(' · ');
      this.redraw();
    }
    await this.play(`facility.${this.townId}.${this.facility}`);
  }

  private async play(key: string): Promise<void> {
    const lines = takeScene(this.save, key);
    if (!lines) return;
    storeSave(this.save);
    await playLines(this, lines, this.save);
  }

  private redraw(): void {
    this.layer.removeAll(true);
    const L = this.layer;
    const town = WORLD.towns[this.townId];
    drawJourneyBar(this, this.save, L);
    L.add(addText(this, 10, 20, town.desc, { size: 'small', color: COLORS.silver }));

    town.facilities.forEach((f, i) =>
      L.add(
        addButton(this, 54, 44 + i * 21, FACILITY_NAMES[f], () => this.open(f), {
          width: 96,
          height: 18,
          size: 'small',
          highlight: f === this.facility,
        }),
      ),
    );
    L.add(addButton(this, 54, 44 + town.facilities.length * 21 + 6, '마을 나가기 ▶', () => this.scene.start('Map'), { width: 96, height: 18, size: 'small' }));

    L.add(addPanel(this, 108, 36, 366, 212, 0.9));
    switch (this.facility) {
      case 'shop':
        this.drawShop();
        break;
      case 'smith':
        this.drawSmith();
        break;
      case 'clinic':
        this.drawClinic();
        break;
      case 'inn':
        this.drawInn();
        break;
      case 'board':
        this.drawBoard();
        break;
      case 'gamble':
        this.drawGamble();
        break;
      case 'craft':
        this.drawCraft();
        break;
    }
    if (this.note) L.add(addText(this, 116, 226, this.note, { size: 'small', color: COLORS.accent }).setWordWrapWidth(352, true));
  }

  private open(f: Facility): void {
    this.facility = f;
    this.note = '';
    this.dice = null;
    this.redraw();
    void this.play(`facility.${this.townId}.${f}`);
  }

  private done(r: Result, okNote?: string): void {
    if (r.ok) storeSave(this.save);
    playSfx(r.ok ? 'ui.coin' : 'ui.error');
    this.note = r.ok ? (r.note ?? okNote ?? '') : (r.reason ?? '');
    this.redraw();
  }

  /** 의뢰를 받거나 보고하면, 처음 한 번은 의뢰인과의 짧은 대화가 나온다. */
  private questDone(r: Result, scene: string, okNote?: string): void {
    this.done(r, okNote);
    if (r.ok) void this.play(scene);
  }

  private title(text: string, right?: string): void {
    this.layer.add(addText(this, 116, 40, text, { color: COLORS.accent }));
    if (right) this.layer.add(addText(this, 466, 43, right, { size: 'small', color: COLORS.dim, originX: 1 }));
  }

  private row(i: number, label: string, right: string, onTap: () => void, opts: { disabled?: boolean; y0?: number } = {}): void {
    this.layer.add(
      addButton(this, 290, (opts.y0 ?? 66) + i * 17, label, onTap, {
        width: 352,
        height: 15,
        size: 'small',
        align: 'left',
        right,
        disabled: opts.disabled,
        onDisabledTap: onTap,
      }),
    );
  }

  private drawShop(): void {
    const town = WORLD.towns[this.townId];
    const rin = inFront(this.save, 'rin');
    const rinNote = isJoined(this.save, 'rin') ? (rin ? '린이 인사해서 1할 싸다' : '린이 함께 오면 1할 싸다') : undefined;
    this.title('잡화점 · 시장', rinNote);
    this.layer.add(addButton(this, 140, 60, '사기', () => ((this.shopTab = 'buy'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'buy' }));
    this.layer.add(addButton(this, 200, 60, '팔기', () => ((this.shopTab = 'sell'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'sell' }));
    if (this.shopTab === 'buy') {
      town.shop.filter((id) => itemVisible(this.save, id)).forEach((id, i) => {
        const def = GAME_DATA.items[id];
        this.row(i, `${def.name} — ${this.have(id)}`, formatMoney(priceOf(this.save, id, this.townId)), () => this.done(buy(this.save, id, this.townId), `${josa(def.name, '을')} 샀다`), { y0: 80 });
      });
      return;
    }
    const goods = Object.entries(this.save.journey.items).filter(([id, n]) => n > 0 && GAME_DATA.items[id]?.sell);
    if (!goods.length) this.layer.add(addText(this, 116, 80, '팔 것이 없다 — 가죽·엄니·고철·약초는 시장에서 산다', { size: 'small', color: COLORS.dim }));
    goods.slice(0, 9).forEach(([id, n], i) => {
      const def = GAME_DATA.items[id];
      this.row(i, `${def.name} ×${n}`, `${formatMoney(def.sell!)}에 팔기`, () => this.done(sell(this.save, id), `${josa(def.name, '을')} 팔았다`), { y0: 80 });
    });
  }

  /** 가진 수: 식량은 일행, 시약·예물은 동료의 자원, 나머지는 가방 */
  private have(id: string): string {
    const def = GAME_DATA.items[id];
    if (def.supply?.resource === 'food') return `가진 것 ${this.save.journey.food}`;
    if (def.supply?.member) {
      const { member, resource } = def.supply;
      return `${GAME_DATA.characters[member].name} ${resourceOf(this.save, member, resource)}/${GAME_DATA.characters[member].resources[resource]}`;
    }
    return `가방 ${this.save.journey.items[id] ?? 0}`;
  }

  private drawSmith(): void {
    const town = WORLD.towns[this.townId];
    this.title('대장간', '장착: 가방 또는 「동료 · 술법」 → 장비');
    const staff = resourceOf(this.save, 'kelly', 'staff');
    this.row(0, `지팡이 수리 — 지금 ${staff}/100${staff === 0 ? ' (금이 갔다)' : ''}`, formatMoney(ECONOMY.staffRepair), () => this.done(repairStaff(this.save), '지팡이를 고쳤다 — 금도 메웠다'));
    (town.smith ?? []).forEach((id, i) => {
      const def = GAME_DATA.items[id];
      const stats = Object.entries(def.stats ?? {})
        .map(([k, v]) => `${({ hp: 'HP', atk: '공격', def: '방어', mag: '술력', spd: '속도' } as Record<string, string>)[k]}${v > 0 ? '+' : ''}${v}`)
        .join(' ');
      this.row(i + 1, `[${SLOT_NAMES[def.slot!]}] ${def.name} — ${stats}${def.notFor?.includes('kelly') ? ' (켈리 제외)' : ''}`, formatMoney(priceOf(this.save, id, this.townId)), () => this.done(buy(this.save, id, this.townId), `${josa(def.name, '을')} 샀다 — 가방에서 바로 입힐 수 있다`));
    });
  }

  private drawClinic(): void {
    this.title('의원');
    const lumps = this.save.members.bart.lumps;
    this.row(0, `바르트의 혹 떼기 — ${lumps}개 (뗀 혹은 시약으로 돌아온다)`, lumps ? formatMoney(lumps * ECONOMY.lumpRemoval) : '없음', () => this.done(removeLumps(this.save)), { disabled: !lumps });
    this.layer.add(addText(this, 116, 84, '피로·HP는 여관에서 쉬면 풀린다. 침식도 여관에서 0이 된다.', { size: 'small', color: COLORS.dim }));
    this.drawBodies(104);
  }

  private drawInn(): void {
    const town = WORLD.towns[this.townId];
    this.title('여관', `1박 ${formatMoney(town.innPrice)}`);
    this.row(0, '묵는다 — 전원 HP 가득, 피로·침식 0, 하루가 지나고 걸음이 다시 찬다', formatMoney(town.innPrice), () => this.done(rest(this.save, this.townId, Math.random)));
    const broke = this.save.journey.money < town.innPrice;
    this.row(1, `성 밖 노숙 — 돈이 모자랄 때만. 식량 ${campFoodCost(this.save)}로 HP +${Math.round(ECONOMY.campHeal * 100)}%, 하루가 지난다`, broke ? '노숙' : '돈이 있다', () => this.done(camp(this.save, Math.random)), { disabled: !broke });
    this.drawBodies(101);
  }

  /** 동료의 몸 상태(HP·피로·혹·침식) — 합류한 동료만 */
  private drawBodies(y: number): void {
    joinedIds(this.save).forEach((id, i) => {
      const m = this.save.members[id];
      const extra = [m.fatigue ? `피로 ${m.fatigue}` : '', m.lumps ? `혹 ${m.lumps}` : '', GAME_DATA.characters[id].erodes ? `침식 ${m.erosion}` : '']
        .filter((s) => s)
        .join(' · ');
      const front = this.save.formation.slice(0, MAX_FRONT).includes(id) ? '출전' : '대기';
      this.layer.add(
        addText(this, 116, y + i * 14, `${GAME_DATA.characters[id].name} Lv${m.level} (${front})  HP ${hpOf(this.save, id)}/${maxHpOf(this.save, id)}  ${extra}`, {
          size: 'small',
          color: m.fatigue ? COLORS.bad : COLORS.silver,
        }),
      );
    });
  }

  private drawBoard(): void {
    const j = this.save.journey;
    const obelNote = isJoined(this.save, 'obel') ? ' · 오벨 출전 시 보수 +20%' : '';
    this.title('의뢰소', `받은 의뢰 ${Object.keys(j.quests).length}/${ECONOMY.maxQuests}${obelNote}`);
    const quests = questsOfTown(this.townId, this.save);
    quests.forEach((id, i) => {
      const q = WORLD.quests[id];
      const st = j.quests[id];
      const reward = [q.reward.money ? formatMoney(q.reward.money) : '', q.reward.food ? `식량 ${q.reward.food}` : '', ...Object.entries(q.reward.items ?? {}).map(([it, n]) => `${GAME_DATA.items[it].name} ${n}`)]
        .filter((s) => s)
        .join(' · ');
      let state: string;
      let onTap: () => void;
      if (j.done.includes(id)) {
        state = '끝냄';
        onTap = () => this.done({ ok: false, reason: '이미 끝낸 의뢰다' });
      } else if (!st) {
        state = '받기';
        onTap = () => this.questDone(acceptQuest(this.save, id), `quest.${id}.accept`, `받았다 — ${q.desc}`);
      } else if (canTurnIn(this.save, id).ok) {
        state = st.status === 'half' ? '보고(절반)' : '보고';
        onTap = () => this.questDone(turnIn(this.save, id), `quest.${id}.report`);
      } else {
        state = '진행 중';
        onTap = () => this.done({ ok: false, reason: `${q.desc} — ${canTurnIn(this.save, id).reason}` });
      }
      const where = q.node ? ` @${WORLD.map.nodes[q.node].name}` : '';
      this.row(i, `${q.name}${where} — ${reward}`, state, onTap);
    });
    this.layer.add(addText(this, 116, 66 + quests.length * 17 + 6, '전투 의뢰는 지도에서 그 지점에 가서 「의뢰 전투」. 납품은 물건을 가지고 와서 보고.', { size: 'small', color: COLORS.dim }).setWordWrapWidth(352, true));
  }

  private drawGamble(): void {
    const j = this.save.journey;
    const plays = j.gambleDay === j.day ? j.gamblePlays : 0;
    this.title('도박장 — 주사위 셋', `오늘 ${ECONOMY.gamblePlays - plays}판 남음`);
    this.layer.add(addText(this, 116, 60, '합이 11~18이면 「높음」, 3~10이면 「낮음」. 맞히면 판돈의 두 배. 셋이 같으면 집이 먹는다.', { size: 'small', color: COLORS.silver }).setWordWrapWidth(352, true));
    const nika = inFront(this.save, 'nika');
    const nikaNote = nika
      ? `니카: 「높음도 낮음도 ${halPunRi(gambleOdds())}예요. 셋이 같은 눈 때문에 반이 안 돼요.」`
      : isJoined(this.save, 'nika')
        ? '(니카가 함께 오면 확률을 말해 준다)'
        : '';
    this.layer.add(
      addText(this, 116, 88, nikaNote, {
        size: 'small',
        color: nika ? COLORS.good : COLORS.dim,
      }),
    );
    ECONOMY.gambleBets.forEach((bet, i) =>
      this.layer.add(addButton(this, 150 + i * 62, 116, `${formatMoney(bet)}`, () => ((this.bet = bet), this.redraw()), { width: 58, height: 16, size: 'small', highlight: this.bet === bet })),
    );
    this.layer.add(addButton(this, 200, 142, '높음에 건다', () => this.roll('high'), { width: 120, height: 20 }));
    this.layer.add(addButton(this, 330, 142, '낮음에 건다', () => this.roll('low'), { width: 120, height: 20 }));
    if (this.dice) {
      const sum = this.dice[0] + this.dice[1] + this.dice[2];
      this.layer.add(addText(this, 290, 172, `주사위 ${this.dice.join(' · ')}  = ${sum}`, { size: 'title', color: COLORS.text, originX: 0.5 }));
    }
  }

  private roll(guess: 'high' | 'low'): void {
    const r = gamble(this.save, this.bet, guess, Math.random);
    if (!r.ok) return this.done(r);
    this.dice = r.dice!;
    this.done(r, r.win ? `맞혔다! ${josa(formatMoney(this.bet * 2), '을')} 받았다` : r.note ?? `틀렸다 — ${josa(formatMoney(this.bet), '을')} 잃었다`);
  }

  private drawCraft(): void {
    this.title('조합대 — 바르트', '재료는 채집·전리품으로');
    const recipes = recipesShown(this.save);
    recipes.forEach((id, i) => {
      const r = WORLD.recipes[id];
      const inputs = Object.entries(r.inputs).map(([it, n]) => `${GAME_DATA.items[it].name} ${this.save.journey.items[it] ?? 0}/${n}`).join(', ');
      const out = Object.entries(r.output).map(([it, n]) => `${GAME_DATA.items[it].name} ${n}`).join(', ');
      this.row(i, `${r.name}: ${inputs} → ${out}`, '만들기', () => this.done(craft(this.save, id), `${josa(out, '을')} 만들었다`));
    });
    if (recipes.includes('r_waterproof')) {
      this.layer.add(addText(this, 116, 66 + recipes.length * 17 + 8, '방수 먹임: 비 오는 날 전투마다 하나씩 저절로 써서 오벨의 계약서가 젖지 않는다.', { size: 'small', color: COLORS.dim }).setWordWrapWidth(352, true));
    }
  }
}
