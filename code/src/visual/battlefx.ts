/**
 * 술법 이펙트 · 공격 몸짓을 그린다(설계서 20.11). 그림 파일 없이 코드로 만든 작은 질감 · 입자 · 트윈만 쓴다.
 * 표(어느 기술에 무엇을)는 visual/skillfx.ts. 모든 함수는 「맞는 순간」에 끝나는 Promise 를 돌려준다(사라지는 것은 뒤에서 혼자).
 */
import { fitScale } from '../assets';
import * as Phaser from 'phaser';
import { GAME_WIDTH } from '../config';
import { ensureFxTextures } from './fx';
import type { Impact, Travel } from './skillfx';

export interface Pt {
  x: number;
  y: number;
}

export interface FxCtx {
  scene: Phaser.Scene;
  /** 시간 배율 — 「▶▶ 빠르게」면 0.5 */
  k: number;
  depth: number;
}

export interface ImpactOpts {
  /** 공격이 나아가는 방향: -1 = 왼쪽(동료가 적을), 1 = 오른쪽(적이 동료를) */
  dir: number;
  scale?: number;
  /** 발 위치(바닥 이펙트) — 없으면 가운데 + 14 */
  feet?: Pt;
  /** 갈라지는 칼 · 화살 비: 시전자와 대상들 */
  from?: Pt;
  targets?: Pt[];
}

type Img = Phaser.GameObjects.Image;
const ADD = Phaser.BlendModes.ADD;

// ───────── 질감 ─────────

function tex(scene: Phaser.Scene, key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D) => void, smooth = false): void {
  if (scene.textures.exists(key)) return;
  const t = scene.textures.createCanvas(key, w, h);
  if (!t) return;
  draw(t.getContext());
  t.refresh();
  if (smooth) t.setFilter(Phaser.Textures.FilterMode.LINEAR);
}

function px(c: CanvasRenderingContext2D, color: string, cells: Array<[number, number, number?, number?]>): void {
  c.fillStyle = color;
  for (const [x, y, w = 1, h = 1] of cells) c.fillRect(x, y, w, h);
}

