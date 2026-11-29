import * as Phaser from 'phaser';
import { playSfx } from '../audio';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { BEAM, beamJudge } from '../game/journey';
import { addButton } from './button';
import { addText } from './text';

/** 힘 눈금 1~6칸. 바늘 높이 = TOP × sin(πf)^SHAPE — 위(켈리의 눈금)에는 잠깐만 머문다. */
const TOP = 6;
const SHAPE = 1.4;
const GAUGE = { h: 132, w: 18 } as const;
const STEPS = ['속도 — 다리', '근력 — 팔', '받치기 — 들보'] as const;

/**
 * 들보 받치기(옛 돌산 구덩이): 세 번 건다. 바늘이 켈리의 눈금(4~6)에 왔을 때 누른다.
 * 세 번째(받치기)는 4~5에서만 — 6이면 넘침이 들보로 간다. 돌려주는 값은 걸기마다 맞았는가(그만둘 수 없다).
 */
export function playBeam(scene: Phaser.Scene): Promise<boolean[]> {
  return new Promise((resolve) => {
    const root = scene.add.container(0, 0).setDepth(1100);
    const blocker = scene.add.rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT, 0x000000, 0.6).setOrigin(0).setInteractive();
    const box = scene.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT / 2, 320, 220, 0x0d0f1a, 0.96).setStrokeStyle(1, COLORS.accentHex);
    root.add([blocker, box]);
    const top = GAME_HEIGHT / 2 - 110;
    const cx = GAME_WIDTH / 2;
    root.add(addText(scene, cx, top + 6, '들보 받치기 — 「지금은 걸 자리가 있었다.」', { color: COLORS.accent, bold: true, originX: 0.5 }));

    const hits: boolean[] = [];
    let done = false;
    const end = () => {
      if (done) return;
      done = true;
      scene.events.off(Phaser.Scenes.Events.UPDATE, tick);
      scene.input.keyboard?.off('keydown', onKey);
      root.destroy();
      resolve(hits);
    };
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, end);

    // ── 설명 ──
    const intro = scene.add.container(0, 0);
    root.add(intro);
    intro.add(
      addText(
        scene,
        cx,
        top + 34,
        '지팡이를 놓는다. 세 번 건다 — 다리, 팔, 그리고 받치기.\n바늘이 켈리의 눈금(4~6)에 왔을 때 누른다.\n세 번째 받치기는 4~5에서만 — 6이면 넘침이 들보로 간다.',
        { size: 'small', color: COLORS.silver, originX: 0.5 },
      ).setAlign('center'),
    );
    intro.add(addText(scene, cx, top + 100, `어긋날 때마다 넘침이 손등으로 온다 — 켈리 HP -${Math.round(BEAM.missHp * 100)}%`, { size: 'small', color: COLORS.dim, originX: 0.5 }));
    intro.add(addButton(scene, cx, top + 146, '구덩이로 내려간다', () => start(), { width: 170, height: 20, highlight: true }));

    // ── 걸기 ──
    const game = scene.add.container(0, 0).setVisible(false);
    root.add(game);
    const gx = cx - 70;
    const gBottom = top + 186;
    const unit = GAUGE.h / TOP;
    const bands = scene.add.graphics();
    const needle = scene.add.graphics();
    game.add(bands);
    for (let lv = 1; lv <= TOP; lv++) {
      game.add(addText(scene, gx - GAUGE.w / 2 - 4, gBottom - (lv - 0.5) * unit, `${lv}`, { size: 'tiny', color: COLORS.silver, originX: 1, originY: 0.5 }));
    }
    game.add(needle);
    const stepText = addText(scene, cx + 40, top + 40, '', { size: 'small', color: COLORS.accent, originX: 0.5 }).setAlign('center');
    const result = addText(scene, cx + 40, top + 120, '', { size: 'small', color: COLORS.accent, originX: 0.5 }).setWordWrapWidth(170, true).setAlign('center');
    const pips = Array.from({ length: BEAM.tries }, (_, i) =>
      scene.add.rectangle(cx + 40 + (i - 1) * 22, top + 92, 16, 12, 0x3a4566).setStrokeStyle(1, COLORS.silverHex),
    );
    game.add([stepText, result, ...pips]);

    /** 이번 걸기에 맞는 칸을 칠한다: 맞는 칸 초록, 넘침 빨강, 모자람 회색 */
    const paintBands = (step: number) => {
      bands.clear();
      for (let lv = 1; lv <= TOP; lv++) {
        const ok = beamJudge(step, lv);
        const color = ok ? 0x3f9e4f : lv > BEAM.lo ? 0xa8433a : 0x4a5068;
        bands.fillStyle(color, 0.55).fillRect(gx - GAUGE.w / 2, gBottom - lv * unit, GAUGE.w, unit - 1);
      }
      stepText.setText(`${step + 1} / ${BEAM.tries}\n${STEPS[step]}\n화면을 누른다 (Space)`);
    };

    let playing = false;
    let paused = false;
    let period = 1300;
    let t0 = 0;
    let lastLevel = 0;
    const level = (now: number) => {
      const f = (((now - t0) / period) % 1 + 1) % 1;
      return TOP * Math.pow(Math.sin(Math.PI * f), SHAPE);
    };

    function tick(): void {
      if (!playing) return;
      const v = paused ? lastLevel : level(performance.now());
      const y = gBottom - v * unit;
      needle.clear();
      needle.lineStyle(2, 0xffffff, 1).lineBetween(gx - GAUGE.w / 2 - 2, y, gx + GAUGE.w / 2 + 2, y);
      needle.fillStyle(0xffffff, 1).fillTriangle(gx + GAUGE.w / 2 + 3, y, gx + GAUGE.w / 2 + 9, y - 4, gx + GAUGE.w / 2 + 9, y + 4);
    }

    const press = () => {
      if (!playing || paused || done) return;
      lastLevel = level(performance.now());
      const step = hits.length;
      const ok = beamJudge(step, lastLevel);
      hits.push(ok);
      const n = Math.max(1, Math.ceil(lastLevel));
      pips[step].setFillStyle(ok ? 0x3f9e4f : 0xa8433a);
      playSfx(ok ? 'buff' : 'blast.small');
      const why = ok ? '걸렸다' : n > (BEAM.hi[step] ?? 6) ? '넘쳤다 — 넘침이 들보로, 손등으로' : '모자라다 — 흙이 다시 덮인다';
      result.setText(`${n}째 — ${why}`).setColor(ok ? COLORS.good : COLORS.bad);
      if (!ok) scene.cameras.main.shake(180, 0.006);
      paused = true;
      if (hits.length >= BEAM.tries) {
        scene.time.delayedCall(1300, end);
        return;
      }
      scene.time.delayedCall(900, () => {
        paused = false;
        period *= 0.9;
        t0 = performance.now() - Math.random() * period * 0.3;
        result.setText('');
        paintBands(hits.length);
      });
    };

    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Space' || e.code === 'Enter') press();
    };

    function start(): void {
      intro.destroy();
      game.setVisible(true);
      paintBands(0);
      t0 = performance.now();
      scene.time.delayedCall(250, () => {
        playing = true;
        blocker.on('pointerdown', press);
        scene.input.keyboard?.on('keydown', onKey);
      });
    }

    scene.events.on(Phaser.Scenes.Events.UPDATE, tick);
  });
}
