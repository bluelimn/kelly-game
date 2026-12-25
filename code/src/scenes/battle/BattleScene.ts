import { fitScale, queueLazy } from '../../assets';
import * as Phaser from 'phaser';
import { GAME_DATA } from '../../battle/data';
import { Battle, ELEMENT_NAMES, GAUGE_LEVELS, LUMP, MEASURE, NET_RELEASE, scaleValue } from '../../battle/engine';
import { mulberry32 } from '../../battle/rng';
import type { BattleEvent, Combatant, Command, Kind, MeasureMode, Outcome, SkillDef } from '../../battle/types';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../../config';
import { applyBattle, type BattleContext, type BattleSummary } from '../../game/journey';
import { battleBgm } from '../../game/bgm';
import { battleSetup, loadSave, storeSave } from '../../game/progress';
import { affinityBadge } from '../../ui/affinity';
import { addButton } from '../../ui/button';
import { addPanel } from '../../ui/panel';
import { addText, type TextSize } from '../../ui/text';
import { halPun, josa } from '../../ui/josa';
import { currentZoom, fitCamera } from '../../viewport';
import { bgAmbience, MOODS } from '../../visual/ambience';
import { addCloudShadows, addForeground, addLights, addParticles, addVignette, applyBackdrop, burst, fpsGuard, makeBurst, moodTint } from '../../visual/fx';
import { afterimage, ensureMoveTextures, impact, magicCircle, packRun, travel, type FxCtx, type Pt } from '../../visual/battlefx';
import { fxOn } from '../../visual/settings';
import { enemyFx, fallbackFx, HIT_IMPACTS, SKILL_FX, type Impact, type MoveFx } from '../../visual/skillfx';
import { drawOrderBar, drawPartyPanel } from './hud';
import { enemySlots, ESCORT_SLOT, GUEST_EXTRA_SLOT, MENU_W, MENU_X, MSG_H, MSG_Y, PANEL_H, PANEL_Y, PARTY_SLOTS } from './layout';
import { playBgm, playJingle, playSfx, type SfxKey } from '../../audio';

interface Shown {
  hp: number;
  breakPts: number;
  broken: boolean;
}

interface UnitView {
  c: Combatant;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Ellipse;
  home: { x: number; y: number };
  shown: Shown;
  label?: Phaser.GameObjects.Container;
  statusText?: Phaser.GameObjects.Text;
  /** 한 번에 둘: 뒤에서 기다린다고 어둡게 칠해 두었다 */
  dimmed?: boolean;
}

type SkillDraft = { type: 'skill'; skill: string; gauge?: number; measure?: MeasureMode };
type ItemDraft = { type: 'item'; item: string };
type Draft = { type: 'attack' } | SkillDraft | ItemDraft;

type MenuState =
  | { kind: 'commands' }
  | { kind: 'skills' }
  | { kind: 'items' }
  | { kind: 'itemBill'; item: string; target: string }
  | { kind: 'gauge'; draft: SkillDraft }
  | { kind: 'measure'; draft: SkillDraft }
  | { kind: 'target'; draft: Draft; side: 'enemy' | 'party'; ids: string[] }
  | { kind: 'swapOut' }
  | { kind: 'swapIn'; out: string }
  | { kind: 'shareBill' }
  | { kind: 'sharePartner'; uid: number };

export interface BattleSceneData {
  encounter: string;
  seed?: number;
  /** 여정 전투(몸·가방·날씨를 들고 와서 결과를 남긴다) / 전투 시험(가득 찬 몸, 경험치만) */
  ctx?: BattleContext;
}

const BROKEN_TINT = 0x8a8aa0;
/** 전투 시트의 동작 칸(0·1 = 대기) — tools/gen_anims.py */
const POSE_FRAME = { attack: 2, cast: 3, hit: 4, ko: 5 } as const;
type Pose = keyof typeof POSE_FRAME | 'idle';
const RESOURCE_NAMES: Record<string, string> = {
  staff: '지팡이',
  reagent: '시약',
  hp: 'HP',
  offering: '예물',
  food: '식량',
  paper: '부적 종이',
};
const FIELD_NAMES: Record<string, string> = { ttuksae: '뚝새', gate: '외길의 문' };

/** 유안의 오자 확률: 니카가 있으면 할·푼으로, 없으면 말로 */
function misfireOdds(p: number, exact: boolean): string {
  return exact ? halPun(p) : p >= 0.3 ? '잦음' : p >= 0.15 ? '가끔' : '드묾';
}

/** 물러가게 한 것(레크의 「계약서.」 · 린이 인사해 둔 돌담 · 헤델) */
const WITHDRAW_TEXT: Record<string, string> = {
  lek: '레크: 「계약서.」 — 회색 외투는 적을 것이 없다. 추적대가 개를 불러들이고 물러간다',
  wall: '오래 참은 숨을 내쉬는 소리 — 밤새 인사받은 돌담이 늦게 대답했다. 끝자락이 내려앉아 돌들이 틈을 메운다',
  hedel: '종이를 쥔 사내가 뛰어든다 — 「내리— 내리시오! 부탁하러 왔소!」 인부들이 몽둥이를 내린다',
  arno: '아르노 키스: 「칼 넣게. 배가 먼저네.」 — 「생사 불문입니다.」 「적어서 올리게.」 집검관이 칼을 넣는다',
  noma: '한 노마: 「일어서지도 못하는 것들을 베어서 명부에 무엇이라 적겠느냐.」 — 「손대지 마라. 노마 가문의 수배다. 길 위에서 잡는다.」 장화 자국이 서쪽으로',
  wieg: '위그: 「종이는 회수과 것입니다.」 — 「…알아.」 위그가 일곱을 세고, 칼을 뽑지 않고 돌아선다. 「이행을 확인한다. 돌아가라.」',
};
/** 규칙 안내 한 줄 — 누가 물러가게 하나 */
const WITHDRAW_WHO: Record<string, string> = {
  lek: '레크 「계약서.」',
  wall: '돌담이 대답한다',
  hedel: '헤델 「부탁하러 왔소!」',
  arno: '아르노 「배가 먼저네」',
  noma: '한 노마 「길 위에서 잡는다」',
  wieg: '위그가 돌아선다',
};

/** 끝내는 술법이 들었을 때의 한 줄(판자 깨기 · 굴림 · 쇠먹이) */
const FINISH_SET: Record<string, string> = {
  kelly_planks: '판자 석 장이 한꺼번에 갔다 — 이 라운드가 끝나면 우두머리가 손을 내린다',
  obel_gulim: '맨 앞 수레를 끌어안고 굴림이 구른다 — 열두 대가 줄줄이 미끄러진다. 이 라운드가 끝나면 길이 빈다',
  obel_feast: '쇠먹이가 솥부터 — 칼도 쇠뇌 걸쇠도 한 뼘씩 먹혔다. 이 라운드가 끝나면 모두 발을 멈춘다',
  kelly_sixth: '열린 쪽으로만 — 쐐기 바위가 이 빠지듯 빠지고 흙더미가 문짝처럼 골짜기로. 한 번 터진 것이 네 번 울린다. 이 라운드가 끝나면 수비대가 문을 비운다',
  kelly_aim: '가슴 앞 한 뼘에서 폭발이 문짝처럼 위로 꺾여 하늘로 — 칼이 해를 한 번 가렸다. 이 라운드가 끝나면 물러간다',
  kelly_contact: '손을 더 꽉, 전부를 쥔 나무로 — 지팡이 끝을 칼날 가운데에. 칼이 비앙카의 손을 떠나 바퀴 자국에 꽂혔다',
  kelly_tip: '장대를 쥐고 중량 — 짐칸이 뒤로 기울고 끌채가 들려 말 둘이 뒷발로 선다. 자루가 쏟아진다. 이 라운드가 끝나면 짐칸째 서쪽으로',
  kelly_close: '펴진 손바닥으로 문짝을 민다 — 다섯, 강화 없이. 할머니가 창 자루를 빗장에 건다. 이 라운드가 끝나면 문이 닫힌다',
  'c19_hands:obel_gulim': '「굴림. 제1조!」 — 노마 · 위그 · 회색 외투 · 쇠틀이 한 덩어리로 비탈 아래로. 엎드린 켈리 「…번호야?」 요 노마 「…엄마가 지었어.」',
};
/** 세 손: 켈리를 노린 공격을 막은 무리의 한마디 */
const RIVAL_LINES: Record<string, string> = {
  noma: '「생사 불문! 노마 가문의 수배다!」',
  recovery: '「회수합니다 — 산 채로.」',
  academy: '「쏘지 마십시오. 표본입니다.」',
};

/** 혹이 붙을 때 속도가 더 떨어지는지(최대치에 닿으면 더 떨어지지 않는다). */
function lumpNote(total: number): string {
  return total * LUMP.spdPer <= LUMP.maxPenalty ? `혹 +1(속도 −${LUMP.spdPer})` : '혹 +1';
}

function tenths(p: number): string {
  return `${Math.round(p * 10)}할`;
}

/** 니카가 없으면 확률을 말로만 짐작한다. */
function roughOdds(p: number): string {
  return p >= 0.6 ? '높음' : p >= 0.3 ? '반반' : '낮음';
}

/** 전투 이벤트마다 울릴 효과음(상태 걸림은 장면에서 좋고 나쁨을 보고 고른다). */
function sfxFor(e: BattleEvent): SfxKey | null {
  switch (e.t) {
    case 'damage':
      return e.lucky ? 'lucky' : e.explosion ? 'blast.mid' : e.aff === 'strong' ? 'staff.strong' : 'staff.hit';
    case 'miss':
    case 'resist':
      return 'miss';
    case 'broken':
    case 'outOfFuel':
      return 'break';
    case 'heal':
      return 'heal';
    case 'ko':
      return 'ko';
    case 'summon':
    case 'fieldOn':
      return 'summon';
    case 'billArrive':
      return 'bill.arrive';
    case 'backfire':
      return 'backfire';
    case 'guard':
      return 'barrier';
    case 'pacify':
      return e.ok ? 'pacify' : 'miss';
    case 'flee':
      return e.ok ? 'flee' : 'ui.error';
    case 'item':
      return 'item';
    case 'steal':
      return 'steal';
    case 'recover':
      return 'ui.coin';
    case 'capture':
      return e.ok ? 'summon' : 'ui.error';
    case 'staffCracked':
      return 'staff.crack';
    case 'strike':
      return 'blast.big';
    case 'overflow':
      return 'blast.small';
    case 'charge':
      return 'debuff';
    case 'peck':
    case 'billHurt':
      return 'staff.hit';
    case 'holdOut':
      return 'levelup';
    case 'stickSnap':
      return 'staff.crack';
    case 'unwrap':
      return 'item';
    case 'propScale':
      return 'barrier';
    case 'stopped':
      return 'break';
    case 'bank':
      return 'staff.crack';
    case 'shield':
      return 'ui.error';
    case 'scribe':
    case 'lure':
    case 'howl':
    case 'withdraw':
      return 'summon';
    case 'escape':
      return 'flee';
    case 'misfire':
      return 'backfire';
    case 'gate':
      return 'barrier';
    case 'surrender':
      return 'levelup';
    case 'react':
      return 'barrier';
    case 'release':
      return 'item';
    case 'cowed':
      return 'flee';
    case 'stepUp':
      return 'debuff';
    case 'finishSet':
      return 'summon';
    case 'finish':
    case 'tallyDone':
      return 'levelup';
    case 'tally':
      return 'ui.coin';
    case 'mustFall':
      return 'ui.error';
    case 'bowl':
      return 'item';
    case 'sweep':
      return 'blast.big';
    case 'sixthShare':
      return 'summon';
    case 'ward':
    case 'rivalBlock':
      return 'barrier';
    case 'chain':
      return 'break';
    case 'kneel':
      return 'levelup';
    case 'intercept':
      return 'debuff';
    default:
      return null;
  }
}

/**
 * 전투 화면. 규칙은 Battle(엔진)이 정하고, 이 장면은 이벤트를 차례로 연출하고 명령을 받는다.
 */
export class BattleScene extends Phaser.Scene {
  private battle!: Battle;
  private encounterId = '';
  private seed = 0;
  private ctx: BattleContext = { mode: 'test' };
  private views = new Map<string, UnitView>();
  private orderLayer!: Phaser.GameObjects.Container;
  private partyLayer!: Phaser.GameObjects.Container;
  private menuLayer!: Phaser.GameObjects.Container;
  private targetLayer!: Phaser.GameObjects.Container;
  private message!: Phaser.GameObjects.Text;
  private messagePanel!: Phaser.GameObjects.Rectangle;
  private fieldText!: Phaser.GameObjects.Text;
  private fieldSprite: Phaser.GameObjects.Sprite | null = null;
  private turnCursor!: Phaser.GameObjects.Image;
  private menuStack: MenuState[] = [];
  private popupOffsets = new Map<string, number>();
  private lastEvent: BattleEvent | null = null;
  /** 시간대 색(밤은 푸르게) — 인물에 곱한다. 번쩍인 뒤 · 일어난 뒤 이 색으로 돌아온다. */
  private unitTint = 0xffffff;
  private sparks: Phaser.GameObjects.Particles.ParticleEmitter | null = null;
  private shards: Phaser.GameObjects.Particles.ParticleEmitter | null = null;
  /** 「▶▶」 빠르게 — 멈춤 · 컷인을 짧게 */
  private fast = false;
  /** 지금 행동(act)이 닿는 전투원 — 뒤따르는 피해 · 회복 · 상태 줄에서 미리 읽는다(설계서 20.11) */
  private actTargets: string[] = [];
  /** 그 가운데 맞힌 것(피해 · 빗나감) — 같은 대상을 여러 번 치면 여러 번 */
  private actHits: string[] = [];
  /** 달려간 전투원(넉백이 그 몸을 제자리로 끌어오지 않게) */
  private dashing = new Set<string>();

  constructor() {
    super('Battle');
  }

  init(data: BattleSceneData): void {
    this.encounterId = data.encounter;
    this.seed = data.seed ?? Math.floor(Math.random() * 2 ** 31);
    this.ctx = data.ctx ?? { mode: 'test' };
    this.views = new Map();
    this.menuStack = [];
    this.popupOffsets = new Map();
    this.lastEvent = null;
    this.fieldSprite = null;
    this.unitTint = 0xffffff;
    this.sparks = null;
    this.shards = null;
    this.fast = false;
    this.actTargets = [];
    this.actHits = [];
    this.dashing = new Set();
  }

  /** 이 전투의 배경만 불러온다(앞 장면의 배경류 그림은 버린다 — 설계서 24.4) */
  preload(): void {
    queueLazy(this, [GAME_DATA.encounters[this.encounterId]?.bg]);
  }

