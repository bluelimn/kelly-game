import * as Phaser from 'phaser';
import { createAnims, queueManifest } from '../assets';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { fitCamera } from '../viewport';

/** 모든 그림을 불러오는 동안 진행 막대를 보여 주고, 끝나면 타이틀로 간다. */
export class BootScene extends Phaser.Scene {
  constructor() {
    super('Boot');
  }

  preload(): void {
    fitCamera(this);
    const width = GAME_WIDTH;
    const height = GAME_HEIGHT;
    const barWidth = 160;
    this.add.rectangle(width / 2, height / 2, barWidth + 4, 8).setStrokeStyle(1, COLORS.silverHex);
    const bar = this.add.rectangle(width / 2 - barWidth / 2, height / 2, 0, 4, COLORS.silverHex).setOrigin(0, 0.5);
    this.load.on('progress', (p: number) => {
      bar.width = Math.round(barWidth * p);
    });
    queueManifest(this.load);
  }

  create(): void {
    createAnims(this.anims, this.textures);
    this.scene.start('Title');
  }
}
