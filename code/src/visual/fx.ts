/**
 * 화면 효과(설계서 20.2 · 20.5): 배경 원근 흐림 · 빛 번짐(필터), 가장자리 어둡게, 떠다니는 입자 · 비, 불빛, 앞쪽 테, 구름 그림자.
 * 그림 파일 없이 코드로 작은 질감을 만들어 쓴다. 설정이 「끔」이면 아무것도 하지 않는다(예전 화면 그대로).
 */
import * as Phaser from 'phaser';
import { MOODS, type Ambience, type Foreground, type Light, type Particle } from './ambience';
import { filtersOn, fxOn } from './settings';
import { densityOf } from '../assets';

export interface Region {
  x: number;
  y: number;
  w: number;
  h: number;
}

type Emitter = Phaser.GameObjects.Particles.ParticleEmitter;
type P = Phaser.GameObjects.Particles.Particle;

// ───────── 질감 ─────────

function canvasTexture(scene: Phaser.Scene, key: string, w: number, h: number, draw: (ctx: CanvasRenderingContext2D) => void, smooth = false): void {
  if (scene.textures.exists(key)) return;
  const tex = scene.textures.createCanvas(key, w, h);
  if (!tex) return;
  draw(tex.getContext());
  tex.refresh();
  if (smooth) tex.setFilter(Phaser.Textures.FilterMode.LINEAR);
}

function radial(ctx: CanvasRenderingContext2D, w: number, h: number, stops: Array<[number, string]>): void {
  ctx.save();
  ctx.translate(w / 2, h / 2);
  ctx.scale(w / 2, h / 2);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
  for (const [at, c] of stops) g.addColorStop(at, c);
  ctx.fillStyle = g;
  ctx.fillRect(-1, -1, 2, 2);
  ctx.restore();
}

/** 효과에 쓰는 작은 질감을 한 번만 만든다. */
export function ensureFxTextures(scene: Phaser.Scene): void {
  canvasTexture(scene, 'fx.mote', 1, 1, (c) => ((c.fillStyle = '#fff'), c.fillRect(0, 0, 1, 1)));
  canvasTexture(scene, 'fx.dot2', 2, 2, (c) => ((c.fillStyle = '#fff'), c.fillRect(0, 0, 2, 2)));
  canvasTexture(scene, 'fx.leaf', 3, 2, (c) => {
    c.fillStyle = '#fff';
    c.fillRect(0, 0, 2, 1);
    c.fillRect(1, 1, 2, 1);
  });
  canvasTexture(scene, 'fx.rain', 1, 7, (c) => {
    for (let y = 0; y < 7; y++) {
      c.fillStyle = `rgba(255,255,255,${0.25 + (y / 7) * 0.75})`;
      c.fillRect(0, y, 1, 1);
    }
  });
  canvasTexture(scene, 'fx.shard', 3, 3, (c) => {
    c.fillStyle = '#fff';
    c.fillRect(1, 0, 1, 3);
    c.fillRect(0, 1, 3, 1);
  });
  canvasTexture(scene, 'fx.glow', 64, 64, (c) => radial(c, 64, 64, [[0, 'rgba(255,255,255,1)'], [0.35, 'rgba(255,255,255,0.45)'], [1, 'rgba(255,255,255,0)']]), true);
  canvasTexture(scene, 'fx.mist', 128, 40, (c) => radial(c, 128, 40, [[0, 'rgba(255,255,255,0.9)'], [0.6, 'rgba(255,255,255,0.35)'], [1, 'rgba(255,255,255,0)']]), true);
  canvasTexture(scene, 'fx.cloud', 192, 80, (c) => radial(c, 192, 80, [[0, 'rgba(0,0,0,1)'], [0.55, 'rgba(0,0,0,0.6)'], [1, 'rgba(0,0,0,0)']]), true);
  canvasTexture(
    scene,
    'fx.vignette',
    240,
    135,
    (c) => radial(c, 240, 135, [[0, 'rgba(0,0,0,0)'], [0.62, 'rgba(0,0,0,0)'], [0.86, 'rgba(0,0,0,0.55)'], [1, 'rgba(0,0,0,1)']]),
    true,
  );
}

