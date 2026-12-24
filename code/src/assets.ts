import * as Phaser from 'phaser';
import manifestJson from '../../img/manifest.json';

/**
 * 그림은 전부 에셋 키로 부른다. 키 → 파일 대응은 img/manifest.json 에 있다.
 * 그림을 바꿀 때는 파일을 덮어쓰거나 manifest 만 고치면 되고, 코드는 건드리지 않는다.
 */
interface ImageEntry {
  file: string;
  frameWidth?: number;
  frameHeight?: number;
  /**
   * 그림 밀도: 2 면 설계 1칸을 그림 2×2칸으로 그린 인물(설계서 24). frameWidth · frameHeight 는 설계 크기 그대로 두고,
   * 불러올 때 칸 크기에 곱하며, 화면에는 fitScale 로 1/density 배율로 놓는다.
   */
  density?: number;
}

interface AnimEntry {
  texture: string;
  frames: number[];
  frameRate: number;
  repeat: number;
}

interface Manifest {
  images: Record<string, ImageEntry>;
  anims?: Record<string, AnimEntry>;
}

const manifest = manifestJson as Manifest;

// img/concept 는 설계용 참고 그림이라 게임에 묶지 않는다.
const urls = import.meta.glob<string>(['../../img/**/*.png', '!../../img/concept/**'], {
  eager: true,
  query: '?url',
  import: 'default',
});

function urlFor(file: string): string | undefined {
  return urls[`../../img/${file}`];
}

/**
 * 쓸 때 불러오는 그림(설계서 24.4): 배경 · 거리 · 컷 · 마을 그림은 크고 많아서(2배면 수백 MB) 시작할 때 다 불러오지 않는다.
 * 전투 · 마을 장면은 preload 에서 제 배경만 불러오고(queueLazy — 앞 장면의 배경은 버린다), 대사는 컷을 불러 쓰고 끝나면 버린다.
 */
const LAZY = new Set(['bg', 'street', 'cut', 'town']);
export const isLazy = (key: string): boolean => LAZY.has(key.split('.')[0]);

function queueOne(load: Phaser.Loader.LoaderPlugin, key: string, entry: ImageEntry): void {
  const url = urlFor(entry.file);
  if (!url) {
    console.warn(`[assets] 파일 없음: ${key} → img/${entry.file}`);
    return;
  }
  if (entry.frameWidth && entry.frameHeight) {
    const d = entry.density ?? 1;
    load.spritesheet(key, url, { frameWidth: entry.frameWidth * d, frameHeight: entry.frameHeight * d });
  } else {
    load.image(key, url);
  }
}

export function queueManifest(load: Phaser.Loader.LoaderPlugin): void {
  for (const [key, entry] of Object.entries(manifest.images)) if (!isLazy(key)) queueOne(load, key, entry);
}

/** 배경류 그림을 버린다(그 그림으로 구운 원근 흐림 · 빛 번짐도). keep 에 든 것은 남긴다. */
export function releaseLazy(scene: Phaser.Scene, keep: ReadonlySet<string> = new Set()): void {
  for (const key of scene.textures.getTextureKeys()) {
    const base = key.replace(/\.fx\.(tilt|bloom)$/, '');
    if (isLazy(base) && !keep.has(base)) scene.textures.remove(key);
  }
}

/** 장면의 preload 에서: 이 장면이 쓸 배경류 그림만 남기고 버린 뒤, 없는 것을 불러오게 줄 세운다. */
export function queueLazy(scene: Phaser.Scene, keys: Array<string | null | undefined>): void {
  const want = new Set(keys.filter((k): k is string => !!k && !!manifest.images[k]));
  releaseLazy(scene, want);
  for (const key of want) if (!scene.textures.exists(key)) queueOne(scene.load, key, manifest.images[key]);
}

/** 장면 도중에 필요한 그림(대사의 컷): 없는 것만 불러오고, 다 되면 돌아온다. */
export function loadLazy(scene: Phaser.Scene, keys: string[]): Promise<void> {
  const need = keys.filter((k) => !!manifest.images[k] && !scene.textures.exists(k));
  if (!need.length) return Promise.resolve();
  return new Promise((resolve) => {
    for (const key of need) queueOne(scene.load, key, manifest.images[key]);
    scene.load.once(Phaser.Loader.Events.COMPLETE, () => resolve());
    scene.load.start();
  });
}

/** 그림 밀도(그림 칸 ÷ 설계 칸). 목록에 없거나 1배 그림이면 1 */
export function densityOf(key: string): number {
  return manifest.images[key]?.density ?? 1;
}

/** 인물 그림을 설계 크기로 놓는다: scale 은 설계 기준 배율이고, 2배로 그린 그림은 그 절반 배율이 된다. 그림을 바꾼 뒤에도 다시 부른다. */
export function fitScale<T extends Phaser.GameObjects.Sprite | Phaser.GameObjects.Image>(o: T, scale = 1): T {
  o.setScale(scale / densityOf(o.texture.key));
  return o;
}

export function createAnims(anims: Phaser.Animations.AnimationManager, textures: Phaser.Textures.TextureManager): void {
  for (const [key, a] of Object.entries(manifest.anims ?? {})) {
    // 그림 파일이 아직 없으면 애니메이션도 만들지 않는다(없는 그림을 재생하다 멈추지 않게).
    if (anims.exists(key) || !textures.exists(a.texture)) continue;
    anims.create({
      key,
      frames: anims.generateFrameNumbers(a.texture, { frames: a.frames }),
      frameRate: a.frameRate,
      repeat: a.repeat,
    });
  }
}
