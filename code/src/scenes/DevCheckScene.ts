import * as Phaser from 'phaser';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { FONT_FAMILY } from '../fonts';
import { addButton } from '../ui/button';
import { addText } from '../ui/text';
import { currentZoom, fitCamera } from '../viewport';

/**
 * 개발 확인 화면: 스프라이트 애니메이션, 글꼴, 화면 배율, 터치 좌표를 한 화면에서 확인한다.
 */
export class DevCheckScene extends Phaser.Scene {
  private infoValues?: Phaser.GameObjects.Text;
  private lastTouch = '아직 없음';

  constructor() {
    super('DevCheck');
  }

  create(): void {
    fitCamera(this);
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(300, 0, 0, 0);

    addText(this, 16, 10, '개발 확인', { size: 'title' });

    this.add.rectangle(16, 48, 160, 120, 0x161a2c).setOrigin(0).setStrokeStyle(1, 0x2a3150);
    this.add.sprite(62, 132, 'party.kelly.stand').setScale(2).play('party.kelly.idle');
    this.add.sprite(96, 148, 'fx.campfire').setScale(2).play('fx.campfire.burn');
    this.add.sprite(132, 132, 'party.bart.stand').setScale(2).play('party.bart.idle');
    addText(this, 24, 54, '스프라이트·애니메이션', { size: 'small', color: COLORS.dim });

    addText(this, 192, 50, `${FONT_FAMILY} 12 — 가나다 ABC 123`, {});
    addText(this, 192, 66, '「제1조!」 ▲유리 ▼불리', { color: COLORS.accent });
    addText(this, 192, 82, `${FONT_FAMILY} 10 — 잠깐. 2그램 남아.`, { size: 'small' });

    const labels = ['창 크기', '확대 배율', '렌더러', '터치', '실행 방식', '글꼴', '마지막 터치'];
    addText(this, 192, 104, labels.join('\n'), { size: 'small', color: COLORS.dim });
    this.infoValues = addText(this, 252, 104, '', { size: 'small', color: COLORS.silver });
    this.refreshInfo();
    this.time.addEvent({ delay: 500, loop: true, callback: () => this.refreshInfo() });

    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => {
      this.lastTouch = `(${Math.round(p.worldX)}, ${Math.round(p.worldY)})`;
      const ring = this.add.circle(p.worldX, p.worldY, 3).setStrokeStyle(1, COLORS.silverHex);
      this.tweens.add({ targets: ring, scale: 4, alpha: 0, duration: 400, onComplete: () => ring.destroy() });
      this.refreshInfo();
    });

    addButton(this, GAME_WIDTH - 60, 246, '타이틀로', () => this.scene.start('Title'));
  }

  private refreshInfo(): void {
    if (!this.infoValues) return;
    const installed =
      window.matchMedia('(display-mode: fullscreen)').matches ||
      window.matchMedia('(display-mode: standalone)').matches;
    const renderer = this.game.renderer.type === Phaser.WEBGL ? 'WebGL' : 'Canvas';
    const touch = navigator.maxTouchPoints > 0 ? `지원 (${navigator.maxTouchPoints}점)` : '없음';
    this.infoValues.setText(
      [
        `${window.innerWidth}×${window.innerHeight}  (픽셀 비율 ${window.devicePixelRatio})`,
        `×${currentZoom().toFixed(2)} 기기 픽셀  (설계 ${GAME_WIDTH}×${GAME_HEIGHT})`,
        renderer,
        touch,
        installed ? '설치형 앱 (PWA)' : '브라우저 탭',
        document.fonts.check(`12px ${FONT_FAMILY}`) ? '불러옴' : '실패',
        this.lastTouch,
      ].join('\n'),
    );
  }
}
