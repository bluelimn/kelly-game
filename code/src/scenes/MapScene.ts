import { fitScale, releaseLazy } from '../assets';
import * as Phaser from 'phaser';
import { playBgm, playSfx } from '../audio';
import { averageLevel, canTame } from '../battle/engine';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_WIDTH } from '../config';
import { arriveEffects, beforeEffects, chapterCardKey, chapterName, interludeKey, lockReason, nextGoal, nodeOpen, revealed, type EffectNotes } from '../game/chapter';
import {
  beam,
  beamDone,
  camp,
  campHint,
  doShare,
  stepsPerDay,
  EXPEL_TO,
  bountyActive,
  BOUNTY,
  formatBarley,
  gather,
  goshScents,
  hire,
  hireAt,
  huntCounts,
  isLocalMove,
  moveTo,
  neighbors,
  node,
  prePacify,
  prePacifyChance,
  pursuitActive,
  pursuitBonus,
  questAt,
  refreshForecast,
  retreat,
  shareCoverCandidates,
  shareDone,
  shareTasks,
  stepsLeft,
  storyTravel,
  chooseSacks,
  rainMasksScent,
  sacksKeptText,
  sacksPending,
  SACKS,
  talk,
  talkAt,
  type Arrival,
} from '../game/journey';
import { inFront, isJoined, isStarving, loadSave, memberSprite, storeSave, wrathStage, type SaveData } from '../game/progress';
import { campfireLabel, campfireReady, seenScene, takeBanter, takeCampfire, takeScene } from '../game/story';
import { WORLD, type MapDecor, type MapNode } from '../game/world';
import { addButton } from '../ui/button';
import { bubbleLines, playLines } from '../ui/dialogue';
import { openDialog } from '../ui/dom';
import { josa } from '../ui/josa';
import { drawJourneyBar, drawJourneyNav } from '../ui/journey';
import { addPanel } from '../ui/panel';
import { addLabel } from '../ui/label';
import { addText } from '../ui/text';
import { askShare } from '../ui/share';
import { askTame } from '../ui/tame';
import { playBeam } from '../ui/beam';
import { fitCamera, currentZoom } from '../viewport';
import { journeyBgm, sceneBgm } from '../game/bgm';
import { addCloudShadows, addParticles, addVignette } from '../visual/fx';

const NODE_COLORS: Record<MapNode['type'], number> = {
  town: 0xd9a441,
  road: 0xb89a6a,
  camp: 0x6f9a52,
  site: 0x5f86b8,
  boss: 0xb84a3e,
};
const TYPE_NAMES: Record<MapNode['type'], string> = {
  town: '마을',
  road: '길 — 야생 습격이 있을 수 있다',
  camp: '야영지 — 야생 습격이 있을 수 있다',
  site: '의뢰 지점',
  boss: '이야기 전투',
};
const INK = '#3a2a18';
/** 지도가 보이는 창(설계 좌표). 지도가 이보다 크면 끌어서 본다. */
const VIEW = { x: 6, y: 18, w: GAME_WIDTH - 12, h: 202 };
/** 한 칸(길이 약 85)을 걷는 시간(ms). 짧은 길은 조금 빨리, 긴 길은 조금 늦게. */
const WALK = { msPer85: 1000, min: 600, max: 1400, fast: 3 };
/** 야생 습격은 길의 이 지점에서 일어난다 */
const AMBUSH_AT = 0.55;
/** 도착 장면이 없는 길에서 잡담이 나올 확률 */
const BANTER_CHANCE = 0.45;
/** 이만큼 넘게 끌면 누르기가 아니라 지도 끌기 */
const DRAG_SLOP = 5;

/**
 * 여정 지도(노드형, 위쪽이 북). 화면보다 큰 지도를 끌어서 본다. 이웃 칸을 누르면 식량 1·걸음 1을 쓰고 일행이 길을 따라 걸어간다.
 * 하루에 4칸, 다 걸으면 강행군 1칸(전원 피로 +1)까지 — 그다음은 야영·여관에서 쉰다.
 * 장(이야기)이 넘어가야 새 칸이 보이고, 먼저 이겨야 할 전투·합류해야 할 동료가 있으면 막혀 있다.
 * 처음 닿는 칸·이야기 전투 전후·장이 넘어갈 때는 대화창으로 장면이 나온다.
 */
export class MapScene extends Phaser.Scene {
  private save!: SaveData;
  private world!: Phaser.GameObjects.Container;
  /** 땅 이름 · 메모 글자(화면 배율이 바뀌면 다시 굽는다) */
  private decorLabels!: Phaser.GameObjects.Container;
  private layer!: Phaser.GameObjects.Container;
  private hud!: Phaser.GameObjects.Container;
  private panel!: Phaser.GameObjects.Container;
  private trail!: Phaser.GameObjects.Graphics;
  private marker!: Phaser.GameObjects.Sprite;
  private bob: Phaser.Tweens.Tween | null = null;
  private note = '';
  private busy = false;
  private walking = false;
  private pending: Arrival | null = null;
  /** 야생 습격으로 길 중간에 멈춘 자리 */
  private midRoad: { from: string; to: string; t: number } | null = null;
  private stopBubbles: (() => void) | null = null;
  private scroll = { x: 0, y: 0 };
  private drag: { px: number; py: number; sx: number; sy: number } | null = null;
  private dragMoved = false;

  constructor() {
    super('Map');
  }

  /** 지도에는 배경류 그림이 없다 — 앞 장면(마을 거리 · 전투 배경)의 그림을 버린다(설계서 24.4) */
  preload(): void {
    releaseLazy(this);
  }

