import * as Phaser from 'phaser';
import { playSfx } from '../audio';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { LAUNDRY, laundryJudge, type LaundryHit } from '../game/journey';
import { addButton } from './button';
import { addText } from './text';

/** 힘 눈금: 1~6칸. 바늘 높이 = TOP_LEVEL × sin(πf)^shape — 켈리의 힘은 금세 위로 치솟아 오래 머물고, 아래(살짝)는 빨리 지나간다. */
const TOP_LEVEL = 6;
const GAUGE = { h: 132, w: 18 } as const;
/** 바늘 모양: 작을수록 위에 오래 머문다(살짝을 익히면 커져서 아래에 더 머문다). 살짝(1~3) 칸에 머무는 시간은 한 바퀴의 약 16%(익히면 24%). */
export function laundryParams(learned: boolean): { shape: number; period: number } {
  return learned ? { shape: 0.7, period: 1600 } : { shape: 0.5, period: 1500 };
}

/** 누르는 때 맞추기(빨래터 · 도리깨): 판정마다 good(초록) · mid(노랑) · bad(빨강 — 거기서 끝) */
export interface TimingConfig<H extends string> {
  title: string;
  /** 고르기 화면의 설명(여러 줄) */
  intro: string;
  /** 품삯 한 줄 */
  pay: string;
  start: string;
  tries: number;
  /** 초록 칸의 끝(1~goodMax), 노랑 칸의 끝(~midMax) */
  goodMax: number;
  midMax: number;
  goodLabel: string;
  hint: string;
  judge: (level: number) => H;
  grade: (h: H) => 'good' | 'mid' | 'bad';
  text: Record<H, string>;
  learned: boolean;
}

const RESULT_TEXT: Record<LaundryHit, string> = {
  clean: `깨끗이 — 홑이불 한 장 (${LAUNDRY.pay}돈)`,
  torn: '홑이불이 반쪽 둘 — 「…때는 빠졌어요.」',
  snap: '방망이가 결 따라 갈라졌다 — 오늘 일은 끝',
};

/**
 * 빨래터 「살짝이 몇째예요?」: 홑이불 세 장. 바늘이 1~3(살짝)에 있을 때 누르면 깨끗이,
 * 4면 반쪽, 5~6이면 방망이가 갈라져 그날 일이 끝난다. 그만두면 null.
 */
export function playLaundry(scene: Phaser.Scene, opts: { learned: boolean }): Promise<LaundryHit[] | null> {
  return playTiming<LaundryHit>(scene, {
    title: '빨래터 — 「…살짝이 몇째예요?」',
    intro: `홑이불 ${LAUNDRY.sheets}장. 바늘이 1~3(살짝)에 있을 때 방망이를 내린다.\n4는 홑이불이 반쪽, 5~6이면 방망이가 갈라진다.\n4~6은 켈리의 눈금 — 바늘은 금세 위로 치솟는다.`,
    pay: `깨끗이 한 장 ${LAUNDRY.pay}돈 · 셋 다 깨끗이면 +${LAUNDRY.allBonus}돈 · 하루 한 번`,
    start: '방망이를 든다',
    tries: LAUNDRY.sheets,
    goodMax: LAUNDRY.cleanMax,
    midMax: LAUNDRY.tornMax,
    goodLabel: '살짝',
    hint: '바늘이 초록(1~3)에 있을 때\n화면을 누른다 (Space)',
    judge: laundryJudge,
    grade: (h) => (h === 'clean' ? 'good' : h === 'torn' ? 'mid' : 'bad'),
    text: RESULT_TEXT,
    learned: opts.learned,
  });
}

