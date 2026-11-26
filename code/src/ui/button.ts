import * as Phaser from 'phaser';
import { playSfx } from '../audio';
import { COLORS } from '../config';
import { addText, type TextSize } from './text';

export interface ButtonOptions {
  width?: number;
  height?: number;
  size?: TextSize;
  align?: 'center' | 'left';
  /** 오른쪽 끝에 작게 붙는 보조 글자(값·비용 등) */
  right?: string;
  disabled?: boolean;
  /** 비활성 버튼을 눌렀을 때(이유를 알려 줄 때) */
  onDisabledTap?: () => void;
  highlight?: boolean;
}

/** 터치·마우스 공용 버튼. 누르는 동안 색이 바뀌고, 손을 뗄 때 실행된다. (x, y)는 버튼 가운데. */
export function addButton(
  scene: Phaser.Scene,
  x: number,
  y: number,
  label: string,
  onTap: () => void,
  opts: ButtonOptions = {},
): Phaser.GameObjects.Container {
  const width = opts.width ?? 80;
  const height = opts.height ?? 20;
  const idle = opts.disabled ? COLORS.disabled : opts.highlight ? COLORS.navyLight : COLORS.navy;
  const bg = scene.add
    .rectangle(0, 0, width, height, idle)
    .setStrokeStyle(1, opts.disabled ? COLORS.border : COLORS.silverHex)
    .setInteractive({ useHandCursor: !opts.disabled });
  const color = opts.disabled ? COLORS.dim : COLORS.text;
  const items: Phaser.GameObjects.GameObject[] = [bg];
  if (opts.align === 'left') {
    items.push(addText(scene, -width / 2 + 6, 0, label, { size: opts.size, color, originY: 0.5 }));
  } else {
    items.push(addText(scene, 0, 0, label, { size: opts.size, color, originX: 0.5, originY: 0.5 }));
  }
  if (opts.right) {
    items.push(
      addText(scene, width / 2 - 5, 0, opts.right, {
        size: 'small',
        color: opts.disabled ? COLORS.dim : COLORS.silver,
        originX: 1,
        originY: 0.5,
      }),
    );
  }

  let pressed = false;
  bg.on('pointerdown', () => {
    pressed = true;
    if (!opts.disabled) bg.setFillStyle(COLORS.navyLight);
  });
  bg.on('pointerout', () => {
    pressed = false;
    bg.setFillStyle(idle);
  });
  bg.on('pointerup', () => {
    bg.setFillStyle(idle);
    if (pressed) {
      playSfx(opts.disabled ? 'ui.error' : 'ui.tap');
      if (opts.disabled) opts.onDisabledTap?.();
      else onTap();
    }
    pressed = false;
  });

  return scene.add.container(Math.round(x), Math.round(y), items);
}
