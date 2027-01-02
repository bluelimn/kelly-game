import { fitScale, queueLazy } from '../assets';
import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import {
  acceptQuest,
  BARLEY,
  barleyTown,
  buy,
  camp,
  campHint,
  canPay,
  canTurnIn,
  exchange,
  facilityOpen,
  flail,
  flailCheck,
  FLAIL,
  formatBarley,
  formatPrice,
  craft,
  craftRoom,
  ECONOMY,
  formatMoney,
  gamble,
  gambleOdds,
  itemVisible,
  laundry,
  laundryCheck,
  laundryLearned,
  LAUNDRY,
  priceOf,
  GUIDE,
  questsOfTown,
  recipesShown,
  removeLumps,
  lumpPrice,
  repairStaff,
  staffRepairInShop,
  staffRepairPrice,
  craftOutputText,
  rest,
  nightFee,
  sell,
  sellBarley,
  sellPrice,
  stall,
  stallCheck,
  stallMembers,
  STALL,
  GRANARY,
  turnIn,
  work,
  approachFolk,
  FOLK_WAYS,
  folkPrice,
  folkState,
  folkWayCheck,
  sniff,
  sniffCheck,
  type FolkWay,
  type Result,
} from '../game/journey';
import { hpOf, inFront, isJoined, joinedIds, loadSave, maxHpOf, MAX_FRONT, memberSprite, resourceMax, resourceOf, storeSave, townWalkers, walkSprite, type SaveData } from '../game/progress';
import { WORLD, type Facility, type FolkDef } from '../game/world';
import { campfireLabel, campfireReady, takeCampfire, takeScene } from '../game/story';
import { arriveEffects, interludeKey } from '../game/chapter';
import { playBgm, playSfx } from '../audio';
import { addButton } from '../ui/button';
import { playLines } from '../ui/dialogue';
import { josa } from '../ui/josa';
import { oddsLabel, riskLabel } from '../ui/odds';
import { bannedText, fitText, statText } from '../ui/gear';
import { drawJourneyBar, drawJourneyNav } from '../ui/journey';
import { playFlail } from '../ui/flail';
import { playLaundry } from '../ui/laundry';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';
import { townBgm } from '../game/bgm';
import { MOODS, streetAmbience } from '../visual/ambience';
import { addParticles, addVignette, applyBackdrop } from '../visual/fx';

const FACILITY_NAMES: Record<Facility, string> = {
  shop: '잡화점 · 시장',
  smith: '대장간',
  clinic: '의원',
  inn: '여관',
  board: '의뢰소',
  gamble: '도박장',
  craft: '조합대',
  laundry: '빨래터',
  field: '밭일',
  flail: '탈곡 마당',
  broker: '중개인',
  stall: '장날 좌판',
  granary: '곡물청 창고',
  guide: '물길잡이 좌판',
  square: '광장 — 마을 사람들',
};

const SLOT_NAMES = { weapon: '무기', armor: '옷', accessory: '장신구' } as const;

/** 간판에 쓰는 짧은 이름 */
const SIGN_NAMES: Record<Facility, string> = {
  shop: '잡화점',
  smith: '대장간',
  clinic: '의원',
  inn: '여관',
  board: '의뢰소',
  gamble: '도박장',
  craft: '조합대',
  laundry: '빨래터',
  field: '밭일',
  flail: '탈곡',
  broker: '중개인',
  stall: '좌판',
  granary: '창고',
  guide: '물길잡이',
  square: '광장',
};
const SIGN_COLOR = '#f2e4c4';

/**
 * 거리 그림의 자리(tools/gen_towns.py 와 맞춘다): 간판 가운데 signY·대문 간판 gateSignY, 일행 발 feetY.
 * 누르는 곳: top~bottom(위 띠·아래 단추 사이), 가게 문 앞 near 안이면 그 가게로 들어간다. 걷는 빠르기 speed(초당 픽셀), 줄 간격 spacing.
 */
const STREET = { signY: 152, gateSignY: 112, doorZoneY: 146, feetY: 232, top: 32, bottom: 240, near: 34, speed: 130, spacing: 20 } as const;

type Mode = 'street' | 'facility' | 'quick' | 'leaving';
interface Walker {
  id: string;
  sprite: Phaser.GameObjects.Sprite;
  x: number;
  idle: string;
  walk: string;
}

/** 0.486 → 「4할 8푼 6리」 (니카는 리까지 센다) */
function halPunRi(p: number): string {
  const n = Math.round(p * 1000);
  const [hal, pun, ri] = [Math.floor(n / 100), Math.floor(n / 10) % 10, n % 10];
  return [hal ? `${hal}할` : '', pun ? `${pun}푼` : '', ri ? `${ri}리` : ''].filter((s) => s).join(' ') || '0할';
}

/**
 * 마을: 옆에서 보는 거리를 켈리 일행이 걸어 다닌다(그림: tools/gen_towns.py, 자리: data/towns.json street).
 * 누른 곳으로 걷고, 가게 문 앞에 닿으면 들어가 오른쪽 판에 상점·여관·의뢰소 등이 뜬다. 왼쪽 끝 대문으로 가면 지도로 나간다.
 * 「바로 가기」로 걷지 않고 시설을 고를 수도 있다. 들어올 때 자동 저장된다.
 */
export class TownScene extends Phaser.Scene {
  private townId = '';
  private save!: SaveData;
  private mode: Mode = 'street';
  private facility: Facility = 'shop';
  private layer!: Phaser.GameObjects.Container;
  private note = '';
  private shopTab: 'buy' | 'sell' | 'gear' = 'buy';
  private bet = 10;
  private dice: [number, number, number] | null = null;
  /** 장날 좌판에 앉힐 동료(셋까지) */
  private stallPick: string[] = [];
  /** 아래 공통 단추가 돌아올 자리(지금 상태로 계속 고쳐 쓴다) */
  private back = { scene: 'Town', data: {} as Record<string, unknown> };

