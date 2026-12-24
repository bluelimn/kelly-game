import { fitScale } from '../assets';
import * as Phaser from 'phaser';
import { playSfx } from '../audio';
import { PACIFY } from '../battle/engine';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { addButton } from './button';
import { addText } from './text';

/** 숨 맞추기: 짐승의 숨(흰 원)이 이 반지름 사이를 오르내리고, 금빛 고리(RING)에 닿을 때 누른다. */
const BREATH = { min: 12, max: 60 } as const;
const RING = 36;
const TRIES = 3;
const NEED = 2;

/**
 * 확률이 낮을수록 어렵다: 고리가 가늘어지고 숨이 빨라진다.
 * 5할 바로 아래면 고리 ±8·한 숨 2초, 최저(5%)면 고리 ±3.5·한 숨 1.1초.
 */
export function tameParams(chance: number): { band: number; period: number } {
  const span = PACIFY.tameBelow - PACIFY.min;
  const d = Math.min(1, Math.max(0, (PACIFY.tameBelow - chance) / span));
  return { band: 8 - 4.5 * d, period: 2000 - 900 * d };
}

export interface TameOptions {
  chance: number;
  /** 「2할」(니카가 있을 때) 또는 「낮음」 */
  odds: string;
  beastName: string;
  /** 가운데 띄울 짐승 그림 */
  texture?: string;
  frame?: number;
}

/**
 * 회유 확률이 5할 미만일 때: 길들이기(숨 맞추기)를 할지 운에 맡길지 고른다.
 * 길들이기를 하면 3번 눌러 2번 맞히면 성공(true), 아니면 실패(false). 운에 맡기면 undefined.
 */
