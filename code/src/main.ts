import * as Phaser from 'phaser';
import { registerSW } from 'virtual:pwa-register';
import { loadFonts } from './fonts';
import { BootScene } from './scenes/BootScene';
import { BattleResultScene } from './scenes/BattleResultScene';
import { BattleSelectScene } from './scenes/BattleSelectScene';
import { BattleScene } from './scenes/battle/BattleScene';
import { BagScene } from './scenes/BagScene';
import { DevCheckScene } from './scenes/DevCheckScene';
import { FormationScene } from './scenes/FormationScene';
import { LedgerScene } from './scenes/LedgerScene';
import { MapScene } from './scenes/MapScene';
import { PartyScene } from './scenes/PartyScene';
import { SlotScene } from './scenes/SlotScene';
import { TitleScene } from './scenes/TitleScene';
import { TownScene } from './scenes/TownScene';
import { initialGameSize, installViewport } from './viewport';
import { installAudioUnlock } from './audio';

async function start(): Promise<void> {
  // 캔버스 글자는 글꼴이 준비된 뒤에 그려야 한다(늦게 오면 기본 글꼴로 굳어 버린다).
  await loadFonts();

  const size = initialGameSize();
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent: 'game',
    width: size.width,
    height: size.height,
    backgroundColor: '#05060a',
    pixelArt: true,
    roundPixels: true,
    scale: {
      mode: Phaser.Scale.NONE,
      zoom: size.zoom,
    },
    input: { activePointers: 2 },
    banner: false,
    scene: [
      BootScene,
      TitleScene,
      SlotScene,
      MapScene,
      TownScene,
      LedgerScene,
      BagScene,
      BattleSelectScene,
      FormationScene,
      PartyScene,
      BattleScene,
      BattleResultScene,
      DevCheckScene,
    ],
  });
  installViewport(game);
  // 태블릿 브라우저는 첫 터치 전에는 소리를 막는다 — 첫 입력 때 소리를 깨운다.
  installAudioUnlock();
  if (import.meta.env.DEV) (window as unknown as { __game: Phaser.Game }).__game = game;
}

registerSW({ immediate: true });
void start();