  // ── 거리 ──
  private streetRoot!: Phaser.GameObjects.Container;
  private walkers: Walker[] = [];
  private signs = new Map<Facility, Phaser.GameObjects.Text>();
  private leaderX = 0;
  private targetX = 0;
  private facing = 1;
  /** 앞장선 켈리가 지나온 자리(1픽셀마다 하나, 최근 것이 앞) — 뒤따르는 동료가 이 길을 밟는다 */
  private trail: number[] = [];
  private pendingEnter: Facility | 'gate' | null = null;
  private scroll = 0;
  private talking = false;
  private startX: number | undefined;
  private keys?: { left: Phaser.Input.Keyboard.Key; right: Phaser.Input.Keyboard.Key; enter: Phaser.Input.Keyboard.Key[]; esc: Phaser.Input.Keyboard.Key };

  constructor() {
    super('Town');
  }

  init(data: { town: string; facility?: Facility; x?: number }): void {
    this.townId = data.town;
    this.mode = data.facility ? 'facility' : 'street';
    this.facility = data.facility ?? WORLD.towns[data.town].facilities[0];
    this.startX = data.x;
    this.note = '';
    this.dice = null;
    this.walkers = [];
    this.signs = new Map();
    this.pendingEnter = null;
    this.talking = false;
    this.facing = 1;
  }

  /** 이 마을의 거리 그림만 불러온다(앞 장면의 배경류 그림은 버린다 — 설계서 24.4) */
  preload(): void {
    queueLazy(this, [WORLD.towns[this.townId]?.street?.bg]);
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    const town = WORLD.towns[this.townId];
    this.save.journey.node = town.node;
    this.save.journey.lastTown = town.node;
    storeSave(this.save);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    playBgm(townBgm(this.townId));

    this.buildStreet();
    const st = town.street;
    const start = this.mode === 'facility' ? this.doorX(this.facility) : (this.startX ?? st.gate + 44);
    this.leaderX = start;
    this.buildWalkers();
    this.scroll = this.scrollFor(this.leaderX);
    this.streetRoot.x = -Math.round(this.scroll);
    // 거리 분위기(설계서 20.2): 원근 흐림 · 입자 · 비 · 가장자리 어둡게 — 위 띠 · 시설 창 아래에
    const amb = streetAmbience(this.townId);
    applyBackdrop(this, this.streetRoot.list[0] as Phaser.GameObjects.Image, amb);
    addParticles(this, amb.particles, { x: 0, y: 32, w: GAME_WIDTH, h: GAME_HEIGHT - 58 }, 0, this.save.journey.weather === 'rain');
    addVignette(this, { x: 0, y: 0, w: GAME_WIDTH, h: GAME_HEIGHT }, MOODS[amb.mood].vignette * 0.8, 0);

    this.add.rectangle(0, 0, GAME_WIDTH, 32, 0x0d0f1a, 0.7).setOrigin(0);
    addText(this, 10, 4, town.name, { color: COLORS.accent, bold: true });
    addText(this, 10, 19, town.desc, { size: 'small', color: COLORS.silver });
    this.layer = this.add.container(0, 0).setDepth(5);
    this.updateBack();
    this.redraw();
    drawJourneyNav(this, this.back);

    const kb = this.input.keyboard;
    if (kb) {
      const K = Phaser.Input.Keyboard.KeyCodes;
      this.keys = {
        left: kb.addKey(K.LEFT),
        right: kb.addKey(K.RIGHT),
        enter: [kb.addKey(K.UP), kb.addKey(K.SPACE), kb.addKey(K.ENTER)],
        esc: kb.addKey(K.ESC),
      };
    }
    void this.openingScenes();
  }

  /** 처음 들어오면 도착 장면(합류 등 이야기 효과를 먼저 적용), 시설 안에서 시작하면 그 시설의 첫 대사. */
  private async openingScenes(): Promise<void> {
    const nodeId = WORLD.towns[this.townId].node;
    const eff = arriveEffects(this.save, nodeId);
    if (eff) storeSave(this.save);
    await this.play(`arrive.${nodeId}`);
    await this.play(interludeKey(WORLD.map.nodes[nodeId]?.onArrive));
    if (eff?.notes.length) {
      if (eff.joined.length) {
        playSfx('levelup');
        this.buildWalkers();
      }
      this.note = eff.notes.join(' · ');
      this.redraw();
    }
    if (this.mode === 'facility') await this.play(`facility.${this.townId}.${this.facility}`);
  }

  private async play(key: string): Promise<void> {
    const lines = takeScene(this.save, key);
    if (!lines) return;
    storeSave(this.save);
    this.talking = true;
    await playLines(this, lines, this.save);
    this.talking = false;
  }

  // ───────── 거리 ─────────

  /** 지금 열린 시설(할름의 중개인은 두 장의 계약서 뒤에) */
  private facilities(): Facility[] {
    return WORLD.towns[this.townId].facilities.filter((f) => facilityOpen(this.save, this.townId, f));
  }

  /** 이 마을의 값 글자(할름은 보리) */
  private price(n: number): string {
    return formatPrice(this.townId, n);
  }

  private doorX(f: Facility): number {
    const st = WORLD.towns[this.townId].street;
    if (f === 'square') return st.gate + 44;
    return st.doors[f] ?? st.gate;
  }

  private scrollFor(x: number): number {
    const w = WORLD.towns[this.townId].street.width;
    return Phaser.Math.Clamp(x - GAME_WIDTH / 2, 0, Math.max(0, w - GAME_WIDTH));
  }

  private buildStreet(): void {
    const town = WORLD.towns[this.townId];
    const st = town.street;
    this.streetRoot = this.add.container(0, 0);
    const R = this.streetRoot;
    R.add(fitScale(this.add.image(0, 0, st.bg)).setOrigin(0));
    // 빈 땅을 누르면 그 자리로 걷는다(가게·대문 근처면 들어간다)
    const ground = this.add.zone(0, STREET.top, st.width, STREET.bottom - STREET.top).setOrigin(0).setInteractive();
    ground.on('pointerup', (p: Phaser.Input.Pointer) => this.tapStreet(p.worldX + this.scroll));
    R.add(ground);
    // 광장은 문이 없다(대문 앞) — 위의 「광장」 단추 · 바로 가기로 들어간다.
    for (const f of this.facilities().filter((x) => x !== 'square')) {
      const x = this.doorX(f);
      const zone = this.add.zone(x, STREET.doorZoneY, 96, 112).setInteractive({ useHandCursor: true });
      zone.on('pointerup', () => this.walkTo(x, f));
      const label = addText(this, x, STREET.signY, this.signName(f), { size: 'small', bold: true, color: SIGN_COLOR, originX: 0.5, originY: 0.5 });
      this.signs.set(f, label);
      R.add([zone, label]);
    }
    const gate = this.add.zone(st.gate, STREET.doorZoneY, 64, 112).setInteractive({ useHandCursor: true });
    gate.on('pointerup', () => this.walkTo(st.gate, 'gate'));
    R.add([gate, addText(this, st.gate, STREET.gateSignY, '◀ 지도로', { size: 'small', bold: true, color: SIGN_COLOR, originX: 0.5, originY: 0.5 })]);
  }