export function ensureMoveTextures(scene: Phaser.Scene): void {
  ensureFxTextures(scene);
  tex(scene, 'mv.ring', 64, 64, (c) => {
    c.strokeStyle = '#fff';
    c.lineWidth = 3;
    c.beginPath();
    c.arc(32, 32, 28, 0, Math.PI * 2);
    c.stroke();
  }, true);
  // 술법 원: 바깥 고리 · 안쪽 고리 · 눈금 여섯
  tex(scene, 'mv.circle', 64, 64, (c) => {
    c.strokeStyle = '#fff';
    c.lineWidth = 2;
    c.beginPath();
    c.arc(32, 32, 29, 0, Math.PI * 2);
    c.stroke();
    c.lineWidth = 1;
    c.beginPath();
    c.arc(32, 32, 20, 0, Math.PI * 2);
    c.stroke();
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      c.beginPath();
      c.moveTo(32 + Math.cos(a) * 20, 32 + Math.sin(a) * 20);
      c.lineTo(32 + Math.cos(a + Math.PI / 3) * 20, 32 + Math.sin(a + Math.PI / 3) * 20);
      c.stroke();
      c.fillStyle = '#fff';
      c.fillRect(32 + Math.cos(a) * 25 - 1.5, 32 + Math.sin(a) * 25 - 1.5, 3, 3);
    }
  }, true);
  // 반달 베기: 바깥 호에서 안쪽 호를 뺀 초승달
  tex(scene, 'mv.slash', 64, 64, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 64);
    g.addColorStop(0, 'rgba(255,255,255,0)');
    g.addColorStop(0.5, 'rgba(255,255,255,1)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g;
    c.beginPath();
    c.arc(26, 32, 28, -1.35, 1.35);
    c.arc(18, 32, 24, 1.2, -1.2, true);
    c.closePath();
    c.fill();
  }, true);
  tex(scene, 'mv.claw', 40, 40, (c) => {
    c.strokeStyle = '#fff';
    c.lineCap = 'round';
    for (let i = 0; i < 3; i++) {
      c.lineWidth = 3 - i * 0.5;
      c.beginPath();
      c.moveTo(8 + i * 9, 4);
      c.quadraticCurveTo(14 + i * 9, 20, 6 + i * 9, 36);
      c.stroke();
    }
  }, true);
  tex(scene, 'mv.hex', 40, 46, (c) => {
    c.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = Math.PI / 6 + (i / 6) * Math.PI * 2;
      const x = 20 + Math.cos(a) * 18;
      const y = 23 + Math.sin(a) * 21;
      if (i === 0) c.moveTo(x, y);
      else c.lineTo(x, y);
    }
    c.closePath();
    c.fillStyle = 'rgba(255,255,255,0.22)';
    c.fill();
    c.strokeStyle = '#fff';
    c.lineWidth = 2;
    c.stroke();
  }, true);
  tex(scene, 'mv.flame', 16, 24, (c) => {
    const g = c.createRadialGradient(8, 16, 0, 8, 16, 10);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g;
    c.beginPath();
    c.moveTo(8, 0);
    c.quadraticCurveTo(16, 14, 8, 24);
    c.quadraticCurveTo(0, 14, 8, 0);
    c.fill();
  }, true);
  tex(scene, 'mv.coin', 4, 4, (c) => {
    px(c, '#ffd060', [[1, 0, 2, 1], [0, 1, 4, 2], [1, 3, 2, 1]]);
    px(c, '#fff4c0', [[1, 1]]);
  });
  tex(scene, 'mv.paper', 5, 7, (c) => {
    px(c, '#f4efe0', [[0, 0, 5, 7]]);
    px(c, '#8a8070', [[1, 2, 3, 1], [1, 4, 2, 1]]);
  });
  tex(scene, 'mv.talisman', 5, 9, (c) => {
    px(c, '#ffe28a', [[0, 0, 5, 9]]);
    px(c, '#c0302a', [[2, 1, 1, 5], [1, 3, 3, 1], [1, 7, 3, 1]]);
  });
  tex(scene, 'mv.vial', 4, 7, (c) => {
    px(c, '#8a6a4a', [[1, 0, 2, 1]]);
    px(c, '#dfe8ee', [[1, 1, 2, 1], [0, 2, 4, 5]]);
    px(c, '#ffffff', [[1, 3, 2, 3]]);
  });
  tex(scene, 'mv.meat', 7, 4, (c) => {
    px(c, '#f4e8dc', [[0, 1, 2, 2]]);
    px(c, '#b0503a', [[2, 0, 4, 4], [6, 1, 1, 2]]);
  });
  tex(scene, 'mv.bolt', 12, 3, (c) => {
    px(c, '#c8b8a0', [[0, 1, 9, 1]]);
    px(c, '#e8ecf0', [[9, 0, 1, 3], [10, 1, 2, 1]]);
    px(c, '#ffffff', [[0, 0, 2, 1], [0, 2, 2, 1]]);
  });
  tex(scene, 'mv.stone', 3, 3, (c) => px(c, '#ffffff', [[0, 0, 3, 3]]));
  tex(scene, 'mv.rock', 4, 3, (c) => px(c, '#ffffff', [[1, 0, 2, 1], [0, 1, 4, 2]]));
  tex(scene, 'mv.feather', 6, 2, (c) => px(c, '#ffffff', [[0, 0, 5, 1], [1, 1, 5, 1]]));
  tex(scene, 'mv.plus', 5, 5, (c) => px(c, '#ffffff', [[2, 0, 1, 5], [0, 2, 5, 1]]));
  tex(scene, 'mv.scale', 4, 5, (c) => px(c, '#ffffff', [[1, 0, 2, 1], [0, 1, 4, 3], [1, 4, 2, 1]]));
  tex(scene, 'mv.arrow', 3, 12, (c) => {
    px(c, '#e8ecf0', [[1, 9, 1, 3], [0, 10, 3, 1]]);
    px(c, '#ffe28a', [[1, 0, 1, 9]]);
    px(c, '#ffffff', [[0, 0, 1, 2], [2, 0, 1, 2]]);
  });
  tex(scene, 'mv.eye', 11, 7, (c) => {
    px(c, '#ffffff', [[2, 1, 7, 1], [1, 2, 9, 3], [2, 5, 7, 1]]);
    px(c, '#2a2a3a', [[4, 2, 3, 3]]);
    px(c, '#ffe28a', [[5, 3]]);
  });
  tex(scene, 'mv.stamp', 22, 22, (c) => {
    c.strokeStyle = '#d0402e';
    c.lineWidth = 2;
    c.beginPath();
    c.arc(11, 11, 9.5, 0, Math.PI * 2);
    c.stroke();
    px(c, '#d0402e', [[7, 6, 8, 2], [10, 8, 2, 8], [6, 11, 10, 2], [7, 15, 8, 1]]);
  });
  tex(scene, 'mv.net', 16, 16, (c) => {
    c.strokeStyle = '#ffffff';
    c.lineWidth = 1;
    for (let i = 0; i <= 16; i += 5) {
      c.beginPath();
      c.moveTo(i + 0.5, 0);
      c.lineTo(i + 0.5, 16);
      c.moveTo(0, i + 0.5);
      c.lineTo(16, i + 0.5);
      c.stroke();
    }
  });
}

// ───────── 작은 도구 ─────────

const wait = (ctx: FxCtx, ms: number) => new Promise<void>((r) => ctx.scene.time.delayedCall(ms * ctx.k, () => r()));

function img(ctx: FxCtx, key: string, x: number, y: number, color?: number, add = true): Img {
  const o = ctx.scene.add.image(x, y, key).setDepth(ctx.depth);
  if (color !== undefined) o.setTint(color);
  if (add) o.setBlendMode(ADD);
  return o;
}

function tween(ctx: FxCtx, cfg: Phaser.Types.Tweens.TweenBuilderConfig): void {
  const scaled: Phaser.Types.Tweens.TweenBuilderConfig = { ...cfg, duration: ((cfg.duration as number) ?? 300) * ctx.k };
  if (typeof cfg.delay === 'number') scaled.delay = cfg.delay * ctx.k;
  if (typeof cfg.hold === 'number') scaled.hold = cfg.hold * ctx.k;
  ctx.scene.tweens.add(scaled);
}

/** 퍼지며 사라지는 빛 */
function glow(ctx: FxCtx, p: Pt, color: number, size: number, ms = 260, alpha = 0.9): void {
  const o = img(ctx, 'fx.glow', p.x, p.y, color).setScale(size * 0.3).setAlpha(alpha);
  tween(ctx, { targets: o, scale: size, alpha: 0, duration: ms, ease: 'Quad.easeOut', onComplete: () => o.destroy() });
}

