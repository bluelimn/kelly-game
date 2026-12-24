import { fitScale, loadLazy } from '../assets';
import * as Phaser from 'phaser';
import { currentBgm, playBgm, type BgmKey } from '../audio';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { BGM, CUT, CUT_NONE, isDirective, parseSpeaker, portraitKey, speakerName, type Line } from '../game/story';
import type { SaveData } from '../game/progress';
import { addButton } from './button';
import { addText } from './text';

const BOX = { x: 6, y: 192, w: GAME_WIDTH - 12, h: 72 };
const TYPE_MS = 22;

/**
 * 대화창: 화면 아래에 얼굴·이름·대사. 누르면(또는 Space·Enter) 글자가 다 나오고, 한 번 더 누르면 다음 줄.
 * 「건너뛰기」로 장면 전체를 넘긴다. 떠 있는 동안 뒤의 화면은 눌리지 않는다.
 * ["@cut", 키] 줄을 만나면 그 컷(원작 삽화)을 화면 전체에 천천히 깔고 다음 줄로 넘어간다. 컷은 장면이 끝나면 걷힌다.
 * ["@bgm", 곡] 줄을 만나면 그 곡으로 바꾸고, 장면이 끝나면 원래 곡으로 돌아간다.
 */
export function playLines(scene: Phaser.Scene, lines: Line[], save?: SaveData): Promise<void> {
  if (!lines.some(([who]) => !isDirective(who))) return Promise.resolve();
  // 컷(원작 삽화)은 쓸 때 불러오고 장면이 끝나면 버린다(설계서 24.4)
  const cuts = [...new Set(lines.filter(([who, v]) => who === CUT && v !== CUT_NONE).map(([, v]) => v))];
  return loadLazy(scene, cuts).then(() => playScene(scene, lines, cuts, save));
}

function playScene(scene: Phaser.Scene, lines: Line[], cuts: string[], save?: SaveData): Promise<void> {
  return new Promise((resolve) => {
    const root = scene.add.container(0, 0).setDepth(1000);
    const blocker = scene.add.rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT, 0x000000, 0.25).setOrigin(0).setInteractive();
    const box = scene.add.rectangle(BOX.x, BOX.y, BOX.w, BOX.h, 0x0d0f1a, 0.95).setOrigin(0).setStrokeStyle(1, COLORS.accentHex);
    const frame = scene.add.rectangle(BOX.x + 6, BOX.y + 8, 56, 56, 0x1f2a4a, 1).setOrigin(0).setStrokeStyle(1, COLORS.border);
    const face = scene.add.sprite(BOX.x + 34, BOX.y + 62, '__DEFAULT').setOrigin(0.5, 1);
    const name = addText(scene, 0, BOX.y + 5, '', { color: COLORS.accent, bold: true });
    const text = addText(scene, 0, BOX.y + 22, '', { size: 'small' });
    const more = addText(scene, BOX.x + BOX.w - 8, BOX.y + BOX.h - 4, '▼', { size: 'small', color: COLORS.accent, originX: 1, originY: 1 });
    scene.tweens.add({ targets: more, alpha: 0.2, duration: 400, yoyo: true, repeat: -1 });
    const skip = addButton(scene, BOX.x + BOX.w - 34, BOX.y - 9, '건너뛰기 ▶▶', () => finish(), { width: 64, height: 14, size: 'tiny' });
    root.add([blocker, box, frame, face, name, text, more, skip]);

    let index = -1;
    let full = '';
    let shown = 0;
    let typing: Phaser.Time.TimerEvent | null = null;
    let done = false;
    let cut: Phaser.GameObjects.Image | null = null;
    /** 장면이 음악을 바꿨으면 끝날 때 돌아갈 곡 */
    let musicBefore: BgmKey | null | undefined;

    const setBgm = (key: string) => {
      if (musicBefore === undefined) musicBefore = currentBgm();
      playBgm(key as BgmKey);
    };

    const setCut = (key: string) => {
      const old = cut;
      cut = null;
      if (old) scene.tweens.add({ targets: old, alpha: 0, duration: 300, onComplete: () => old.destroy() });
      if (key === CUT_NONE || !scene.textures.exists(key)) return;
      const img = scene.add.image(0, 0, key).setOrigin(0).setDisplaySize(GAME_WIDTH, GAME_HEIGHT).setAlpha(0);
      root.addAt(img, root.getIndex(blocker) + 1);
      scene.tweens.add({ targets: img, alpha: 1, duration: 450 });
      cut = img;
    };

    const show = (i: number) => {
      const [who, line] = lines[i];
      const { id, expr } = parseSpeaker(who, line);
      const def = GAME_DATA.characters[id];
      const narration = who === '';
      // 초상화가 있으면 표정 칸으로, 없으면 동료의 전투 그림으로
      const portrait = portraitKey(id, save);
      const hasPortrait = !!portrait && scene.textures.exists(portrait);
      const hasFace = hasPortrait || !!def;
      frame.setVisible(hasFace);
      face.setVisible(hasFace);
      face.anims.stop();
      if (hasPortrait) {
        fitScale(face.setTexture(portrait!, expr)).setPosition(BOX.x + 34, BOX.y + 60);
      } else if (def) {
        fitScale(face.setTexture(def.sprite, 0), 1.5).setPosition(BOX.x + 34, BOX.y + 62);
        if (scene.anims.exists(`${def.sprite}.idle`)) face.play(`${def.sprite}.idle`);
      }
      const left = hasFace ? BOX.x + 70 : BOX.x + 10;
      name.setPosition(left, BOX.y + 5).setText(narration ? '' : speakerName(who));
      text.setPosition(left, narration ? BOX.y + 12 : BOX.y + 22);
      text.setColor(narration ? COLORS.silver : COLORS.text);
      text.setWordWrapWidth(BOX.x + BOX.w - left - 12, true);
      full = line;
      shown = 0;
      text.setText('');
      more.setVisible(false);
      typing?.remove();
      typing = scene.time.addEvent({
        delay: TYPE_MS,
        repeat: full.length - 1,
        callback: () => {
          shown += 1;
          text.setText(full.slice(0, shown));
          if (shown >= full.length) more.setVisible(true);
        },
      });
    };

    const advance = () => {
      if (done) return;
      if (typing && shown < full.length) {
        typing.remove();
        typing = null;
        shown = full.length;
        text.setText(full);
        more.setVisible(true);
        return;
      }
      index += 1;
      while (index < lines.length && isDirective(lines[index][0])) {
        const [who, value] = lines[index++];
        if (who === BGM) setBgm(value);
        else setCut(value);
      }
      if (index >= lines.length) finish();
      else show(index);
    };

    const onKey = (e: KeyboardEvent) => {
      if (e.code === 'Space' || e.code === 'Enter') advance();
    };

    function finish(): void {
      if (done) return;
      done = true;
      typing?.remove();
      scene.input.keyboard?.off('keydown', onKey);
      root.destroy();
      for (const key of cuts) if (scene.textures.exists(key)) scene.textures.remove(key);
      if (musicBefore !== undefined) playBgm(musicBefore);
      resolve();
    }

    blocker.on('pointerup', advance);
    scene.input.keyboard?.on('keydown', onKey);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, finish);
    advance();
  });
}