  private buildWalkers(): void {
    for (const w of this.walkers) w.sprite.destroy();
    this.walkers = townWalkers(this.save).map((id) => {
      const sprite = fitScale(this.add.sprite(this.leaderX, STREET.feetY, walkSprite(this.save, id), 0)).setOrigin(0.5, 1);
      this.streetRoot.add(sprite);
      return { id, sprite, x: this.leaderX, idle: `${memberSprite(this.save, id)}.idle`, walk: `${walkSprite(this.save, id)}.cycle` };
    });
    this.placeParty(this.leaderX, this.facing);
  }

  /** 일행을 x 에 바로 세운다(뒤따르는 동료는 바라보는 반대쪽으로 줄을 선다). */
  private placeParty(x: number, facing: number): void {
    const w = WORLD.towns[this.townId].street.width;
    this.leaderX = this.targetX = Phaser.Math.Clamp(x, 8, w - 8);
    this.facing = facing;
    this.pendingEnter = null;
    const len = STREET.spacing * Math.max(1, this.walkers.length) + 1;
    this.trail = Array.from({ length: len }, (_, k) => Phaser.Math.Clamp(this.leaderX - k * facing, 4, w - 4));
    this.walkers.forEach((wk, i) => {
      wk.x = this.trail[Math.min(this.trail.length - 1, i * STREET.spacing)];
      wk.sprite.setX(Math.round(wk.x)).setFlipX(facing > 0);
      if (this.anims.exists(wk.idle)) wk.sprite.play(wk.idle, true);
    });
  }

  private tapStreet(x: number): void {
    const st = WORLD.towns[this.townId].street;
    if (Math.abs(x - st.gate) < STREET.near) return this.walkTo(st.gate, 'gate');
    const near = this.nearestDoor(x);
    if (near) return this.walkTo(this.doorX(near), near);
    this.walkTo(x, null);
  }

  private nearestDoor(x: number): Facility | null {
    let best: Facility | null = null;
    let dist: number = STREET.near;
    for (const f of this.facilities()) {
      const d = Math.abs(this.doorX(f) - x);
      if (d < dist) {
        best = f;
        dist = d;
      }
    }
    return best;
  }

  private walkTo(x: number, enter: Facility | 'gate' | null): void {
    if (this.mode !== 'street' || this.talking) return;
    const w = WORLD.towns[this.townId].street.width;
    this.targetX = Phaser.Math.Clamp(x, 8, w - 8);
    this.pendingEnter = enter;
  }

  private enter(to: Facility | 'gate'): void {
    if (to === 'gate') {
      this.leave();
      return;
    }
    this.open(to);
  }

  private leave(): void {
    this.mode = 'leaving';
    this.cameras.main.fadeOut(200, 0, 0, 0);
    this.time.delayedCall(220, () => this.scene.start('Map'));
  }

  update(_time: number, delta: number): void {
    if (!this.walkers.length) return;
    const st = WORLD.towns[this.townId].street;
    // 눌림은 매 프레임 읽어 버린다(대화 중에 누른 Space 가 나중에 들어가기로 남지 않게)
    const pressed = this.keys ? this.keys.enter.map((k) => Phaser.Input.Keyboard.JustDown(k)).some((v) => v) : false;
    const escaped = this.keys ? Phaser.Input.Keyboard.JustDown(this.keys.esc) : false;
    if (this.mode === 'street' && !this.talking && this.keys) {
      if (this.keys.left.isDown) this.walkTo(this.leaderX - 24, null);
      else if (this.keys.right.isDown) this.walkTo(this.leaderX + 24, null);
      if (pressed) {
        if (Math.abs(this.leaderX - st.gate) < STREET.near) this.walkTo(st.gate, 'gate');
        else {
          const near = this.nearestDoor(this.leaderX);
          if (near) this.walkTo(this.doorX(near), near);
        }
      }
    } else if ((this.mode === 'facility' || this.mode === 'quick') && !this.talking && escaped) {
      this.toStreet();
    }

    // 앞장선 켈리
    const step = (STREET.speed * delta) / 1000;
    const before = this.leaderX;
    const gap = this.targetX - this.leaderX;
    if (Math.abs(gap) <= step) this.leaderX = this.targetX;
    else this.leaderX += Math.sign(gap) * step;
    if (this.leaderX !== before) this.facing = Math.sign(this.leaderX - before);
    while (Math.abs(this.leaderX - this.trail[0]) >= 1) this.trail.unshift(this.trail[0] + Math.sign(this.leaderX - this.trail[0]));
    this.trail.length = Math.min(this.trail.length, STREET.spacing * this.walkers.length + 1);

    // 뒤따르는 동료는 켈리가 밟은 길을 그대로 밟는다
    this.walkers.forEach((wk, i) => {
      const x = i === 0 ? this.leaderX : this.trail[Math.min(this.trail.length - 1, i * STREET.spacing)];
      const moved = Math.abs(x - wk.x) > 0.01;
      if (moved) wk.sprite.setFlipX(x > wk.x);
      wk.x = x;
      wk.sprite.setX(Math.round(x));
      const anim = moved && this.anims.exists(wk.walk) ? wk.walk : wk.idle;
      if (this.anims.exists(anim)) wk.sprite.play(anim, true);
    });

    // 도착하면 들어간다
    if (this.leaderX === this.targetX && this.pendingEnter && this.mode === 'street') {
      const to = this.pendingEnter;
      this.pendingEnter = null;
      this.enter(to);
    }

    // 문 앞이면 간판이 밝아진다
    const near = this.leaderX === this.targetX ? this.nearestDoor(this.leaderX) : null;
    for (const [f, label] of this.signs) label.setColor(f === near ? COLORS.accent : SIGN_COLOR);

    // 화면이 켈리를 따라간다
    const want = this.scrollFor(this.leaderX);
    this.scroll += (want - this.scroll) * Math.min(1, delta / 140);
    if (Math.abs(want - this.scroll) < 0.5) this.scroll = want;
    this.streetRoot.x = -Math.round(this.scroll);
    if (this.mode === 'street') this.back.data = { town: this.townId, x: Math.round(this.leaderX) };
  }