export function askTame(scene: Phaser.Scene, opts: TameOptions): Promise<boolean | undefined> {
  return new Promise((resolve) => {
    const root = scene.add.container(0, 0).setDepth(1100);
    const blocker = scene.add.rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT, 0x000000, 0.6).setOrigin(0).setInteractive();
    const box = scene.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT / 2, 300, 210, 0x0d0f1a, 0.96).setStrokeStyle(1, COLORS.accentHex);
    root.add([blocker, box]);
    const top = GAME_HEIGHT / 2 - 105;
    root.add(addText(scene, GAME_WIDTH / 2, top + 6, `길들이기 — ${opts.beastName}`, { color: COLORS.accent, bold: true, originX: 0.5 }));

    let done = false;
    const end = (v: boolean | undefined) => {
      if (done) return;
      done = true;
      scene.events.off(Phaser.Scenes.Events.UPDATE, tick);
      scene.input.keyboard?.off('keydown', onKey);
      root.destroy();
      resolve(v);
    };
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => end(undefined));

    // ── 고르기 ──
    const choice = scene.add.container(0, 0);
    root.add(choice);
    choice.add(
      addText(scene, GAME_WIDTH / 2, top + 30, `쉽지 않다 (${opts.odds}). 고슈가 숨을 맞춰 다가가 볼 수 있다.`, {
        size: 'small',
        color: COLORS.silver,
        originX: 0.5,
      })
        .setWordWrapWidth(280, true)
        .setAlign('center'),
    );
    choice.add(
      addText(scene, GAME_WIDTH / 2, top + 62, `짐승의 숨(흰 원)이 금빛 고리에 닿을 때 누른다\n${TRIES}번 중 ${NEED}번 맞히면 돌아간다 · 확률이 낮을수록 어렵다`, {
        size: 'small',
        color: COLORS.dim,
        originX: 0.5,
      }).setAlign('center'),
    );
    choice.add(addButton(scene, GAME_WIDTH / 2, top + 120, '길들이기 (숨 맞추기)', () => start(), { width: 180, height: 20, highlight: true }));
    choice.add(addButton(scene, GAME_WIDTH / 2, top + 146, `운에 맡기기 (${opts.odds})`, () => end(undefined), { width: 180, height: 20 }));

    // ── 숨 맞추기 ──
    const { band, period: basePeriod } = tameParams(opts.chance);
    const cx = GAME_WIDTH / 2;
    const cy = GAME_HEIGHT / 2 + 2;
    const game = scene.add.container(0, 0).setVisible(false);
    root.add(game);
    const beast =
      opts.texture && scene.textures.exists(opts.texture) ? fitScale(scene.add.sprite(cx, cy, opts.texture, opts.frame ?? 0), 1.5).setAlpha(0.85) : null;
    if (beast) game.add(beast);
    const g = scene.add.graphics();
    game.add(g);
    const hint = addText(scene, cx, top + 30, '흰 원이 금빛 고리에 닿을 때 — 화면을 누른다 (Space)', { size: 'small', color: COLORS.silver, originX: 0.5 });
    const result = addText(scene, cx, top + 186, '', { size: 'small', color: COLORS.accent, originX: 0.5 });
    game.add([hint, result]);
    const pips = Array.from({ length: TRIES }, (_, i) => scene.add.circle(cx + (i - 1) * 16, top + 170, 5, 0x3a4566).setStrokeStyle(1, COLORS.silverHex));
    game.add(pips);

    let playing = false;
    let paused = false;
    let period = basePeriod;
    let t0 = 0;
    let hits = 0;
    let misses = 0;
    let flash: { color: number; until: number } | null = null;

    const radius = (now: number) => {
      const f = (((now - t0) / period) % 1 + 1) % 1;
      const tri = 1 - Math.abs(2 * f - 1);
      return BREATH.min + (BREATH.max - BREATH.min) * tri;
    };

    function tick(): void {
      if (!playing) return;
      const now = performance.now();
      const r = radius(now);
      const ringColor = flash && now < flash.until ? flash.color : COLORS.accentHex;
      g.clear();
      g.lineStyle(band * 2, ringColor, 0.35).strokeCircle(cx, cy, RING);
      g.lineStyle(1, ringColor, 1).strokeCircle(cx, cy, RING + band).strokeCircle(cx, cy, Math.max(1, RING - band));
      g.lineStyle(2, 0xffffff, 0.95).strokeCircle(cx, cy, r);
      beast?.setScale(1.5 + ((r - BREATH.min) / (BREATH.max - BREATH.min)) * 0.15);
    }

    const press = () => {
      if (!playing || paused || done) return;
      const now = performance.now();
      const hit = Math.abs(radius(now) - RING) <= band + 1;
      const i = hits + misses;
      pips[i].setFillStyle(hit ? 0x3f9e4f : 0xa8433a);
      if (hit) hits += 1;
      else misses += 1;
      playSfx(hit ? 'ui.coin' : 'miss');
      flash = { color: hit ? 0x7ee08a : 0xff7a6b, until: now + 300 };
      result.setText(hit ? '숨이 맞았다' : '어긋났다').setColor(hit ? COLORS.good : COLORS.bad);
      paused = true;
      if (hits >= NEED || misses > TRIES - NEED) {
        const ok = hits >= NEED;
        scene.time.delayedCall(350, () => {
          result.setText(ok ? '짐승이 고개를 숙인다 — 통했다' : '짐승이 이빨을 드러낸다 — 통하지 않았다').setColor(ok ? COLORS.good : COLORS.bad);
          if (ok) playSfx('pacify');
        });
        scene.time.delayedCall(1100, () => end(ok));
        return;
      }
      scene.time.delayedCall(450, () => {
        paused = false;
        period *= 0.92;
        t0 = performance.now() - Math.random() * period;
        result.setText('');
      });
    };

    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Space' || e.code === 'Enter') press();
    };

    function start(): void {
      choice.destroy();
      game.setVisible(true);
      t0 = performance.now() - Math.random() * period;
      // 첫 탭이 「길들이기」 단추를 뗀 손으로 눌리지 않게 잠깐 쉬었다 시작한다.
      scene.time.delayedCall(250, () => {
        playing = true;
        blocker.on('pointerdown', press);
        scene.input.keyboard?.on('keydown', onKey);
      });
    }

    scene.events.on(Phaser.Scenes.Events.UPDATE, tick);
  });
}
