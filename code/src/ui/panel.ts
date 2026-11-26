import * as Phaser from 'phaser';
import { COLORS } from '../config';

/** 반투명 남색 판. 전투 하단 패널·카드·메시지 띠에 쓴다. */
export function addPanel(
  scene: Phaser.Scene,
  x: number,
  y: number,
  w: number,
  h: number,
  alpha = 0.88,
): Phaser.GameObjects.Rectangle {
  return scene.add.rectangle(x, y, w, h, 0x0d0f1a, alpha).setOrigin(0).setStrokeStyle(1, COLORS.border);
}
