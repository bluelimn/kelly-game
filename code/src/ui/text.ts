import * as Phaser from 'phaser';
import { COLORS } from '../config';
import { FONT_FAMILY } from '../fonts';
import { currentZoom } from '../viewport';

export type TextSize = 'title' | 'body' | 'small' | 'tiny';

// 크기는 480×270 설계 좌표 기준. 실제 화면에서는 확대 배율만큼 커지고, 글자는 그 해상도로 선명하게 그려진다.
const STYLES: Record<TextSize, { size: number; weight: string }> = {
  title: { size: 24, weight: 'bold' },
  body: { size: 12, weight: 'normal' },
  small: { size: 10, weight: 'normal' },
  tiny: { size: 8, weight: 'normal' },
};

export interface TextOptions {
  size?: TextSize;
  color?: string;
  shadow?: boolean;
  bold?: boolean;
  originX?: number;
  originY?: number;
}

/** 글자 모양(글꼴 · 크기 · 굵기 · 색) — addText 와 글자 질감(ui/label)이 같이 쓴다 */
export function textStyle(opts: TextOptions): Phaser.Types.GameObjects.Text.TextStyle {
  const s = STYLES[opts.size ?? 'body'];
  return {
    fontFamily: FONT_FAMILY,
    fontSize: `${s.size}px`,
    fontStyle: opts.bold ? 'bold' : s.weight,
    color: opts.color ?? COLORS.text,
  };
}

export function addText(
  scene: Phaser.Scene,
  x: number,
  y: number,
  text: string,
  opts: TextOptions = {},
): Phaser.GameObjects.Text {
  const t = scene.add.text(x, y, text, textStyle(opts));
  t.setResolution(currentZoom());
  if (opts.shadow !== false) t.setShadow(0.75, 0.75, COLORS.shadow, 0.5, false, true);
  t.setOrigin(opts.originX ?? 0, opts.originY ?? 0);
  return t;
}