/** 누르는 때 맞추기 한 판. 그만두면 null. */
export function playTiming<H extends string>(scene: Phaser.Scene, cfg: TimingConfig<H>): Promise<H[] | null> {
  return new Promise((resolve) => {
    const root = scene.add.container(0, 0).setDepth(1100);
    const blocker = scene.add.rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT, 0x000000, 0.6).setOrigin(0).setInteractive();
    const box = scene.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT / 2, 320, 220, 0x0d0f1a, 0.96).setStrokeStyle(1, COLORS.accentHex);
    root.add([blocker, box]);
    const top = GAME_HEIGHT / 2 - 110;
    const cx = GAME_WIDTH / 2;
    root.add(addText(scene, cx, top + 6, cfg.title, { color: COLORS.accent, bold: true, originX: 0.5 }));

    const hits: H[] = [];
    let done = false;
    const end = (v: H[] | null) => {
      if (done) return;
      done = true;
      scene.events.off(Phaser.Scenes.Events.UPDATE, tick);
      scene.input.keyboard?.off('keydown', onKey);
      root.destroy();
      resolve(v);
    };
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => end(null));

    // ── 고르기 ──
    const choice = scene.add.container(0, 0);
    root.add(choice);
    choice.add(addText(scene, cx, top + 32, cfg.intro, { size: 'small', color: COLORS.silver, originX: 0.5 }).setAlign('center'));
    choice.add(addText(scene, cx, top + 96, cfg.pay, { size: 'small', color: COLORS.dim, originX: 0.5 }));
    choice.add(addButton(scene, cx, top + 136, cfg.start, () => start(), { width: 160, height: 20, highlight: true }));
    choice.add(addButton(scene, cx, top + 162, '그만둔다', () => end(null), { width: 160, height: 20 }));

    // ── 방망이질 ──
    const { shape, period: basePeriod } = laundryParams(cfg.learned);
    const game = scene.add.container(0, 0).setVisible(false);
    root.add(game);
    const gx = cx - 70;
    const gBottom = top + 186;
    const unit = GAUGE.h / TOP_LEVEL;
    const g = scene.add.graphics();
    game.add(g);
    // 칸 색: 살짝(초록) · 가운데(노랑) · 켈리(빨강)
    for (let lv = 1; lv <= TOP_LEVEL; lv++) {
      const color = lv <= cfg.goodMax ? 0x3f9e4f : lv <= cfg.midMax ? 0xc9a13b : 0xa8433a;
      g.fillStyle(color, 0.55).fillRect(gx - GAUGE.w / 2, gBottom - lv * unit, GAUGE.w, unit - 1);
      game.add(addText(scene, gx - GAUGE.w / 2 - 4, gBottom - (lv - 0.5) * unit, `${lv}`, { size: 'tiny', color: COLORS.silver, originX: 1, originY: 0.5 }));
    }
    game.add(addText(scene, gx + GAUGE.w / 2 + 4, gBottom - (cfg.goodMax / 2) * unit, cfg.goodLabel, { size: 'tiny', color: COLORS.good, originY: 0.5 }));
    game.add(addText(scene, gx + GAUGE.w / 2 + 4, gBottom - 5 * unit, '켈리', { size: 'tiny', color: COLORS.bad, originY: 0.5 }));
    const needle = scene.add.graphics();
    game.add(needle);
    const hint = addText(scene, cx + 40, top + 40, cfg.hint, { size: 'small', color: COLORS.silver, originX: 0.5 }).setAlign('center');
    const result = addText(scene, cx + 40, top + 120, '', { size: 'small', color: COLORS.accent, originX: 0.5 }).setWordWrapWidth(170, true).setAlign('center');
    game.add([hint, result]);
    const pips = Array.from({ length: cfg.tries }, (_, i) =>
      scene.add.rectangle(cx + 40 + (i - 1) * 22, top + 92, 16, 12, 0x3a4566).setStrokeStyle(1, COLORS.silverHex),
    );
    game.add(pips);

    let playing = false;
    let paused = false;
    let period = basePeriod;
    let t0 = 0;

    const level = (now: number) => {
      const f = (((now - t0) / period) % 1 + 1) % 1;
      return TOP_LEVEL * Math.pow(Math.sin(Math.PI * f), shape);
    };

    function tick(): void {
      if (!playing) return;
      const v = paused ? lastLevel : level(performance.now());
      const y = gBottom - v * unit;
      needle.clear();
      needle.lineStyle(2, 0xffffff, 1).lineBetween(gx - GAUGE.w / 2 - 2, y, gx + GAUGE.w / 2 + 2, y);
      needle.fillStyle(0xffffff, 1).fillTriangle(gx + GAUGE.w / 2 + 3, y, gx + GAUGE.w / 2 + 9, y - 4, gx + GAUGE.w / 2 + 9, y + 4);
    }
    let lastLevel = 0;

    const press = () => {
      if (!playing || paused || done) return;
      lastLevel = level(performance.now());
      const hit = cfg.judge(lastLevel);
      const grade = cfg.grade(hit);
      hits.push(hit);
      const i = hits.length - 1;
      pips[i].setFillStyle(grade === 'good' ? 0x3f9e4f : grade === 'mid' ? 0xc9a13b : 0xa8433a);
      playSfx(grade === 'good' ? 'ui.coin' : grade === 'mid' ? 'miss' : 'ui.error');
      result.setText(`${Math.max(1, Math.ceil(lastLevel))}째 — ${cfg.text[hit]}`).setColor(grade === 'good' ? COLORS.good : grade === 'mid' ? COLORS.accent : COLORS.bad);
      paused = true;
      if (grade === 'bad' || hits.length >= cfg.tries) {
        scene.time.delayedCall(1300, () => end(hits));
        return;
      }
      scene.time.delayedCall(800, () => {
        paused = false;
        period *= 0.93;
        t0 = performance.now() - Math.random() * period * 0.3;
        result.setText('');
      });
    };

    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Space' || e.code === 'Enter') press();
    };

    function start(): void {
      choice.destroy();
      game.setVisible(true);
      t0 = performance.now();
      // 첫 탭이 「방망이를 든다」 단추를 뗀 손으로 눌리지 않게 잠깐 쉬었다 시작한다.
      scene.time.delayedCall(250, () => {
        playing = true;
        blocker.on('pointerdown', press);
        scene.input.keyboard?.on('keydown', onKey);
      });
    }

    scene.events.on(Phaser.Scenes.Events.UPDATE, tick);
  });
}