  create(): void {
    fitCamera(this);
    const enc = GAME_DATA.encounters[this.encounterId];
    const { front, opts, useWaterproof } = battleSetup(loadSave(), { fresh: this.ctx.mode === 'test', encounter: this.encounterId });
    this.ctx = { ...this.ctx, waterproof: useWaterproof };
    this.battle = new Battle(enc, mulberry32(this.seed), GAME_DATA, front, opts);
    this.time.timeScale = 1;
    this.tweens.timeScale = 1;

    // 배경: 원근 흐림 · 빛 번짐(배경에만) → 불빛 · 구름 그림자 · 가장자리 어둡게 → 인물(시간대 색) → 입자 · 앞쪽 테(설계서 20.2 · 20.5)
    const amb = bgAmbience(enc.bg);
    const bg = fitScale(this.add.image(0, 0, enc.bg)).setOrigin(0);
    const dropFilters = applyBackdrop(this, bg, amb);
    const field = { x: 0, y: MSG_Y + MSG_H, w: GAME_WIDTH, h: PANEL_Y - MSG_Y - MSG_H };
    addLights(this, amb.lights, 1);
    addCloudShadows(this, amb.clouds, field, 1.5);
    addVignette(this, { x: 0, y: 0, w: GAME_WIDTH, h: GAME_HEIGHT }, MOODS[amb.mood].vignette, 3);
    this.unitTint = moodTint(amb);
    this.createUnits();
    addParticles(this, amb.particles, { x: 0, y: 16, w: GAME_WIDTH, h: PANEL_Y - 16 }, 25, this.battle.weather === 'rain');
    addForeground(this, amb.fg, field, 28);
    fpsGuard(this, dropFilters);
    if (fxOn()) {
      this.sparks = makeBurst(this, 'fx.dot2', 45);
      this.shards = makeBurst(this, 'fx.shard', 45);
    }
    playBgm(battleBgm(this.encounterId, !!enc.noEscape || this.battle.enemies.some((e) => GAME_DATA.enemies[e.defId]?.boss)));

    this.add.rectangle(0, 0, GAME_WIDTH, 16, 0x0d0f1a, 0.8).setOrigin(0).setDepth(30);
    this.orderLayer = this.add.container(0, 0).setDepth(31);
    this.messagePanel = addPanel(this, 0, MSG_Y, GAME_WIDTH, MSG_H, 0.6).setDepth(30);
    this.message = addText(this, GAME_WIDTH / 2, MSG_Y + 1, '', { originX: 0.5 }).setDepth(31).setAlign('center');
    const elements = this.battle.elements.map((e) => ELEMENT_NAMES[e]).join('·');
    const rain = this.battle.weather === 'rain' ? ` · 비${this.battle.contractsWet ? '(계약서 젖음)' : ''}` : '';
    addText(this, GAME_WIDTH - 4, MSG_Y + MSG_H + 2, `원소 ${elements}${rain}`, { size: 'small', color: COLORS.dim, originX: 1 }).setDepth(29);
    this.fieldText = addText(this, GAME_WIDTH - 4, MSG_Y + MSG_H + 13, '', { size: 'small', color: COLORS.accent, originX: 1 }).setDepth(29);
    this.createSpeedToggle();

    addPanel(this, 0, PANEL_Y, GAME_WIDTH, PANEL_H, 0.92).setDepth(30);
    this.add.rectangle(MENU_X + MENU_W + 1, PANEL_Y + 4, 1, PANEL_H - 8, COLORS.border).setOrigin(0).setDepth(30);
    this.partyLayer = this.add.container(0, 0).setDepth(31);
    this.menuLayer = this.add.container(0, 0).setDepth(32);
    this.targetLayer = this.add.container(0, 0).setDepth(40);
    this.turnCursor = this.add.image(0, 0, 'ui.cursor').setOrigin(0.5, 1).setDepth(41).setVisible(false);
    this.tweens.add({ targets: this.turnCursor, y: '-=3', duration: 400, yoyo: true, repeat: -1 });

    this.refreshHud();
    const opening: string[] = [this.ctx.ambush ? `기습! ${enc.name} — 편성을 바꿀 틈이 없었다` : `${enc.name} — ${enc.desc}`];
    if (this.battle.starving) opening.push('굶주림 — 켈리 강화 위력 -30%, 최대 HP -20%');
    if (this.ctx.waterproof) opening.push('비 — 방수 먹임을 하나 써서 계약서를 지켰다');
    this.say(opening.join(' · '));
    this.cameras.main.fadeIn(300, 0, 0, 0);
    this.time.delayedCall(900, () => void this.run());
  }

  // ───────── 진행 ─────────

  private async run(): Promise<void> {
    for (let guard = 0; guard < 1000; guard++) {
      const step = this.battle.step();
      if (step.kind === 'events') {
        await this.play(step.events);
        continue;
      }
      if (step.kind === 'playerTurn') {
        this.beginPlayerTurn(step.actor);
        return;
      }
      await this.finish(step.outcome);
      return;
    }
  }

  private beginPlayerTurn(actor: Combatant): void {
    this.refreshHud();
    this.say(`${actor.name}의 차례`);
    const v = this.views.get(actor.id);
    if (v) this.turnCursor.setPosition(v.home.x, v.home.y - v.sprite.displayHeight - 2).setVisible(true);
    this.menuStack = [{ kind: 'commands' }];
    this.drawMenu();
  }

  private async submit(cmd: Command): Promise<void> {
    this.clearMenu();
    let events: BattleEvent[];
    try {
      events = this.battle.submit(cmd);
    } catch (err) {
      this.say((err as Error).message);
      this.drawMenu();
      return;
    }
    this.turnCursor.setVisible(false);
    await this.play(events);
    void this.run();
  }

  /** 나눠 지기는 행동을 쓰지 않는다 — 연출이 끝나면 같은 동료의 명령으로 돌아온다. */
  private async share(uid: number, partner: string): Promise<void> {
    this.clearMenu();
    let events: BattleEvent[];
    try {
      events = this.battle.shareBill(uid, partner);
    } catch (err) {
      this.say((err as Error).message);
      this.drawMenu();
      return;
    }
    await this.play(events);
    this.menuStack = [{ kind: 'commands' }];
    this.refreshHud();
    this.drawMenu();
  }