  private updateBack(): void {
    this.back.data = this.mode === 'facility' ? { town: this.townId, facility: this.facility } : { town: this.townId, x: Math.round(this.leaderX) };
  }

  // ───────── 화면 ─────────

  private redraw(): void {
    this.layer.removeAll(true);
    const L = this.layer;
    drawJourneyBar(this, this.save, L);

    if (this.mode === 'street' || this.mode === 'leaving') {
      L.add(this.add.rectangle(0, 240, GAME_WIDTH, 11, 0x0d0f1a, 0.6).setOrigin(0));
      L.add(addText(this, 8, 241, '가고 싶은 곳을 누르면 걸어간다 · 가게 문 앞에 닿으면 들어간다 · ←→ 걷기 · ↑ 들어가기', { size: 'tiny', color: COLORS.silver }));
      L.add(addButton(this, GAME_WIDTH - 42, 44, '바로 가기 ▤', () => ((this.mode = 'quick'), this.redraw()), { width: 74, height: 16, size: 'small' }));
      if (this.facilities().includes('square')) L.add(addButton(this, GAME_WIDTH - 112, 44, '광장', () => this.open('square'), { width: 60, height: 16, size: 'small' }));
      if (this.note) L.add(addText(this, 10, 36, this.note, { size: 'small', color: COLORS.accent }).setWordWrapWidth(380, true));
      return;
    }

    // 바로 가기: 거리를 어둡게 덮고(눌리지 않게) 왼쪽에 시설 단추 — 고르면 걷지 않고 그 시설에 들어간다.
    L.add(this.add.rectangle(0, 32, GAME_WIDTH, 218, 0x0d0f1a, this.mode === 'quick' ? 0.35 : 0.5).setOrigin(0).setInteractive());
    if (this.mode === 'quick') {
      const open = this.facilities();
      open.forEach((f, i) =>
        L.add(addButton(this, 54, 44 + i * 21, this.facilityName(f), () => this.open(f), { width: 96, height: 18, size: 'small' })),
      );
      const below = 44 + open.length * 21 + 6;
      L.add(addButton(this, 54, below, '◀ 거리로', () => this.toStreet(), { width: 96, height: 18, size: 'small' }));
      L.add(addButton(this, 54, below + 21, '마을 나가기 ▶', () => this.leave(), { width: 96, height: 18, size: 'small' }));
      L.add(addText(this, 110, 44, '◀ 갈 곳을 고른다 — 걷지 않고 바로 들어간다', { size: 'small', color: COLORS.silver }));
      return;
    }

    // 시설 안: 시설 창과 「거리로」뿐 — 다른 시설은 거리로 나와서 걸어간다(또는 거리의 바로 가기).
    L.add(addButton(this, 54, 46, '◀ 거리로', () => this.toStreet(), { width: 96, height: 22, highlight: true }));
    L.add(addText(this, 54, 62, this.facilityName(this.facility), { size: 'small', color: COLORS.accent, originX: 0.5 }));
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
      case 'laundry':
        this.drawLaundry();
        break;
      case 'field':
        this.drawField();
        break;
      case 'flail':
        this.drawFlail();
        break;
      case 'broker':
        this.drawBroker();
        break;
      case 'stall':
        this.drawStall();
        break;
      case 'granary':
        this.drawGranary();
        break;
      case 'guide':
        this.drawGuide();
        break;
      case 'square':
        this.drawSquare();
        break;
    }
    if (this.note) L.add(addText(this, 116, 226, this.note, { size: 'small', color: COLORS.accent }).setWordWrapWidth(352, true));
  }

  /** 시설에 들어간다. 걷지 않고 골랐으면(바로 가기·시설 단추) 일행이 그 문 앞으로 옮겨 선다. */
  private open(f: Facility): void {
    if (Math.abs(this.leaderX - this.doorX(f)) > 1) this.placeParty(this.doorX(f), this.facing);
    this.facility = f;
    this.mode = 'facility';
    this.note = '';
    this.dice = null;
    this.updateBack();
    this.redraw();
    void this.play(`facility.${this.townId}.${f}`);
  }

  private toStreet(): void {
    this.mode = 'street';
    this.note = '';
    this.updateBack();
    this.redraw();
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

  private row(i: number, label: string, right: string, onTap: () => void, opts: { disabled?: boolean; y0?: number; step?: number } = {}): void {
    const step = opts.step ?? 17;
    this.layer.add(
      addButton(this, 290, (opts.y0 ?? 66) + i * step, label, onTap, {
        width: 352,
        height: step - 2,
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
    const barley = barleyTown(this.townId) ? `값은 보리 — 가진 보리 ${this.save.journey.barley}되` : '';
    this.title(this.facilityName('shop'), [barley, rinNote].filter(Boolean).join(' · ') || undefined);
    const gear = town.shop.filter((id) => GAME_DATA.items[id]?.slot);
    this.layer.add(addButton(this, 140, 60, '사기', () => ((this.shopTab = 'buy'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'buy' || (this.shopTab === 'gear' && !gear.length) }));
    this.layer.add(addButton(this, 200, 60, '팔기', () => ((this.shopTab = 'sell'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'sell' }));
    if (gear.length) this.layer.add(addButton(this, 260, 60, '장비', () => ((this.shopTab = 'gear'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'gear' }));
    if (this.shopTab === 'buy' || (this.shopTab === 'gear' && !gear.length)) {
      const goods = town.shop.filter((id) => itemVisible(this.save, id) && !GAME_DATA.items[id].slot);
      goods.forEach((id, i) => {
        const def = GAME_DATA.items[id];
        this.row(i, `${def.name} — ${this.have(id)}`, this.price(priceOf(this.save, id, this.townId)), () => this.done(buy(this.save, id, this.townId), `${josa(def.name, '을')} 샀다`), { y0: 80 });
      });
      // 대장간이 고치지 않는 마을: 상점 뒤 땜장이에게 지팡이를 맡긴다(가득 · 금도 메운다)
      if (staffRepairInShop(this.townId)) {
        const staff = resourceOf(this.save, 'kelly', 'staff');
        this.row(goods.length, `지팡이 수리 맡기기 — 지금 ${staff}/${resourceMax(this.save, 'kelly', 'staff')}${staff === 0 ? ' (금이 갔다)' : ''}`, this.price(staffRepairPrice(this.townId)), () => this.done(repairStaff(this.save, this.townId), '땜장이가 지팡이를 고쳤다 — 금도 메웠다'), { y0: 80 });
      }
      return;
    }
    // 장비 탭(장터 — 드란 무구 좌판): 대장간처럼 능력치와 맞는 동료를 보여 준다.
    if (this.shopTab === 'gear') {
      gear.forEach((id, i) => {
        const def = GAME_DATA.items[id];
        this.row(i, this.gearLabel(id), this.price(priceOf(this.save, id, this.townId)), () => this.done(buy(this.save, id, this.townId), `${josa(def.name, '을')} 샀다 — 가방에서 바로 입힐 수 있다`), { y0: 80 });
      });
      this.layer.add(addText(this, 116, 80 + gear.length * 17 + 4, '드란에서 내려온 무구 좌판 — 장착: 가방 또는 「동료 · 술법」 → 장비', { size: 'small', color: COLORS.dim }));
      return;
    }
    const goods = Object.entries(this.save.journey.items).filter(([id, n]) => n > 0 && GAME_DATA.items[id]?.sell);
    if (!goods.length) this.layer.add(addText(this, 116, 80, '팔 것이 없다 — 가죽·엄니·고철·약초는 시장에서 산다', { size: 'small', color: COLORS.dim }));
    goods.slice(0, 9).forEach(([id, n], i) => {
      const def = GAME_DATA.items[id];
      this.row(i, `${def.name} ×${n}`, `${this.price(sellPrice(id, this.townId))}에 팔기`, () => this.done(sell(this.save, id, this.townId), `${josa(def.name, '을')} 팔았다`), { y0: 80 });
    });
  }

  /** 물길잡이 좌판(하렌 나루 — 타르실 값): 장비를 1.5배로 팔고, 가방의 무엇이든 1.5배로 산다 */
  private drawGuide(): void {
    const town = WORLD.towns[this.townId];
    this.title(this.facilityName('guide'), `타르실 값 — 사고파는 값 모두 ${GUIDE.rate}배`);
    this.layer.add(addButton(this, 140, 60, '사기', () => ((this.shopTab = 'buy'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab !== 'sell' }));
    this.layer.add(addButton(this, 200, 60, '팔기', () => ((this.shopTab = 'sell'), this.redraw()), { width: 56, height: 14, size: 'small', highlight: this.shopTab === 'sell' }));
    if (this.shopTab !== 'sell') {
      (town.guide ?? []).forEach((id, i) => {
        const def = GAME_DATA.items[id];
        this.row(i, this.gearLabel(id), this.price(priceOf(this.save, id, this.townId, true)), () => this.done(buy(this.save, id, this.townId, true), `${josa(def.name, '을')} 샀다 — 「먼저 지나가시는 값이었습니다」`), { y0: 80 });
      });
      this.layer.add(addText(this, 116, 80 + (town.guide ?? []).length * 17 + 4, '「타르실은 무엇이든 씁니다.」 — 장착: 가방 또는 「동료 · 술법」 → 장비', { size: 'small', color: COLORS.dim }));
      return;
    }
    const goods = Object.entries(this.save.journey.items).filter(([id, n]) => n > 0 && GAME_DATA.items[id]?.sell);
    if (!goods.length) this.layer.add(addText(this, 116, 80, '팔 것이 없다 — 「닭이 있으시잖아요」 「이건 원금이에요」', { size: 'small', color: COLORS.dim }));
    goods.slice(0, 9).forEach(([id, n], i) => {
      const def = GAME_DATA.items[id];
      this.row(i, `${def.name} ×${n}`, `${this.price(sellPrice(id, this.townId, true))}에 팔기`, () => this.done(sell(this.save, id, this.townId, true), `${josa(def.name, '을')} 팔았다 — 타르실 값으로`), { y0: 80 });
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

  private facilityName(f: Facility): string {
    const town = WORLD.towns[this.townId];
    if (town.names?.[f]) return town.names[f]!;
    return f === 'smith' && town.smithName ? town.smithName : FACILITY_NAMES[f];
  }

  private signName(f: Facility): string {
    const town = WORLD.towns[this.townId];
    if (town.names?.[f]) return town.names[f]!;
    return f === 'smith' && town.smithName ? town.smithName : SIGN_NAMES[f];
  }

  private drawSmith(): void {
    const town = WORLD.towns[this.townId];
    this.title(this.facilityName('smith'), barleyTown(this.townId) ? `값은 보리 — 가진 보리 ${this.save.journey.barley}되` : '장착: 가방 또는 「동료 · 술법」 → 장비');
    const repairPrice = staffRepairPrice(this.townId);
    const repair = !staffRepairInShop(this.townId);
    // 줄이 10개를 넘으면 촘촘히(아래 알림 줄과 겹치지 않게)
    const rows = (town.smith ?? []).length + (repair ? 1 : 0);
    const fit = rows > 10 ? { y0: 61, step: 15 } : {};
    if (repair) {
      const staff = resourceOf(this.save, 'kelly', 'staff');
      this.row(0, `지팡이 수리 — 지금 ${staff}/${resourceMax(this.save, 'kelly', 'staff')}${staff === 0 ? ' (금이 갔다)' : ''}`, this.price(repairPrice), () => this.done(repairStaff(this.save, this.townId), '지팡이를 고쳤다 — 금도 메웠다'), fit);
    }
    (town.smith ?? []).forEach((id, i) => {
      const def = GAME_DATA.items[id];
      this.row(i + (repair ? 1 : 0), this.gearLabel(id), this.price(priceOf(this.save, id, this.townId)), () => this.done(buy(this.save, id, this.townId), `${josa(def.name, '을')} 샀다 — 가방에서 바로 입힐 수 있다`), fit);
    });
  }

  /** 「[무기] 드란 창 — 공격+17 (켈리·린 제외)」 */
  private gearLabel(id: string): string {
    const def = GAME_DATA.items[id];
    const extra = [fitText(id), bannedText(id) && `(${bannedText(id)})`].filter((s) => s).join(' ');
    return `[${SLOT_NAMES[def.slot!]}] ${def.name} — ${statText(def.stats)}${extra ? ` ${extra}` : ''}`;
  }

  private drawClinic(): void {
    this.title('의원');
    const lumps = this.save.members.bart.lumps;
    this.row(0, `바르트의 혹 떼기 — ${lumps}개 (뗀 혹은 시약으로 돌아온다)`, lumps ? this.price(lumps * lumpPrice(this.townId)) : '없음', () => this.done(removeLumps(this.save, this.townId)), { disabled: !lumps });
    this.layer.add(addText(this, 116, 84, '피로·HP는 여관에서 쉬면 풀린다. 침식도 여관에서 0이 된다.', { size: 'small', color: COLORS.dim }));
    this.drawBodies(104);
  }

  private drawInn(): void {
    const town = WORLD.towns[this.townId];
    const fee = nightFee(this.save, this.townId);
    const total = town.innPrice + fee;
    this.title(this.facilityName('inn'), fee ? `1박 ${this.price(town.innPrice)} + 자릿값 ${this.price(fee)}` : `1박 ${this.price(town.innPrice)}`);
    this.row(0, '묵는다 — 전원 HP 가득, 피로·침식 0, 하루가 지나고 걸음이 다시 찬다', this.price(total), () => this.after(rest(this.save, this.townId, Math.random)));
    const broke = !canPay(this.save, this.townId, total);
    const money = barleyTown(this.townId) ? '보리' : '돈';
    if (town.nightFee) {
      this.row(1, fee ? '노숙은 안 된다 — 자릿값을 낼 돈이 없으면 장터 감고가 내보낸다' : '장날 손님 — 아직 자릿값은 받지 않는다(노숙은 안 된다)', broke ? '돈이 없다' : '', () => this.done({ ok: false, reason: '장터에서는 노숙할 수 없다 — 「칼 찬 사람은 하룻밤에 한 냥」' }), { disabled: true });
    } else {
      this.row(1, `성 밖 노숙 — ${money}가 모자랄 때만. ${campHint(this.save)}, 하루가 지난다`, broke ? '노숙' : `${money}가 있다`, () => this.done(camp(this.save, Math.random)), { disabled: !broke });
    }
    // 의원이 없는 마을(할름 · 창고 마을): 여관에서 의원을 불러 혹을 뗀다.
    const clinic = !!town.innClinic && isJoined(this.save, 'bart');
    if (clinic) {
      const lumps = this.save.members.bart.lumps;
      this.row(2, `의원을 부른다 — 바르트의 혹 떼기 ${lumps}개 (뗀 혹은 시약으로 돌아온다)`, lumps ? this.price(lumps * lumpPrice(this.townId)) : '없음', () => this.done(removeLumps(this.save, this.townId)), { disabled: !lumps });
    }
    // 잔 날 밤: 들을 수 있는 모닥불 이야기(설계서 20.8)
    let rows = clinic ? 3 : 2;
    const fire = campfireReady(this.save);
    if (fire) this.row(rows++, campfireLabel(fire), '듣기', () => void this.listenFire(fire.id));
    this.drawBodies(67 + rows * 17);
  }

  /** 모닥불 이야기를 듣는다(한 번만). */
  private async listenFire(id: string): Promise<void> {
    if (this.talking) return;
    const lines = takeCampfire(this.save, id);
    if (!lines) return;
    storeSave(this.save);
    this.talking = true;
    await playLines(this, lines, this.save);
    this.talking = false;
    this.redraw();
  }

  /** 광장(설계서 20.7): 마을 사람 둘 — 동료의 방법(계약 · 확률 · 힘 · 인사)으로 물건을 얻는다. 고슈는 숨은 물건을 찾는다. */
  private drawSquare(): void {
    const town = WORLD.towns[this.townId];
    this.title(this.facilityName('square'), '물건은 한 사람에 한 번');
    (town.folk ?? []).forEach((f, i) => {
      const y = 60 + i * 66;
      const state = folkState(this.save, this.townId, f.id);
      const has = Object.entries(f.items)
        .map(([id, n]) => `${GAME_DATA.items[id].name}${n > 1 ? ` ${n}` : ''}`)
        .join(' · ');
      const tag = state === 'got' ? '받았다' : state === 'refused' ? '오늘은 퇴짜' : `가진 것: ${has}`;
      this.layer.add(addText(this, 116, y, f.name, { size: 'small', color: COLORS.accent, bold: true }));
      this.layer.add(addText(this, 466, y, tag, { size: 'small', color: state === 'open' ? COLORS.silver : COLORS.dim, originX: 1 }));
      this.layer.add(addText(this, 116, y + 13, `「${f.line}」`, { size: 'tiny', color: COLORS.silver }).setWordWrapWidth(352, true));
      const ways = (Object.keys(FOLK_WAYS) as FolkWay[]).filter((w) => isJoined(this.save, FOLK_WAYS[w].member));
      ways.forEach((w, k) => {
        const check = folkWayCheck(this.save, this.townId, f.id, w);
        this.layer.add(
          addButton(this, 160 + k * 88, y + 44, this.wayLabel(f, w), () => this.done(approachFolk(this.save, this.townId, f.id, w, Math.random)), {
            width: 84,
            height: 16,
            size: 'tiny',
            disabled: !check.ok,
            onDisabledTap: () => this.done(check),
          }),
        );
      });
    });
    if (town.hidden && isJoined(this.save, 'gosh')) {
      const check = sniffCheck(this.save, this.townId);
      const found = this.save.journey.folk.sniffed.includes(this.townId);
      this.row(0, '고슈 · 냄새 맡기 — 마을 어딘가에 숨은 것', found ? '찾았다' : '맡는다', () => this.done(sniff(this.save, this.townId)), {
        y0: 200,
        disabled: !check.ok,
      });
    }
  }

  private wayLabel(f: FolkDef, w: FolkWay): string {
    const who = GAME_DATA.characters[FOLK_WAYS[w].member].name;
    switch (w) {
      case 'contract':
        return `${who} · 계약 ${this.price(folkPrice(this.save, this.townId, f))}`;
      case 'odds':
        return `${who} · ${oddsLabel(f.odds, inFront(this.save, 'nika'))}`;
      case 'strength':
        return `${who} · 힘 Lv${f.strength}`;
      case 'greet':
        return `${who} · 인사`;
    }
  }

  /** 결과에 따라: 감고에게 쫓겨났으면 장면을 보고 지도로(장터 남쪽 둑), 아니면 그대로 */
  private after(r: Result & { expelled?: boolean }): void {
    if (!r.expelled) return this.done(r);
    storeSave(this.save);
    playSfx('ui.error');
    void (async () => {
      await this.play(`expel.${this.townId}`);
      this.scene.start('Map', { note: r.note });
    })();
  }

  /** 장날 좌판(장터): 동료를 셋까지 골라 하루 번다. 자릿값은 벌이에서 먼저 뗀다. */
  private drawStall(): void {
    const check = stallCheck(this.save, this.townId);
    const fee = nightFee(this.save, this.townId);
    this.title(this.facilityName('stall'), `돈 ${formatMoney(this.save.journey.money)}${fee ? ` · 자릿값 ${formatMoney(fee)}` : ' · 장날 손님(자릿값 없음)'}`);
    const can = stallMembers(this.save);
    this.stallPick = this.stallPick.filter((id) => can.includes(id));
    can.forEach((id, i) => {
      const s = STALL.stalls[id];
      const on = this.stallPick.includes(id);
      const mishap = s.mishap ? ` · 사고 ${riskLabel(s.mishap.chance, inFront(this.save, 'nika'))}` : '';
      this.row(
        i,
        `${on ? '[✓]' : '[ ]'} ${GAME_DATA.characters[id].name} — ${s.name}${mishap}`,
        `${formatMoney(s.money)}${s.food ? ` · 식량 ${s.food}` : ''}`,
        () => {
          if (on) this.stallPick = this.stallPick.filter((x) => x !== id);
          else if (this.stallPick.length < STALL.max) this.stallPick.push(id);
          else this.note = `좌판은 ${STALL.max}까지 — 하나를 먼저 뺀다`;
          this.redraw();
        },
        { step: 16, y0: 62 },
      );
    });
    const nika = isJoined(this.save, 'nika') ? '니카가 셈을 맡는다(벌이 +1할). ' : '';
    this.layer.add(
      addText(this, 116, 66 + can.length * 16, `${nika}하루가 지나고 걸음이 다시 찬다. HP는 오르지 않는다. 자릿값을 못 내면 장터 감고가 내보낸다.`, {
        size: 'tiny',
        color: COLORS.dim,
      }).setWordWrapWidth(352, true),
    );
    this.layer.add(
      addButton(this, 290, 92 + can.length * 16, check.ok ? `좌판을 편다 (${this.stallPick.length}/${STALL.max})` : '오늘 장은 파했다', () => this.after(stall(this.save, this.townId, this.stallPick, Math.random)), {
        width: 200,
        height: 18,
        highlight: check.ok && this.stallPick.length > 0,
        disabled: !check.ok || !this.stallPick.length,
        onDisabledTap: () => this.done(check.ok ? { ok: false, reason: '좌판에 앉을 동료를 고른다(셋까지)' } : check),
      }),
    );
  }

  /** 곡물청 창고: 남은 보리를 1되에 5돈으로 사 준다. */
  private drawGranary(): void {
    const j = this.save.journey;
    this.title(this.facilityName('granary'), `가진 보리 ${j.barley}되 · 돈 ${formatMoney(j.money)}`);
    [1, 5].forEach((n, i) =>
      this.row(i, `보리 ${n}되를 판다`, formatMoney(n * GRANARY.rate), () => this.done(sellBarley(this.save, this.townId, n)), { disabled: j.barley < n }),
    );
    this.row(2, `남은 보리를 다 판다 (${j.barley}되)`, formatMoney(j.barley * GRANARY.rate), () => this.done(sellBarley(this.save, this.townId)), { disabled: j.barley <= 0 });
    this.layer.add(
      addText(this, 116, 124, `「곡물청 값표대로요.」 — 1되에 ${formatMoney(GRANARY.rate)}. 할름의 보리는 할름에서만 값이었다.`, { size: 'small', color: COLORS.dim }).setWordWrapWidth(352, true),
    );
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
    const obelNote = isJoined(this.save, 'obel') && !barleyTown(this.townId) ? ' · 오벨 출전 시 보수 +20%' : '';
    this.title(this.facilityName('board'), `받은 의뢰 ${Object.keys(j.quests).length}/${ECONOMY.maxQuests}${obelNote}`);
    const quests = questsOfTown(this.townId, this.save);
    quests.forEach((id, i) => {
      const q = WORLD.quests[id];
      const st = j.quests[id];
      const reward = [q.reward.money ? formatMoney(q.reward.money) : '', q.reward.barley ? formatBarley(q.reward.barley) : '', q.reward.food ? `식량 ${q.reward.food}` : '', ...Object.entries(q.reward.items ?? {}).map(([it, n]) => `${GAME_DATA.items[it].name} ${n}`)]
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
    this.title('조합대', '마을 조합대에서는 몇 번이든 만든다 — 재료는 채집·전리품으로');
    const recipes = recipesShown(this.save);
    recipes.forEach((id, i) => {
      const r = WORLD.recipes[id];
      const inputs = Object.entries(r.inputs).map(([it, n]) => `${GAME_DATA.items[it].name} ${this.save.journey.items[it] ?? 0}/${n}`).join(', ');
      const out = craftOutputText(id);
      const room = craftRoom(this.save, id);
      this.row(i, `${GAME_DATA.characters[r.by].name} · ${r.name}: ${inputs} → ${out}`, room.ok ? '만들기' : room.reason?.includes('가득') ? '가득' : '자리 없음', () => this.done(craft(this.save, id), `${josa(out, '을')} 만들었다`), { disabled: !room.ok });
    });
    if (recipes.includes('r_waterproof')) {
      this.layer.add(addText(this, 116, 66 + recipes.length * 17 + 8, '방수 먹임: 비 오는 날 전투마다 하나씩 저절로 써서 오벨의 계약서가 젖지 않는다.', { size: 'small', color: COLORS.dim }).setWordWrapWidth(352, true));
    }
  }

  /** 빨래터(소아레): 켈리가 홑이불 세 장을 「살짝」 두드린다 — 하루 한 번 품삯. */
  private drawLaundry(): void {
    const j = this.save.journey;
    this.title('빨래터 — 홑이불 세 장', `깨끗이 빤 홑이불 ${j.laundryClean}장`);
    const lines = [
      `힘 눈금 1~6. 바늘이 1~3(살짝)에 있을 때 내리치면 깨끗이 — 한 장 ${formatMoney(LAUNDRY.pay)}, 셋 다면 +${formatMoney(LAUNDRY.allBonus)}.`,
      `4는 홑이불이 반쪽(품삯 없음), 5~6은 방망이가 갈라져 그날 일이 끝난다(방망이 값 ${formatMoney(LAUNDRY.paddle)}).`,
      laundryLearned(this.save)
        ? '켈리가 「살짝」을 조금 익혔다 — 바늘이 아래쪽에 더 머문다.'
        : `깨끗이 ${LAUNDRY.learnAt}장을 넘기면 켈리가 「살짝」을 조금 익힌다.`,
    ];
    lines.forEach((t, i) => this.layer.add(addText(this, 116, 62 + i * 26, t, { size: 'small', color: i === 2 ? COLORS.dim : COLORS.silver }).setWordWrapWidth(352, true)));
    const check = laundryCheck(this.save);
    this.layer.add(
      addButton(this, 290, 158, check.ok ? '방망이를 든다' : '오늘 빨래는 끝났다', () => void this.doLaundry(), {
        width: 180,
        height: 22,
        highlight: check.ok,
        disabled: !check.ok,
        onDisabledTap: () => this.done(check),
      }),
    );
  }

  /** 계단밭 일(할름): 하루 일하고 보리. */
  private drawField(): void {
    const j = this.save.journey;
    this.title(this.facilityName('field'), `가진 보리 ${j.barley}되`);
    this.row(0, '하루 보리를 거둔다 (하루가 지난다)', formatBarley(BARLEY.field), () => this.done(work(this.save, this.townId, Math.random)));
    this.layer.add(
      addText(this, 116, 90, '젊은이들이 용병으로 나가 보리 벨 손이 없다. 「여섯이면 손이 여섯이오.」\n끼니는 잉가네가 낸다(식량이 들지 않는다). HP는 오르지 않는다 — 쉬려면 잉가네에 묵는다. 오래 머물수록 산 밖 길의 추적대가 잦아진다.', {
        size: 'small',
        color: COLORS.dim,
      }).setWordWrapWidth(352, true),
    );
  }

  /** 잉가네 마당(할름): 도리깨 탈곡 — 하루 한 번 보리. */
  private drawFlail(): void {
    this.title(this.facilityName('flail'), `가진 보리 ${this.save.journey.barley}되`);
    const lines = [
      `힘 눈금 1~6. 바늘이 1~2(살살)에 있을 때 내리치면 이삭이 떨어진다 — 한 번 ${formatBarley(FLAIL.pay)}, 셋 다면 +${FLAIL.allBonus}되.`,
      '3~4는 낟알째 가루(「그건 방아야」), 5~6은 끈이 끊어져 막대가 돌담 너머로 — 그날 탈곡 끝.',
      laundryLearned(this.save) ? '빨래터에서 「살짝」을 익힌 손 — 바늘이 아래쪽에 더 머문다.' : '빨래터에서 「살짝」을 익히면 바늘이 아래쪽에 더 머문다.',
    ];
    lines.forEach((t, i) => this.layer.add(addText(this, 116, 62 + i * 26, t, { size: 'small', color: i === 2 ? COLORS.dim : COLORS.silver }).setWordWrapWidth(352, true)));
    const check = flailCheck(this.save);
    this.layer.add(
      addButton(this, 290, 158, check.ok ? '도리깨를 든다' : '오늘 탈곡은 끝났다', () => void this.doFlail(), {
        width: 180,
        height: 22,
        highlight: check.ok,
        disabled: !check.ok,
        onDisabledTap: () => this.done(check),
      }),
    );
  }

  private async doFlail(): Promise<void> {
    const check = flailCheck(this.save);
    if (!check.ok) return this.done(check);
    const hits = await playFlail(this, { learned: laundryLearned(this.save) });
    if (!hits || !this.scene.isActive()) return;
    this.done(flail(this.save, hits));
  }

  /** 타르실 중개인(할름 — 두 장의 계약서 뒤): 돈을 보리로 바꿔 준다(나쁜 시세). */
  private drawBroker(): void {
    const j = this.save.journey;
    this.title(this.facilityName('broker'), `돈 ${formatMoney(j.money)} · 보리 ${j.barley}되`);
    [1, 5, 10].forEach((n, i) =>
      this.row(i, `보리 ${n}되로 바꾼다`, formatMoney(n * BARLEY.broker), () => this.done(exchange(this.save, this.townId, n)), { disabled: j.money < n * BARLEY.broker }),
    );
    this.layer.add(
      addText(this, 116, 124, `「키엔 뒤로 보리값이 올랐습니다.」 — ${formatMoney(BARLEY.broker)}에 1되(할름의 값으로는 ${formatMoney(BARLEY.rate)}어치). 산에서는 돈을 받지 않는다.`, {
        size: 'small',
        color: COLORS.dim,
      }).setWordWrapWidth(352, true),
    );
  }

  private async doLaundry(): Promise<void> {
    const check = laundryCheck(this.save);
    if (!check.ok) return this.done(check);
    const hits = await playLaundry(this, { learned: laundryLearned(this.save) });
    if (!hits || !this.scene.isActive()) return;
    const r = laundry(this.save, hits);
    this.done(r);
    if (r.ok && r.note2) this.note = `${this.note}${this.note ? ' · ' : ''}${r.note2}`;
    this.redraw();
  }
}