const webgl = (scene: Phaser.Scene) => scene.game.renderer.type === Phaser.WEBGL;

// ───────── 배경 필터 ─────────

type Source = CanvasImageSource & { width: number; height: number };

/** 원본을 1/shrink 크기 캔버스로 줄인다(부드럽게) — 늘려 그리면 흐림이 된다 */
function shrinkCanvas(src: Source, shrink: number): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(src.width / shrink));
  c.height = Math.max(1, Math.round(src.height / shrink));
  const ctx = c.getContext('2d')!;
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(src, 0, 0, c.width, c.height);
  return c;
}

function bakeCanvas(scene: Phaser.Scene, key: string, canvas: HTMLCanvasElement): void {
  const tex = scene.textures.addCanvas(key, canvas);
  tex?.setFilter(Phaser.Textures.FilterMode.LINEAR);
}

/** 원근 흐림: 흐린 배경을 위 · 아래로만 남긴다(가운데 — 싸우는 자리 — 는 또렷하게) */
function tiltTexture(scene: Phaser.Scene, key: string, src: Source): string {
  const out = `${key}.fx.tilt`;
  if (scene.textures.exists(out)) return out;
  // 2배 배경(설계서 24)은 두 배로 줄여야 흐림이 설계 크기에서 같다
  const c = shrinkCanvas(src, 3 * densityOf(key));
  const ctx = c.getContext('2d')!;
  ctx.globalCompositeOperation = 'destination-in';
  const g = ctx.createLinearGradient(0, 0, 0, c.height);
  g.addColorStop(0, 'rgba(0,0,0,1)');
  g.addColorStop(0.3, 'rgba(0,0,0,0)');
  g.addColorStop(0.82, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.85)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, c.width, c.height);
  bakeCanvas(scene, out, c);
  return out;
}

