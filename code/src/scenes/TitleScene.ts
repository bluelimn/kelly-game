import * as Phaser from 'phaser';
import { fitScale } from '../assets';
import { getSoundSettings, playBgm, toggleMuted } from '../audio';
import { COLORS, DEV_MODE, GAME_HEIGHT, GAME_WIDTH, VERSION } from '../config';
import { activeSlot, hasSlot, readSlot } from '../game/storage';
import { addButton } from '../ui/button';
import { goJourney } from '../ui/journey';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';
import { cycleFxLevel, FX_NAMES, fxLevel } from '../visual/settings';

/** 타이틀: 원작 Title.png(노을 아래 켈리와 일행)를 변환한 배경 + 제목 + 이어하기·새로 시작·불러오기·전투 시험. */
export class TitleScene extends Phaser.Scene {
  private leaving = false;

  constructor() {
    super('Title');
  }

  create(): void {
    fitCamera(this);
    this.leaving = false;
    fitScale(this.add.image(0, 0, 'title.bg')).setOrigin(0);
    this.addDustInLight();

    this.add.image(16, 44, 'ui.emblem').setOrigin(0);
    addText(this, 16, 82, '물리법사 켈리', { size: 'title' });
    addText(this, 18, 112, '— 때리는 편이 싸다 —', { color: COLORS.silver });

    // 이어하기는 마지막에 쓴 슬롯을 연다. 슬롯이 하나도 없으면 「새로 시작」부터.
    const last = activeSlot();
    const canContinue = hasSlot(last);
    const menu: Array<[string, () => void, boolean]> = [
      ['이어하기', () => this.leave(() => goJourney(this)), canContinue],
      ['새로 시작', () => this.leave(() => this.scene.start('Slots', { mode: 'new', back: { scene: 'Title' } })), true],
      ['불러오기 · 슬롯', () => this.leave(() => this.scene.start('Slots', { mode: 'load', back: { scene: 'Title' } })), true],
    ];
    if (DEV_MODE) menu.push(['전투 시험', () => this.leave(() => this.scene.start('BattleSelect')), true]);
    menu.forEach(([label, onTap, enabled], i) =>
      addButton(this, 76, 150 + i * 24, label, onTap, {
        width: 120,
        height: 20,
        disabled: !enabled,
        highlight: i === 0 && enabled,
        onDisabledTap: () => undefined,
      }),
    );
    if (canContinue) {
      const raw = readSlot(last) as { name?: string; journey?: { day?: number } } | null;
      addText(this, 142, 144, `${raw?.name ?? '켈리 일행'} · ${raw?.journey?.day ?? 1}일째`, { size: 'small', color: COLORS.silver });
    }

    addText(this, GAME_WIDTH - 6, GAME_HEIGHT - 4, VERSION, {
      size: 'small',
      color: COLORS.dim,
      originX: 1,
      originY: 1,
    });

    this.cameras.main.fadeIn(600, 0, 0, 0);
    playBgm('title');
    if (DEV_MODE) {
      const dev = addText(this, GAME_WIDTH - 6, 6, '개발 확인', { size: 'small', color: COLORS.dim, originX: 1 });
      dev.setInteractive({ useHandCursor: true }).on('pointerup', () => this.leave(() => this.scene.start('DevCheck')));
    }
    const soundLabel = () => (getSoundSettings().muted ? '소리 끔' : '소리 켬');
    const sound = addButton(this, GAME_WIDTH - 90, 10, soundLabel(), () => {
      toggleMuted();
      sound.destroy();
      this.scene.restart();
    }, { width: 56, height: 14, size: 'small', highlight: !getSoundSettings().muted });
    // 화면 효과: 켬(필터 + 입자) → 가볍게(입자 · 손맛만 — 태블릿이 느리면) → 끔(예전 화면)
    addButton(this, GAME_WIDTH - 162, 10, FX_NAMES[fxLevel()], () => {
      cycleFxLevel();
      this.scene.restart();
    }, { width: 80, height: 14, size: 'small', highlight: fxLevel() === 'full' });
  }

  private leave(next: () => void): void {
    if (this.leaving) return;
    this.leaving = true;
    this.cameras.main.fadeOut(300, 0, 0, 0);
    this.cameras.main.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, next);
  }

  /** 오른쪽 노을빛 속에서 떠오르는 불티·먼지. 1픽셀 점을 코드로 만들어 쓴다. */
  private addDustInLight(): void {
    if (!this.textures.exists('fx.mote')) {
      const g = this.add.graphics();
      g.fillStyle(0xffffff).fillRect(0, 0, 1, 1);
      g.generateTexture('fx.mote', 1, 1);
      g.destroy();
    }
    this.add.particles(0, 0, 'fx.mote', {
      x: { min: 300, max: 478 },
      y: { min: 60, max: 268 },
      lifespan: 6000,
      speedX: { min: -4, max: 2 },
      speedY: { min: -8, max: -3 },
      alpha: { onUpdate: (_p: Phaser.GameObjects.Particles.Particle, _k: string, t: number) => Math.sin(t * Math.PI) * 0.8 },
      tint: 0xffc98a,
      frequency: 220,
      blendMode: 'ADD',
    });
  }
}
