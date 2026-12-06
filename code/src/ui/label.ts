import * as Phaser from 'phaser';
import { COLORS } from '../config';
import { currentZoom } from '../viewport';
import { textStyle, type TextOptions } from './text';

export interface LabelOptions extends Omit<TextOptions, 'shadow'> {
  align?: 'left' | 'center' | 'right';
  lineSpacing?: number;
}

/**
 * 자주 다시 그리는 그림자 없는 글자(지도의 칸 이름 · Lv · 표시 · 땅 이름)를 한 번만 그려 질감으로 남겨 두고
 * 그림으로 다시 쓴다(설계서 20.12). 글자 하나를 새로 만들 때마다 캔버스에 그려 그래픽 메모리로 올리는 일이
 * 태블릿에서 무겁기 때문이다. 흰 글자로 굽고 색은 덧칠(tint)로 — 같은 글자는 색이 달라도 질감 하나.
 * 질감은 게임을 켠 동안 남는다(화면 배율이 바뀌면 그 배율로 새로 굽는다).
 */
export function addLabel(scene: Phaser.Scene, x: number, y: number, text: string, opts: LabelOptions = {}): Phaser.GameObjects.Image {
  const zoom = currentZoom();
  const key = `lbl:${opts.size ?? 'body'}:${opts.bold ? 'b' : 'n'}:${opts.align ?? ''}:${opts.lineSpacing ?? ''}:${zoom}:${text}`;
  if (!scene.textures.exists(key)) {
    const t = scene.make.text({ x: 0, y: 0, text, style: { ...textStyle({ ...opts, color: '#ffffff' }), align: opts.align } }, false);
    if (opts.lineSpacing !== undefined) t.setLineSpacing(opts.lineSpacing);
    t.setResolution(zoom);
    const copy = document.createElement('canvas');
    copy.width = t.canvas.width;
    copy.height = t.canvas.height;
    copy.getContext('2d')!.drawImage(t.canvas, 0, 0);
    t.destroy();
    scene.textures.addCanvas(key, copy);
  }
  return scene.add
    .image(x, y, key)
    .setOrigin(opts.originX ?? 0, opts.originY ?? 0)
    .setScale(1 / zoom)
    .setTint(Phaser.Display.Color.HexStringToColor(opts.color ?? COLORS.text).color);
}