/** 빛 번짐: 밝은 곳만 남겨(문턱 넘은 만큼) 흐린 것 — 더하기로 얹는다 */
function bloomTexture(scene: Phaser.Scene, key: string, src: Source): string {
  const out = `${key}.fx.bloom`;
  if (scene.textures.exists(out)) return out;
  const c = shrinkCanvas(src, 2 * densityOf(key));
  const ctx = c.getContext('2d', { willReadFrequently: true })!;
  const img = ctx.getImageData(0, 0, c.width, c.height);
  const d = img.data;
  const lum = new Float32Array(d.length / 4);
  for (let i = 0; i < d.length; i += 4) lum[i / 4] = ((0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]) / 255) * (d[i + 3] / 255);
  // 문턱은 그림마다: 가장 밝은 4%만(낮 들판 전체가 뿌예지지 않게 · 밤 등불도 잡히게)
  const T = Math.min(0.82, Math.max(0.4, Float32Array.from(lum).sort()[Math.floor(lum.length * 0.96)]));
  for (let i = 0; i < d.length; i += 4) {
    const l = lum[i / 4];
    const k = l > T ? Math.min(1, ((l - T) / (1 - T)) * 1.6) : 0;
    d[i] *= k;
    d[i + 1] *= k;
    d[i + 2] *= k;
    d[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  bakeCanvas(scene, out, shrinkCanvas(c, 3));
  return out;
}

/**
 * 배경 그림에 원근 흐림(위 · 아래) · 빛 번짐을 얹는다 — 배경 바로 위에 미리 구운 그림 두 장으로(인물은 흐리지 않는다).
 * 셰이더 필터를 쓰지 않는다: 기기에 따라 배경이 검게 나와서(설계서 20.10). 돌려받은 함수를 부르면 걷어 낸다.
 */
export function applyBackdrop(scene: Phaser.Scene, image: Phaser.GameObjects.Image, amb: Ambience): () => void {
  if (!filtersOn() || !webgl(scene) || typeof document === 'undefined') return () => undefined;
  const src = image.texture.getSourceImage() as Source;
  if (!src?.width) return () => undefined;
  const key = image.texture.key;
  const made: Phaser.GameObjects.Image[] = [];
  const parent = image.parentContainer;
  const lay = (tex: string, alpha: number, blend: Phaser.BlendModes) => {
    const o = scene.add
      .image(image.x, image.y, tex)
      .setOrigin(image.originX, image.originY)
      .setDisplaySize(image.displayWidth, image.displayHeight)
      .setScrollFactor(image.scrollFactorX, image.scrollFactorY)
      .setDepth(image.depth)
      .setAlpha(alpha)
      .setBlendMode(blend);
    if (parent) parent.addAt(o, parent.getIndex(image) + 1 + made.length);
    else scene.children.moveAbove(o, (made[made.length - 1] ?? image) as Phaser.GameObjects.GameObject);
    made.push(o);
  };
  const tilt = MOODS[amb.mood].tilt;
  if (tilt > 0) lay(tiltTexture(scene, key, src), tilt, Phaser.BlendModes.NORMAL);
  lay(bloomTexture(scene, key, src), amb.mood === 'night' || amb.mood === 'inside' ? 0.7 : 0.45, Phaser.BlendModes.ADD);
  return () => {
    for (const o of made) o.setVisible(false);
  };
}

/** 처음 몇 초 동안 화면이 버거우면(초당 40장 아래) 무거운 효과를 끈다. */
export function fpsGuard(scene: Phaser.Scene, onSlow: () => void, after = 3000): void {
  if (!filtersOn()) return;
  scene.time.delayedCall(after, () => {
    if (scene.game.loop.actualFps < 40) onSlow();
  });
}

// ───────── 가장자리 어둡게 · 불빛 ─────────

export function addVignette(scene: Phaser.Scene, region: Region, strength: number, depth: number): Phaser.GameObjects.Image | null {
  if (!fxOn()) return null;
  ensureFxTextures(scene);
  return scene.add
    .image(region.x, region.y, 'fx.vignette')
    .setOrigin(0)
    .setDisplaySize(region.w, region.h)
    .setAlpha(strength)
    .setDepth(depth);
}

export function addLights(scene: Phaser.Scene, lights: Light[] | undefined, depth: number, ox = 0, oy = 0): void {
  if (!fxOn() || !lights?.length) return;
  ensureFxTextures(scene);
  for (const l of lights) {
    const img = scene.add
      .image(ox + l.x, oy + l.y, 'fx.glow')
      .setScale((l.r * 2) / 64)
      .setTint(l.color)
      .setBlendMode(Phaser.BlendModes.ADD)
      .setAlpha(0.5)
      .setDepth(depth);
    if (l.flicker) {
      scene.tweens.add({
        targets: img,
        alpha: { from: 0.38, to: 0.62 },
        scale: { from: (l.r * 2) / 64, to: (l.r * 2.12) / 64 },
        duration: 260 + Math.random() * 380,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut',
        delay: Math.random() * 400,
      });
    } else {
      scene.tweens.add({ targets: img, alpha: { from: 0.42, to: 0.55 }, duration: 2400, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    }
  }
}

/** 인물에 곱할 시간대 색(밤은 푸르고 어둡게) — 효과가 꺼져 있으면 흰색 */
export function moodTint(amb: Ambience): number {
  return fxOn() ? MOODS[amb.mood].tint : 0xffffff;
}

// ───────── 입자 ─────────

const pulse = (peak: number) => (_p: P, _k: string, t: number) => Math.sin(t * Math.PI) * peak;

function emitterConfig(kind: Particle, r: Region): Phaser.Types.GameObjects.Particles.ParticleEmitterConfig {
  const xs = { min: r.x, max: r.x + r.w };
  const ys = { min: r.y, max: r.y + r.h };
  switch (kind) {
    case 'pollen':
      return { x: xs, y: ys, lifespan: 7000, speedX: { min: 2, max: 8 }, speedY: { min: -3, max: 3 }, alpha: { onUpdate: pulse(0.7) }, tint: [0xfff4c0, 0xffffff], frequency: 240, advance: 7000 };
    case 'leaves':
      return {
        texture: 'fx.leaf',
        x: { min: r.x - 30, max: r.x + r.w },
        y: { min: r.y - 4, max: r.y + r.h * 0.4 },
        lifespan: 7000,
        speedX: { min: 6, max: 16 },
        speedY: { min: 7, max: 14 },
        rotate: { min: 0, max: 360 },
        alpha: { onUpdate: pulse(0.9) },
        tint: [0x9cc070, 0xd8c060, 0x7aa050],
        frequency: 650,
        advance: 7000,
      };
    case 'fireflies':
      return {
        x: xs,
        y: { min: r.y + r.h * 0.35, max: r.y + r.h },
        lifespan: 5200,
        speedX: { min: -6, max: 6 },
        speedY: { min: -5, max: 3 },
        scale: { min: 1, max: 2 },
        alpha: { onUpdate: (_p: P, _k: string, t: number) => Math.sin(t * Math.PI) * (0.55 + 0.45 * Math.sin(t * Math.PI * 6)) },
        tint: [0xd8ff8a, 0xfff2a0],
        blendMode: 'ADD',
        frequency: 380,
        advance: 5200,
      };
    case 'mist':
      return {
        texture: 'fx.mist',
        x: { min: r.x - 120, max: r.x + r.w },
        y: { min: r.y + r.h * 0.55, max: r.y + r.h },
        lifespan: 16000,
        speedX: { min: 4, max: 9 },
        scale: { min: 1, max: 2 },
        alpha: { onUpdate: pulse(0.16) },
        tint: 0xdde6ea,
        frequency: 1600,
        advance: 16000,
      };
    case 'fog':
      return {
        texture: 'fx.mist',
        x: { min: r.x - 160, max: r.x + r.w },
        y: ys,
        lifespan: 14000,
        speedX: { min: 6, max: 12 },
        scale: { min: 2, max: 3.2 },
        alpha: { onUpdate: pulse(0.24) },
        tint: 0xe8ecef,
        frequency: 700,
        advance: 14000,
      };
    case 'embers':
      return {
        x: xs,
        y: { min: r.y + r.h * 0.5, max: r.y + r.h },
        lifespan: 4200,
        speedX: { min: -3, max: 6 },
        speedY: { min: -15, max: -6 },
        alpha: { onUpdate: pulse(0.9) },
        tint: [0xffa040, 0xff6a20, 0xffd080],
        blendMode: 'ADD',
        frequency: 170,
        advance: 4200,
      };
    case 'ash':
      return { x: xs, y: { min: r.y - 6, max: r.y + r.h * 0.6 }, lifespan: 9000, speedX: { min: -4, max: 4 }, speedY: { min: 4, max: 10 }, alpha: { onUpdate: pulse(0.6) }, tint: [0xbfb8b0, 0x8f8a86], frequency: 190, advance: 9000 };
    case 'dust':
      return { x: xs, y: ys, lifespan: 8000, speedX: { min: -2, max: 2 }, speedY: { min: -2, max: 2 }, alpha: { onUpdate: pulse(0.45) }, tint: 0xfff0d8, frequency: 330, advance: 8000 };
    case 'rain':
      return {
        texture: 'fx.rain',
        x: { min: r.x - 20, max: r.x + r.w + 30 },
        y: r.y - 8,
        lifespan: Math.round((r.h + 16) / 0.3),
        speedX: -16,
        speedY: { min: 280, max: 320 },
        alpha: { min: 0.35, max: 0.6 },
        tint: 0xb8d0ff,
        frequency: 14,
        quantity: 2,
        advance: 1500,
      };
  }
}

/** 분위기의 입자(+ 비 오는 날이면 빗줄기)를 이 영역에 띄운다. */
export function addParticles(scene: Phaser.Scene, kinds: Particle[], region: Region, depth: number, rain = false): Emitter[] {
  if (!fxOn()) return [];
  ensureFxTextures(scene);
  const list = rain && !kinds.includes('rain') ? [...kinds, 'rain' as const] : kinds;
  return list.map((kind) => {
    const cfg = emitterConfig(kind, region);
    const tex = (cfg.texture as string | undefined) ?? 'fx.mote';
    delete cfg.texture;
    return scene.add.particles(0, 0, tex, cfg).setDepth(depth);
  });
}

/** 맞은 자리 불꽃 · 무너짐 파편: 멈춰 있다가 burst 로 한 번에 터뜨린다. */
export function makeBurst(scene: Phaser.Scene, texture: string, depth: number): Emitter {
  ensureFxTextures(scene);
  return scene.add
    .particles(0, 0, texture, {
      emitting: false,
      lifespan: { min: 260, max: 520 },
      speed: { min: 40, max: 120 },
      angle: { min: 0, max: 360 },
      gravityY: 220,
      alpha: { start: 1, end: 0 },
      rotate: { min: 0, max: 360 },
    })
    .setDepth(depth);
}

export function burst(emitter: Emitter | null, x: number, y: number, count: number, tint: number): void {
  if (!emitter || !fxOn()) return;
  emitter.setParticleTint(tint);
  emitter.explode(count, x, y);
}

// ───────── 겹(앞쪽 테 · 구름 그림자) ─────────

const FG_SIZE: Record<Foreground, { w: number; h: number; top?: boolean }> = {
  grass: { w: 34, h: 46 },
  reeds: { w: 32, h: 78 },
  wheat: { w: 34, h: 58 },
  branches: { w: 44, h: 64, top: true },
  rocks: { w: 40, h: 26 },
};
const FG_COLOR: Record<Foreground, [string, string]> = {
  grass: ['#121a10', '#1d2a17'],
  reeds: ['#16170f', '#2a2a16'],
  wheat: ['#24190b', '#3a2a12'],
  branches: ['#0e120d', '#1a2216'],
  rocks: ['#141418', '#22222a'],
};

/** 아주 단순한 고정 난수(그림이 매번 같게) */
function seeded(seed: number): () => number {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

/** 앞쪽 테 질감: 3칸(곧게 · 왼쪽으로 · 오른쪽으로) — 한 칸씩 바꿔 가며 흔든다(도트 그대로, 회전 없이). */
function fgTexture(scene: Phaser.Scene, kind: Foreground): string {
  const key = `fx.fg.${kind}`;
  if (scene.textures.exists(key)) return key;
  const { w, h, top } = FG_SIZE[kind];
  const [dark, light] = FG_COLOR[kind];
  const leans = [0, -1.6, 1.6];
  const tex = scene.textures.createCanvas(key, w * 3, h);
  if (!tex) return key;
  const c = tex.getContext();
  leans.forEach((lean, f) => {
    const rnd = seeded(7 + kind.length * 31);
    const ox = f * w;
    const px = (x: number, y: number, col: string) => {
      if (x < 0 || x >= w || y < 0 || y >= h) return;
      c.fillStyle = col;
      c.fillRect(ox + Math.round(x), Math.round(y), 1, 1);
    };
    if (kind === 'rocks') {
      for (let i = 0; i < 5; i++) {
        const cx = rnd() * w;
        const rw = 7 + rnd() * 9;
        const rh = 5 + rnd() * 8;
        for (let y = 0; y < rh; y++) {
          const half = rw * Math.sqrt(1 - ((y - rh) / rh) ** 2);
          for (let x = -half; x <= half; x++) px(cx + x, h - 1 - y, y > rh * 0.7 ? light : dark);
        }
      }
      return;
    }
    if (top) {
      // 가지: 위 모서리에서 비스듬히 내려오고 잎이 매달린다(잎만 흔들린다).
      for (let i = 0; i < 3; i++) {
        const y0 = rnd() * 10;
        const len = 26 + rnd() * 18;
        for (let t = 0; t < len; t++) px(w - t * 0.95, y0 + t * 0.55 + (i * 7), dark);
        for (let k = 0; k < 9; k++) {
          const t = rnd() * len;
          const lx = w - t * 0.95 + lean * (0.5 + rnd());
          const ly = y0 + t * 0.55 + i * 7 + 2 + rnd() * 6;
          for (let a = 0; a < 3; a++) for (let b = 0; b < 2; b++) px(lx + a, ly + b + (a === 1 ? 1 : 0), b ? dark : light);
        }
      }
      return;
    }
    const blades = kind === 'reeds' ? 9 : kind === 'wheat' ? 11 : 16;
    for (let i = 0; i < blades; i++) {
      const bx = 1 + rnd() * (w - 3);
      const bh = h * (0.45 + rnd() * 0.55);
      const bend = (rnd() - 0.5) * 3;
      for (let y = 0; y < bh; y++) {
        const t = y / bh;
        const x = bx + bend * t + lean * t * t * (kind === 'grass' ? 2.2 : 3.2);
        px(x, h - 1 - y, t > 0.75 && kind === 'grass' ? light : dark);
        if (y < bh * 0.3 && kind === 'grass') px(x + 1, h - 1 - y, dark);
      }
      const tipX = bx + bend + lean * (kind === 'grass' ? 2.2 : 3.2);
      if (kind === 'reeds' && rnd() < 0.7) for (let y = 0; y < 6; y++) for (let a = 0; a < 2; a++) px(tipX + a - 0.5, h - bh + y, light);
      if (kind === 'wheat') for (let y = 0; y < 7; y++) px(tipX + (y % 2 ? 1 : -1), h - bh + y, light);
    }
  });
  tex.refresh();
  for (let f = 0; f < 3; f++) tex.add(f, 0, f * w, 0, w, h);
  return key;
}

/**
 * 앞쪽 테: 화면 양 끝(왼쪽 · 오른쪽)에 풀 · 갈대 · 밀 · 가지 · 돌 그림자. 바람에 한 칸씩 흔들린다.
 * region = 인물이 서는 영역(테가 그 위 · 아래 모서리에 붙는다).
 */
export function addForeground(scene: Phaser.Scene, kind: Foreground | undefined, region: Region, depth: number): void {
  if (!fxOn() || !kind) return;
  const key = fgTexture(scene, kind);
  const { top } = FG_SIZE[kind];
  const y = top ? region.y : region.y + region.h;
  const oy = top ? 0 : 1;
  const left = scene.add.image(region.x, y, key, 0).setOrigin(0, oy).setDepth(depth).setFlipX(true).setAlpha(0.92);
  const right = scene.add.image(region.x + region.w, y, key, 0).setOrigin(1, oy).setDepth(depth).setAlpha(0.92);
  if (kind === 'rocks') return;
  const order = [0, 1, 0, 2];
  [left, right].forEach((img, i) => {
    let step = i;
    scene.time.addEvent({
      delay: 650 + i * 170,
      loop: true,
      callback: () => {
        step = (step + 1) % order.length;
        if (img.active) img.setFrame(order[step]);
      },
    });
  });
}

/** 구름 그림자: 낮 들판 위를 천천히 지나가는 옅은 그늘(배경 바로 위, 인물 아래). */
export function addCloudShadows(scene: Phaser.Scene, on: boolean | undefined, region: Region, depth: number): void {
  if (!fxOn() || !on) return;
  ensureFxTextures(scene);
  for (let i = 0; i < 2; i++) {
    const img = scene.add.image(0, 0, 'fx.cloud').setAlpha(0.14).setTint(0x102030).setDepth(depth).setScale(1.2 + Math.random() * 0.6, 1);
    const run = (first: boolean) => {
      const from = region.x - 140;
      const to = region.x + region.w + 140;
      img.setPosition(first ? from + Math.random() * (to - from) : from, region.y + region.h * (0.35 + Math.random() * 0.55));
      scene.tweens.add({
        targets: img,
        x: to,
        duration: ((to - img.x) / (to - from)) * (52000 + Math.random() * 20000),
        onComplete: () => img.active && run(false),
      });
    };
    run(true);
  }
}