/**
 * 말풍선: 따라갈 위치(걷는 일행 표식) 위에 잡담을 한 줄씩 띄웠다가 지운다. 화면을 막지 않는다.
 * 돌려받은 함수를 부르면 바로 멈춘다.
 */
export function bubbleLines(
  scene: Phaser.Scene,
  follow: () => { x: number; y: number },
  lines: Line[],
  depth = 30,
): () => void {
  let stopped = false;
  let current: Phaser.GameObjects.Container | null = null;
  const timers: Phaser.Time.TimerEvent[] = [];

  const place = () => {
    if (!current) return;
    const p = follow();
    const b = current.getBounds();
    current.setPosition(
      Phaser.Math.Clamp(p.x, b.width / 2 + 4, GAME_WIDTH - b.width / 2 - 4),
      Math.max(b.height + 20, p.y - 22),
    );
  };

  const showLine = (i: number) => {
    if (stopped) return;
    current?.destroy();
    current = null;
    if (i >= lines.length) return;
    const [who, line] = lines[i];
    const label = who ? `${speakerName(who)}: ${line}` : line;
    const t = addText(scene, 0, 0, label, { size: 'small', color: '#2a1f12', shadow: false, originX: 0.5, originY: 1 });
    t.setWordWrapWidth(200, true);
    const w = Math.ceil(t.width) + 10;
    const h = Math.ceil(t.height) + 6;
    t.setY(-4);
    const g = scene.add.graphics();
    g.fillStyle(0xf4ead2, 0.95).fillRoundedRect(-w / 2, -h - 1, w, h, 4);
    g.lineStyle(1, 0x6b5232).strokeRoundedRect(-w / 2, -h - 1, w, h, 4);
    g.fillStyle(0xf4ead2, 0.95).fillTriangle(-4, -1, 4, -1, 0, 5);
    current = scene.add.container(0, 0, [g, t]).setDepth(depth).setAlpha(0);
    place();
    scene.tweens.add({ targets: current, alpha: 1, duration: 150 });
    const hold = 1400 + line.length * 45;
    timers.push(scene.time.delayedCall(hold, () => showLine(i + 1)));
  };

  scene.events.on(Phaser.Scenes.Events.UPDATE, place);
  showLine(0);
  return () => {
    stopped = true;
    for (const t of timers) t.remove();
    current?.destroy();
    current = null;
    scene.events.off(Phaser.Scenes.Events.UPDATE, place);
  };
}
