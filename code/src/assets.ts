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

export function queueManifest(load: Phaser.Loader.LoaderPlugin): void {
  for (const [key, entry] of Object.entries(manifest.images)) {
    const url = urlFor(entry.file);
    if (!url) {
      console.warn(`[assets] 파일 없음: ${key} → img/${entry.file}`);
      continue;
    }
    if (entry.frameWidth && entry.frameHeight) {
      load.spritesheet(key, url, { frameWidth: entry.frameWidth, frameHeight: entry.frameHeight });
    } else {
      load.image(key, url);
    }
  }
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