/** 퍼지는 고리 — flat 이 작을수록 바닥에 누운 고리 */
function ring(ctx: FxCtx, p: Pt, color: number, from: number, to: number, ms = 320, flat = 1, alpha = 0.9): void {
  const o = img(ctx, 'mv.ring', p.x, p.y, color).setScale(from / 28, (from / 28) * flat).setAlpha(alpha);
  tween(ctx, { targets: o, scaleX: to / 28, scaleY: (to / 28) * flat, alpha: 0, duration: ms, ease: 'Quad.easeOut', onComplete: () => o.destroy() });
}

/** 입자를 한 번 터뜨리고 치운다 */
function spray(ctx: FxCtx, key: string, p: Pt, count: number, cfg: Phaser.Types.GameObjects.Particles.ParticleEmitterConfig, add = true): void {
  const life = typeof cfg.lifespan === 'number' ? cfg.lifespan : 600;
  const scaled = { ...cfg, emitting: false, lifespan: typeof cfg.lifespan === 'number' ? cfg.lifespan * ctx.k : cfg.lifespan };
  const em = ctx.scene.add.particles(0, 0, key, scaled).setDepth(ctx.depth);
  if (add) em.setBlendMode(ADD);
  em.explode(count, p.x, p.y);
  ctx.scene.time.delayedCall(life * ctx.k * 1.6 + 400, () => em.destroy());
}

const sparks = (ctx: FxCtx, p: Pt, color: number, n = 8, speed = 120) =>
  spray(ctx, 'fx.dot2', p, n, { speed: { min: speed * 0.4, max: speed }, angle: { min: 0, max: 360 }, lifespan: 380, alpha: { start: 1, end: 0 }, tint: color, gravityY: 160 });

const feetOf = (p: Pt, o: ImpactOpts): Pt => o.feet ?? { x: p.x, y: p.y + 14 };

// ───────── 닿은 자리 ─────────