  init(data: { note?: string }): void {
    this.note = data?.note ?? '';
    this.pending = null;
    this.midRoad = null;
    this.busy = false;
    this.walking = false;
    this.stopBubbles = null;
    this.bob = null;
    this.drag = null;
    this.dragMoved = false;
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    const j = this.save.journey;
    // 새 일행이나 옛 저장본은 습격 예보가 비어 있다 — 처음 한 번 정해 둔다.
    if (node(j.node).links.some((id) => node(id).wild?.length && !(id in j.forecast))) {
      refreshForecast(this.save, Math.random);
      storeSave(this.save);
    }
    this.cameras.main.setBackgroundColor(0x2a2116);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    playBgm(journeyBgm(j.chapter));

    // 지도 전체(끌어서 움직인다) — 창 밖으로 넘친 부분은 테두리 띠가 가린다.
    this.world = this.add.container(VIEW.x, VIEW.y).setDepth(-10);
    this.drawBase();
    this.layer = this.add.container(0, 0);
    this.trail = this.add.graphics();
    this.marker = fitScale(this.add.sprite(0, 0, memberSprite(this.save, 'kelly'), 0), 0.75).setOrigin(0.5, 1);
    this.world.add([this.layer, this.trail, this.marker]);
    // 지도 위: 구름 그림자 · 비 · 가장자리 어둡게(설계서 20.2 — 효과가 꺼져 있으면 없다)
    addCloudShadows(this, true, VIEW, -8);
    addParticles(this, [], VIEW, -6, j.weather === 'rain');
    addVignette(this, VIEW, 0.4, -5);
    this.drawFrame();
    this.hud = this.add.container(0, 0).setDepth(5);
    this.panel = this.add.container(0, 0).setDepth(20);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.stopBubbles?.());
    // 화면을 돌리거나 창 크기가 바뀌면(배율이 바뀜) 구워 둔 글자를 새 배율로 다시 그린다 — 걷거나 장면 중이면 다음 그리기 때
    const onResize = () => {
      if (!this.sys.isActive()) return;
      if (WORLD.map.decor) this.drawDecorLabels(WORLD.map.decor);
      if (!this.busy && !this.walking && !this.midRoad) this.redraw();
    };
    this.scale.on(Phaser.Scale.Events.RESIZE, onResize);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off(Phaser.Scale.Events.RESIZE, onResize));
    this.installDrag();
    this.redraw();
    this.placeMarker(j.node);
    this.centerOn(node(j.node).x, node(j.node).y);
    drawJourneyNav(this, { scene: 'Map' });
    // 이야기 전투 칸에 서 있으면 싸울지 물러날지 고른다.
    const here = node(j.node);
    if (here.story && !j.cleared.includes(j.node)) this.pending = { kind: 'story', encounter: here.story };
    this.drawPanel();
    void this.openingScenes();
  }

  /**
   * 새로 시작하면 프롤로그. 전투에서 돌아왔을 때 등: 아직 못 본 도착 장면, 이긴 이야기 전투의 뒷이야기,
   * 넘어간 장의 첫 장면, 싸울 이야기 전투의 앞이야기.
   */
  private async openingScenes(): Promise<void> {
    const j = this.save.journey;
    const here = node(j.node);
    this.busy = true;
    this.drawPanel();
    await this.play('prologue');
    const notes: string[] = [];
    // 장터 감고에게 쫓겨났다(부순 좌판 값을 다 못 냈다 — 전투 뒤): 그날 밤 장면
    if (j.unlocks.includes('expelled')) for (const town of Object.keys(EXPEL_TO)) await this.play(`expel.${town}`);
    const firstArrival = here.type !== 'town' && !seenScene(this.save, `arrive.${j.node}`);
    if (here.type !== 'town') notes.push(...(await this.arriveScene(j.node)));
    if (here.story && j.cleared.includes(j.node)) await this.play(`story.${j.node}.after`);
    // 막간(국가 이야기)은 장 카드보다 먼저 — 「그 무렵 —」
    if (here.story && j.cleared.includes(j.node)) await this.play(interludeKey(here.onWin));
    const newChapter = !seenScene(this.save, chapterCardKey(j.chapter));
    await this.play(chapterCardKey(j.chapter));
    // 곡식 자루(통과로 짐칸을 이긴 뒤): 돌려줄지 싣고 갈지 고른다
    if (sacksPending(this.save)) notes.push(...(await this.askSacks()));
    // 이야기가 일행을 옮긴다(여울 건너편 → 실베인 마을): 새 장이 시작되는 곳으로
    const moved = storyTravel(this.save, Math.random);
    if (moved) {
      storeSave(this.save);
      notes.push(moved.note);
      this.placeMarker(j.node);
      this.centerOn(node(j.node).x, node(j.node).y);
      this.cameras.main.flash(300, 20, 16, 10);
      // 옮겨 간 칸의 도착 장면, 거기가 이야기 전투면 앞이야기까지(구덩이 → 뿌리 밑)
      const now = node(j.node);
      if (now.type !== 'town') notes.push(...(await this.arriveScene(j.node)));
      if (now.story && !j.cleared.includes(j.node)) {
        notes.push(...(await this.beforeScene(j.node)));
        this.pending = { kind: 'story', encounter: now.story };
        notes.push(`이야기 전투: ${GAME_DATA.encounters[now.story].name} — 도주할 수 없다. 편성하고 싸우거나 물러난다.`);
      }
    }
    if (here.story && !j.cleared.includes(j.node) && !moved) notes.push(...(await this.beforeScene(j.node)));
    // 새 장(새 칸이 보인다)이나 옮겨 간 뒤에만 목적지를 비추기 전에 다시 그린다 — 끝에서 한 번 더 그린다
    if (newChapter || moved) this.redraw();
    // 장이 넘어가면 다음 목적지가 화면 밖일 때 그쪽을 한 번 비춰 준다.
    if (newChapter) await this.showGoal(false);
    this.busy = false;
    if (notes.length) this.note = notes.join(' · ');
    this.redraw();
    this.drawPanel();
    if (!this.pending && firstArrival) await this.offerTask();
  }

  /** 다음 목적지(장의 다음 할 일)를 비춘다. force 가 아니면 이미 화면 안일 때는 그대로 둔다. 다 보면 일행 쪽으로 돌아온다. */
  private async showGoal(force: boolean): Promise<void> {
    const goal = nextGoal(this.save);
    if (!goal) return;
    const n = node(goal);
    const s = this.scroll;
    const inView = n.x >= s.x + 24 && n.x <= s.x + VIEW.w - 24 && n.y >= s.y + 24 && n.y <= s.y + VIEW.h - 30;
    if (inView && !force) return;
    const wasBusy = this.busy;
    this.busy = true;
    const back = { x: s.x, y: s.y };
    await this.panTo(n.x - VIEW.w / 2, n.y - VIEW.h / 2);
    this.floatAt(n.x, n.y - 30, `다음 ▶ ${n.name}`, COLORS.accent);
    await new Promise((r) => this.time.delayedCall(1100, r));
    await this.panTo(back.x, back.y);
    this.busy = wasBusy;
  }

  private panTo(x: number, y: number): Promise<void> {
    const from = { x: this.scroll.x, y: this.scroll.y };
    return new Promise((resolve) => {
      this.tweens.addCounter({
        from: 0,
        to: 1,
        duration: 700,
        ease: 'Sine.easeInOut',
        onUpdate: (tw) => {
          const t = tw.getValue() ?? 1;
          this.setScroll(from.x + (x - from.x) * t, from.y + (y - from.y) * t);
        },
        onComplete: () => resolve(),
      });
    });
  }

  private async play(key: string): Promise<void> {
    const lines = takeScene(this.save, key);
    if (!lines) return;
    storeSave(this.save);
    this.stopBubbles?.();
    // 장 카드 · 이야기 전투 앞뒤 = 이벤트 곡, 막간 = 막간 곡 — 끝나면 지도 곡으로
    const music = sceneBgm(key);
    if (music) playBgm(music);
    await playLines(this, lines, this.save);
    if (music && this.sys.isActive()) playBgm(journeyBgm(this.save.journey.chapter));
  }

  /** 처음 닿은 칸: 합류 등 이야기 효과를 먼저 적용하고(합류한 동료도 말하도록) 도착 장면을 본다. 칸에 닿아 장이 넘어가면 장 카드까지. */
  private async arriveScene(id: string): Promise<string[]> {
    const eff = arriveEffects(this.save, id);
    if (eff) storeSave(this.save);
    await this.play(`arrive.${id}`);
    await this.play(interludeKey(node(id).onArrive));
    if (eff?.chapter !== undefined) await this.play(chapterCardKey(this.save.journey.chapter));
    return this.effectNotes(eff);
  }

  /** 곡식 자루: 둑 아래 사람들이 「자진 납부」로 저울에 올린 자플랜 징발 곡식 — 돌려준다 / 싣고 간다(한 번만 묻는다) */
  private async askSacks(): Promise<string[]> {
    this.stopBubbles?.();
    const pick = await openDialog({
      title: '곡식 자루',
      message:
        '짐칸에 자플랜 징발 곡식 자루가 실려 왔다 — 둑 아래 사람들이 「자진 납부」로 제 손으로 저울에 올린 자루다. 귀퉁이를 기운 것, 매듭이 다른 것.\n\n' +
        `돌려준다: 바닷가 마을이 일행을 숨겨 준다 — 상점 ${Math.round(SACKS.discount * 10)}할 싸고 식량 값이 제값, 19장 길의 수배 습격 절반.\n` +
        `싣고 간다: 식량 +${SACKS.food} · ${SACKS.money}돈. 경비대가 쫓는다 — 19장 길의 수배 습격 ${sacksKeptText(this.save)}.`,
      ok: '돌려준다',
      cancel: '싣고 간다',
    });
    const give = pick !== null;
    const r = chooseSacks(this.save, give);
    if (!r.ok) return [];
    storeSave(this.save);
    playSfx(give ? 'levelup' : 'ui.coin');
    await this.play(give ? 'sacks.return' : 'sacks.keep');
    return r.note ? [r.note] : [];
  }

  /** 접경의 몫: 몫 화면 → (켈리가 「때리는 거요?」라고 물었으면 그 대화) → 마친다 → 대신 진 동료의 대사 → 걸쭉해진 죽. */
  private async doShareTask(): Promise<void> {
    if (this.busy || shareDone(this.save)) return;
    this.busy = true;
    this.drawPanel();
    const pick = await askShare(this, { tasks: shareTasks(this.save), candidates: isJoined(this.save, 'nika') ? shareCoverCandidates(this.save) : [] });
    if (!pick) {
      this.busy = false;
      this.note = '몫을 마쳐야 옛길 늪으로 들어간다 — 「몫」을 누른다';
      this.drawPanel();
      return;
    }
    if (pick.askedHit) await this.play('share.kelly.hit');
    const r = doShare(this.save, pick.cover);
    if (r.ok) {
      storeSave(this.save);
      playSfx('levelup');
      if (pick.cover) await this.play(`share.cover.${pick.cover}`);
      await this.play('share.done');
    } else playSfx('ui.error');
    this.busy = false;
    this.note = r.ok ? (r.note ?? '') : (r.reason ?? '');
    this.redraw();
    this.drawPanel();
  }

  /** 이야기 전투 앞: 효과(합류·배움)를 적용하고 앞이야기를 본다. 구덩이면 들보 받치기 → 결과 → 포위. */
  private async beforeScene(id: string): Promise<string[]> {
    const eff = beforeEffects(this.save, id);
    if (eff) storeSave(this.save);
    await this.play(`story.${id}.before`);
    const notes = this.effectNotes(eff);
    if (node(id).beam && !beamDone(this.save, id)) {
      this.stopBubbles?.();
      const hits = await playBeam(this);
      const r = beam(this.save, id, hits);
      storeSave(this.save);
      await this.play(`story.${id}.${r.saved ? 'saved' : 'helped'}`);
      if (r.note) notes.push(r.note);
    }
    await this.play(`story.${id}.surround`);
    // 굽이의 밤: 품삯 보리로 용병(호른 가르)을 살지 고른다. 지고 돌아와도 다시 고를 수 있다.
    const h = hireAt(id);
    if (h && !this.save.journey.hired.includes(h.id)) {
      const have = this.save.journey.barley;
      const can = have >= h.barley;
      this.stopBubbles?.();
      const pick = await openDialog({
        title: `${josa(h.name, '과')} 열셋`,
        message: `품삯 보리 한 자루(${formatBarley(h.barley)})로 ${josa(h.name, '을')} 산다 — 가진 보리 ${have}되.\n사면 굽이의 밤과 틈 두 싸움에 함께 싸운다(조작할 수 없다).\n사지 않으면 일행끼리 지킨다 — 질 수도 있다.${can ? '' : '\n\n보리가 모자라다 — 계단밭 일·탈곡·의뢰로 모으거나 중개인에게 바꾼다.'}`,
        ok: can ? `산다 (${formatBarley(h.barley)})` : '일행끼리 지킨다',
        cancel: can ? '일행끼리 지킨다' : null,
      });
      if (can && pick !== null) {
        const r = hire(this.save, id);
        if (r.ok) {
          storeSave(this.save);
          playSfx('ui.coin');
          await this.play(`story.${id}.hire`);
          if (r.note) notes.push(r.note);
        }
      } else notes.push(`${josa(h.name, '을')} 사지 않았다 — 일행끼리 굽이를 지킨다`);
    }
    return notes;
  }

  private effectNotes(eff: EffectNotes | null): string[] {
    if (!eff?.notes.length) return [];
    if (eff.joined.length || eff.unlocked.length) playSfx('levelup');
    return eff.notes;
  }

  // ───────── 그리기 ─────────

  private get mapW(): number {
    return Math.max(VIEW.w, WORLD.map.width ?? VIEW.w);
  }

  private get mapH(): number {
    return Math.max(VIEW.h, WORLD.map.height ?? VIEW.h);
  }

  private setScroll(x: number, y: number): void {
    this.scroll.x = Phaser.Math.Clamp(x, 0, this.mapW - VIEW.w);
    this.scroll.y = Phaser.Math.Clamp(y, 0, this.mapH - VIEW.h);
    this.world.setPosition(VIEW.x - this.scroll.x, VIEW.y - this.scroll.y);
  }

  private centerOn(x: number, y: number): void {
    this.setScroll(x - VIEW.w / 2, y - VIEW.h / 2);
  }

  /** 지도 위를 끌면 지도가 움직인다(걷는 중에는 일행을 따라간다). */
  private installDrag(): void {
    const inView = (p: Phaser.Input.Pointer) =>
      p.worldX >= VIEW.x && p.worldX <= VIEW.x + VIEW.w && p.worldY >= VIEW.y && p.worldY <= VIEW.y + VIEW.h;
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => {
      this.dragMoved = false;
      this.drag = !this.walking && inView(p) ? { px: p.worldX, py: p.worldY, sx: this.scroll.x, sy: this.scroll.y } : null;
    });
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
      if (!this.drag || !p.isDown) return;
      const dx = p.worldX - this.drag.px;
      const dy = p.worldY - this.drag.py;
      if (!this.dragMoved && Math.abs(dx) + Math.abs(dy) < DRAG_SLOP) return;
      this.dragMoved = true;
      this.setScroll(this.drag.sx - dx, this.drag.sy - dy);
    });
    this.input.on('pointerup', () => {
      this.drag = null;
    });
  }

  /** 지도 창 바깥 띠: 넘친 지도를 가리고, 가려진 칸이 눌리지 않게 막는다. 창이 16:9보다 길거나 넓으면 화면 밖도 보이므로 넉넉히 덮는다. */
  private drawFrame(): void {
    const M = 1000;
    const bands: Array<[number, number, number, number]> = [
      [-M, -M, GAME_WIDTH + 2 * M, VIEW.y + M],
      [-M, VIEW.y, VIEW.x + M, VIEW.h],
      [VIEW.x + VIEW.w, VIEW.y, GAME_WIDTH - VIEW.x - VIEW.w + M, VIEW.h],
      [-M, VIEW.y + VIEW.h, GAME_WIDTH + 2 * M, 270 - VIEW.y - VIEW.h + M],
    ];
    for (const [x, y, w, h] of bands) this.add.rectangle(x, y, w, h, 0x2a2116).setOrigin(0).setDepth(-5).setInteractive();
    this.add.graphics().setDepth(-4).lineStyle(2, 0x6b5232).strokeRect(VIEW.x, VIEW.y, VIEW.w, VIEW.h);
  }

  /**
   * 지도 바탕(양피지 무늬 · 땅 장식 · 강)은 바뀌지 않으므로 처음 한 번만 그려 그림 한 장으로 구워 두고
   * 게임을 켠 동안 다시 쓴다(설계서 20.12). 도형 명령 15만 개를 매 프레임 다시 그리지 않게.
   * 기기 해상도 그대로 구우면 태블릿에서 너무 커서 최대 2배로 굽는다. 땅 이름 · 메모 글자는 따로(선명하게).
   */
  private drawBase(): void {
    const key = 'map.base';
    const renderer = this.game.renderer as { getMaxTextureSize?: () => number };
    const maxTex = renderer.getMaxTextureSize?.() ?? 4096;
    const scale = Math.max(1, Math.min(2, currentZoom(), maxTex / this.mapW, maxTex / this.mapH));
    const old = this.textures.exists(key) ? this.textures.get(key) : null;
    if (old && (old.customData as { scale?: number }).scale !== scale) this.textures.remove(key);
    if (!this.textures.exists(key)) {
      const g = this.make.graphics({}, false);
      this.paintParchment(g);
      if (WORLD.map.decor) this.paintDecor(g, WORLD.map.decor);
      g.setScale(scale);
      const tex = this.textures.addDynamicTexture(key, Math.ceil(this.mapW * scale), Math.ceil(this.mapH * scale));
      if (tex) {
        tex.draw(g, 0, 0).render();
        (tex.customData as { scale?: number }).scale = scale;
      }
      g.destroy();
    }
    if (this.textures.exists(key)) this.world.add(this.add.image(0, 0, key).setOrigin(0).setScale(1 / scale));
    this.decorLabels = this.add.container(0, 0);
    this.world.add(this.decorLabels);
    if (WORLD.map.decor) this.drawDecorLabels(WORLD.map.decor);
  }

  private paintParchment(g: Phaser.GameObjects.Graphics): void {
    const [w, h] = [this.mapW, this.mapH];
    g.fillStyle(0xcdb98e).fillRect(0, 0, w, h);
    // 종이 얼룩(고정 무늬)
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < (w * h) / 430; i++) {
      g.fillStyle(rnd() < 0.5 ? 0xbfa978 : 0xd8c69d, 0.6).fillRect(2 + rnd() * (w - 6), 2 + rnd() * (h - 6), 2, 1);
    }
  }

  /** 땅 덩어리(자플랜·대치 회랑·경계의 숲·벨류엔), 강. 위쪽이 북이다. 글자는 drawDecorLabels. */
  private paintDecor(g: Phaser.GameObjects.Graphics, d: MapDecor): void {
    const poly = (pts: Array<[number, number]>) => pts.map(([x, y]) => new Phaser.Math.Vector2(x, y));
    // 땅 덩어리마다 다각형은 한 번만 만든다(점마다 새로 만들면 느리다)
    const polys = new Map<Array<[number, number]>, Phaser.Geom.Polygon>();
    const inside = (pts: Array<[number, number]>, x: number, y: number) => {
      let p = polys.get(pts);
      if (!p) polys.set(pts, (p = new Phaser.Geom.Polygon(pts.flat())));
      return Phaser.Geom.Polygon.Contains(p, x, y);
    };
    let seed = 11;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

    for (const r of d.regions) {
      const xs = r.points.map((p) => p[0]);
      const ys = r.points.map((p) => p[1]);
      const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
      switch (r.kind) {
        case 'zaflan':
          g.fillStyle(0x8c8579, 0.55).fillPoints(poly(r.points), true);
          // 산줄기
          for (let x = x0 + 4; x < x1 - 6; x += 15) {
            const h = 6 + rnd() * 6;
            g.fillStyle(0x5e584e, 0.8).fillTriangle(x, y1, x + 7, y1 - h, x + 14, y1);
            g.fillStyle(0xe8e2d2, 0.7).fillTriangle(x + 5, y1 - h + 3, x + 7, y1 - h, x + 9, y1 - h + 3);
          }
          break;
        case 'corridor':
          g.fillStyle(0x6f6556, 0.35).fillPoints(poly(r.points), true);
          g.lineStyle(1, 0x4a4036, 0.6);
          for (let x = x0 + 6; x < x1; x += 13) {
            for (let y = y0 + 4; y < y1 - 2; y += 6) {
              if (!inside(r.points, x, y) || rnd() < 0.5) continue;
              g.lineBetween(x - 2, y - 2, x + 2, y + 2).lineBetween(x - 2, y + 2, x + 2, y - 2);
            }
          }
          break;
        case 'forest':
          g.fillStyle(0x3b5232, 0.8).fillPoints(poly(r.points), true);
          for (let y = y0 + 6; y < y1; y += 9) {
            for (let x = x0 + 3; x < x1 - 3; x += 8) {
              if (!inside(r.points, x + 3, y)) continue;
              g.fillStyle(rnd() < 0.5 ? 0x2a3d23 : 0x4c6a3e, 0.9).fillTriangle(x, y + 5, x + 3, y - 2, x + 6, y + 5);
            }
          }
          break;
        case 'wetland':
          // 실베인 늪지: 물빛 땅에 물웅덩이와 갈대 무늬
          g.fillStyle(0x7f9a7a, 0.35).fillPoints(poly(r.points), true);
          for (let y = y0 + 5; y < y1; y += 8) {
            for (let x = x0 + 4; x < x1 - 4; x += 11) {
              const jx = x + (rnd() - 0.5) * 4;
              if (!inside(r.points, jx, y)) continue;
              const k = rnd();
              if (k < 0.3) g.fillStyle(0x6f93b5, 0.45).fillEllipse(jx, y, 7, 2.5);
              else if (k < 0.6) g.lineStyle(1, 0x4f6b45, 0.7).lineBetween(jx, y + 2, jx - 1, y - 3).lineBetween(jx + 2, y + 2, jx + 2, y - 2);
            }
          }
          break;
        case 'belluen':
          g.fillStyle(0x6b5a8a, 0.45).fillPoints(poly(r.points), true);
          // 요새탑(땅 덩어리 오른쪽 아래 구석에)
          for (const [dx, dy] of [[22, 30], [48, 18], [16, 74], [70, 44]]) {
            const [tx, ty] = [x1 - dx, y1 - dy];
            if (!inside(r.points, tx, ty)) continue;
            g.fillStyle(0x3e3352, 0.85).fillRect(tx - 3, ty - 8, 6, 8).fillTriangle(tx - 4, ty - 8, tx, ty - 13, tx + 4, ty - 8);
          }
          break;
        case 'mountain':
          // 옛 돌산: 허연 흙 — 바위 봉우리
          g.fillStyle(0xb7ab92, 0.5).fillPoints(poly(r.points), true);
          for (let y = y0 + 10; y < y1; y += 14) {
            for (let x = x0 + 6; x < x1 - 8; x += 17) {
              const jx = x + (rnd() - 0.5) * 6;
              if (!inside(r.points, jx + 6, y)) continue;
              const h = 5 + rnd() * 6;
              g.fillStyle(0x7d735f, 0.75).fillTriangle(jx, y, jx + 6, y - h, jx + 12, y);
              g.fillStyle(0xe6dfcf, 0.7).fillTriangle(jx + 4, y - h + 2, jx + 6, y - h, jx + 8, y - h + 2);
            }
          }
          break;
        case 'dran':
          // 드란: 무릎 높이 돌담의 계단밭
          g.fillStyle(0x9a8d6c, 0.45).fillPoints(poly(r.points), true);
          g.lineStyle(1, 0x5f5640, 0.7);
          for (let y = y0 + 6; y < y1; y += 6) {
            const row: number[] = [];
            for (let x = x0; x <= x1; x += 2) if (inside(r.points, x, y)) row.push(x);
            if (row.length > 1) g.lineBetween(row[0] + 2, y, row[row.length - 1] - 2, y);
          }
          break;
        case 'mist':
          // 산안개: 흰 안개 덩어리(길잡이 없이 들어가면 길을 잃는 칸 둘레)
          for (let y = y0 + 3; y < y1; y += 6) {
            for (let x = x0 + 3; x < x1; x += 9) {
              const jx = x + (rnd() - 0.5) * 5;
              if (!inside(r.points, jx, y)) continue;
              g.fillStyle(0xf4f2ec, 0.35 + rnd() * 0.25).fillEllipse(jx, y, 12 + rnd() * 8, 4 + rnd() * 2);
            }
          }
          break;
        case 'wheat':
          // 로엔 북부 들: 마른 밀밭 — 누런 땅에 이랑 줄과 이삭 점
          g.fillStyle(0xd3b66a, 0.32).fillPoints(poly(r.points), true);
          for (let y = y0 + 8; y < y1; y += 9) {
            for (let x = x0 + 4; x < x1 - 4; x += 14) {
              const jx = x + (rnd() - 0.5) * 6;
              if (!inside(r.points, jx, y) || !inside(r.points, jx + 9, y)) continue;
              g.lineStyle(1, 0xa08540, 0.55).lineBetween(jx, y, jx + 9, y - 1);
              if (rnd() < 0.35) g.fillStyle(0xc49a3c, 0.7).fillRect(jx + 4, y - 3, 1, 2);
            }
          }
          break;
        case 'sea':
          // 서쪽 바다: 짙은 물빛에 물결 줄(아르베인 관문 아래 — 길이 끝나는 데)
          g.fillStyle(0x4f7fae, 0.55).fillPoints(poly(r.points), true);
          for (let y = y0 + 3; y < y1; y += 5) {
            for (let x = x0 + 2; x < x1 - 6; x += 11) {
              const jx = x + (rnd() - 0.5) * 4;
              if (!inside(r.points, jx, y) || !inside(r.points, jx + 6, y)) continue;
              g.lineStyle(1, 0xcfe0f0, 0.5).lineBetween(jx, y, jx + 3, y - 1);
              g.lineBetween(jx + 3, y - 1, jx + 6, y);
            }
          }
          break;
        case 'sand':
          // 모래벌: 강 한가운데 물 밑 모래 등 — 강물 위에 엷은 모래빛과 비스듬한 줄무늬
          g.fillStyle(0xe2cf9a, 0.55).fillPoints(poly(r.points), true);
          g.lineStyle(1, 0xb79f62, 0.6);
          for (let y = y0 + 4; y < y1; y += 5) {
            for (let x = x0 + 2; x < x1 - 2; x += 8) {
              if (inside(r.points, x, y) && inside(r.points, x + 5, y - 2)) g.lineBetween(x, y, x + 5, y - 2);
            }
          }
          break;
      }
    }

    for (const river of d.rivers) {
      const pts = poly(river.points);
      // 윗늪 개울: 잿빛 — 돌마다 재를 풀어 가라앉힌 빛
      g.lineStyle(6, river.ashen ? 0x8a8a86 : 0x5f86b8, 0.5).strokePoints(pts);
      g.lineStyle(2, river.ashen ? 0xc2c0b6 : 0xa9c7e2, 0.6).strokePoints(pts);
    }
  }

  /** 땅 이름 · 지도 메모(구운 바탕 위에 선명한 글자로) */
  private drawDecorLabels(d: MapDecor): void {
    this.decorLabels.removeAll(true);
    for (const r of d.regions) {
      if (!r.label || !r.labelAt) continue;
      const color =
        r.kind === 'forest'
          ? '#d8e6c8'
          : r.kind === 'belluen'
            ? '#3a2a52'
            : r.kind === 'wetland'
              ? '#2c4030'
              : r.kind === 'dran'
                ? '#3d3526'
                : r.kind === 'wheat'
                  ? '#5a4618'
                  : r.kind === 'sea'
                    ? '#e8f0f8'
                    : '#2f2a24';
      const originX = r.kind === 'belluen' ? 1 : 0.5;
      const forest = r.kind === 'forest';
      this.decorLabels.add(addLabel(this, r.labelAt[0], r.labelAt[1], r.label, { size: 'tiny', color, bold: true, originX, ...(forest ? { align: 'center', lineSpacing: -1 } : {}) }));
    }
    for (const n of d.notes) this.decorLabels.add(addLabel(this, n.x, n.y, n.text, { size: 'tiny', color: '#5a4126', originX: n.originX ?? 0 }));
  }

  /** 칸·길·표시. 아직 이르지 않은 장의 칸은 보이지 않고, 지나온 칸·막힌 칸은 흐리게. 걷는 동안에는 갈 수 있는 칸 고리를 숨긴다. */
  private redraw(): void {
    this.layer.removeAll(true);
    this.hud.removeAll(true);
    this.save = loadSave();
    const L = this.layer;
    drawJourneyBar(this, this.save, this.hud);
    const j = this.save.journey;
    const title = addText(this, 8, 4, chapterName(j.chapter), { size: 'small', color: COLORS.accent, bold: true });
    this.hud.add(title);
    // 다음 목적지: 누르면 지도가 그쪽을 비춘다.
    const goal = nextGoal(this.save);
    if (goal) {
      const next = addText(this, 8 + title.width + 8, 4, `다음 ▶ ${node(goal).name}`, { size: 'small', color: COLORS.silver });
      next.setInteractive({ useHandCursor: true }).on('pointerup', () => {
        if (!this.busy && !this.walking) void this.showGoal(true);
      });
      this.hud.add(next);
    }
    const nodes = WORLD.map.nodes;
    const idle = !this.walking && !this.midRoad && !this.busy;
    const reach = idle ? neighbors(this.save) : [];
    const here = node(j.node);
    const stuck = !!here.story && !j.cleared.includes(j.node);
    const seen = (id: string) => revealed(this.save, id);

    const g = this.add.graphics();
    L.add(g);
    const drawn = new Set<string>();
    for (const [id, n] of Object.entries(nodes)) {
      if (!seen(id)) continue;
      for (const to of n.links) {
        const key = [id, to].sort().join('-');
        if (drawn.has(key) || !seen(to)) continue;
        drawn.add(key);
        const m = nodes[to];
        const open = nodeOpen(this.save, id) && nodeOpen(this.save, to);
        g.lineStyle(2, 0x7a5c38, open ? 0.8 : 0.3).lineBetween(n.x, n.y, m.x, m.y);
      }
    }

    const scent = goshScents(this.save);
    const partyLevel = averageLevel(this.save.formation.slice(0, 4).filter((id) => isJoined(this.save, id)).map((id) => this.save.members[id].level));
    for (const [id, n] of Object.entries(nodes)) {
      if (!seen(id)) continue;
      const cleared = j.cleared.includes(id);
      const open = nodeOpen(this.save, id);
      const color = !open || (n.type === 'boss' && cleared) ? 0x8a8170 : NODE_COLORS[n.type];
      const canGo = reach.includes(id);
      if (canGo) {
        const ring = this.add.circle(n.x, n.y, 11, 0xffffff, 0).setStrokeStyle(2, COLORS.accentHex);
        this.tweens.add({ targets: ring, alpha: 0.3, duration: 600, yoyo: true, repeat: -1 });
        L.add(ring);
      }
      const a = open ? 1 : 0.45;
      g.fillStyle(0x3a2a18, a).fillCircle(n.x, n.y, 8);
      g.fillStyle(color, a).fillCircle(n.x, n.y, 6.5);
      if (n.type === 'town') g.fillStyle(0x3a2a18, a).fillRect(n.x - 2.5, n.y - 2.5, 5, 5);
      if (n.type === 'boss') g.fillStyle(0x3a2a18, a).fillTriangle(n.x, n.y - 4, n.x - 3.5, n.y + 3, n.x + 3.5, n.y + 3);
      if (n.type === 'camp') g.fillStyle(0x3a2a18, a).fillTriangle(n.x, n.y - 4, n.x - 4, n.y + 3, n.x + 4, n.y + 3);

      L.add(addLabel(this, n.x, n.y + 9, n.name, { size: 'small', color: open ? INK : '#7a6a50', originX: 0.5 }));
      // 지역 레벨: 일행보다 많이 낮으면 회색(경험치가 적다), 많이 높으면 빨강(위험하다)
      if (n.type !== 'town' && n.level) {
        const gap = n.level - partyLevel;
        const color = gap >= 2 ? '#a11f12' : gap <= -2 ? '#8a8170' : '#3a2a18';
        L.add(addLabel(this, n.x + 9, n.y - 5, `Lv${n.level}`, { size: 'tiny', color, bold: gap >= 2 }));
      }
      const marks: string[] = [];
      if (!open) marks.push(lockReason(this.save, id)?.startsWith('지나온') ? '지나옴' : '잠김');
      else {
        if (n.type === 'boss') marks.push(cleared ? '✓' : '★');
        if (id === goal && n.type !== 'boss') marks.push('▶');
        if (questAt(this.save, id)) marks.push('!의뢰');
        if (talkAt(this.save, id)) marks.push('!교섭');
        if (n.town && Object.entries(j.quests).some(([q, st]) => st.status !== 'active' && WORLD.quests[q].town === n.town)) marks.push('보고');
      }
      if (marks.length) L.add(addLabel(this, n.x, n.y - 20, marks.join(' '), { size: 'small', color: open ? '#8a1f12' : '#7a6a50', originX: 0.5, bold: true }));
      // 고슈의 코: 이웃 길에 무엇이 기다리는지 미리 안다.
      if (scent && canGo && id in j.forecast) {
        const enc = j.forecast[id];
        const smell = enc ? `${GAME_DATA.encounters[enc].name} 냄새` : '조용하다';
        L.add(addLabel(this, n.x, n.y + 22, smell, { size: 'tiny', color: enc ? '#8a1f12' : '#2f5a22', originX: 0.5, bold: true }));
      }
      // 갈 수 있는 이웃은 누르면 걷고, 막힌 이웃은 누르면 까닭을 알려 준다.
      const lockedNeighbor = idle && !stuck && !open && here.links.includes(id);
      if (canGo || lockedNeighbor) {
        const zone = this.add.zone(n.x, n.y + 4, 44, 30).setInteractive({ useHandCursor: true });
        zone.on('pointerup', () => {
          if (this.dragMoved) return;
          if (canGo) void this.go(id);
          else this.say(lockReason(this.save, id) ?? '아직 갈 수 없다', true);
        });
        L.add(zone);
      }
    }
    if (rainMasksScent(this.save)) {
      this.hud.add(addLabel(this, VIEW.x + 4, VIEW.y + VIEW.h - 10, '비가 냄새를 먹었다 — 오늘은 고슈도 길의 습격을 미리 맡지 못한다', { size: 'tiny', color: '#5a4126' }));
    } else if (!scent && isJoined(this.save, 'gosh')) {
      this.hud.add(addLabel(this, VIEW.x + 4, VIEW.y + VIEW.h - 10, '고슈가 출전하면 길의 습격 냄새가 보인다(비 오는 날은 못 맡는다)', { size: 'tiny', color: '#5a4126' }));
    }
    if (this.mapW > VIEW.w || this.mapH > VIEW.h) {
      this.hud.add(addLabel(this, VIEW.x + VIEW.w - 4, VIEW.y + VIEW.h - 10, '끌어서 지도를 본다', { size: 'tiny', color: '#5a4126', originX: 1 }));
    }
  }

  private say(text: string, error = false): void {
    if (error) playSfx('ui.error');
    this.note = text;
    this.drawPanel();
  }

  /** 아래 판: 지금 있는 곳과 할 수 있는 일. */
  private drawPanel(): void {
    this.panel.removeAll(true);
    const P = this.panel;
    const j = this.save.journey;
    const here = node(j.node);
    P.add(addPanel(this, 6, 222, GAME_WIDTH - 12, 28, 0.92));

    const actions: Array<[string, () => void, boolean?]> = [];
    const p = this.pending;
    const tired = !stepsLeft(this.save).normal;
    if (this.walking || this.busy) {
      // 걷는 중·장면 중에는 고를 것이 없다
    } else if (p?.kind === 'story') {
      actions.push(['싸운다', () => void this.fight(p.encounter, { story: j.node }), true]);
      actions.push(['물러난다', () => void this.retreat()]);
    } else if (p?.kind === 'wild' && !p.ambush) {
      actions.push(['맞선다', () => void this.fight(p.encounter, {}), true]);
      const c = prePacifyChance(this.save, p.encounter, false);
      if (c > 0) {
        const odds = inFront(this.save, 'nika') ? `${Math.round(c * 10)}할` : '';
        actions.push([`회유 ${odds}`.trim(), () => void this.pacify(p.encounter, false)]);
        if (j.food > 0) actions.push(['먹이+회유', () => void this.pacify(p.encounter, true)]);
      }
      actions.push(['피한다', () => void this.avoid()]);
    } else {
      if (here.type === 'town' && here.town) actions.push(['마을로', () => this.scene.start('Town', { town: here.town }), true]);
      if (here.task === 'share' && !shareDone(this.save)) actions.push(['몫', () => void this.doShareTask(), true]);
      const quest = questAt(this.save, j.node);
      if (quest) actions.push(['의뢰 전투', () => void this.fight(WORLD.quests[quest].encounter!, { quest }), true]);
      const talkQ = talkAt(this.save, j.node);
      if (talkQ) actions.push(['교섭', () => this.doTalk(talkQ), true]);
      if (here.gather) actions.push(['채집', () => this.doGather()]);
      if (here.type !== 'town') actions.push(['야영', () => this.doCamp(), tired]);
      // 야영한 밤: 들을 수 있는 모닥불 이야기(설계서 20.8)
      const fire = campfireReady(this.save);
      if (fire) actions.unshift(['모닥불', () => void this.doCampfire(fire.id), true]);
    }
    const shown = actions.slice(0, 4);
    const left = GAME_WIDTH - 8 - shown.length * 54;
    shown.forEach(([label, onTap, hi], i) =>
      P.add(addButton(this, left + 27 + i * 54, 236, label, onTap, { width: 52, height: 20, size: 'small', highlight: !!hi })),
    );
    let desc: string;
    if (this.walking) desc = `${josa(node(j.node).name, '으로')} 걷는 중… 화면을 누르면 빨리 걷는다`;
    else if (this.note) desc = this.note;
    else {
      const rest = here.type !== 'town' ? ` · 야영: ${campHint(this.save)}·하루 지남` : '';
      const tiredNote = tired ? (stepsLeft(this.save).forced ? ' · 오늘 걸음을 다 썼다(강행군 1칸 가능)' : ' · 지쳤다 — 쉬어야 걷는다') : '';
      const area = here.type !== 'town' && here.level ? ` · 지역 Lv${here.level}` : '';
      const fog = here.fog ? ' · 산안개 — 길잡이(유안 · 출전한 고슈) 없이 들어오면 길을 잃기도 한다' : '';
      // 습격이 느는 만큼: 확률 숫자는 니카가 출전해 있을 때만
      const nika = inFront(this.save, 'nika');
      const more = (n: string) => (nika ? `습격 +${n}` : '습격이 잦다');
      const chase = here.pursuit && pursuitActive(this.save) ? ` · 추적대 순찰(${more(`${Math.round(pursuitBonus(this.save) * 100)}%`)})` : '';
      const wrath = wrathStage(j.favor);
      const angry = wrath && here.type !== 'town' ? ` · 숲의 분노 ${wrath}단계(${more(`${wrath}할`)})` : '';
      const hunted = here.bounty && bountyActive(this.save) ? ` · 현상금 사냥꾼(${more(`${Math.round(BOUNTY.rate * 10)}할`)})` : '';
      desc = `${here.name}${area} — ${TYPE_NAMES[here.type]}${fog}${chase}${hunted}${angry}${tiredNote || rest}${isStarving(this.save) ? ' · 굶주림: 켈리 강화 위력 -30%, 최대 HP -20%' : ''}`;
    }
    const color = this.note && !this.walking ? COLORS.accent : COLORS.silver;
    P.add(addText(this, 12, 224, desc, { size: 'small', color }).setWordWrapWidth(left - 18, true));
  }

  // ───────── 걷기 ─────────

  private placeMarker(id: string): void {
    const n = node(id);
    this.bob?.stop();
    this.marker.setPosition(n.x, n.y - 6);
    this.bob = this.tweens.add({ targets: this.marker, y: n.y - 9, duration: 500, yoyo: true, repeat: -1 });
  }

  /** 일행 표식의 화면 좌표(말풍선용) */
  private markerScreen(): { x: number; y: number } {
    return { x: this.marker.x + this.world.x, y: this.marker.y + this.world.y - 22 };
  }

  /** from → to 길의 t0 ~ t1 구간을 걷는다. 발자국을 남기고, 지도가 일행을 따라간다. 화면을 누르면 빨리 걷는다. */
  private walk(from: string, to: string, t0: number, t1: number): Promise<void> {
    const a = node(from);
    const b = node(to);
    const dist = Phaser.Math.Distance.Between(a.x, a.y, b.x, b.y);
    const duration = Phaser.Math.Clamp((WALK.msPer85 * dist) / 85, WALK.min, WALK.max) * Math.abs(t1 - t0);
    this.bob?.stop();
    this.bob = null;
    // 일행 그림은 왼쪽을 본다 — 오른쪽으로 갈 때만 뒤집는다.
    this.marker.setFlipX(b.x > a.x);
    let lastStep = t0 * dist;
    let foot = 0;
    return new Promise((resolve) => {
      const tween = this.tweens.addCounter({
        from: t0,
        to: t1,
        duration: Math.max(1, duration),
        onUpdate: (tw) => {
          const t = tw.getValue() ?? t1;
          const x = Phaser.Math.Linear(a.x, b.x, t);
          const y = Phaser.Math.Linear(a.y, b.y, t);
          const d = t * dist;
          this.marker.setPosition(x, y - 6 - Math.abs(Math.sin(d * 0.35)) * 2.5);
          this.centerOn(x, y);
          if (d - lastStep >= 5) {
            lastStep = d;
            foot += 1;
            if (foot % 2) playSfx('walk.step', { volume: 0.5 });
            const nx = -(b.y - a.y) / dist;
            const ny = (b.x - a.x) / dist;
            const side = foot % 2 ? 2 : -2;
            this.trail.fillStyle(0x2a1d10, 0.85).fillRect(x + nx * side - 1, y + ny * side - 1, 2, 2);
          }
        },
        onComplete: () => {
          this.input.off('pointerdown', hurry);
          resolve();
        },
      });
      const hurry = () => {
        tween.timeScale = WALK.fast;
      };
      this.input.on('pointerdown', hurry);
    });
  }

  private floatText(text: string, color: string): void {
    this.floatAt(this.marker.x, this.marker.y - 26, text, color, 500);
  }

  private floatAt(x: number, y: number, text: string, color: string, delay = 900): void {
    const t = addText(this, x, y, text, { size: 'small', color, bold: true, originX: 0.5 });
    this.world.add(t);
    this.tweens.add({ targets: t, y: t.y - 14, alpha: 0, delay, duration: 700, onComplete: () => t.destroy() });
  }

  /** 하루 걸음을 다 썼으면 강행군을 할지 묻는다. */
  private async confirmForced(to: string): Promise<boolean> {
    if (isLocalMove(this.save.journey.node, to)) return true;
    const left = stepsLeft(this.save);
    if (left.normal || !left.forced) return true;
    const ok = await openDialog({
      title: '강행군',
      message: `오늘 걸을 수 있는 ${stepsPerDay(this.save)}칸을 다 걸었다.\n한 칸 더 가면 일행 모두 피로 +1 (피로는 여관에서 풀린다).\n그다음은 야영하거나 여관에서 쉬어야 걸을 수 있다.`,
      ok: '강행군',
      cancel: '그만두기',
    });
    return ok !== null;
  }

  private async go(to: string): Promise<void> {
    if (this.busy || this.pending || this.walking) return;
    if (!(await this.confirmForced(to))) return;
    const from = this.save.journey.node;
    const hadFood = this.save.journey.food > 0;
    const r = moveTo(this.save, to, Math.random);
    if (!r.ok) {
      this.say(r.reason ?? '', true);
      return;
    }
    playSfx('ui.tap');
    // 산안개: 길을 잃고 떠난 칸으로 돌아왔다(걸음·식량은 들었다).
    if (r.lost) {
      storeSave(this.save);
      this.floatText('산안개 — 길을 잃었다', COLORS.bad);
      this.note = r.note ?? '';
      this.redraw();
      this.drawPanel();
      return;
    }
    const a = r.arrival!;
    // 처음 닿는 칸이 아니면 가끔 길 위 잡담
    const banter =
      !r.local && a.kind !== 'story' && a.kind !== 'town' && seenScene(this.save, `arrive.${to}`) && Math.random() < BANTER_CHANCE
        ? takeBanter(this.save, Math.random)
        : null;
    storeSave(this.save);

    this.note = '';
    this.walking = true;
    this.stopBubbles?.();
    this.trail.clear();
    this.redraw();
    this.drawPanel();
    if (r.local) this.floatText('마을 안', COLORS.silver);
    else if (r.forced) this.floatText('강행군 — 전원 피로 +1', COLORS.bad);
    else this.floatText(hadFood ? '식량 -1' : '식량 없음 — 굶주린 채', hadFood ? COLORS.accent : COLORS.bad);
    if (banter) this.stopBubbles = bubbleLines(this, () => this.markerScreen(), banter);

    if (a.kind === 'wild') {
      await this.walk(from, to, 0, AMBUSH_AT);
      this.midRoad = { from, to, t: AMBUSH_AT };
      this.walking = false;
      await this.alarm();
      this.onWild(a);
      if (r.note) this.prependNote(r.note);
      return;
    }
    await this.walk(from, to, 0, 1);
    this.walking = false;
    this.placeMarker(to);
    await this.arrive(a);
    // 산안개의 길잡이(유안의 바람의 길잡이 · 고슈의 코)
    if (r.note) this.prependNote(r.note);
  }

  private prependNote(text: string): void {
    this.note = this.note ? `${text} · ${this.note}` : text;
    this.drawPanel();
  }

  /** 길 중간에서 무언가 튀어나온다 */
  private alarm(): Promise<void> {
    const t = addText(this, this.marker.x, this.marker.y - 26, '!', { size: 'title', color: '#c0392b', bold: true, originX: 0.5, originY: 1 });
    this.world.add(t);
    this.stopBubbles?.();
    playSfx('map.alarm');
    this.note = '무언가 튀어나왔다!';
    this.drawPanel();
    this.cameras.main.shake(250, 0.006);
    this.tweens.add({ targets: t, y: t.y - 4, duration: 120, yoyo: true, repeat: 2 });
    return new Promise((resolve) =>
      this.time.delayedCall(650, () => {
        t.destroy();
        resolve();
      }),
    );
  }

  private onWild(a: Extract<Arrival, { kind: 'wild' }>): void {
    const enc = GAME_DATA.encounters[a.encounter];
    if (a.ambush) {
      this.busy = true;
      this.note = rainMasksScent(this.save)
        ? `기습! ${enc.name} — 비가 냄새를 먹었다. 고슈도 미리 맡지 못했다`
        : `기습! ${enc.name} — 편성을 바꿀 틈이 없다`;
      this.drawPanel();
      this.time.delayedCall(700, () => this.scene.start('Battle', { encounter: a.encounter, ctx: { mode: 'journey', ambush: true } }));
      return;
    }
    this.pending = a;
    const hunt = huntCounts(this.save, a.encounter) ? ' (맞서서 쓰러뜨리면 숲의 호의 -1)' : '';
    this.note = `고슈: 「…${enc.name}. 온다.」 — 미리 알았다. 맞서거나, 회유하거나, 피한다.${hunt}`;
    this.redraw();
    this.drawPanel();
  }

  /** 습격을 넘기고 남은 길을 마저 걷는다 */
  private async finishRoad(note: string): Promise<void> {
    const m = this.midRoad;
    this.pending = null;
    this.midRoad = null;
    if (m) {
      this.walking = true;
      this.drawPanel();
      await this.walk(m.from, m.to, m.t, 1);
      this.walking = false;
      this.placeMarker(m.to);
    }
    this.busy = true;
    const notes = await this.arriveScene(this.save.journey.node);
    this.busy = false;
    this.note = [note, ...notes].join(' · ');
    this.redraw();
    this.drawPanel();
    await this.offerTask();
  }

  /** 할 일이 있는 칸(접경의 몫)에 닿으면 바로 그 화면을 연다. 「나중에」면 아래 판의 단추로 다시 연다. */
  private async offerTask(): Promise<void> {
    const here = node(this.save.journey.node);
    if (here.task === 'share' && !shareDone(this.save)) await this.doShareTask();
  }

  private async arrive(a: Arrival): Promise<void> {
    const here = this.save.journey.node;
    if (a.kind === 'town') {
      this.scene.start('Town', { town: a.town });
      return;
    }
    this.busy = true;
    this.drawPanel();
    const notes = await this.arriveScene(here);
    switch (a.kind) {
      case 'story':
        notes.push(...(await this.beforeScene(here)));
        this.pending = a;
        notes.push(`이야기 전투: ${GAME_DATA.encounters[a.encounter].name} — 도주할 수 없다. 편성하고 싸우거나 물러난다.`);
        break;
      case 'quest':
        notes.push(`의뢰 지점 — 「${WORLD.quests[a.quest].name}」. 준비되면 「의뢰 전투」를 누른다.`);
        break;
      default: {
        const t = talkAt(this.save, here);
        if (t) notes.push(`교섭 지점 — 「${WORLD.quests[t].name}」. 「교섭」을 누른다.`);
        else if (!notes.length) notes.push(`${node(here).name}에 닿았다. 조용하다.`);
      }
    }
    this.busy = false;
    this.note = notes.join(' · ');
    this.redraw();
    this.drawPanel();
    await this.offerTask();
  }

  // ───────── 고르기 ─────────

  private async fight(encounter: string, extra: { story?: string; quest?: string }): Promise<void> {
    if (this.busy) return;
    if (extra.quest) {
      this.busy = true;
      await this.play(`quest.${extra.quest}.battle`);
    }
    const ctx = { mode: 'journey', node: this.save.journey.node, ...extra };
    this.scene.start('Formation', { encounter, ctx, back: { scene: 'Map' } });
  }

  private async retreat(): Promise<void> {
    const from = this.save.journey.node;
    retreat(this.save, Math.random);
    storeSave(this.save);
    this.pending = null;
    this.walking = true;
    this.trail.clear();
    this.redraw();
    this.drawPanel();
    await this.walk(from, this.save.journey.node, 0, 1);
    this.walking = false;
    this.placeMarker(this.save.journey.node);
    this.note = '물러났다.';
    this.redraw();
    this.drawPanel();
  }

  private avoid(): Promise<void> {
    playSfx('flee');
    return this.finishRoad('고슈를 따라 바람을 거슬러 돌아갔다 — 마주치지 않았다.');
  }

  private async pacify(encounter: string, bait: boolean): Promise<void> {
    const chance = prePacifyChance(this.save, encounter, bait);
    let tamed: boolean | undefined;
    if (canTame(chance) && goshScents(this.save) && (!bait || this.save.journey.food > 0)) {
      const enc = GAME_DATA.encounters[encounter];
      const lead = enc.enemies.map((id) => GAME_DATA.enemies[id]).find((e) => e.leader) ?? GAME_DATA.enemies[enc.enemies[0]];
      this.busy = true;
      this.drawPanel();
      tamed = await askTame(this, {
        chance,
        odds: inFront(this.save, 'nika') ? `${Math.round(chance * 10)}할` : chance >= 0.3 ? '반반' : '낮음',
        beastName: lead.name,
        texture: lead.sprite,
      });
      this.busy = false;
    }
    const r = prePacify(this.save, encounter, bait, Math.random, tamed);
    if (!r.ok) {
      this.say(r.reason ?? '', true);
      this.drawPanel();
      return;
    }
    storeSave(this.save);
    const how = tamed !== undefined ? '길들이기' : '회유';
    if (r.success) {
      playSfx('pacify');
      const ups = r.levelUps?.length ? ` · 레벨업 ${r.levelUps.length}명` : '';
      await this.finishRoad(`${how} 성공 — 무리가 돌아갔다. 경험치 ${r.exp}${ups}${r.note ? ` · ${r.note}` : ''}`);
      return;
    }
    this.pending = null;
    this.busy = true;
    this.say(`${how} 실패 — 덤벼든다!`, true);
    this.time.delayedCall(800, () => this.scene.start('Battle', { encounter, ctx: { mode: 'journey' } }));
  }

  private doGather(): void {
    const r = gather(this.save, Math.random);
    if (r.ok) {
      storeSave(this.save);
      playSfx('item');
    } else playSfx('ui.error');
    this.note = r.ok ? (r.note ?? '') : (r.reason ?? '');
    this.redraw();
    this.drawPanel();
  }

  private doCamp(): void {
    const r = camp(this.save, Math.random);
    if (r.ok) {
      storeSave(this.save);
      playSfx('heal');
    } else playSfx('ui.error');
    this.note = r.ok ? (r.note ?? '') : (r.reason ?? '');
    const fire = r.ok ? campfireReady(this.save) : null;
    if (fire) this.note = `${this.note} · ${campfireLabel(fire)}`;
    this.redraw();
    this.drawPanel();
  }

  /** 모닥불 이야기를 듣는다(한 번만). */
  private async doCampfire(id: string): Promise<void> {
    if (this.busy) return;
    const lines = takeCampfire(this.save, id);
    if (!lines) return;
    storeSave(this.save);
    this.busy = true;
    this.drawPanel();
    await playLines(this, lines, this.save);
    this.busy = false;
    this.note = '';
    this.drawPanel();
  }

  private doTalk(id: string): void {
    const r = talk(this.save, id);
    if (r.ok) {
      storeSave(this.save);
      playSfx('buff');
      const who = WORLD.quests[id].needs;
      if (who) this.stopBubbles = bubbleLines(this, () => this.markerScreen(), [[who, '…응, 응. 그랬구나. 이제 괜찮대.']]);
    } else playSfx('ui.error');
    this.note = r.ok ? (r.note ?? '') : (r.reason ?? '');
    this.redraw();
    this.drawPanel();
  }
}
