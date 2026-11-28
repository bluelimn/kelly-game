import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { COLORS, GAME_HEIGHT, GAME_WIDTH } from '../config';
import { addButton } from './button';
import { addText } from './text';

export interface ShareOptions {
  tasks: Array<{ id: string; task: string; cost: string }>;
  /** 니카의 몫을 대신 질 수 있는 동료(니카가 없으면 빈 배열) */
  candidates: string[];
}

export interface ShareChoice {
  /** 니카의 몫을 대신 질 동료(니카가 없으면 '') */
  cover: string;
  /** 켈리가 먼저 「때리는 거요?」라고 물었다 */
  askedHit: boolean;
}

/**
 * 접경의 몫: 동료마다 마을에 해 줄 일과 값을 보이고, 니카의 몫을 누가 질지·켈리가 무엇을 할지 고른다.
 * 「나중에」면 null — 몫을 마치기 전에는 옛길 늪이 열리지 않는다.
 */
export function askShare(scene: Phaser.Scene, opts: ShareOptions): Promise<ShareChoice | null> {
  return new Promise((resolve) => {
    const root = scene.add.container(0, 0).setDepth(1100);
    const W = 400;
    const H = 236;
    const left = (GAME_WIDTH - W) / 2;
    const top = (GAME_HEIGHT - H) / 2;
    root.add(scene.add.rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT, 0x000000, 0.6).setOrigin(0).setInteractive());
    root.add(scene.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT / 2, W, H, 0x0d0f1a, 0.96).setStrokeStyle(1, COLORS.accentHex));
    root.add(addText(scene, GAME_WIDTH / 2, top + 6, '접경의 몫 — 「말한 일을 하면 들어오시오」', { color: COLORS.accent, bold: true, originX: 0.5 }));
    root.add(
      addText(scene, GAME_WIDTH / 2, top + 22, '실베인은 통행세를 받지 않는다. 무리마다 마을에 해 줄 일을 하나씩 말하고, 한 사람이 못 하면 다른 사람이 그 몫까지 진다.', {
        size: 'tiny',
        color: COLORS.dim,
        originX: 0.5,
      })
        .setWordWrapWidth(W - 20, true)
        .setAlign('center'),
    );

    let cover = opts.candidates.includes('rin') ? 'rin' : (opts.candidates[0] ?? '');
    let kelly: 'none' | 'grass' = 'none';
    let askedHit = false;
    const dyn = scene.add.container(0, 0);
    root.add(dyn);
    const name = (id: string) => GAME_DATA.characters[id]?.name ?? id;

    const draw = () => {
      dyn.removeAll(true);
      let y = top + 46;
      for (const t of opts.tasks) {
        if (t.id === 'kelly') continue;
        dyn.add(addText(scene, left + 12, y, `${name(t.id)} — ${t.task}`, { size: 'small', color: COLORS.silver }).setWordWrapWidth(W - 120, true));
        dyn.add(addText(scene, left + W - 12, y, t.cost, { size: 'tiny', color: COLORS.dim, originX: 1 }));
        y += 16;
      }
      if (opts.candidates.length) {
        dyn.add(addText(scene, left + 12, y + 2, '니카의 몫은 —', { size: 'small', color: COLORS.accent }));
        opts.candidates.forEach((id, i) =>
          dyn.add(
            addButton(scene, left + 108 + i * 48, y + 8, name(id), () => ((cover = id), draw()), {
              width: 44,
              height: 14,
              size: 'tiny',
              highlight: cover === id,
            }),
          ),
        );
        y += 22;
      }
      dyn.add(addText(scene, left + 12, y + 2, '켈리 — 땅을 모른다. 할 줄 아는 것은…', { size: 'small', color: COLORS.accent }));
      y += 18;
      dyn.add(
        addButton(scene, left + 90, y + 6, '「때리는 거요?」', () => {
          askedHit = true;
          kelly = 'none';
          draw();
        }, { width: 150, height: 16, size: 'small', disabled: askedHit }),
      );
      dyn.add(
        addButton(scene, left + 250, y + 6, '풀 고르기 (여섯 줄)', () => ((kelly = 'grass'), draw()), {
          width: 150,
          height: 16,
          size: 'small',
          highlight: kelly === 'grass',
        }),
      );
      y += 18;
      if (askedHit && kelly === 'none') {
        dyn.add(addText(scene, left + 12, y + 2, '노파: 「그건 몫이 아니오. 그건 소문이오. 여기는 때릴 사람이 없소.」', { size: 'tiny', color: COLORS.bad }));
      }
      const ready = kelly === 'grass' && (!opts.candidates.length || !!cover);
      dyn.add(
        addButton(scene, GAME_WIDTH / 2 - 60, top + H - 16, '몫을 한다', () => finish({ cover, askedHit }), {
          width: 110,
          height: 20,
          highlight: ready,
          disabled: !ready,
        }),
      );
      dyn.add(addButton(scene, GAME_WIDTH / 2 + 60, top + H - 16, '나중에', () => finish(null), { width: 110, height: 20 }));
    };

    let done = false;
    const finish = (v: ShareChoice | null) => {
      if (done) return;
      done = true;
      root.destroy();
      resolve(v);
    };
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => finish(null));
    draw();
  });
}