/** 이펙트 하나를 그린다. 맞는 순간에 끝난다. */
export function impact(ctx: FxCtx, kind: Impact, p: Pt, color: number, o: ImpactOpts): Promise<void> {
  const s = o.scale ?? 1;
  const f = feetOf(p, o);
  switch (kind) {
    case 'slash': {
      const a = img(ctx, 'mv.slash', p.x, p.y, color).setFlipX(o.dir > 0).setRotation(o.dir * 0.5).setScale(0.3 * s, 0.9 * s);
      tween(ctx, { targets: a, scaleX: 1.05 * s, scaleY: 1.05 * s, duration: 90, ease: 'Quad.easeOut' });
      tween(ctx, { targets: a, alpha: 0, delay: 90, duration: 180, onComplete: () => a.destroy() });
      sparks(ctx, p, color, 6);
      return wait(ctx, 70);
    }
    case 'twin': {
      void impact(ctx, 'slash', { x: p.x, y: p.y - 4 }, color, { ...o, scale: 0.9 * s });
      ctx.scene.time.delayedCall(80 * ctx.k, () => {
        const b = img(ctx, 'mv.slash', p.x, p.y + 4, color).setFlipX(o.dir > 0).setFlipY(true).setRotation(-o.dir * 0.5).setScale(0.3 * s, 0.9 * s);
        tween(ctx, { targets: b, scaleX: s, scaleY: s, duration: 80 });
        tween(ctx, { targets: b, alpha: 0, delay: 80, duration: 170, onComplete: () => b.destroy() });
      });
      glow(ctx, p, color, 0.9 * s, 240, 0.6);
      return wait(ctx, 130);
    }
    case 'bash': {
      void impact(ctx, 'slash', p, color, { ...o, scale: 1.35 * s });
      glow(ctx, p, color, 1.3 * s, 280);
      ring(ctx, p, color, 6, 34 * s, 300);
      spray(ctx, 'fx.shard', p, 10, { speed: { min: 60, max: 170 }, angle: { min: 0, max: 360 }, lifespan: 420, alpha: { start: 1, end: 0 }, tint: color, gravityY: 240, rotate: { min: 0, max: 360 } });
      ctx.scene.cameras.main.shake(110 * ctx.k, 0.004);
      return wait(ctx, 80);
    }
    case 'slam': {
      const col = img(ctx, 'fx.glow', p.x, p.y - 40, 0xffffff).setScale(0.25 * s, 1.6 * s).setAlpha(0.9);
      tween(ctx, { targets: col, y: p.y, alpha: 0, duration: 140, ease: 'Quad.easeIn', onComplete: () => col.destroy() });
      ctx.scene.time.delayedCall(110 * ctx.k, () => {
        ring(ctx, f, color, 8, 46 * s, 360, 0.32);
        ring(ctx, f, 0xffffff, 4, 30 * s, 260, 0.32, 0.7);
        spray(ctx, 'mv.rock', f, 10, { speed: { min: 50, max: 140 }, angle: { min: 200, max: 340 }, lifespan: 520, alpha: { start: 1, end: 0 }, tint: color, gravityY: 380, rotate: { min: 0, max: 360 } }, false);
        spray(ctx, 'fx.mist', f, 3, { speedX: { min: -40, max: 40 }, speedY: { min: -10, max: -2 }, lifespan: 600, scale: { start: 0.12 * s, end: 0.35 * s }, alpha: { start: 0.55, end: 0 }, tint: color }, false);
        ctx.scene.cameras.main.shake(150 * ctx.k, 0.006);
      });
      return wait(ctx, 130);
    }
    case 'xflash': {
      const g = ctx.scene.add.graphics().setDepth(ctx.depth).setBlendMode(ADD);
      g.lineStyle(2, color, 1);
      g.lineBetween(p.x - 10 * s, p.y - 10 * s, p.x + 10 * s, p.y + 10 * s);
      g.lineBetween(p.x - 10 * s, p.y + 10 * s, p.x + 10 * s, p.y - 10 * s);
      tween(ctx, { targets: g, alpha: 0, duration: 220, delay: 60, onComplete: () => g.destroy() });
      glow(ctx, p, color, 0.7 * s, 200);
      sparks(ctx, p, color, 5);
      return wait(ctx, 60);
    }
    case 'claw': {
      const a = img(ctx, 'mv.claw', p.x, p.y, color).setFlipX(o.dir > 0).setScale(0.4 * s).setAlpha(1);
      tween(ctx, { targets: a, scale: 0.95 * s, duration: 80, ease: 'Back.easeOut' });
      tween(ctx, { targets: a, alpha: 0, delay: 110, duration: 180, onComplete: () => a.destroy() });
      sparks(ctx, p, 0xffd0c0, 6);
      return wait(ctx, 70);
    }
    case 'burst': {
      glow(ctx, p, color, 0.8 * s, 220);
      ring(ctx, p, color, 4, 20 * s, 240);
      sparks(ctx, p, color, 7);
      return wait(ctx, 60);
    }
    case 'explosion': {
      glow(ctx, p, 0xffffff, 0.8 * s, 160);
      glow(ctx, p, color, 1.7 * s, 420);
      ring(ctx, p, color, 6, 42 * s, 360);
      spray(ctx, 'fx.dot2', p, 18, { speed: { min: 50, max: 190 }, angle: { min: 0, max: 360 }, lifespan: 520, alpha: { start: 1, end: 0 }, tint: [0xffe080, color, 0xff5a2a], gravityY: 120 });
      spray(ctx, 'fx.mist', { x: p.x, y: p.y - 4 }, 3, { speedX: { min: -20, max: 20 }, speedY: { min: -30, max: -12 }, lifespan: 700, scale: { start: 0.15 * s, end: 0.4 * s }, alpha: { start: 0.45, end: 0 }, tint: 0x5a504a }, false);
      ctx.scene.cameras.main.shake(120 * ctx.k, 0.005);
      return wait(ctx, 110);
    }
    case 'nova': {
      glow(ctx, p, 0xffffff, 2.2 * s, 260);
      glow(ctx, p, color, 3.6 * s, 520, 0.8);
      ring(ctx, p, color, 10, 130 * s, 480, 0.6);
      ring(ctx, p, 0xffffff, 6, 90 * s, 360, 0.6, 0.7);
      spray(ctx, 'fx.shard', p, 24, { speed: { min: 120, max: 260 }, angle: { min: 0, max: 360 }, lifespan: 520, alpha: { start: 1, end: 0 }, tint: [0xffe080, color], gravityY: 100, rotate: { min: 0, max: 360 } });
      ctx.scene.cameras.main.flash(140 * ctx.k, 255, 210, 160);
      ctx.scene.cameras.main.shake(220 * ctx.k, 0.008);
      return wait(ctx, 150);
    }
    case 'aura': {
      const col = img(ctx, 'fx.glow', p.x, p.y, color).setScale(0.35 * s, 0.9 * s).setAlpha(0);
      tween(ctx, { targets: col, alpha: 0.85, scaleX: 0.6 * s, duration: 140, yoyo: true, hold: 160, onComplete: () => col.destroy() });
      ring(ctx, f, color, 4, 22 * s, 380, 0.35);
      spray(ctx, 'fx.dot2', f, 10, { x: { min: -10, max: 10 }, speedY: { min: -70, max: -30 }, speedX: { min: -8, max: 8 }, lifespan: 600, alpha: { start: 1, end: 0 }, tint: color });
      return wait(ctx, 160);
    }
    case 'shield': {
      const h = img(ctx, 'mv.hex', p.x + o.dir * -2, p.y, color).setScale(0.5 * s).setAlpha(0);
      tween(ctx, { targets: h, scale: 1 * s, alpha: 0.95, duration: 140, ease: 'Back.easeOut' });
      tween(ctx, { targets: h, alpha: 0, delay: 460, duration: 260, onComplete: () => h.destroy() });
      glow(ctx, p, color, 0.9 * s, 300, 0.5);
      return wait(ctx, 140);
    }
    case 'dust': {
      spray(ctx, 'fx.mist', f, 4, { speedX: { min: -50, max: 50 }, speedY: { min: -14, max: -2 }, lifespan: 650, scale: { start: 0.12 * s, end: 0.4 * s }, alpha: { start: 0.6, end: 0 }, tint: color }, false);
      spray(ctx, 'fx.dot2', f, 8, { speed: { min: 30, max: 90 }, angle: { min: 200, max: 340 }, lifespan: 420, alpha: { start: 1, end: 0 }, tint: color, gravityY: 260 }, false);
      return wait(ctx, 100);
    }
    case 'splash': {
      glow(ctx, p, color, 0.9 * s, 260, 0.7);
      ring(ctx, f, color, 4, 26 * s, 320, 0.35);
      spray(ctx, 'fx.dot2', p, 16, { speed: { min: 50, max: 150 }, angle: { min: 200, max: 340 }, lifespan: 520, alpha: { start: 1, end: 0 }, tint: color, gravityY: 420 }, color < 0x404040 ? false : true);
      return wait(ctx, 70);
    }
    case 'curse': {
      const n = 7;
      const dots: Img[] = [];
      for (let i = 0; i < n; i++) dots.push(img(ctx, 'fx.dot2', p.x, p.y, color).setScale(1.5));
      const counter = { t: 0 };
      tween(ctx, {
        targets: counter,
        t: 1,
        duration: 340,
        onUpdate: () => {
          dots.forEach((d, i) => {
            const a = counter.t * Math.PI * 3 + (i / n) * Math.PI * 2;
            const r = 22 * (1 - counter.t) * s + 2;
            d.setPosition(p.x + Math.cos(a) * r, p.y + Math.sin(a) * r * 0.6);
          });
        },
        onComplete: () => dots.forEach((d) => d.destroy()),
      });
      ctx.scene.time.delayedCall(300 * ctx.k, () => {
        glow(ctx, p, color, 1.1 * s, 320, 0.7);
        spray(ctx, 'fx.dot2', { x: p.x, y: p.y - 16 }, 8, { x: { min: -12, max: 12 }, speedY: { min: 20, max: 60 }, lifespan: 460, alpha: { start: 1, end: 0 }, tint: color });
      });
      return wait(ctx, 330);
    }
    case 'luck':
    case 'coins': {
      glow(ctx, p, color, 1 * s, 320, 0.7);
      spray(ctx, 'mv.coin', kind === 'coins' ? f : p, kind === 'coins' ? 12 : 7, { speed: { min: 60, max: 150 }, angle: { min: 240, max: 300 }, lifespan: 700, alpha: { start: 1, end: 0.2 }, gravityY: 380, rotate: { min: 0, max: 360 } }, false);
      spray(ctx, 'fx.dot2', p, 8, { speed: { min: 20, max: 60 }, angle: { min: 0, max: 360 }, lifespan: 500, alpha: { start: 1, end: 0 }, tint: 0xfff4c0 });
      return wait(ctx, 140);
    }
    case 'stamp': {
      const st = img(ctx, 'mv.stamp', p.x, p.y - 4, undefined, false).setScale(2.4 * s).setAlpha(0);
      tween(ctx, { targets: st, scale: 1.1 * s, alpha: 1, duration: 130, ease: 'Quad.easeIn' });
      tween(ctx, { targets: st, alpha: 0, delay: 620, duration: 260, onComplete: () => st.destroy() });
      ctx.scene.time.delayedCall(130 * ctx.k, () => {
        ring(ctx, p, 0xe04a3a, 6, 26 * s, 260);
        ctx.scene.cameras.main.shake(90 * ctx.k, 0.004);
      });
      return wait(ctx, 140);
    }
    case 'paper': {
      spray(ctx, 'mv.paper', p, 9, { speed: { min: 30, max: 90 }, angle: { min: 0, max: 360 }, lifespan: 800, alpha: { start: 1, end: 0 }, gravityY: 30, rotate: { min: -180, max: 180 }, scale: { min: 0.8, max: 1.2 } }, false);
      glow(ctx, p, 0xe8e0ff, 0.9 * s, 300, 0.5);
      return wait(ctx, 150);
    }
    case 'earth': {
      ring(ctx, f, color, 4, 30 * s, 320, 0.35);
      spray(ctx, 'mv.rock', f, 12, { x: { min: -14, max: 14 }, speedY: { min: -170, max: -80 }, speedX: { min: -30, max: 30 }, lifespan: 600, alpha: { start: 1, end: 0.3 }, tint: [color, 0x8a6a4a], gravityY: 420, rotate: { min: 0, max: 360 } }, false);
      spray(ctx, 'fx.mist', f, 2, { speedX: { min: -30, max: 30 }, speedY: { min: -8, max: -2 }, lifespan: 600, scale: { start: 0.12, end: 0.3 }, alpha: { start: 0.5, end: 0 }, tint: color }, false);
      return wait(ctx, 120);
    }
    case 'wind': {
      const g = ctx.scene.add.graphics().setDepth(ctx.depth).setBlendMode(ADD);
      const lines = Array.from({ length: 5 }, (_, i) => ({ y: p.y - 14 + i * 7 + Math.random() * 3, len: 14 + Math.random() * 12 }));
      const counter = { t: 0 };
      tween(ctx, {
        targets: counter,
        t: 1,
        duration: 300,
        onUpdate: () => {
          g.clear();
          g.lineStyle(1, color, 1 - counter.t);
          for (const l of lines) {
            const x = p.x - o.dir * 40 + o.dir * 80 * counter.t;
            g.lineBetween(x, l.y, x - o.dir * l.len, l.y);
          }
        },
        onComplete: () => g.destroy(),
      });
      spray(ctx, 'fx.leaf', p, 6, { speedX: { min: o.dir * 60, max: o.dir * 120 }, speedY: { min: -30, max: 10 }, lifespan: 500, alpha: { start: 1, end: 0 }, tint: color, rotate: { min: 0, max: 360 } }, false);
      return wait(ctx, 150);
    }
    case 'water': {
      glow(ctx, p, color, 1.1 * s, 320, 0.7);
      ring(ctx, f, color, 4, 34 * s, 380, 0.35);
      ring(ctx, f, 0xffffff, 2, 20 * s, 300, 0.35, 0.6);
      spray(ctx, 'fx.dot2', f, 14, { speed: { min: 50, max: 140 }, angle: { min: 230, max: 310 }, lifespan: 560, alpha: { start: 1, end: 0 }, tint: [color, 0xd8f0ff], gravityY: 420 });
      return wait(ctx, 120);
    }
    case 'fire': {
      glow(ctx, p, color, 1.1 * s, 380, 0.6);
      const em = ctx.scene.add
        .particles(0, 0, 'mv.flame', {
          x: { min: f.x - 16 * s, max: f.x + 16 * s },
          y: f.y,
          speedY: { min: -60, max: -25 },
          speedX: { min: -6, max: 6 },
          lifespan: 420 * ctx.k,
          scale: { start: 0.7, end: 0.1 },
          alpha: { start: 0.95, end: 0 },
          tint: [0xffe080, color, 0xff4a1a],
          frequency: 18 * ctx.k,
          blendMode: ADD,
        })
        .setDepth(ctx.depth);
      ctx.scene.time.delayedCall(360 * ctx.k, () => em.stop());
      ctx.scene.time.delayedCall(900 * ctx.k, () => em.destroy());
      return wait(ctx, 150);
    }
    case 'steam':
    case 'mist': {
      spray(ctx, 'fx.mist', p, kind === 'steam' ? 5 : 6, { speedX: { min: -24, max: 24 }, speedY: { min: kind === 'steam' ? -40 : -8, max: kind === 'steam' ? -12 : 4 }, lifespan: 900, scale: { start: 0.15 * s, end: 0.5 * s }, alpha: { start: 0.6, end: 0 }, tint: color }, false);
      glow(ctx, p, color, 1 * s, 360, 0.35);
      return wait(ctx, 150);
    }
    case 'heal': {
      glow(ctx, p, color, 1 * s, 420, 0.5);
      spray(ctx, 'mv.plus', f, 8, { x: { min: -10, max: 10 }, speedY: { min: -60, max: -25 }, lifespan: 700, alpha: { start: 1, end: 0 }, tint: color });
      spray(ctx, 'fx.dot2', f, 8, { x: { min: -12, max: 12 }, speedY: { min: -80, max: -30 }, lifespan: 600, alpha: { start: 1, end: 0 }, tint: 0xe8ffe8 });
      return wait(ctx, 150);
    }
    case 'leaves': {
      glow(ctx, p, color, 0.9 * s, 400, 0.45);
      spray(ctx, 'fx.leaf', f, 12, { x: { min: -14, max: 14 }, speedY: { min: -70, max: -25 }, speedX: { min: -25, max: 25 }, lifespan: 800, alpha: { start: 1, end: 0 }, tint: [color, 0x4ab04a], rotate: { min: 0, max: 360 } }, false);
      return wait(ctx, 150);
    }
    case 'smoke': {
      spray(ctx, 'fx.mist', p, 6, { speed: { min: 20, max: 60 }, angle: { min: 0, max: 360 }, lifespan: 700, scale: { start: 0.15 * s, end: 0.45 * s }, alpha: { start: 0.75, end: 0 }, tint: color }, false);
      sparks(ctx, p, 0xe8e0d0, 6, 80);
      return wait(ctx, 120);
    }
    case 'feathers': {
      glow(ctx, p, color, 0.9 * s, 360, 0.5);
      spray(ctx, 'mv.feather', { x: p.x, y: p.y - 18 }, 9, { x: { min: -16, max: 16 }, speedY: { min: 10, max: 40 }, speedX: { min: -20, max: 20 }, lifespan: 900, alpha: { start: 1, end: 0 }, rotate: { min: -40, max: 40 }, tint: color }, false);
      return wait(ctx, 150);
    }
    case 'arrows': {
      for (let i = 0; i < 6; i++) {
        const tx = p.x + (Math.random() - 0.5) * 26;
        const ty = p.y + (Math.random() - 0.3) * 18;
        const a = img(ctx, 'mv.arrow', tx + 28, ty - 90, color, false).setRotation(0.3).setScale(1.5).setAlpha(0);
        tween(ctx, {
          targets: a,
          x: tx,
          y: ty,
          alpha: 1,
          delay: i * 35,
          duration: 150,
          ease: 'Quad.easeIn',
          onComplete: () => {
            sparks(ctx, { x: tx, y: ty }, 0xffffff, 3, 70);
            tween(ctx, { targets: a, alpha: 0, delay: 120, duration: 200, onComplete: () => a.destroy() });
          },
        });
      }
      return wait(ctx, 170);
    }
    case 'split': {
      const from = o.from ?? { x: GAME_WIDTH - 60, y: f.y };
      const pts = o.targets?.length ? o.targets : [p];
      const y = pts.reduce((a, t) => a + t.y, 0) / pts.length + 14;
      const g = ctx.scene.add.graphics().setDepth(ctx.depth).setBlendMode(ADD);
      const counter = { t: 0 };
      const endX = Math.min(...pts.map((t) => t.x)) - 30;
      tween(ctx, {
        targets: counter,
        t: 1,
        duration: 220,
        ease: 'Quad.easeIn',
        onUpdate: () => {
          g.clear();
          const x = from.x + (endX - from.x) * counter.t;
          g.lineStyle(3, color, 0.9);
          g.lineBetween(from.x, from.y, x, y);
          g.lineStyle(1, 0xffffff, 1);
          g.lineBetween(from.x, from.y, x, y);
        },
        onComplete: () => tween(ctx, { targets: g, alpha: 0, duration: 380, onComplete: () => g.destroy() }),
      });
      ctx.scene.time.delayedCall(200 * ctx.k, () => {
        for (const t of pts) {
          const col = img(ctx, 'fx.glow', t.x, t.y, color).setScale(0.3, 1.8).setAlpha(0.9);
          tween(ctx, { targets: col, alpha: 0, scaleX: 0.1, duration: 360, onComplete: () => col.destroy() });
          spray(ctx, 'mv.rock', { x: t.x, y: t.y + 14 }, 8, { speedY: { min: -170, max: -70 }, speedX: { min: -40, max: 40 }, lifespan: 520, alpha: { start: 1, end: 0 }, tint: 0xc8b89a, gravityY: 420, rotate: { min: 0, max: 360 } }, false);
        }
        ctx.scene.cameras.main.shake(180 * ctx.k, 0.006);
      });
      return wait(ctx, 230);
    }
    case 'buff': {
      const r = img(ctx, 'mv.ring', f.x, f.y, color).setScale(0.6 * s, 0.22 * s).setAlpha(0.9);
      tween(ctx, { targets: r, y: f.y - 28, alpha: 0, duration: 480, ease: 'Quad.easeOut', onComplete: () => r.destroy() });
      glow(ctx, p, color, 0.9 * s, 380, 0.5);
      spray(ctx, 'fx.dot2', f, 8, { x: { min: -10, max: 10 }, speedY: { min: -70, max: -30 }, lifespan: 560, alpha: { start: 1, end: 0 }, tint: color });
      return wait(ctx, 130);
    }
    case 'debuff': {
      spray(ctx, 'fx.dot2', { x: p.x, y: p.y - 22 }, 10, { x: { min: -12, max: 12 }, speedY: { min: 30, max: 80 }, lifespan: 460, alpha: { start: 1, end: 0 }, tint: color });
      const r = img(ctx, 'mv.ring', f.x, f.y, color).setScale(1 * s, 0.35 * s).setAlpha(0.8);
      tween(ctx, { targets: r, scaleX: 0.3 * s, scaleY: 0.1 * s, alpha: 0, duration: 420, onComplete: () => r.destroy() });
      glow(ctx, p, color, 0.8 * s, 320, 0.45);
      return wait(ctx, 140);
    }
    case 'scales': {
      const h = img(ctx, 'mv.hex', p.x, p.y, color).setScale(0.8 * s).setAlpha(0);
      tween(ctx, { targets: h, alpha: 0.7, duration: 160, yoyo: true, hold: 260, onComplete: () => h.destroy() });
      spray(ctx, 'mv.scale', p, 12, { speed: { min: 20, max: 60 }, angle: { min: 0, max: 360 }, lifespan: 620, alpha: { start: 1, end: 0 }, tint: color });
      return wait(ctx, 150);
    }
    case 'eye': {
      const e = img(ctx, 'mv.eye', p.x, p.y - 22, undefined, false).setScale(0.2 * s, 0.05 * s);
      tween(ctx, { targets: e, scaleX: 1.3 * s, scaleY: 1.3 * s, duration: 160, ease: 'Back.easeOut' });
      tween(ctx, { targets: e, alpha: 0, delay: 560, duration: 240, onComplete: () => e.destroy() });
      glow(ctx, { x: p.x, y: p.y - 22 }, color, 0.7 * s, 360, 0.6);
      return wait(ctx, 160);
    }
    case 'shout': {
      for (let i = 0; i < 3; i++) ctx.scene.time.delayedCall(i * 90 * ctx.k, () => ring(ctx, p, color, 8, 40 * s, 320, 0.8, 0.7));
      ctx.scene.cameras.main.shake(140 * ctx.k, 0.003);
      return wait(ctx, 120);
    }
    case 'pillar': {
      const col = img(ctx, 'fx.glow', f.x, f.y - 50, color).setScale(0.35 * s, 0.4 * s).setAlpha(0.95);
      tween(ctx, { targets: col, scaleY: 3 * s, duration: 200, ease: 'Quad.easeOut' });
      tween(ctx, { targets: col, alpha: 0, delay: 360, duration: 300, onComplete: () => col.destroy() });
      ring(ctx, f, color, 6, 28 * s, 400, 0.35);
      spray(ctx, 'fx.dot2', f, 12, { x: { min: -8, max: 8 }, speedY: { min: -120, max: -50 }, lifespan: 600, alpha: { start: 1, end: 0 }, tint: color });
      return wait(ctx, 160);
    }
  }
}