  private async finish(outcome: Outcome): Promise<void> {
    this.clearMenu();
    this.turnCursor.setVisible(false);
    const failed = this.battle.encounter.swamp ? '막지 못했다 — 징발대가 둑을 건넜다' : '지키지 못했다';
    this.say({ win: '승리', lose: '패배', fled: '도망쳤다', failed, routed: '패주 — 살아서 졌다' }[outcome]);
    if (outcome === 'win') playJingle('victory');
    else playBgm(null);

    // 이긴 전투: 끝까지 서 있던 출전 동료는 제 레벨에 맞춘 경험치, 대기석은 절반. 몸에 남는 것(혹·침식·외상)은 결과와 상관없이 남는다.
    // 여정이면 HP·자원·식량·가방·전리품·의뢰·이야기 진행까지 저장본에 남긴다(applyBattle). 패주는 경험치만.
    const lines = this.battle.settle();
    const exp = outcome === 'win' || outcome === 'routed' ? this.battle.expEarned() : 0;
    const summary: BattleSummary = {
      encounter: this.encounterId,
      outcome,
      lines,
      exp,
      enemies: this.battle.fought(),
      food: this.battle.food,
      items: { ...this.battle.items },
      captured: [...this.battle.captured],
      backfires: { ...this.battle.stats.backfires },
      summoned: [...this.battle.summoned],
      moneyLost: this.battle.moneyLost,
      carriedOff: this.battle.carriedOff,
      wreck: this.battle.stats.wreck,
      gaugeUses: { ...this.battle.stats.gaugeUses },
      paper: { ...this.battle.stats.paper },
      sleepless: this.battle.stats.sleepless,
      escortLost: this.battle.escortLost(),
    };
    const save = loadSave();
    const report = applyBattle(save, summary, this.ctx, Math.random);
    storeSave(save);
    const pacified = this.battle.enemies.filter((e) => e.away === 'pacified').length;
    const fled = this.battle.enemies.filter((e) => e.away === 'fled').length;

    await this.wait(900);
    this.cameras.main.fadeOut(400, 0, 0, 0);
    this.cameras.main.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () =>
      this.scene.start('BattleResult', {
        encounter: this.encounterId,
        outcome,
        rounds: this.battle.round,
        lines,
        exp,
        expBy: report.expBy,
        expGainers: report.expGainers,
        benchGainers: report.benchGainers,
        levelUps: report.levelUps,
        pacified,
        fled,
        ctx: this.ctx,
        loot: report.loot,
        notes: report.notes,
        wiped: report.wiped,
      }),
    );
  }

  // ───────── 연출 ─────────

  private async play(events: BattleEvent[]): Promise<void> {
    for (let i = 0; i < events.length; i++) {
      const e = events[i];
      if (e.t === 'act') this.readTargets(events, i);
      await this.playEvent(e);
      this.lastEvent = e;
      this.refreshHud();
    }
  }

  private async playEvent(e: BattleEvent): Promise<void> {
    const S = GAME_DATA.statuses;
    const sound = sfxFor(e);
    if (sound) playSfx(sound);
    switch (e.t) {
      case 'round':
        this.say(`제 ${e.round} 라운드`);
        await this.wait(450);
        return;
      case 'billArrive': {
        const where = this.views.has(e.who) ? '' : '(대기석) ';
        this.popup(e.who, `청구 도착 — ${S[e.status].name}`, COLORS.accent);
        this.say(`${where}${this.name(e.who)}에게 청구서가 도착했다: ${S[e.status].name} — ${S[e.status].desc}`);
        this.shake(e.who, 2);
        await this.wait(900);
        return;
      }
      case 'statusOn': {
        const def = S[e.status];
        if (def.form) this.setForm(e.who, def.form);
        const fromBill =
          this.lastEvent?.t === 'billArrive' && this.lastEvent.who === e.who && this.lastEvent.status === e.status;
        if (e.status === 'guard' || e.status === 'charging' || fromBill) return;
        playSfx(def.bad ? 'debuff' : 'buff');
        this.popup(e.who, def.short, def.bad ? COLORS.bad : COLORS.good, 'small');
        await this.wait(260);
        return;
      }
      case 'statusOff':
        if (S[e.status]?.form) {
          this.setForm(e.who, null);
          this.popup(e.who, `${S[e.status].name} 풀림`, COLORS.silver, 'small');
          await this.wait(400);
        }
        return;
      case 'breakRestore': {
        const v = this.view(e.who);
        v.shown.broken = false;
        v.shown.breakPts = v.c.breakMax;
        this.restTint(v);
        this.popup(e.who, '버팀 회복', COLORS.silver, 'small');
        await this.wait(450);
        return;
      }
      case 'skip': {
        const reason =
          e.reason === 'broken' ? '무너져 움직이지 못한다' : `${S[e.status ?? 'stiff'].name} — 차례를 건너뛴다`;
        this.popup(e.who, e.reason === 'broken' ? '무너져 있다' : S[e.status ?? 'stiff'].short, COLORS.dim, 'small');
        this.say(`${this.name(e.who)} — ${reason}`);
        await this.wait(650);
        return;
      }
      case 'act': {
        const label = e.gauge ? `${e.name} [눈금 ${e.gauge}]` : e.name;
        if (e.special) {
          // 적의 기술·방어는 이름표를 크게 띄우고 무엇을 하는지 알려 준다.
          const kindLabel = e.special.kind === 'skill' ? '기술' : '방어';
          this.say(`${this.name(e.who)}의 ${kindLabel} 「${e.name}」${e.special.desc ? ` — ${e.special.desc}` : ''}`);
          this.showActBanner(e.who, e.name, e.special.kind);
          if (fxOn()) {
            await this.perform(e);
            await this.wait(e.special.kind === 'skill' ? 600 : 350);
            return;
          }
          this.pose(e.who, this.actPose(e));
          await this.lunge(e.who);
          this.pose(e.who, 'idle');
          await this.wait(e.special.kind === 'skill' ? 900 : 600);
          return;
        }
        this.say(`${this.name(e.who)}: ${label}`);
        if (this.wantsCutIn(e)) await this.cutIn(e.who, e.gauge ? `${e.name} · 눈금 ${e.gauge}` : e.name);
        if (fxOn()) {
          await this.perform(e);
          return;
        }
        this.pose(e.who, this.actPose(e));
        await this.lunge(e.who);
        this.time.delayedCall(160, () => this.pose(e.who, 'idle'));
        return;
      }
      case 'charge':
        this.popup(e.who, '준비!', COLORS.bad);
        this.say(`${josa(this.name(e.who), '이')} ${josa(`「${e.name}」`, '을')} 준비한다 — 다음 차례: ${e.desc}. 무너뜨리거나 소리를 흩으면 끊긴다`);
        await this.wait(1100);
        return;
      case 'chargeLost':
        this.popup(e.who, '준비 끊김', COLORS.good, 'small');
        this.say(`${this.name(e.who)} — ${e.reason} 「${e.name}」 준비가 끊겼다`);
        await this.wait(800);
        return;
      case 'outOfFuel': {
        const v = this.views.get(e.who);
        v?.sprite.setTint(0x777788);
        this.popup(e.who, '연료 바닥!', COLORS.good);
        this.say(`연료가 떨어졌다 — ${josa(this.name(e.who), '이')} 철관이 되었다. 움직이지 못하고 받는 피해가 1.5배`);
        this.cameras.main.shake(250, 0.004);
        await this.wait(1200);
        return;
      }
      case 'deferred':
        this.popup(e.who, '달아서…', COLORS.silver, 'small');
        this.say(`${this.name(e.who)}: 「달아서 하지.」 — ${josa(e.name, '은')} 라운드 끝에`);
        await this.wait(800);
        return;
      case 'fizzle':
        this.say(`${this.name(e.who)}: ${e.name} — ${e.reason ?? '대상이 없다'}`);
        await this.wait(e.reason ? 900 : 650);
        return;
      case 'measure': {
        const v = this.views.get(e.who);
        if (e.result === 'careful') this.popup(e.who, '정확히 달았다 ×1.0', COLORS.good, 'small');
        else if (e.result === 'exact') this.popup(e.who, `정확. 위력 ×${e.mult}`, COLORS.strong, 'small');
        else if (e.result === 'surplus') {
          if (v) v.shown.hp = e.hp ?? v.shown.hp;
          this.popup(e.who, '잠깐. 2그램 남아.', COLORS.accent);
          this.popup(e.who, `${lumpNote(e.lumps ?? 0)} · HP −${e.hpLoss} · 위력 ×${e.mult}`, COLORS.bad, 'small');
          this.flash(e.who);
        } else {
          if (v) v.shown.hp = e.hp ?? v.shown.hp;
          this.popup(e.who, '모자람! 몸에서 가져갔다', COLORS.bad);
          this.popup(e.who, `HP −${e.hpLoss} · 위력 ×${e.mult}`, COLORS.bad, 'small');
          this.flash(e.who);
        }
        await this.wait(e.result === 'exact' || e.result === 'careful' ? 500 : 850);
        return;
      }
      case 'cost': {
        const v = this.views.get(e.who);
        if (e.resource === 'hp' && v) v.shown.hp = e.left;
        this.popup(e.who, `${RESOURCE_NAMES[e.resource] ?? e.resource} −${e.amount}`, e.resource === 'hp' ? COLORS.bad : '#c9a27a', 'small');
        await this.wait(250);
        return;
      }
      case 'scatter':
        if (e.outcome === 'miss') {
          this.popup(e.who, '빗나갔다 — 허공', COLORS.dim, 'small');
          this.say(`${this.name(e.who)}: 폭발이 허공으로 날아갔다`);
        } else if (e.outcome === 'ally') {
          this.popup(e.target!, '이쪽으로 왔다!', COLORS.bad, 'small');
          this.say(`조준이 빗나갔다 — ${this.name(e.target!)} 쪽으로 터진다!`);
        } else {
          this.say(`${this.name(e.target!)} 쪽으로 터진다`);
        }
        await this.wait(600);
        return;
      case 'misplace':
        this.popup(e.target, '결계에 갇혔다', COLORS.accent, 'small');
        this.say(`결계가 엉뚱한 자리에 섰다 — ${josa(this.name(e.target), '이')} 갇혔다`);
        this.shake(e.target, 2);
        await this.wait(800);
        return;
      case 'resupply': {
        const gains = e.gains.map((g) => `${RESOURCE_NAMES[g.resource] ?? g.resource} +${g.amount}`).join(' · ');
        this.popup(e.target, gains, COLORS.good, 'small');
        this.popup(e.who, lumpNote(e.lumps), COLORS.bad, 'small');
        this.say(`${this.name(e.who)}: ${this.name(e.target)}에게 변성 보급 — ${gains}`);
        await this.wait(800);
        return;
      }
      case 'billHurt': {
        const v = this.views.get(e.who);
        if (v) v.shown.hp = e.hp;
        this.popup(e.who, `−${e.amount}`, COLORS.bad);
        if (e.debt !== undefined) {
          this.say(`미뤄 둔 아픔(${e.debt})이 한꺼번에 왔다 — ${e.amount} 피해${e.hp <= 0 ? '. 버티지 못했다' : ''}`);
        }
        this.flash(e.who);
        await this.wait(e.debt !== undefined ? 900 : 450);
        return;
      }
      case 'endure':
        this.popup(e.who, `${e.taken ? 'HP −1만' : '버틴다'} — 미룬 아픔 +${e.stored}`, COLORS.accent, 'small');
        await this.wait(350);
        return;
      case 'overflow':
        this.view(e.who).shown.hp = e.hp;
        this.popup(e.who, `넘침! 손등 −${e.amount}`, COLORS.bad);
        this.flash(e.who);
        await this.wait(650);
        return;
      case 'staffCracked':
        this.popup(e.who, '지팡이에 금이 갔다', COLORS.accent);
        this.say('지팡이에 금이 갔다. 이제부터 넘친 힘은 손으로 돌아온다.');
        await this.wait(1000);
        return;
      case 'damage': {
        const v = this.view(e.who);
        v.shown.hp = e.hp;
        v.shown.breakPts = e.breakPts;
        this.flash(e.who);
        if (fxOn()) this.knock(e.who, e.amount >= v.c.maxHp * 0.15);
        else this.shake(e.who, 2);
        if (e.hp > 0) this.pose(e.who, 'hit', 260);
        if (e.explosion) {
          this.popup(e.who, '펑!', '#ff9a4a');
          // 화약이 켈리의 한 방에 터진다
          if (fxOn()) {
            ensureMoveTextures(this);
            const s = this.spotOf(v);
            void impact({ scene: this, k: 1, depth: 46 }, 'explosion', s.p, 0xff8a3a, { dir: v.c.side === 'enemy' ? -1 : 1, feet: s.feet });
          }
        }
        if (e.lucky) {
          this.popup(e.who, '대박!', COLORS.strong);
          this.say(`대박! — ${this.name(e.from)}에게 운이 몰렸다`);
        }
        if (e.aff === 'strong') this.popup(e.who, '효과적!', COLORS.good, 'small');
        const color = e.aff === 'strong' ? COLORS.strong : e.aff === 'weak' ? COLORS.dim : COLORS.text;
        // 손맛(설계서 20.3): 큰 한 방은 잠깐 멈추고, 맞은 자리에서 불꽃이 튄다. 마지막 적을 쓰러뜨린 한 방은 더 길게 · 화면을 당긴다.
        const big = e.amount >= v.c.maxHp * 0.15 || e.aff === 'strong' || !!e.lucky || !!e.explosion;
        const spark = e.explosion ? 0xff8a40 : e.aff === 'strong' || e.lucky ? 0xffd060 : e.aff === 'weak' ? 0x9098a8 : 0xffffff;
        burst(this.sparks, v.home.x, v.home.y - v.sprite.displayHeight / 2, big ? 14 : 6, spark);
        this.popNumber(e.who, e.aff === 'weak' ? `▼${e.amount}` : `${e.amount}`, color, big);
        if (this.isFinalBlow(e.who, e.hp)) {
          this.punch(0.06, 140);
          await this.hitStop(150);
        } else if (big) await this.hitStop(60);
        await this.wait(420);
        return;
      }
      case 'miss':
        this.popup(e.who, e.evaded ? '피했다' : '빗나감', e.evaded ? COLORS.good : COLORS.dim, 'small');
        this.say(e.evaded ? `${this.name(e.from)}의 공격이 빗나갔다 — 확률이 이쪽 편이다` : `${this.name(e.from)}의 공격이 빗나갔다`);
        await this.wait(400);
        return;
      case 'chip': {
        this.view(e.who).shown.breakPts = e.breakPts;
        this.popup(e.who, '버팀 −', COLORS.strong, 'small');
        await this.wait(300);
        return;
      }
      case 'broken': {
        const v = this.view(e.who);
        v.shown.broken = true;
        v.shown.breakPts = 0;
        v.sprite.setTint(BROKEN_TINT);
        this.say(`${this.name(e.who)} — 무너짐! 다음 라운드까지 움직이지 못하고, 받는 피해가 커진다`);
        this.shake(e.who, 3);
        if (fxOn()) {
          this.slam(v, '무너짐!');
          burst(this.shards, v.home.x, v.home.y - v.sprite.displayHeight / 2, 16, 0xe8d8a0);
          this.cameras.main.shake(180, 0.005);
          this.punch(0.04, 120);
          await this.hitStop(100);
        } else this.popup(e.who, '무너짐!', COLORS.accent);
        await this.wait(900);
        return;
      }
      case 'heal': {
        const v = this.view(e.who);
        const wasDown = v.shown.hp <= 0;
        v.shown.hp = e.hp;
        if (wasDown && e.hp > 0) {
          this.restTint(v);
          v.sprite.setAlpha(1);
          this.pose(e.who, 'idle');
        }
        this.popup(e.who, `+${e.amount}`, COLORS.good);
        await this.wait(450);
        return;
      }
      case 'billIssue':
        this.popup(e.who, `청구서 — ${S[e.status].name} (${e.inRounds}R 뒤)`, COLORS.accent, 'small');
        await this.wait(650);
        return;
      case 'guard':
        this.popup(e.who, '방어', COLORS.silver, 'small');
        await this.wait(350);
        return;
      case 'flee':
        if (e.ok) {
          this.say('도망쳤다!');
          await this.wait(500);
        } else {
          this.popup(e.who, '도주 실패', COLORS.bad, 'small');
          this.say('도주에 실패했다');
          await this.wait(900);
        }
        return;
      case 'resist':
        this.popup(e.who, '안 걸렸다', COLORS.dim, 'small');
        await this.wait(250);
        return;
      case 'backfire':
        this.popup(e.who, e.luck ? '운이 빠졌다!' : '되돌아왔다!', COLORS.bad);
        this.say(e.luck ? `운을 나눠 준 값 — ${this.name(e.who)}만 ${S[e.status].name}` : `저주가 되돌아왔다 — ${this.name(e.who)}도 ${S[e.status].name}`);
        this.shake(e.who, 2);
        await this.wait(800);
        return;
      case 'summon': {
        const name = this.summonName(e.summon);
        this.say(`${this.name(e.who)}: 「${name}. 제1조!」`);
        await this.showSummon(e.summon);
        return;
      }
      case 'strikeSet':
        this.popup(e.who, `${e.inRounds}R 뒤 — ${e.label}`, COLORS.accent, 'small');
        await this.wait(600);
        return;
      case 'strike':
        this.say(e.label);
        if (e.who === 'obel') void this.showSummon('gulim');
        this.cameras.main.shake(300, 0.006);
        await this.wait(700);
        return;
      case 'fieldOn':
        if (e.field === 'gate') {
          this.say(`외길의 문이 섰다(R${e.until}까지) — 켈리의 폭발이 동료 쪽으로 튀면 문으로 빨려 들어간다`);
          await this.wait(1000);
          return;
        }
        this.say(
          `${FIELD_NAMES[e.field] ?? e.field}가 내려앉았다 — 모두 입을 다문다. 술법을 쓰면 쪼인다(켈리${this.battle.members.some((c) => c.id === 'gosh') ? '·늑대 고슈' : ''}만 무사)`,
        );
        this.fieldSprite?.destroy();
        this.fieldSprite = fitScale(this.add.sprite(240, 78, `summon.${e.field}`)).setOrigin(0.5, 1).setDepth(25).setAlpha(0);
        if (this.anims.exists(`summon.${e.field}.idle`)) this.fieldSprite.play(`summon.${e.field}.idle`);
        this.tweens.add({ targets: this.fieldSprite, alpha: 1, duration: 300 });
        await this.wait(1100);
        return;
      case 'fieldOff':
        if (e.field === 'gate') {
          this.say('외길의 문이 닫혔다');
          await this.wait(450);
          return;
        }
        this.say(`${FIELD_NAMES[e.field] ?? e.field}가 돌아갔다`);
        if (this.fieldSprite) {
          const s = this.fieldSprite;
          this.fieldSprite = null;
          this.tweens.add({ targets: s, alpha: 0, duration: 300, onComplete: () => s.destroy() });
        }
        await this.wait(450);
        return;
      case 'peck': {
        const v = this.views.get(e.who);
        if (v) v.shown.hp = e.hp;
        this.popup(e.who, `쪼였다 −${e.amount}`, COLORS.bad);
        this.flash(e.who);
        this.shake(e.who, 2);
        await this.wait(500);
        return;
      }
      case 'pacify': {
        const odds = this.battle.oddsVisible ? tenths(e.chance) : roughOdds(e.chance);
        const how = `회유 (${odds})`;
        this.popup(e.target, e.ok ? '돌아간다' : '등을 돌리지 않는다', e.ok ? COLORS.good : COLORS.dim, 'small');
        this.say(`${this.name(e.who)}: ${how} — ${e.ok ? '통했다' : '통하지 않았다'}`);
        await this.wait(800);
        return;
      }
      case 'leave': {
        const v = this.views.get(e.who);
        const c = this.views.get(e.who)?.c;
        const loot = c?.loot && (c.loot.food > 0 || c.loot.money > 0 || c.loot.items.length > 0);
        const holdOut =
          this.lastEvent?.t === 'holdOut' || this.lastEvent?.t === 'leave' || this.lastEvent?.t === 'howl' || this.lastEvent?.t === 'withdraw' || this.lastEvent?.t === 'surrender';
        const calm = this.battle.encounter.withdraw !== undefined || this.battle.encounter.surrender !== undefined;
        const swamp = !!this.battle.encounter.swamp;
        const scale = swamp && this.battle.isBreakOnly(this.battle.byId(e.who));
        const why =
          e.reason === 'fled' && loot
            ? '훔친 것을 들고 달아났다 — 돌아오지 않는다'
            : e.reason === 'fled' && ((holdOut && this.battle.escort) || (this.battle.outcome === 'win' && this.battle.encounter.finisher))
              ? '물러갔다'
              : e.reason === 'fled' && swamp
                ? '장비를 버리고 둑 너머로 물러갔다'
                : e.reason === 'sunk'
                  ? scale
                    ? '늪으로 가라앉았다'
                    : '늪에 빠졌다 — 갑옷을 벗고 등으로 누워 물러났다'
                  : {
                      pacified: '숲으로 돌아갔다',
                      fled: holdOut && this.battle.encounter.wolfHowl !== undefined ? '냄새를 잃고 물러갔다' : holdOut && calm ? '무기를 내려놓고 물러갔다' : '겁먹고 달아났다',
                      captured: '계약서 속으로 들어갔다',
                      lured: '무언가에 끌려 한 방향으로 멀어졌다',
                      gone: '숲으로 들어갔다',
                      sent: this.lastEvent?.t === 'bowl' ? '보리 한 바가지를 받아 들고 물러났다' : '물에 빠졌다 — 통나무를 붙잡고 떠내려갔다',
                    }[e.reason];
        this.say(`${this.name(e.who)} — ${why}`);
        if (v) {
          v.label?.setVisible(false);
          v.statusText?.setVisible(false);
          this.tweens.add({ targets: [v.sprite, v.shadow], alpha: 0, x: '-=30', duration: 500 });
        }
        await this.wait(500);
        return;
      }
      case 'erosion': {
        const color = e.value >= 80 ? COLORS.bad : COLORS.accent;
        this.popup(e.who, `침식 ${e.value}`, color, 'small');
        if (e.value >= 50 && e.value - e.delta < 50) this.say(`${this.name(e.who)}: 「…괜, 찮다.」 — 말이 어눌해진다(침식 50)`);
        await this.wait(300);
        return;
      }
      case 'feral':
        this.popup(e.who, '야성!', COLORS.bad);
        this.say(`침식이 가득 찼다 — ${josa(this.name(e.who), '이')} 말을 듣지 않는다(다음 차례는 조작할 수 없다)`);
        await this.wait(900);
        return;
      case 'seal': {
        const name = GAME_DATA.skills[e.skill]?.name ?? e.skill;
        this.popup(e.who, `${josa(name, '을')} 잊었다`, COLORS.bad, 'small');
        this.say(`건망 — ${josa(this.name(e.who), '은')} 이 전투 동안 ${josa(`「${name}」`, '을')} 쓸 수 없다`);
        await this.wait(900);
        return;
      }
      case 'offeringDebt':
        this.popup(e.who, '외상!', COLORS.bad, 'small');
        this.say('예물이 모자라 외상으로 빌렸다 — 다음 전투 첫 차례에 정령이 삐친다');
        await this.wait(800);
        return;
      case 'swap':
        this.swapView(e.out, e.in);
        this.say(`${this.name(e.out)} ↔ ${this.name(e.in)} 교대 — ${josa(this.name(e.in), '은')} 다음 라운드부터 움직인다`);
        await this.wait(800);
        return;
      case 'share': {
        const status = S[e.status]?.name ?? e.status;
        if (e.ok) {
          this.popup(e.from, '나눠 졌다', COLORS.good, 'small');
          this.popup(e.to, '함께 진다', COLORS.good, 'small');
          this.say(`${josa(this.name(e.from), '과')} ${josa(this.name(e.to), '이')} ${josa(`「${status}」`, '을')} 나눠 졌다 — 둘이 합쳐 80%`);
        } else {
          this.popup(e.to, '거절', COLORS.dim, 'small');
          this.say(`${this.name(e.to)}: 「${e.reason}」`);
        }
        await this.wait(1000);
        return;
      }
      case 'ko': {
        const v = this.views.get(e.who);
        if (!v) return;
        v.shown.hp = 0;
        const ko = v.c.side === 'enemy' ? this.battle.encounter.koText : undefined;
        this.say(`${v.c.name} — ${ko ?? '쓰러졌다'}`);
        if (v.c.side === 'enemy') {
          v.label?.setVisible(false);
          v.statusText?.setVisible(false);
          this.pose(e.who, 'ko');
          this.tweens.add({ targets: [v.sprite, v.shadow], alpha: 0, delay: 150, duration: 450 });
        } else {
          this.setForm(v.c.id, null);
          // 눕는 칸이 있으면 누운 채 어둡게, 없으면 흐리게
          const lies = v.sprite.texture.has(String(POSE_FRAME.ko));
          this.pose(e.who, 'ko');
          v.sprite.setTint(0x666677).setAlpha(lies ? 0.85 : 0.5);
        }
        await this.wait(500);
        return;
      }
      case 'item': {
        const item = GAME_DATA.items[e.item];
        this.say(`${this.name(e.who)} — ${item.name}${e.target !== e.who ? ` → ${this.name(e.target)}` : ''} (남은 것 ${e.left})`);
        this.popup(e.target, item.name, COLORS.accent, 'small');
        await this.wait(450);
        return;
      }
      case 'delayBill': {
        const left = e.arriveRound - this.battle.round;
        this.popup(e.who, `청구 미룸 → ${left}R 뒤`, COLORS.accent, 'small');
        this.say(`「${S[e.status].name}」 청구가 ${left}라운드 뒤로 밀렸다 — 대신 1.5배로 불었다`);
        await this.wait(800);
        return;
      }
      case 'capture': {
        const odds = this.battle.oddsVisible ? tenths(e.chance) : roughOdds(e.chance);
        const skill = e.skill ? GAME_DATA.skills[e.skill]?.name : '';
        this.popup(e.target, e.ok ? '계약!' : '찢었다', e.ok ? COLORS.good : COLORS.bad, 'small');
        this.say(`${this.name(e.who)}: 「여기 서명을.」 (${odds}) — ${e.ok ? `계약했다! ${josa(`「${skill}」`, '을')} 부를 수 있다` : '요괴가 계약서를 찢었다'}`);
        await this.wait(1000);
        return;
      }
      case 'steal': {
        const what =
          e.what === 'item'
            ? GAME_DATA.items[e.item!]?.name ?? '물건'
            : e.what === 'food'
              ? `식량 ${e.amount}`
              : e.what === 'money'
                ? `${e.amount}돈`
                : e.what === 'contract'
                  ? '빈 계약지'
                  : '계약서';
        this.popup(e.who, e.what === 'gnaw' ? '계약서를 갉았다!' : `${what} 훔침!`, COLORS.bad, 'small');
        this.say(
          e.what === 'gnaw'
            ? `${josa(this.name(e.who), '이')} 오벨의 계약서를 갉았다 — 2라운드 동안 요괴를 부를 수 없다`
            : e.what === 'contract'
              ? `${josa(this.name(e.who), '이')} 빈 계약지를 먹어 버렸다 — 돌아오지 않는다`
              : `${josa(this.name(e.who), '이')} ${josa(what, '을')} 훔쳤다 — 쓰러뜨리면 돌려받고, 달아나면 잃는다`,
        );
        this.shake(e.who, 2);
        await this.wait(900);
        return;
      }
      case 'recover': {
        const parts = [e.money ? `${e.money}돈` : '', e.food ? `식량 ${e.food}` : '', ...e.items.map((i) => GAME_DATA.items[i]?.name ?? i)].filter((s) => s);
        this.popup(e.who, '되찾았다', COLORS.good, 'small');
        this.say(`훔쳐 간 것을 되찾았다 — ${parts.join(', ')}`);
        await this.wait(800);
        return;
      }
      case 'holdOut':
        this.say(`${e.rounds}라운드를 버텼다 — ${GAME_DATA.encounters[this.encounterId].escort?.name ?? '수레'}가 빠져나갔다! 남은 적은 물러간다`);
        this.cameras.main.flash(200, 255, 240, 200);
        await this.wait(1100);
        return;
      case 'stickSnap':
        this.popup(e.who, '뚝!', COLORS.bad);
        this.say(e.rumor ? '개암나무 가지가 첫 타격에 부러졌다 — 「…막대기 든 애다!」 패거리가 움찔한다' : '막대기가 첫 타격에 부러졌다');
        this.shake(e.who, 2);
        if (e.rumor) this.cameras.main.flash(150, 255, 230, 190);
        await this.wait(1100);
        return;
      case 'unwrap':
        this.popup(e.who, '천을 풀었다', COLORS.good, 'small');
        this.say(`${josa(this.name(e.who), '이')} 지팡이에 감은 천을 풀었다 — 지팡이 술법을 다시 쓸 수 있다`);
        await this.wait(800);
        return;
      case 'footing':
        this.say('발밑이 꺼진다 — 늪이 징발대의 버팀을 갉는다');
        await this.wait(600);
        return;
      case 'propScale': {
        this.view(e.scale).shown.breakPts = e.breakPts;
        this.popup(e.scale, '받쳤다', COLORS.bad, 'small');
        this.say(`${this.name(e.who)}: 「관물이다, 받쳐라!」 — 저울 수레의 버팀이 돌아온다`);
        await this.wait(800);
        return;
      }
      case 'deadline':
        if (e.left > 3) return;
        this.say(e.left <= 1 ? '기한 마지막 라운드 — 이번에 저울을 가라앉히지 못하면 둑을 건넌다!' : `기한 ${e.left}라운드 — 저울이 둑을 건너기 전에 가라앉혀라`);
        await this.wait(700);
        return;
      case 'scribe':
        if (e.skill === 'yuan_wind') {
          this.popup(e.who, '「바람의 길잡이」!', COLORS.accent, 'small');
          this.say('종이가 재로 말리며 바람이 두 사람 폭으로 안개를 가른다 — 이 라운드가 끝나면 빠져나간다');
          this.cameras.main.flash(200, 235, 240, 245);
          await this.wait(1400);
          return;
        }
        this.popup(e.who, '본 것을 적어라', COLORS.accent, 'small');
        this.say('「이 자리에서 본 것을 적어라. 내가 부르는 대로. 끝까지.」 — 「종이에」를 일부러 뺐다. 서기의 손이 소매와 가슴에 적는다');
        this.cameras.main.flash(200, 230, 230, 255);
        await this.wait(1400);
        this.say('쇠뇌 열둘이 모두 서기의 손을 따라 돈다 — 이 라운드가 끝나면 빠져나간다');
        await this.wait(1000);
        return;
      case 'escape':
        if (this.battle.encounter.escape?.skill === 'yuan_wind') {
          this.say(e.by === 'scribe' ? '바람이 낸 길을 따라 망루 쪽으로 — 양치기들의 고함이 안개 속에 남았다' : '개들이 지쳐 주저앉았다 — 안개 속으로 빠져나갔다');
          this.cameras.main.flash(200, 240, 240, 235);
          await this.wait(1400);
          return;
        }
        this.say(e.by === 'scribe' ? '가슴에 「증인 6」 — 모두의 눈이 장교의 가슴에 가 있는 몇 숨. 고슈: 「…지금.」 흙더미 뒤로!' : '고슈: 「…지금.」 — 흙더미 뒤로 빠져나갔다');
        this.cameras.main.flash(200, 255, 240, 200);
        await this.wait(1400);
        return;
      case 'lure': {
        this.say(`${this.name(e.who)}: 「…내가.」 — 털가죽 둘을 린에게 건네고 늑대가 된다. 쇠뇌병의 다리를 물고 등불을 떨어뜨린 뒤 숲으로`);
        const gone = [e.who, ...e.enemies].map((id) => this.views.get(id)).filter((v): v is UnitView => !!v);
        for (const v of gone) {
          v.label?.setVisible(false);
          v.statusText?.setVisible(false);
        }
        this.tweens.add({ targets: gone.flatMap((v) => [v.sprite, v.shadow]), alpha: 0, duration: 700 });
        await this.wait(1800);
        this.say(`늑대는 나오지 않는다 — 숲은 사람을 들이지 않았다. 짐승은 들였다. (쇠뇌병은 ${e.back}라운드에 돌아온다)`);
        await this.wait(1400);
        return;
      }
      case 'return': {
        const back = e.who.map((id) => this.views.get(id)).filter((v): v is UnitView => !!v);
        for (const v of back) {
          v.label?.setVisible(true);
          v.statusText?.setVisible(true);
        }
        this.tweens.add({ targets: back.flatMap((v) => [v.sprite, v.shadow]), alpha: 1, duration: 500 });
        this.say('쇠뇌병들이 들어간 덤불로 그대로 나왔다');
        await this.wait(1000);
        return;
      }
      case 'stopped':
        this.popup(e.who, '멈췄다', COLORS.good);
        this.say(`몇 해 치 녹이 몇 숨에 — ${josa(this.name(e.who), '이')} 무릎을 꿇고 김이 빠졌다. 멈춘 쇠`);
        this.shake(e.who, 3);
        await this.wait(1200);
        return;
      case 'shield': {
        const why = { stopped: '쇠틀 하나를 멈췄다. 숲에서 되돌아 나온 쇠뇌가 일행을 겨눈다', rounds: '숲에서 되돌아 나온 쇠뇌와 지휘자가 일행을 겨눈다', alone: '쓰러진 일행 앞 — 남은 것은 켈리뿐이다' }[e.by];
        this.say(why);
        await this.wait(1300);
        this.say('지휘자: 「무기를 내려놓으시오.」');
        await this.wait(1100);
        this.popup(e.who, '예. 알겠습니다.', COLORS.bad, 'small');
        this.say('켈리: 「예. 알겠습니다.」 — 지팡이가 떨어진 소리를 듣고서야 알았다');
        await this.wait(1500);
        this.say('켈리의 명령은 하나뿐 — 「다시 줍기 — 둑을 친다」');
        await this.wait(900);
        return;
      }
      case 'bank':
        this.say('넷째 눈금 — 손가락이 닫힌다. 넘친 힘이 지팡이로 간다');
        await this.wait(1100);
        this.popup(e.who, '틱', COLORS.bad);
        this.say('틱. — 쇠 테가 갈라지는 소리를 이번에는 켈리도 들었다');
        this.cameras.main.shake(300, 0.01);
        await this.wait(1500);
        this.say('사람을 치지 않는다. 둑을 친다 — 잿빛 물과 진흙이 등불을 덮는다. 「물이다!」 저들이 만든 물이었다');
        this.cameras.main.flash(300, 120, 120, 120);
        await this.wait(1700);
        return;
      case 'howl':
        this.say('길고 낮게 시작해 끝이 높아지는 소리 — 개들이 한 방향으로 멀어진다');
        this.cameras.main.flash(200, 200, 200, 210);
        await this.wait(1500);
        return;
      case 'misfire':
        this.popup(e.who, `「${e.name}」 → ${e.alt}`, COLORS.bad, 'small');
        this.say(`${this.name(e.who)}: 「…획이 하나 빗나갔습니다.」 — 「${e.name}」가 아니라 ${e.alt}`);
        this.shake(e.who, 2);
        await this.wait(1000);
        return;
      case 'gate':
        this.popup(e.who, '문으로 빨려 들어갔다', COLORS.accent, 'small');
        this.say('동료 쪽으로 튄 폭발이 외길의 문으로 빨려 들어간다 — 쾅이 아니라 「웅」. 남은 것은 따뜻한 돌 하나');
        await this.wait(1100);
        return;
      case 'withdraw':
        this.say(WITHDRAW_TEXT[e.by] ?? '남은 적이 물러간다');
        this.cameras.main.flash(200, 220, 210, 190);
        await this.wait(1500);
        return;
      case 'surrender':
        this.popup(e.who, '…배고파', COLORS.accent, 'small');
        this.say(`${josa(this.name(e.who), '이')} 멈췄다 — 남은 사람들이 창을 내려놓는다`);
        await this.wait(1400);
        return;
      case 'react':
        if (e.broke) {
          this.popup(e.who, '흘렸다!', COLORS.accent, 'small');
          this.popup(e.from, '칼이 꺾였다', COLORS.bad, 'small');
          this.say(`목덜미 높이의 칼 — ${josa(this.name(e.who), '이')} 흘린 칼을 근력으로 비틀어 꺾는다. 한 뼘 남은 날(공격 절반, 제25조를 다시 못 쓴다)`);
          this.shake(e.from, 3);
          await this.wait(1300);
          return;
        }
        this.popup(e.who, '흘렸다!', COLORS.accent, 'small');
        this.say(`소리가 늘어지고 먼지 알갱이가 보인다 — ${josa(this.name(e.who), '이')} ${this.name(e.from)}의 공격을 흘리고 되친다`);
        await this.wait(800);
        return;
      case 'stepUp':
        this.popup(e.who, '앞으로', COLORS.accent, 'small');
        this.say(`${josa(this.name(e.who), '이')} 앞으로 올라왔다 — 수레 하나 폭, 한 번에 둘`);
        await this.wait(700);
        return;
      case 'finishSet':
        this.say(FINISH_SET[`${this.encounterId}:${e.skill}`] ?? FINISH_SET[e.skill] ?? '이 라운드가 끝나면 남은 적이 물러간다');
        this.cameras.main.shake(250, 0.006);
        await this.wait(1300);
        return;
      case 'finish':
        this.say(e.note);
        this.cameras.main.flash(200, 220, 210, 190);
        await this.wait(1500);
        return;
      case 'tally':
        this.popup(e.who, `통 ${e.count}/${e.goal}`, COLORS.accent, 'small');
        this.say(
          e.by === 'bench'
            ? `바르트가 통 앞에서 잰다 — 통마다 2그램(통 ${e.count}/${e.goal})`
            : `「잠깐. 2그램 남아.」 — 쇠뇌병들이 숨을 참는다(통 ${e.count}/${e.goal})`,
        );
        await this.wait(900);
        return;
      case 'tallyDone':
        this.say(`마흔여덟. — 마지막 통에 2그램. 바르트의 발뒤꿈치가 건너편을 밟자 물이 일어선다`);
        this.cameras.main.flash(250, 200, 220, 230);
        await this.wait(1600);
        return;
      case 'mustFall':
        this.say(`${josa(this.name(e.who), '이')} 쓰러졌다 — 이름 받은 물이 길을 거둔다. 물길이 닫혔다`);
        await this.wait(1400);
        return;
      case 'bowl':
        this.popup(e.target, '보리 한 바가지', COLORS.good, 'small');
        this.say(`${josa(this.name(e.who), '이')} 보리 한 바가지를 내민다 — ${josa(this.name(e.target), '이')} 받아 든다(식량 −1)`);
        await this.wait(900);
        return;
      case 'sweep':
        this.say('가벼울 땐 참새, 무거울 땐 소 한 마리 — 다리 한가운데로 떨어지며 뼈 속을 한꺼번에 무겁게');
        this.cameras.main.shake(400, 0.012);
        await this.wait(1300);
        return;
      case 'sixthShare': {
        for (const p of e.paid) this.popup(p.who, p.what, COLORS.accent, 'small');
        const paid = e.paid.map((p) => `${this.name(p.who)} ${p.what}`).join(' · ');
        this.say(`「하나」 — 「외길의 문」! — 「둘」 「셋」. 여섯이 값을 나눠 낸다${paid ? `: ${paid}` : ''}`);
        await this.wait(1300);
        return;
      }
      case 'ward':
        this.popup(e.who, `같이 기침 −${e.amount}`, COLORS.bad, 'small');
        this.say(`냄새 없는 벽 — ${josa(this.name(e.for), '이')} 받은 피해의 절반을 ${josa(this.name(e.who), '이')} 받는다. 둘이 같은 피를 닦는다`);
        await this.wait(800);
        return;
      case 'chain':
        for (const id of e.enemies) this.popup(id, '포개짐', COLORS.accent, 'small');
        this.say('「점호는 셋에서 멎었는데, 넘어지는 것은 셋까지 갔다.」 — 큰 것부터 차례로 포개졌다');
        this.cameras.main.shake(250, 0.006);
        await this.wait(1100);
        return;
      case 'rivalBlock': {
        const faction = GAME_DATA.enemies[this.battle.byId(e.who).defId]?.faction ?? '';
        this.popup(e.who, '막았다', COLORS.accent, 'small');
        this.say(`${RIVAL_LINES[faction] ?? '「산 채로다!」'} — ${josa(this.name(e.who), '이')} ${this.name(e.from)}의 공격을 막았다(세 손)`);
        await this.wait(1000);
        return;
      }
      case 'kneel':
        this.popup(e.who, '무릎', COLORS.accent, 'small');
        this.say(`「…또 무릎이면요. 먼저 꿇을게요.」 — ${josa(this.name(e.who), '이')} 스스로 무릎을 꿇었다`);
        await this.wait(1200);
        return;
      case 'intercept':
        this.popup(e.who, '대신!', COLORS.accent, 'small');
        this.say(`반응 — ${josa(this.name(e.who), '이')} ${josa(this.name(e.from), '을')} 밀고 쇠실 그물에 대신 걸렸다. 「잡았다! 짐 칸에 실어라!」 — 장대 갈고리에 매달린다`);
        this.shake(e.who, 3);
        await this.wait(1300);
        return;
      case 'release':
        this.popup(e.who, '그물을 풀었다', COLORS.good, 'small');
        this.say(`${josa(this.name(e.from), '이')} 매듭을 순서대로 풀었다 — ${this.name(e.who)}의 그물이 벗겨졌다`);
        await this.wait(800);
        return;
      case 'cowed':
        for (const id of e.enemies) this.popup(id, '꼬리를 만다', COLORS.accent, 'small');
        this.say(`${this.name(e.by)} 쪽 냄새에 개들이 꼬리를 말고 물러난다`);
        await this.wait(1100);
        return;
      case 'allot':
        this.popup(e.who, '배분표', COLORS.accent, 'small');
        this.say('오벨의 강화 배분표 — 「팔 1회.」 정해 둔 한 번이라 지팡이가 들지 않았다');
        await this.wait(700);
        return;
      case 'noScale':
        this.popup(e.who, '저울 없이', COLORS.bad, 'small');
        this.say(`${josa(this.name(e.who), '은')} 저울 쪽을 열지 않는다 — 달지 않고 바로 쓴다`);
        await this.wait(800);
        return;
      case 'end':
        return;
    }
  }

  // ───────── 메뉴 ─────────

  private drawMenu(): void {
    this.clearMenu();
    const actor = this.battle.pendingActor;
    const state = this.menuStack[this.menuStack.length - 1];
    if (!actor || !state) return;
    switch (state.kind) {
      case 'commands':
        return this.drawCommands(actor);
      case 'skills':
        return this.drawSkills(actor);
      case 'items':
        return this.drawItems(actor);
      case 'itemBill':
        return this.drawItemBill(state.item, state.target);
      case 'gauge':
        return this.drawGauge(state.draft);
      case 'measure':
        return this.drawMeasure(actor, state.draft);
      case 'target':
        return this.drawTargets(actor, state.draft, state.side, state.ids);
      case 'swapOut':
        return this.drawSwapOut(actor);
      case 'swapIn':
        return this.drawSwapIn(state.out);
      case 'shareBill':
        return this.drawShareBill(actor);
      case 'sharePartner':
        return this.drawSharePartner(actor, state.uid);
    }
  }

  private drawCommands(actor: Combatant): void {
    const attack = this.battle.attackCheck(actor);
    const flee = this.battle.fleeCheck();
    const swap = this.battle.swapCheck(actor);
    const bag = this.battle.battleItems();
    const noItems = this.ctx.mode === 'test' ? '전투 시험에는 도구를 가져가지 않는다(여정에서 쓴다)' : '가방에 전투 도구가 없다 — 마을에서 산다';
    const items: Array<{ label: string; onTap: () => void; disabled?: string }> = [
      {
        label: '공격',
        onTap: () => this.goTarget({ type: 'attack' }, 'enemy', this.battle.enemyTargets(actor, 'attack')),
        disabled: attack.ok ? undefined : attack.reason,
      },
      { label: '술법', onTap: () => this.push({ kind: 'skills' }) },
      { label: '방어', onTap: () => void this.submit({ type: 'guard' }) },
      { label: '도구', onTap: () => this.push({ kind: 'items' }), disabled: bag.length ? undefined : noItems },
      {
        label: '교대',
        onTap: () =>
          this.battle.swapOuts(actor).length > 1 ? this.push({ kind: 'swapOut' }) : this.push({ kind: 'swapIn', out: actor.id }),
        disabled: swap.ok ? undefined : swap.reason,
      },
      {
        label: flee.ok ? '도주' : '도주 불가',
        onTap: () => void this.submit({ type: 'flee' }),
        disabled: flee.ok ? undefined : flee.reason,
      },
    ];
    items.forEach((it, i) => {
      const col = i % 2;
      const row = Math.floor(i / 2);
      this.menuLayer.add(
        addButton(this, MENU_X + 48 + col * 92, PANEL_Y + 14 + row * 23, it.label, it.onTap, {
          width: 88,
          height: 20,
          disabled: !!it.disabled,
          onDisabledTap: () => this.say(it.disabled ?? ''),
        }),
      );
    });
    // 나눠 지기: 행동을 쓰지 않는 보조 명령이라 명령판 위에 따로 띄운다.
    if (this.battle.shareCheck(actor).ok) {
      const bills = this.battle.shareableBills(actor);
      this.menuLayer.add(
        addButton(
          this,
          MENU_X + 46,
          PANEL_Y - 9,
          '⇄ 나눠 지기',
          () => (bills.length > 1 ? this.push({ kind: 'shareBill' }) : this.push({ kind: 'sharePartner', uid: bills[0].uid })),
          { width: 88, height: 14, size: 'small', highlight: true },
        ),
      );
    }
  }

  private drawSkills(actor: Combatant): void {
    // 장착 칸이 4개까지라 한 줄 16px로 4줄을 쌓고, 「뒤로」는 오른쪽 위에 둔다.
    // 흔한 막대기 전투에서는 「천 풀기」가 하나 더 붙어 다섯 줄이 되므로 줄 간격을 좁힌다.
    // 「그물 풀기」는 그물에 걸린 동료가 있을 때만 보인다.
    const shown = actor.skills.filter((id) => id !== NET_RELEASE || this.battle.skillCheck(actor, id).ok);
    const step = shown.length > 4 ? 13 : 16;
    shown.forEach((id, i) => {
      const sk = GAME_DATA.skills[id];
      const check = this.battle.skillCheck(actor, id);
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 10 + i * step, sk.name, () => this.chooseSkill(id), {
          width: 150,
          height: step - 2,
          size: 'small',
          align: 'left',
          right: this.costLabel(sk, actor, id),
          disabled: !check.ok,
          onDisabledTap: () => this.say(`${sk.name} — ${check.reason ?? ''}`),
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private drawItems(actor: Combatant): void {
    this.battle.battleItems().slice(0, 4).forEach((id, i) => {
      const def = GAME_DATA.items[id];
      const check = this.battle.itemCheck(actor, id);
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 10 + i * 16, def.name, () => this.chooseItem(id), {
          width: 150,
          height: 14,
          size: 'small',
          align: 'left',
          right: `×${this.battle.items[id]}`,
          disabled: !check.ok,
          onDisabledTap: () => this.say(`${def.name} — ${check.reason ?? ''}`),
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private chooseItem(itemId: string): void {
    const def = GAME_DATA.items[itemId];
    this.say(def.desc);
    const side = def.battle?.effect === 'capture' ? 'enemy' : 'party';
    this.goTarget({ type: 'item', item: itemId }, side, this.battle.itemTargets(itemId));
  }

  /** 미룸 환: 청구서가 여럿이면 어느 것을 미룰지 고른다. */
  private drawItemBill(item: string, target: string): void {
    const c = this.battle.byId(target);
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, `${c.name} — 어느 청구서를 미룰까?`, { size: 'small', color: COLORS.accent }));
    c.bills.slice(0, 4).forEach((b, i) => {
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 20 + i * 13, GAME_DATA.statuses[b.status].name, () => void this.submit({ type: 'item', item, target, bill: b.uid }), {
          width: 150,
          height: 12,
          size: 'small',
          align: 'left',
          right: `${b.arriveRound - this.battle.round}R 뒤`,
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private drawGauge(draft: SkillDraft): void {
    const sk = GAME_DATA.skills[draft.skill];
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, `${sk.name} — 눈금을 고르세요`, { size: 'small', color: COLORS.accent }));
    for (let g = 1; g <= 6; g++) {
      const check = this.battle.gaugeCheck(g);
      this.menuLayer.add(
        addButton(this, MENU_X + 16 + (g - 1) * 25, PANEL_Y + 25, String(g), () => this.toTarget({ ...draft, gauge: g }), {
          width: 22,
          height: 16,
          disabled: !check.ok,
          onDisabledTap: () => this.say('배운 적 없음 — 돌파형은 넷째 눈금 아래를 배우지 않았다. 「살짝」이 없다.'),
        }),
      );
    }
    this.menuLayer.add(
      addButton(this, MENU_X + 167, PANEL_Y + 25, '뒤로', () => this.back(), { width: 34, height: 16, size: 'small' }),
    );
    GAUGE_LEVELS.forEach((g, i) => {
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 36 + i * 11, this.gaugeLine(sk, g, draft.skill), { size: 'small', color: COLORS.silver }));
    });
  }

  private drawMeasure(actor: Combatant, draft: SkillDraft): void {
    const sk = GAME_DATA.skills[draft.skill];
    const shaky = this.battle.living('enemy').some((e) => e.kind && actor.weakVs.includes(e.kind));
    const exactPct = Math.round((shaky ? MEASURE.shaky : MEASURE.normal)[0] * 10);
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 2, `${sk.name} — 어떻게 달까?`, { size: 'small', color: COLORS.accent }));
    this.menuLayer.add(
      addButton(this, MENU_X + 93, PANEL_Y + 21, '달아서', () => this.toTarget({ ...draft, measure: 'careful' }), {
        width: 182,
        height: 16,
        size: 'small',
        align: 'left',
        right: `라운드 끝 · ×${MEASURE.carefulMul} · 값 없음`,
      }),
    );
    this.menuLayer.add(
      addButton(this, MENU_X + 93, PANEL_Y + 39, '급히', () => this.toTarget({ ...draft, measure: 'hasty' }), {
        width: 182,
        height: 16,
        size: 'small',
        align: 'left',
        right: `지금 · ${exactPct}할 ×${MEASURE.exactMul}${shaky ? ' ▼짐승' : ''}`,
      }),
    );
    this.menuLayer.add(
      addText(this, MENU_X + 70, PANEL_Y + 59, `급히 실패(${10 - exactPct}할): ×${MEASURE.failMul}, HP 손실`, {
        size: 'small',
        color: COLORS.bad,
      }),
    );
    this.addBack(PANEL_Y + 64);
  }

  private drawTargets(actor: Combatant, draft: Draft, side: 'enemy' | 'party', ids: string[]): void {
    const sk = draft.type === 'skill' ? GAME_DATA.skills[draft.skill] : undefined;
    const capture = draft.type === 'item' && GAME_DATA.items[draft.item].battle?.effect === 'capture';
    const breaksAny = (sk?.effect.breakAny ?? 0) > 0;
    const pacify = sk?.effect.type === 'pacify';
    this.menuLayer.add(
      addText(this, MENU_X + 6, PANEL_Y + 6, side === 'enemy' ? '대상을 고르세요' : '누구에게?', { color: COLORS.accent }),
    );
    if (capture) {
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 21, '무너진 요괴만 계약할 수 있다', { size: 'small', color: COLORS.good }));
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 32, '다쳤을수록 잘 된다 · 성공하면 오벨의 술법', { size: 'small', color: COLORS.silver }));
    } else if (draft.type === 'item') {
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 21, GAME_DATA.items[draft.item].name, { size: 'small', color: COLORS.silver }));
    } else if (pacify) {
      const how = this.battle.oddsVisible ? '니카가 셈한 성공률(N할)' : '성공 가늠(니카가 있으면 N할로 보인다)';
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 21, how, { size: 'small', color: COLORS.good }));
      this.menuLayer.add(
        addText(this, MENU_X + 6, PANEL_Y + 32, '다쳤을수록·먹이를 받았을수록 잘 된다', { size: 'small', color: COLORS.silver }),
      );
      this.menuLayer.add(
        addText(this, MENU_X + 6, PANEL_Y + 43, '우두머리가 돌아가면 무리 전체가 간다', { size: 'small', color: COLORS.dim }),
      );
    } else if (side === 'enemy') {
      this.menuLayer.add(
        addText(this, MENU_X + 6, PANEL_Y + 21, '▲ 효과적: 피해 ×1.5, 버팀을 깎는다', { size: 'small', color: COLORS.good }),
      );
      this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 32, '▼ 불리: 피해 ×0.7', { size: 'small', color: COLORS.bad }));
      this.menuLayer.add(
        addText(this, MENU_X + 6, PANEL_Y + 43, '빨간 막대 HP · 노란 칸 버팀(다 깎으면 무너짐)', { size: 'small', color: COLORS.dim }),
      );
      if (breaksAny) {
        this.menuLayer.add(
          addText(this, MENU_X + 70, PANEL_Y + 59, '강화 타격은 버팀을 늘 깎는다', { size: 'small', color: COLORS.silver }),
        );
      }
    }
    this.addBack(PANEL_Y + 64);

    for (const id of ids) {
      const c = this.battle.byId(id);
      const v = this.views.get(c.id);
      if (!v) continue;
      const top = v.home.y - v.sprite.displayHeight;
      const cursor = this.add.image(v.home.x, top - 2, 'ui.cursor').setOrigin(0.5, 1);
      this.tweens.add({ targets: cursor, y: '-=3', duration: 350, yoyo: true, repeat: -1 });
      this.targetLayer.add(cursor);
      // 성공률·상성 표시는 머리 위 상태 글자와 겹치지 않게 그림 오른쪽 옆에 붙인다.
      const sideX = v.home.x + Math.ceil(v.sprite.displayWidth / 2) + 2;
      if (capture) {
        const p = this.battle.captureChance(c);
        const label = this.battle.oddsVisible ? tenths(p) : roughOdds(p);
        this.targetLayer.add(addText(this, sideX, top + 2, label, { size: 'small', color: COLORS.good }).setDepth(41));
      } else if (draft.type === 'item') {
        // 도구는 상성이 없다
      } else if (pacify) {
        const p = this.battle.pacifyChance(c);
        const label = this.battle.oddsVisible ? tenths(p) : roughOdds(p);
        this.targetLayer.add(addText(this, sideX, top + 2, label, { size: 'small', color: COLORS.good }).setDepth(41));
      } else if (side === 'enemy') {
        const aff = this.battle.affinity(actor, c);
        if (aff) {
          const color = aff === 'strong' ? COLORS.good : COLORS.bad;
          this.targetLayer.add(addText(this, sideX, top + 2, aff === 'strong' ? '▲' : '▼', { color }));
        }
      }
      const zone = this.add
        .zone(v.home.x, top + v.sprite.displayHeight / 2, Math.max(32, v.sprite.displayWidth + 8), v.sprite.displayHeight + 16)
        .setInteractive({ useHandCursor: true });
      zone.on('pointerup', () => this.pickTarget(c.id));
      this.targetLayer.add(zone);
    }
  }

  private drawSwapOut(actor: Combatant): void {
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, '누구를 대기석으로 보낼까?', { size: 'small', color: COLORS.accent }));
    this.battle.swapOuts(actor).forEach((c, i) => {
      const label = c === actor ? `${c.name} (자신)` : `${c.name} (쓰러짐)`;
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 20 + i * 16, label, () => this.push({ kind: 'swapIn', out: c.id }), {
          width: 150,
          height: 14,
          size: 'small',
          align: 'left',
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private drawSwapIn(out: string): void {
    const kinds = new Set<Kind>(this.battle.living('enemy').flatMap((e) => (e.kind ? [e.kind] : [])));
    this.say(`${this.name(out)} 대신 대기석에서 누가 나갈까? 들어온 동료는 다음 라운드부터 움직인다`);
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, '누가 들어올까?', { size: 'small', color: COLORS.accent }));
    this.battle.livingBench().forEach((c, i) => {
      const badge = affinityBadge(c.defId, kinds);
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 20 + i * 16, `${c.name} Lv${c.level}`, () => void this.submit({ type: 'swap', out, in: c.id }), {
          width: 150,
          height: 14,
          size: 'small',
          align: 'left',
          right: badge.label.split(' ')[0],
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private drawShareBill(actor: Combatant): void {
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, '어느 청구서를 나눌까?', { size: 'small', color: COLORS.accent }));
    this.battle.shareableBills(actor).slice(0, 4).forEach((b, i) => {
      const def = GAME_DATA.statuses[b.status];
      this.menuLayer.add(
        addButton(this, MENU_X + 77, PANEL_Y + 20 + i * 13, def.name, () => this.push({ kind: 'sharePartner', uid: b.uid }), {
          width: 150,
          height: 12,
          size: 'small',
          align: 'left',
          right: `${b.arriveRound - this.battle.round}R 뒤`,
        }),
      );
    });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private drawSharePartner(actor: Combatant, uid: number): void {
    const bill = actor.bills.find((b) => b.uid === uid);
    const name = bill ? GAME_DATA.statuses[bill.status].name : '';
    this.say(`나눠 지기 — ${josa(`「${name}」`, '을')} 함께 질 동료를 고른다. 둘이 합쳐 80%(기간은 둘 다 절반). 다쳤거나 청구서가 많으면 거절한다`);
    this.menuLayer.add(addText(this, MENU_X + 6, PANEL_Y + 3, `「${name}」 누구와?`, { size: 'small', color: COLORS.accent }));
    this.battle
      .livingMembers()
      .filter((c) => c !== actor)
      .forEach((c, i) => {
        this.menuLayer.add(
          addButton(this, MENU_X + 77, PANEL_Y + 20 + i * 16, c.name, () => void this.share(uid, c.id), {
            width: 150,
            height: 14,
            size: 'small',
            align: 'left',
            right: `HP ${c.hp}/${c.maxHp} · 청구 ${c.bills.length}`,
          }),
        );
      });
    this.menuLayer.add(
      addButton(this, MENU_X + 170, PANEL_Y + 10, '뒤로', () => this.back(), { width: 30, height: 14, size: 'small' }),
    );
  }

  private chooseSkill(skillId: string): void {
    const sk = GAME_DATA.skills[skillId];
    this.say(sk.desc);
    const draft: SkillDraft = { type: 'skill', skill: skillId };
    if (sk.gauge) this.push({ kind: 'gauge', draft });
    else if (sk.measure) this.push({ kind: 'measure', draft });
    else this.toTarget(draft);
  }

  private toTarget(draft: SkillDraft): void {
    const sk = GAME_DATA.skills[draft.skill];
    if (sk.gauge && draft.gauge === undefined) return;
    const actor = this.battle.pendingActor;
    if (!actor) return;
    if (sk.target === 'enemy') this.goTarget(draft, 'enemy', this.battle.enemyTargets(actor, draft.skill));
    else if (sk.target === 'ally' || sk.target === 'otherAlly') this.goTarget(draft, 'party', this.battle.allyTargets(actor, draft.skill));
    else void this.submit({ ...draft });
  }

  /** 고를 대상이 하나뿐이면 묻지 않고 바로 실행한다. */
  private goTarget(draft: Draft, side: 'enemy' | 'party', candidates: Combatant[]): void {
    if (candidates.length === 1) {
      this.commit(draft, candidates[0].id);
      return;
    }
    this.push({ kind: 'target', draft, side, ids: candidates.map((c) => c.id) });
  }

  private pickTarget(id: string): void {
    const state = this.menuStack[this.menuStack.length - 1];
    if (state?.kind !== 'target') return;
    this.commit(state.draft, id);
  }

  private commit(draft: Draft, target: string): void {
    if (draft.type === 'attack') return void this.submit({ type: 'attack', target });
    if (draft.type === 'skill') return void this.submit({ ...draft, target });
    if (GAME_DATA.items[draft.item].battle?.effect === 'delay') {
      const bills = this.battle.byId(target).bills;
      if (bills.length > 1) return this.push({ kind: 'itemBill', item: draft.item, target });
      return void this.submit({ type: 'item', item: draft.item, target, bill: bills[0].uid });
    }
    void this.submit({ type: 'item', item: draft.item, target });
  }

  private push(state: MenuState): void {
    this.menuStack.push(state);
    this.drawMenu();
  }

  private back(): void {
    if (this.menuStack.length > 1) this.menuStack.pop();
    const actor = this.battle.pendingActor;
    if (actor) this.say(`${actor.name}의 차례`);
    this.drawMenu();
  }

  private addBack(y: number): void {
    this.menuLayer.add(addButton(this, MENU_X + 34, y, '뒤로', () => this.back(), { width: 60, height: 15, size: 'small' }));
  }

  private clearMenu(): void {
    this.menuLayer.removeAll(true);
    this.targetLayer.removeAll(true);
  }

  private costLabel(sk: SkillDef, actor: Combatant, id: string): string {
    const parts: string[] = [];
    const c = this.battle.costOf(sk);
    if (c?.staff !== undefined) {
      const s = c.staff;
      // 강화 배분표(오벨 출전): 첫 속도 · 첫 근력 강화는 지팡이가 들지 않는다
      if (this.battle.allotFree(actor, id)) parts.push('배분표 — 지팡이 0');
      else parts.push(typeof s === 'number' ? `지팡이 ${s}` : `지팡이 ${s[0]}~${s[s.length - 1]}`);
    }
    if (c?.reagent) parts.push(`시약 ${c.reagent}`);
    if (c?.offering) parts.push(`예물 ${c.offering}`);
    if (c?.food) parts.push(`식량 ${c.food}`);
    if (c?.erosion) parts.push(`침식+${c.erosion}`);
    if (c?.paper) parts.push(`종이 ${c.paper}`);
    if (sk.talisman?.alt) parts.push(`오자 ${misfireOdds(this.battle.misfireChance(actor, sk), this.battle.oddsVisible)}`);
    if (c?.hpPct) parts.push(`HP ${Math.round(c.hpPct * 100)}%`);
    if (sk.summon) parts.push('요괴');
    if (sk.humansOnly) parts.push('사람만');
    // 지금 되돌아올 확률(판돈·이 전투에서 운이 기운 몫까지)
    if (sk.effect.backfire) parts.push(`되돌아옴 ${halPun(this.battle.backfireChance(actor, sk))}`);
    if (sk.bill || sk.bills) parts.push('청구');
    return parts.join(' · ');
  }

  private gaugeLine(sk: SkillDef, g: number, skillId: string): string {
    const parts: string[] = [];
    const eff = sk.effect;
    const actor = this.battle.pendingActor;
    if (eff.type === 'damage') parts.push(`${eff.hits && eff.hits > 1 ? `${eff.hits}회 ` : ''}×${scaleValue(eff.power, g, 1)}`);
    if (eff.type === 'status' && eff.status === 'reacting' && eff.statusValue !== undefined) {
      parts.push(`흘리고 되치기 ×${scaleValue(eff.statusValue, g, 1)}`);
    } else if (eff.type === 'status' && eff.statusValue !== undefined) {
      parts.push(`받는 피해 ${Math.round(scaleValue(eff.statusValue, g, 1) * 100)}%`);
    } else if (eff.type === 'status' && Array.isArray(eff.statusRounds)) {
      parts.push(`${scaleValue(eff.statusRounds, g, 1)}R 동안`);
    }
    const cost = this.battle.costOf(sk);
    if (cost?.staff !== undefined) {
      parts.push(actor && this.battle.allotFree(actor, skillId) ? '지팡이 −0(배분표)' : `지팡이 −${scaleValue(cost.staff, g, 0)}`);
    }
    if (sk.bill) {
      const def = GAME_DATA.statuses[sk.bill.status];
      const amount = def.skipTurn ? `${scaleValue(sk.bill.value, g, 1)}번` : `${scaleValue(sk.bill.rounds, g, 1)}R`;
      const hurt =
        sk.bill.debtRatio !== undefined
          ? ` 미룬 아픔×${sk.bill.debtRatio}`
          : sk.bill.damagePct !== undefined
            ? ` HP−${Math.round(scaleValue(sk.bill.damagePct, g, 0) * 100)}%`
            : '';
      parts.push(`청구 ${def.short} ${amount}${hurt}`);
    }
    return `${g}  ${parts.join(' · ')}`;
  }

  private summonName(id: string): string {
    return Object.values(GAME_DATA.skills).find((s) => s.summon === id)?.name ?? id;
  }

  // ───────── 화면 요소 ─────────

  private createUnits(): void {
    const slots = enemySlots(this.battle.enemies.length);
    this.battle.enemies.forEach((c, i) => {
      const v = this.place(c, slots[i % slots.length]);
      v.label = this.add.container(v.home.x, v.home.y + 2).setDepth(20);
      v.statusText = addText(this, v.home.x, v.home.y - v.sprite.displayHeight - 1, '', {
        size: 'small',
        color: COLORS.bad,
        originX: 0.5,
        originY: 1,
      }).setDepth(20);
    });
    this.battle.party.forEach((c, i) => this.place(c, PARTY_SLOTS[i % PARTY_SLOTS.length]));
    // 동행(가브릴)은 빈 출전 자리에, 지킬 수레는 전장 가운데에. 아래에 이름·HP 막대를 단다.
    let free = this.battle.party.length;
    for (const c of this.battle.allies) {
      const slot = c.objective ? ESCORT_SLOT : free < PARTY_SLOTS.length ? PARTY_SLOTS[free++] : GUEST_EXTRA_SLOT;
      const v = this.place(c, slot);
      v.label = this.add.container(v.home.x, v.home.y + 2).setDepth(20);
    }
  }

  /** 동행·수레 이름표: 이름 + HP 막대(수레는 버틸 라운드도). */
  private drawAllyLabel(v: UnitView): void {
    const label = v.label;
    if (!label) return;
    label.removeAll(true);
    const c = v.c;
    const rounds = c.objective ? GAME_DATA.encounters[this.encounterId].escort?.rounds : undefined;
    const left = rounds !== undefined ? Math.max(0, rounds - this.battle.round + 1) : 0;
    const title = c.objective ? `${c.name} — ${left ? `${left}R 더 지킨다` : '통과!'}` : `${c.name} (동행)`;
    label.add(addText(this, 0, 0, title, { size: 'small', color: c.objective ? COLORS.accent : COLORS.silver, originX: 0.5 }));
    if (v.shown.hp <= 0) return;
    const barW = 40;
    label.add(this.add.rectangle(-barW / 2, 14, barW, 3, 0x2a2f44).setOrigin(0));
    label.add(this.add.rectangle(-barW / 2, 14, Math.round((barW * v.shown.hp) / c.maxHp), 3, 0x6ccf7a).setOrigin(0));
    label.add(addText(this, barW / 2 + 2, 15.5, `${v.shown.hp}`, { size: 'tiny', color: COLORS.silver, originY: 0.5 }));
  }

  private place(c: Combatant, slot: { x: number; y: number }): UnitView {
    const shadow = this.add.ellipse(slot.x, slot.y, 24, 5, 0x000000, 0.35).setDepth(slot.y / 10);
    const sprite = fitScale(this.add.sprite(slot.x, slot.y, c.sprite)).setOrigin(0.5, 1).setDepth(slot.y / 10 + 0.5);
    if (this.unitTint !== 0xffffff) sprite.setTint(this.unitTint);
    if (this.anims.exists(`${c.sprite}.idle`)) sprite.play(`${c.sprite}.idle`);
    const view: UnitView = { c, sprite, shadow, home: { ...slot }, shown: { hp: c.hp, breakPts: c.breakPts, broken: false } };
    this.views.set(c.id, view);
    const form = c.statuses.map((s) => GAME_DATA.statuses[s.id]?.form).find((f) => f);
    if (form) this.setForm(c.id, form);
    return view;
  }

  /** 교대: 나간 동료의 자리에 들어온 동료를 세운다. */
  private swapView(outId: string, inId: string): void {
    const old = this.views.get(outId);
    if (!old) return;
    old.sprite.destroy();
    old.shadow.destroy();
    this.views.delete(outId);
    const v = this.place(this.battle.byId(inId), old.home);
    v.sprite.setAlpha(0).setX(old.home.x + 20);
    this.tweens.add({ targets: v.sprite, alpha: 1, x: old.home.x, duration: 300 });
  }

  /** 변신(늑대)하면 그림을 바꾸고, 풀리면 되돌린다. */
  private setForm(id: string, form: string | null): void {
    const v = this.views.get(id);
    if (!v) return;
    const key = form && this.textures.exists(form) ? form : v.c.sprite;
    if (v.sprite.texture.key === key) return;
    fitScale(v.sprite.setTexture(key, 0));
    if (this.anims.exists(`${key}.idle`)) v.sprite.play(`${key}.idle`);
    else v.sprite.stop();
  }

  /** 적이 기술(울부짖기 등)이나 방어를 쓸 때 머리 위에 띄우는 이름표. */
  private showActBanner(id: string, name: string, kind: 'skill' | 'guard'): void {
    const v = this.views.get(id);
    if (!v) return;
    const skill = kind === 'skill';
    const t = addText(this, 0, 0, `${skill ? '기술' : '방어'} ◆ ${name}`, {
      bold: true,
      color: skill ? COLORS.strong : COLORS.silver,
      originX: 0.5,
      originY: 0.5,
    });
    const bg = this.add
      .rectangle(0, 0, Math.ceil(t.width) + 14, 17, 0x0d0f1a, 0.92)
      .setStrokeStyle(1, skill ? COLORS.accentHex : COLORS.border);
    const x = Math.min(GAME_WIDTH - 60, Math.max(60, v.home.x));
    const y = Math.max(50, v.home.y - v.sprite.displayHeight - 20);
    const banner = this.add.container(x, y, [bg, t]).setDepth(45).setAlpha(0);
    this.tweens.add({
      targets: banner,
      alpha: 1,
      duration: 150,
      yoyo: true,
      hold: 1000,
      onComplete: () => banner.destroy(),
    });
  }

  /** 요괴를 잠깐 전장 가운데에 보여 준다. */
  private showSummon(id: string): Promise<void> {
    const key = `summon.${id}`;
    if (!this.textures.exists(key)) return this.wait(500);
    const s = fitScale(this.add.sprite(240, 150, key), 1.5).setOrigin(0.5, 1).setDepth(26).setAlpha(0);
    if (this.anims.exists(`${key}.idle`)) s.play(`${key}.idle`);
    this.tweens.add({ targets: s, alpha: 1, y: 146, duration: 250, yoyo: true, hold: 600, onComplete: () => s.destroy() });
    return this.wait(900);
  }

  /**
   * 적 이름표: 이름 아래에 막대 두 줄.
   * 빨간 막대 = HP, 노란 칸 막대 = 버팀(칸이 다 비면 무너진다). 무너진 동안은 주황색 「무너짐」.
   * 머리 위: 걸린 상태. 눈·부엉이가 보고 있으면 다음 행동(▶)도 보인다.
   */
  private drawEnemyLabel(v: UnitView): void {
    const label = v.label;
    if (!label) return;
    label.removeAll(true);
    const c = v.c;
    if (v.shown.hp <= 0 || c.away) {
      v.statusText?.setText('');
      return;
    }
    const name = addText(this, 4, 0, c.name, { size: 'small', originX: 0.5 });
    const icon = this.add.image(4 - Math.ceil(name.width / 2) - 6, 6, 'ui.kind', GAME_DATA.kinds[c.kind!].icon);
    label.add([icon, name]);

    const barW = 40;
    const x0 = -barW / 2;
    // 저울 수레처럼 버팀만 있는 것은 HP 막대 대신 기한을 적는다.
    const breakOnly = this.battle.isBreakOnly(c);
    if (breakOnly) {
      const swamp = this.battle.encounter.swamp;
      const left = swamp ? Math.max(0, swamp.rounds - Math.max(1, this.battle.round) + 1) : 0;
      label.add(addText(this, 0, 10, swamp ? `가라앉혀라 · 기한 ${left}R` : GAME_DATA.enemies[c.defId]?.stopOnBreak ? '버팀만 · 다 빠지면 멈춘다' : '버팀만', { size: 'tiny', color: COLORS.accent, originX: 0.5 }));
    } else {
      label.add(this.add.rectangle(x0, 14, barW, 3, 0x2a2f44).setOrigin(0));
      label.add(this.add.rectangle(x0, 14, Math.round((barW * v.shown.hp) / c.maxHp), 3, 0xe0604f).setOrigin(0));
    }

    const gap = 1;
    const seg = (barW - gap * (c.breakMax - 1)) / c.breakMax;
    for (let k = 0; k < c.breakMax; k++) {
      const color = v.shown.broken ? 0xff9a4a : k < v.shown.breakPts ? 0xe8c25f : 0x3a3a48;
      label.add(this.add.rectangle(x0 + k * (seg + gap), 19, seg, 3, color).setOrigin(0));
    }
    label.add(
      addText(this, x0 - 2, 20.5, v.shown.broken ? '무너짐' : '버팀', {
        size: 'tiny',
        color: v.shown.broken ? '#ff9a4a' : COLORS.dim,
        originX: 1,
        originY: 0.5,
      }),
    );
    label.add(addText(this, x0 + barW + 2, breakOnly ? 20.5 : 15.5, `Lv${c.level}`, { size: 'tiny', color: COLORS.silver, originY: 0.5 }));

    // 머리 위: 준비 중인 큰 기술(늘 보인다), 눈·부엉이가 보고 있으면 다음 행동, 그리고 걸린 상태.
    const defs = c.statuses
      .filter((s) => s.id !== 'charging')
      .map((s) => GAME_DATA.statuses[s.id])
      .filter((s) => s);
    const next = c.charged ?? (this.battle.hasFlag(c, 'reveal') ? c.intent : null);
    const intent = next ? `▶${next.name}${c.charged ? ' 준비' : ''} ` : '';
    // 한 번에 둘(좁은 길): 뒤에서 기다리는 적은 흐리게
    const waiting = this.battle.waiting(c);
    if (waiting && !v.dimmed) v.sprite.setTint(0x6a6a78);
    else if (!waiting && v.dimmed) v.sprite.clearTint();
    v.dimmed = waiting;
    v.statusText?.setText((waiting ? '뒤에서 기다린다 ' : '') + intent + defs.map((s) => s.short).join(' '));
    v.statusText?.setColor(c.charged ? COLORS.bad : intent ? COLORS.strong : defs.some((s) => s.bad) ? COLORS.bad : COLORS.good);
  }

  private refreshHud(): void {
    drawOrderBar(this, this.orderLayer, this.battle);
    drawPartyPanel(this, this.partyLayer, this.battle, (c) => this.views.get(c.id)?.shown.hp ?? c.hp);
    for (const v of this.views.values()) {
      if (v.c.side === 'enemy') this.drawEnemyLabel(v);
      else if (this.battle.allies.includes(v.c)) this.drawAllyLabel(v);
    }
    const fields = this.battle.activeFields();
    const swamp = this.battle.encounter.swamp;
    const swampNote = swamp
      ? `늪 — 무너진 사람은 빠져 물러난다 · 발밑이 ${this.battle.livingMembers().some((p) => p.defId === swamp.guide) ? '매 라운드' : `${swamp.drainEvery}라운드마다`} 버팀을 갉는다`
      : '';
    this.fieldText.setText(
      [
        ...fields.map((f) =>
          f.id === 'gate' ? `외길의 문 (R${f.until}까지) — 폭발이 동료 쪽으로 튀면 사라진다` : `${FIELD_NAMES[f.id] ?? f.id}가 있다 (R${f.until}까지) — 술법을 쓰면 쪼인다`,
        ),
        swampNote,
        this.ruleNote(),
      ]
        .filter(Boolean)
        .join(' '),
    );
  }

  /** 이 전투만의 규칙 한 줄(잿빛 · 빠져나가기 · 지는 전투 · 늑대 울음) */
  private ruleNote(): string {
    const enc = this.battle.encounter;
    const round = Math.max(1, this.battle.round);
    const parts: string[] = [];
    if (enc.ashen) parts.push('잿빛 — 물이 대답하지 않는다');
    if (enc.escape) parts.push(`빠져나가기 — R${enc.escape.rounds}가 끝나면(${Math.max(0, enc.escape.rounds - round + 1)}R 남음)`);
    if (enc.rout) parts.push(this.battle.shieldRaised ? '지팡이를 떨궜다 — 켈리: 「다시 줍기」' : '이길 수 없다 — 외골격을 멈추거나 버틴다');
    if (enc.wolfHowl !== undefined) parts.push(`R${enc.wolfHowl}가 끝날 때까지 버틴다`);
    if (enc.withdraw && (!enc.withdraw.needs || this.battle.members.some((m) => m.defId === enc.withdraw!.needs))) {
      parts.push(`R${enc.withdraw.rounds}가 끝나면 ${WITHDRAW_WHO[enc.withdraw.by] ?? '적이 물러간다'}(${Math.max(0, enc.withdraw.rounds - round + 1)}R 남음)`);
    }
    if (enc.surrender) parts.push(`${josa(GAME_DATA.enemies[enc.surrender]?.name ?? '', '을')} 쓰러뜨리거나 묶으면 이긴다`);
    if (enc.hire) parts.push(this.battle.allies.some((a) => a.defId === enc.hire!.id) ? `${josa(enc.hire.guest.name, '이')} 함께 지킨다` : '일행끼리 지킨다');
    if (enc.spare) parts.push(`적은 ${GAME_DATA.characters[enc.spare]?.name ?? ''}${enc.spare === 'kelly' ? '를' : '을'} 노리지 않는다`);
    if (enc.lock) parts.push(`강화 없음(${enc.lock.reason.split(' — ')[0]})`);
    if (enc.solo) parts.push(`${GAME_DATA.characters[enc.solo]?.name ?? ''} 혼자 — 증인은 끼어들 수 없다`);
    if (enc.rivals) parts.push('세 손 — 켈리를 노린 공격을 다른 무리가 막는다');
    if (enc.intercept) parts.push(`쇠실 그물 — ${GAME_DATA.characters[enc.intercept.by]?.name ?? ''}가 ${GAME_DATA.characters[enc.intercept.from]?.name ?? ''} 대신`);
    if (enc.enemyStatus && round <= 1) parts.push('제 종이 — 적이 첫 차례를 망설인다');
    else if (this.battle.locked('kelly_blast')) parts.push('제2조 — 폭발 · 폭파를 쓸 수 없다');
    if (enc.narrow) {
      const back = this.battle.living('enemy').filter((e) => this.battle.waiting(e)).length;
      parts.push(`한 번에 ${enc.narrow}${back ? `(뒤에 ${back})` : ''}`);
    }
    if (enc.tally) {
      const bench = this.battle.bench.some((p) => p.defId === enc.tally!.by && p.hp > 0);
      parts.push(`통 ${this.battle.tally}/${enc.tally.goal}${bench ? `(바르트가 라운드마다 ${enc.tally.bench})` : '(바르트의 「2그램」)'}`);
    }
    if (enc.mustStand) parts.push(`${josa(GAME_DATA.characters[enc.mustStand]?.name ?? '', '이')} 쓰러지면 진다`);
    if (enc.finisher) {
      const fin = enc.finisher;
      const name = GAME_DATA.skills[fin.skill]?.name ?? '';
      parts.push(this.battle.finishing ? '이 라운드가 끝나면 물러간다' : `「${name}」${fin.from > 1 ? ` R${fin.from}부터` : ''} — 쓰면 끝난다`);
    }
    if (enc.cowed && this.battle.party.some((p) => p.defId === enc.cowed!.by)) parts.push(`R${enc.cowed.round}가 끝나면 개가 꼬리를 만다`);
    if (enc.carts) parts.push('수레가 다치면 그만큼 수레를 잃는다');
    return parts.join(' · ');
  }

  private createSpeedToggle(): void {
    let fast = false;
    const btn = addButton(
      this,
      GAME_WIDTH - 14,
      8,
      '▶▶',
      () => {
        fast = !fast;
        this.fast = fast;
        this.time.timeScale = fast ? 2.5 : 1;
        this.tweens.timeScale = fast ? 2.5 : 1;
        btn.setAlpha(fast ? 1 : 0.6);
      },
      { width: 24, height: 13, size: 'small' },
    );
    btn.setDepth(35).setAlpha(0.6);
  }

  private say(text: string): void {
    // 한 줄에 안 들어가면 글자를 줄이고, 그래도 넘치면 두 줄로 접고 띠를 늘린다.
    const maxW = GAME_WIDTH - 8;
    this.message.setWordWrapWidth(null).setFontSize(12).setText(text);
    if (this.message.width > maxW) this.message.setFontSize(10);
    if (this.message.width > maxW) this.message.setWordWrapWidth(maxW, true);
    this.messagePanel.setSize(GAME_WIDTH, this.message.height > MSG_H ? Math.ceil(this.message.height) + 2 : MSG_H);
  }

  private view(id: string): UnitView {
    const v = this.views.get(id);
    if (!v) throw new Error(`화면에 없는 전투원: ${id}`);
    return v;
  }

  private name(id: string): string {
    return this.battle.byId(id).name;
  }

  private popup(id: string, text: string, color: string, size: TextSize = 'body'): void {
    const v = this.views.get(id);
    if (!v) return;
    const offset = this.popupOffsets.get(id) ?? 0;
    this.popupOffsets.set(id, offset + 1);
    this.time.delayedCall(700, () => this.popupOffsets.set(id, Math.max(0, (this.popupOffsets.get(id) ?? 1) - 1)));
    const y = v.home.y - v.sprite.displayHeight - 4 - offset * 11;
    const t = addText(this, v.home.x, y, text, { size, color, originX: 0.5, originY: 1 }).setDepth(50);
    this.tweens.add({ targets: t, y: y - 10, alpha: 0, delay: 650, duration: 450, onComplete: () => t.destroy() });
  }

  private flash(id: string): void {
    const v = this.views.get(id);
    if (!v) return;
    v.sprite.setTint(0xffffff).setTintMode(Phaser.TintModes.FILL);
    this.time.delayedCall(80, () => {
      if (!v.sprite.active) return;
      v.sprite.setTintMode(Phaser.TintModes.MULTIPLY);
      this.restTint(v);
      if (v.shown.broken) v.sprite.setTint(BROKEN_TINT);
      if (v.c.side === 'party' && v.shown.hp <= 0) v.sprite.setTint(0x666677);
    });
  }

  /** 시간대 색으로 되돌린다(낮이면 색을 지운다). */
  private restTint(v: UnitView): void {
    if (this.unitTint === 0xffffff) v.sprite.clearTint();
    else v.sprite.setTint(this.unitTint);
  }

  private shake(id: string, amount: number): void {
    const v = this.views.get(id);
    if (!v) return;
    this.tweens.add({
      targets: v.sprite,
      x: v.home.x + amount,
      duration: 40,
      yoyo: true,
      repeat: 2,
      onComplete: () => v.sprite.setX(v.home.x),
    });
  }

  /**
   * 동작 칸으로 바꾼다(공격·술법·피격·쓰러짐). holdMs 가 있으면 그만큼 뒤에 대기로 돌아온다.
   * 시트에 그 칸이 없으면(수레 등) 그대로 둔다. 쓰러진 동료는 대기로 돌아오지 않는다.
   */
  private pose(id: string, pose: Pose, holdMs = 0): void {
    const v = this.views.get(id);
    if (!v || !v.sprite.active) return;
    const key = v.sprite.texture.key;
    if (pose === 'idle') {
      if (v.shown.hp <= 0) return;
      if (this.anims.exists(`${key}.idle`)) v.sprite.play(`${key}.idle`);
      else v.sprite.setFrame(0);
      return;
    }
    const frame = POSE_FRAME[pose];
    if (!v.sprite.texture.has(String(frame))) return;
    v.sprite.stop();
    v.sprite.setFrame(frame);
    if (holdMs) {
      this.time.delayedCall(holdMs, () => {
        if (v.sprite.active && v.sprite.texture.key === key && v.sprite.frame.name === String(frame)) this.pose(id, 'idle');
      });
    }
  }

  /** 행동의 몸짓: 치는 기술(공격력)이면 공격, 그 밖의 술법이면 술법. 적은 술사만 술법 몸짓. */
  private actPose(e: Extract<BattleEvent, { t: 'act' }>): Pose {
    const c = this.battle.byId(e.who);
    if (c.side === 'enemy') {
      if (e.special?.kind === 'guard') return 'idle';
      return GAME_DATA.enemies[c.defId]?.kind === 'caster' ? 'cast' : 'attack';
    }
    if (!e.skill || e.skill === 'attack') return 'attack';
    const sk = GAME_DATA.skills[e.skill];
    return sk?.effect.stat === 'atk' ? 'attack' : 'cast';
  }

  private lunge(id: string): Promise<void> {
    const v = this.views.get(id);
    if (!v) return Promise.resolve();
    const dir = v.c.side === 'party' ? -1 : 1;
    return new Promise((resolve) =>
      this.tweens.add({
        targets: v.sprite,
        x: v.home.x + dir * 10,
        duration: 90,
        yoyo: true,
        onComplete: () => {
          v.sprite.setX(v.home.x);
          resolve();
        },
      }),
    );
  }

  // ───────── 몸짓 · 술법 이펙트(설계서 20.11) ─────────

  /** act 뒤에 따라오는 줄(다음 act · 라운드 전까지)에서 이 행동이 닿는 전투원을 읽는다. */
  private readTargets(events: BattleEvent[], i: number): void {
    const actor = (events[i] as Extract<BattleEvent, { t: 'act' }>).who;
    const targets: string[] = [];
    const hits: string[] = [];
    for (let j = i + 1; j < events.length; j++) {
      const n = events[j];
      if (n.t === 'act' || n.t === 'round' || n.t === 'end') break;
      let id: string | undefined;
      if ((n.t === 'damage' || n.t === 'miss') && n.from === actor) {
        id = n.who;
        hits.push(n.who);
      } else if (n.t === 'heal' || n.t === 'statusOn' || n.t === 'resist' || n.t === 'release') id = n.who;
      else if (n.t === 'pacify' || n.t === 'capture' || n.t === 'resupply' || n.t === 'misplace') id = n.target;
      if (id && !targets.includes(id)) targets.push(id);
    }
    // 상대를 겨눈 행동이면 제 편(값으로 걸린 제 상태 등)은 빼고 그린다
    const side = this.battle.byId(actor).side;
    const foes = targets.filter((id) => this.battle.byId(id).side !== side);
    this.actTargets = foes.length ? foes : targets;
    this.actHits = hits;
  }

  private moveFx(e: Extract<BattleEvent, { t: 'act' }>, v: UnitView): MoveFx {
    const c = v.c;
    if (c.side === 'enemy') return enemyFx(c.kind, e.name, e.special?.kind === 'guard');
    if (!e.skill || e.skill === 'attack') {
      const beast = v.sprite.texture.key.includes('wolf') || e.name.startsWith('야성');
      return beast ? { motion: 'melee', impact: 'claw', color: 0xffffff } : SKILL_FX.attack;
    }
    const def = GAME_DATA.skills[e.skill];
    return SKILL_FX[e.skill] ?? (def ? fallbackFx(def.effect.type, def.effect.stat, def.target) : SKILL_FX.attack);
  }

  private spotOf(v: UnitView): { p: Pt; feet: Pt } {
    return { p: { x: v.home.x, y: v.home.y - v.sprite.displayHeight / 2 }, feet: { x: v.home.x, y: v.home.y } };
  }

  /** 한쪽 진영의 가운데(서 있는 전투원들의 발 평균) */
  private sideSpot(side: 'party' | 'enemy'): { p: Pt; feet: Pt } {
    const vs = [...this.views.values()].filter((v) => v.c.side === side && v.sprite.visible && v.shown.hp > 0 && !v.c.objective);
    const x = vs.length ? vs.reduce((a, v) => a + v.home.x, 0) / vs.length : side === 'party' ? 405 : 110;
    const y = vs.length ? vs.reduce((a, v) => a + v.home.y, 0) / vs.length : 150;
    return { p: { x, y: y - 16 }, feet: { x, y } };
  }

  /**
   * 행동의 몸짓 + 이펙트: 달려가 치기(melee) · 술법 원(cast) · 던지기(throw) · 제자리(stand) · 제 몸(self).
   * 맞는 순간에 끝난다 — 피해 숫자는 뒤따르는 damage 줄이 띄운다. 달려간 몸은 뒤에서 혼자 돌아온다.
   */
  private async perform(e: Extract<BattleEvent, { t: 'act' }>): Promise<void> {
    const v = this.views.get(e.who);
    if (!v || !v.sprite.active) return;
    ensureMoveTextures(this);
    // 「▶▶ 빠르게」는 장면 시계(time · tweens timeScale 2.5)가 이미 빠르게 돌린다
    const ctx: FxCtx = { scene: this, k: 1, depth: 46 };
    const spec = this.moveFx(e, v);
    const dir = v.c.side === 'enemy' ? 1 : -1;
    const color = spec.color ?? 0xffffff;
    const scale = e.gauge ? 1 + (e.gauge - 1) * 0.25 : 1;
    const targets = this.actTargets.map((id) => this.views.get(id)).filter((t): t is UnitView => !!t);
    const hitViews = this.actHits.map((id) => this.views.get(id)).filter((t): t is UnitView => !!t);
    // 맞히는 이펙트인데 피해가 없으면: 제 몸이면 빛, 같은 편이면 강화, 상대면 약화
    let kind: Impact = spec.impact;
    if (HIT_IMPACTS.includes(kind) && !hitViews.length && spec.travel !== 'pack') {
      if (!targets.length || (targets.length === 1 && targets[0] === v)) kind = 'aura';
      else kind = targets[0].c.side === v.c.side ? 'buff' : 'debuff';
    }
    const at = kind === 'aura' && spec.impact !== 'aura' ? 'self' : (spec.at ?? 'targets');
    const spots =
      at === 'self'
        ? [this.spotOf(v)]
        : at === 'foes'
          ? [this.sideSpot(v.c.side === 'enemy' ? 'party' : 'enemy')]
          : at === 'allies'
            ? [this.sideSpot(v.c.side)]
            : targets.map((t) => this.spotOf(t));
    const hand: Pt = { x: v.home.x + dir * 8, y: v.home.y - v.sprite.displayHeight * 0.6 };
    const hitAll = async () => {
      if (!spots.length) return;
      if (kind === 'split') {
        await impact(ctx, 'split', spots[0].p, color, { dir, scale, from: { x: v.home.x, y: v.home.y }, targets: spots.map((s) => s.p) });
        return;
      }
      await Promise.all(spots.map((s, i) => this.wait(i * 50).then(() => impact(ctx, kind, s.p, color, { dir, scale, feet: s.feet }))));
    };
    const fly = async () => {
      if (!spec.travel || !spots.length) return;
      if (spec.travel === 'pack') {
        const runs = (hitViews.length ? hitViews : targets).map((t) => this.spotOf(t).p);
        await packRun(ctx, runs, ['enemy.wolf', 'enemy.boar', 'enemy.lynx', 'enemy.wolf', 'enemy.hound']);
        return;
      }
      await Promise.all(spots.map((s, i) => travel(ctx, spec.travel!, hand, s.p, color, i * 60)));
    };
    const idleLater = (ms: number) => this.time.delayedCall(ms * ctx.k, () => this.pose(e.who, 'idle'));

    switch (spec.motion) {
      case 'melee': {
        const first = hitViews[0] ?? targets.find((t) => t.c.side !== v.c.side);
        if (!first) {
          this.pose(e.who, this.actPose(e));
          await this.lean(v, dir, 6);
          await hitAll();
          idleLater(160);
          return;
        }
        await this.dashTo(ctx, v, first, dir);
        this.pose(e.who, 'attack');
        await hitAll();
        this.time.delayedCall(150 * ctx.k, () => this.dashBack(ctx, v));
        return;
      }
      case 'cast': {
        this.pose(e.who, 'cast');
        magicCircle(ctx, v.home, spec.circle ?? color);
        this.tweens.add({ targets: v.sprite, y: v.home.y - 3, duration: 160 * ctx.k, yoyo: true, hold: 140 * ctx.k, onComplete: () => v.sprite.setY(v.home.y) });
        await this.wait(150);
        await fly();
        if (spec.travel !== 'pack') await hitAll();
        idleLater(200);
        return;
      }
      case 'throw': {
        this.pose(e.who, this.actPose(e));
        void this.lean(v, dir, 5);
        await this.wait(70);
        await fly();
        await hitAll();
        idleLater(160);
        return;
      }
      case 'stand': {
        this.pose(e.who, this.actPose(e));
        await this.lean(v, dir, 6);
        await fly();
        if (spec.travel !== 'pack') await hitAll();
        idleLater(160);
        return;
      }
      case 'self': {
        this.pose(e.who, 'cast');
        this.tweens.add({ targets: v.sprite, y: v.home.y - 4, duration: 110 * ctx.k, yoyo: true, onComplete: () => v.sprite.setY(v.home.y) });
        await hitAll();
        idleLater(200);
        return;
      }
    }
  }

  /** 제자리에서 몸을 앞으로 기울였다 돌아온다. */
  private lean(v: UnitView, dir: number, d: number): Promise<void> {
    return new Promise((resolve) =>
      this.tweens.add({
        targets: v.sprite,
        x: v.home.x + dir * d,
        duration: 90,
        yoyo: true,
        onYoyo: () => resolve(),
        onComplete: () => v.sprite.setX(v.home.x),
      }),
    );
  }

  /** 살짝 뒤로 당겼다가 대상 앞까지 잔상을 남기며 달려간다. */
  private async dashTo(ctx: FxCtx, v: UnitView, t: UnitView, dir: number): Promise<void> {
    this.dashing.add(v.c.id);
    const tx = t.home.x - dir * 24;
    const ty = t.home.y + 1;
    v.sprite.setDepth(Math.max(v.sprite.depth, t.sprite.depth + 0.2));
    await new Promise<void>((r) => this.tweens.add({ targets: v.sprite, x: v.home.x - dir * 5, duration: 70 * ctx.k, ease: 'Quad.easeOut', onComplete: () => r() }));
    const trail = this.time.addEvent({ delay: 28 * ctx.k, loop: true, callback: () => afterimage(ctx, v.sprite) });
    this.tweens.add({ targets: v.shadow, x: tx, y: ty, duration: 150 * ctx.k, ease: 'Quad.easeIn' });
    await new Promise<void>((r) => this.tweens.add({ targets: v.sprite, x: tx, y: ty, duration: 150 * ctx.k, ease: 'Quad.easeIn', onComplete: () => r() }));
    trail.remove();
  }

  private dashBack(ctx: FxCtx, v: UnitView): void {
    if (!v.sprite.active) return;
    this.tweens.add({ targets: v.shadow, x: v.home.x, y: v.home.y, duration: 200 * ctx.k, ease: 'Quad.easeOut' });
    this.tweens.add({
      targets: v.sprite,
      x: v.home.x,
      y: v.home.y,
      duration: 200 * ctx.k,
      ease: 'Quad.easeOut',
      onComplete: () => {
        v.sprite.setDepth(v.home.y / 10 + 0.5);
        this.dashing.delete(v.c.id);
        this.pose(v.c.id, 'idle');
      },
    });
  }

  /** 넉백: 맞은 쪽이 뒤로 밀렸다 돌아온다(큰 한 방은 더 멀리). */
  private knock(id: string, big: boolean): void {
    const v = this.views.get(id);
    if (!v || !v.sprite.active || this.dashing.has(id)) return;
    const dir = v.c.side === 'enemy' ? -1 : 1;
    this.tweens.add({
      targets: [v.sprite, v.shadow],
      x: v.home.x + dir * (big ? 8 : 5),
      duration: 60,
      ease: 'Quad.easeOut',
      yoyo: true,
      hold: 40,
      onComplete: () => {
        v.sprite.setX(v.home.x);
        v.shadow.setX(v.home.x);
      },
    });
  }

  // ───────── 손맛(설계서 20.3) ─────────

  /** 피해 숫자: 크게 나왔다가 줄어들며 자리를 잡는다(큰 한 방은 더 크게). */
  private popNumber(id: string, text: string, color: string, big: boolean): void {
    if (!fxOn()) return this.popup(id, text, color);
    const v = this.views.get(id);
    if (!v) return;
    const offset = this.popupOffsets.get(id) ?? 0;
    this.popupOffsets.set(id, offset + 1);
    this.time.delayedCall(700, () => this.popupOffsets.set(id, Math.max(0, (this.popupOffsets.get(id) ?? 1) - 1)));
    const y = v.home.y - v.sprite.displayHeight - 4 - offset * 11;
    const end = big ? 1.35 : 1;
    const t = addText(this, v.home.x, y, text, { size: 'body', color, originX: 0.5, originY: 1, bold: big }).setDepth(50).setScale(end * 1.9);
    this.tweens.add({ targets: t, scale: end, duration: 200, ease: 'Back.easeOut' });
    this.tweens.add({ targets: t, y: y - 10, alpha: 0, delay: 700, duration: 450, onComplete: () => t.destroy() });
  }

  /** 맞는 순간 멈춤: 움직임을 잠깐 멈췄다 놓는다(빠르게일 때는 절반). */
  private async hitStop(ms: number): Promise<void> {
    if (!fxOn()) return;
    this.tweens.pauseAll();
    this.anims.pauseAll();
    await new Promise((r) => window.setTimeout(r, this.fast ? ms / 2 : ms));
    if (!this.sys.isActive()) return;
    this.tweens.resumeAll();
    this.anims.resumeAll();
  }

  /** 화면을 살짝 당겼다 놓는다. */
  private punch(amount: number, ms: number): void {
    if (!fxOn()) return;
    const cam = this.cameras.main;
    this.tweens.add({
      targets: cam,
      zoom: currentZoom() * (1 + amount),
      duration: ms,
      yoyo: true,
      ease: 'Quad.easeOut',
      onComplete: () => cam.setZoom(currentZoom()),
    });
  }

  /** 이 한 방으로 전투가 이겼다(남은 적이 없다) */
  private isFinalBlow(who: string, hp: number): boolean {
    if (hp > 0 || this.battle.outcome !== 'win') return false;
    const target = this.views.get(who);
    if (!target || target.c.side !== 'enemy') return false;
    return this.battle.enemies.every((c) => c.id === who || c.away || (this.views.get(c.id)?.shown.hp ?? 0) <= 0);
  }

  /** 「무너짐!」 같은 큰 글자가 쾅 내려앉는다. */
  private slam(v: UnitView, text: string): void {
    const x = Math.min(GAME_WIDTH - 50, Math.max(50, v.home.x));
    const y = Math.max(50, v.home.y - v.sprite.displayHeight - 8);
    const t = addText(this, x, y, text, { size: 'title', color: COLORS.accent, originX: 0.5, originY: 0.5 }).setDepth(55).setScale(2.2).setAlpha(0);
    this.tweens.add({ targets: t, scale: 0.9, alpha: 1, duration: 180, ease: 'Quad.easeIn' });
    this.tweens.add({ targets: t, alpha: 0, y: y - 8, delay: 760, duration: 300, onComplete: () => t.destroy() });
  }

  /** 큰 기술(데이터 cutin)과 켈리의 눈금 3 강화는 컷인을 띄운다. */
  private wantsCutIn(e: Extract<BattleEvent, { t: 'act' }>): boolean {
    if (!fxOn() || e.special || !e.skill) return false;
    const c = this.battle.byId(e.who);
    if (c.side !== 'party') return false;
    return !!GAME_DATA.skills[e.skill]?.cutin || (e.who === 'kelly' && e.gauge === 3);
  }

  /** 컷인: 어두운 띠와 함께 초상화가 오른쪽에서 들어와 기술 이름을 크게 보이고 왼쪽으로 빠진다. */
  private async cutIn(who: string, title: string): Promise<void> {
    const c = this.battle.byId(who);
    const key = `portrait.${c.defId}`;
    if (!this.textures.exists(key)) return;
    const y = 96;
    const frame = ['kelly', 'bart', 'gosh'].includes(c.defId) ? 2 : 0;
    const band = this.add.rectangle(0, y, GAME_WIDTH + 40, 46, 0x0d0f1a, 0.9).setOrigin(0, 0.5).setStrokeStyle(1, COLORS.accentHex);
    const pic = fitScale(this.add.image(96, y + 23, key, frame), 2).setOrigin(0.5, 1);
    const name = addText(this, 160, y - 4, title, { size: 'title', color: COLORS.accent, originY: 0.5 });
    const sub = addText(this, 162, y + 14, c.name, { size: 'small', color: COLORS.silver, originY: 0.5 });
    const parts = [band, pic, name, sub];
    parts.forEach((p) => p.setDepth(p === band ? 60 : 61));
    const shift = GAME_WIDTH + 40;
    for (const p of parts) p.x += shift;
    playSfx('levelup');
    const move = (dx: number, ms: number, ease: string) =>
      new Promise<void>((r) => this.tweens.add({ targets: parts, x: `-=${dx}`, duration: ms, ease, onComplete: () => r() }));
    await move(shift, this.fast ? 110 : 180, 'Cubic.easeOut');
    await this.wait(this.fast ? 220 : 520);
    await move(shift, this.fast ? 110 : 170, 'Cubic.easeIn');
    parts.forEach((p) => p.destroy());
  }

  private wait(ms: number): Promise<void> {
    return new Promise((resolve) => this.time.delayedCall(ms, resolve));
  }
}