// ───────── 날아가는 것 ─────────

const TRAVEL_TEX: Record<Exclude<Travel, 'fireball' | 'pack'>, string> = {
  vial: 'mv.vial',
  talisman: 'mv.talisman',
  coin: 'mv.coin',
  meat: 'mv.meat',
  bolt: 'mv.bolt',
  stone: 'mv.stone',
  net: 'mv.net',
};

/** 시전자 → 대상. 포물선(병 · 돌 · 고기 · 그물) 또는 곧게(쇠뇌 · 부적 · 불덩이). 닿으면 끝난다. */
export function travel(ctx: FxCtx, kind: Travel, from: Pt, to: Pt, color: number, delay = 0): Promise<void> {
  if (kind === 'pack') return Promise.resolve();
  return new Promise((resolve) => {
    const start = () => {
      const dist = Math.hypot(to.x - from.x, to.y - from.y);
      const straight = kind === 'bolt' || kind === 'fireball' || kind === 'talisman';
      const arcH = straight ? (kind === 'talisman' ? 8 : 0) : Math.min(34, 12 + dist * 0.07);
      const ms = kind === 'bolt' ? 140 : kind === 'fireball' ? 230 : straight ? 220 : 300;
      let o: Phaser.GameObjects.Image;
      let trail: Phaser.GameObjects.Particles.ParticleEmitter | null = null;
      if (kind === 'fireball') {
        o = img(ctx, 'fx.glow', from.x, from.y, color).setScale(0.35);
        trail = ctx.scene.add
          .particles(0, 0, 'mv.flame', { follow: o, lifespan: 260 * ctx.k, scale: { start: 0.6, end: 0 }, alpha: { start: 0.9, end: 0 }, tint: [0xffe080, color], frequency: 16, blendMode: ADD })
          .setDepth(ctx.depth - 0.1);
      } else {
        o = img(ctx, TRAVEL_TEX[kind], from.x, from.y, kind === 'vial' ? color : kind === 'stone' ? 0xa09080 : undefined, false);
        if (kind === 'net') o.setScale(0.5).setAlpha(0.9);
        else if (kind !== 'bolt') o.setScale(1.6);
      }
      const counter = { t: 0 };
      const angle = Math.atan2(to.y - from.y, to.x - from.x);
      tween(ctx, {
        targets: counter,
        t: 1,
        duration: ms,
        ease: straight ? 'Linear' : 'Sine.easeInOut',
        onUpdate: () => {
          const t = counter.t;
          const x = from.x + (to.x - from.x) * t;
          const y = from.y + (to.y - from.y) * t - Math.sin(t * Math.PI) * arcH;
          o.setPosition(x, y);
          if (kind === 'bolt') o.setRotation(angle);
          else if (kind === 'net') o.setScale(0.5 + t * 0.9);
          else if (kind === 'talisman') o.setRotation(Math.sin(t * 12) * 0.3);
          else if (kind !== 'fireball') o.setRotation(t * Math.PI * 3);
        },
        onComplete: () => {
          o.destroy();
          trail?.stop();
          if (trail) ctx.scene.time.delayedCall(400, () => trail!.destroy());
          resolve();
        },
      });
    };
    if (delay) ctx.scene.time.delayedCall(delay * ctx.k, start);
    else start();
  });
}

/** 숲의 손님: 돌려보냈던 짐승들이 동료 뒤(오른쪽)에서 달려 나와 대상을 지나 왼쪽으로 빠진다. 첫 짐승이 닿으면 끝난다. */
export function packRun(ctx: FxCtx, targets: Pt[], beasts: string[]): Promise<void> {
  const pool = beasts.filter((k) => ctx.scene.textures.exists(k));
  if (!pool.length || !targets.length) return wait(ctx, 200);
  const speed = 700 / ctx.k;
  let first = Infinity;
  targets.forEach((t, i) => {
    const key = pool[i % pool.length];
    const startX = GAME_WIDTH + 30 + i * 26;
    const s = fitScale(ctx.scene.add.sprite(startX, t.y + 14, key, 0))
      .setOrigin(0.5, 1)
      .setFlipX(true)
      .setDepth(ctx.depth - 1)
      .setTint(0xe8f0dc)
      .setAlpha(0.95);
    const run = ctx.scene.time.addEvent({ delay: 70, loop: true, callback: () => s.active && s.setFrame(s.frame.name === '0' ? 2 : 0) });
    const hitAt = ((startX - t.x) / speed) * 1000;
    first = Math.min(first, hitAt);
    ctx.scene.time.delayedCall(hitAt, () => void impact(ctx, 'claw', t, 0xffffff, { dir: -1 }));
    const dust = ctx.scene.add
      .particles(0, 0, 'fx.mist', { follow: s, followOffset: { x: 10, y: -2 }, lifespan: 380, speedX: { min: 10, max: 30 }, scale: { start: 0.06, end: 0.16 }, alpha: { start: 0.4, end: 0 }, tint: 0xc8b89a, frequency: 40 })
      .setDepth(ctx.depth - 1.1);
    ctx.scene.tweens.add({
      targets: s,
      x: -60,
      duration: ((startX + 60) / speed) * 1000,
      onComplete: () => {
        run.remove();
        s.destroy();
        dust.stop();
        ctx.scene.time.delayedCall(500, () => dust.destroy());
      },
    });
  });
  return new Promise((r) => ctx.scene.time.delayedCall(first + 40, () => r()));
}

// ───────── 몸짓 ─────────

/** 발밑 술법 원(바닥에 누운 고리) — 잠깐 밝아졌다 사라진다 */
export function magicCircle(ctx: FxCtx, feet: Pt, color: number): void {
  const c = img(ctx, 'mv.circle', feet.x, feet.y, color).setScale(0.3, 0.1).setAlpha(0).setDepth(ctx.depth - 30);
  tween(ctx, { targets: c, scaleX: 0.62, scaleY: 0.22, alpha: 0.95, duration: 160, ease: 'Back.easeOut' });
  tween(ctx, { targets: c, alpha: 0, delay: 420, duration: 260, onComplete: () => c.destroy() });
  spray(ctx, 'fx.dot2', feet, 10, { x: { min: -16, max: 16 }, speedY: { min: -60, max: -20 }, lifespan: 600, alpha: { start: 1, end: 0 }, tint: color });
}

/** 잔상: 지금 모습을 흰 빛으로 한 장 남기고 흐려진다 */
export function afterimage(ctx: FxCtx, sprite: Phaser.GameObjects.Sprite, color = 0xbfe0ff): void {
  if (!sprite.active) return;
  const g = ctx.scene.add
    .image(sprite.x, sprite.y, sprite.texture.key, sprite.frame.name)
    .setScale(sprite.scaleX, sprite.scaleY)
    .setOrigin(sprite.originX, sprite.originY)
    .setFlipX(sprite.flipX)
    .setDepth(sprite.depth - 0.05)
    .setTint(color)
    .setTintMode(Phaser.TintModes.FILL)
    .setAlpha(0.55);
  tween(ctx, { targets: g, alpha: 0, duration: 200, onComplete: () => g.destroy() });
}
