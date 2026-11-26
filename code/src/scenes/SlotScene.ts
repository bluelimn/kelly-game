import * as Phaser from 'phaser';
import { COLORS, GAME_WIDTH } from '../config';
import { formatMoney } from '../game/journey';
import { joinedIds, newSave, normalize, storeSave, type SaveData } from '../game/progress';
import { chapterName } from '../game/chapter';
import { activeSlot, decodeSave, deleteSlot, encodeSave, readSlot, setActiveSlot, SLOT_COUNT, writeSlot } from '../game/storage';
import { WORLD } from '../game/world';
import { addButton } from '../ui/button';
import { openDialog } from '../ui/dom';
import { josa } from '../ui/josa';
import { goJourney } from '../ui/journey';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

export interface SlotSceneData {
  /** new 새로 시작할 칸 고르기 / load 불러오기 / manage 여정 중 관리 */
  mode: 'new' | 'load' | 'manage';
  back?: { scene: string; data?: object };
}

/**
 * 저장 슬롯 3개: 이름·날짜·위치·돈을 보고 불러오거나 새로 시작한다.
 * 저장 코드로 다른 기기(PC ↔ 태블릿)에 옮긴다 — 아이디·서버 없이.
 */
export class SlotScene extends Phaser.Scene {
  private mode: SlotSceneData['mode'] = 'load';
  private back: { scene: string; data?: object } = { scene: 'Title' };
  private layer!: Phaser.GameObjects.Container;
  private note = '';

  constructor() {
    super('Slots');
  }

  init(data: SlotSceneData): void {
    this.mode = data?.mode ?? 'load';
    this.back = data?.back ?? { scene: 'Title' };
    this.note = '';
  }

  create(): void {
    fitCamera(this);
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    const title = { new: '새로 시작 — 칸을 고르세요', load: '불러오기 · 슬롯', manage: '저장 · 슬롯' }[this.mode];
    addText(this, 12, 6, title, { color: COLORS.accent, bold: true });
    addText(this, GAME_WIDTH - 12, 9, '자동 저장: 마을에 들어갈 때·전투가 끝날 때·물건을 사고팔 때', {
      size: 'small',
      color: COLORS.dim,
      originX: 1,
    });
    this.layer = this.add.container(0, 0);
    this.redraw();
    addButton(this, 50, 258, '돌아가기', () => this.scene.start(this.back.scene, this.back.data), { width: 80, height: 18 });
  }

  private redraw(): void {
    this.layer.removeAll(true);
    const current = activeSlot();
    for (let n = 1; n <= SLOT_COUNT; n++) this.row(n, 28 + (n - 1) * 72, n === current);
    if (this.note) this.layer.add(addText(this, GAME_WIDTH / 2, 244, this.note, { size: 'small', color: COLORS.accent, originX: 0.5 }));
  }

  private row(n: number, y: number, current: boolean): void {
    const L = this.layer;
    const raw = readSlot(n);
    const save = raw ? normalize(raw) : null;
    const panel = addPanel(this, 10, y, 460, 66, 0.9);
    if (current && save) panel.setStrokeStyle(1, COLORS.accentHex);
    L.add(panel);
    L.add(addText(this, 18, y + 4, `${n}번 칸`, { size: 'small', color: COLORS.dim }));
    if (save) {
      L.add(addText(this, 60, y + 2, save.name, { bold: true, color: current ? COLORS.accent : COLORS.text }));
      L.add(addText(this, 462, y + 4, new Date(save.updatedAt).toLocaleString('ko-KR'), { size: 'small', color: COLORS.dim, originX: 1 }));
      L.add(addText(this, 18, y + 20, this.summary(save), { size: 'small', color: COLORS.silver }));
    } else {
      L.add(addText(this, 60, y + 2, '빈 칸', { color: COLORS.dim }));
    }

    const buttons: Array<[string, () => void]> = [];
    if (this.mode === 'new') {
      buttons.push(['여기에 새로 시작', () => void this.startNew(n, !!save)]);
    } else {
      if (save) buttons.push([current && this.mode === 'manage' ? '지금 쓰는 칸' : '불러오기', () => this.openSlot(n)]);
      if (save) buttons.push(['이름 바꾸기', () => void this.rename(n)]);
      if (save) buttons.push(['코드 내보내기', () => void this.exportCode(n)]);
      buttons.push(['코드 불러오기', () => void this.importCode(n, !!save)]);
      if (save && !(current && this.mode === 'manage')) buttons.push(['지우기', () => void this.remove(n)]);
      if (!save) buttons.push(['여기에 새로 시작', () => void this.startNew(n, false)]);
    }
    buttons.forEach(([label, onTap], i) =>
      L.add(addButton(this, 62 + i * 92, y + 50, label, onTap, { width: 88, height: 16, size: 'small', highlight: i === 0 })),
    );
  }

  private summary(save: SaveData): string {
    const j = save.journey;
    const levels = joinedIds(save).map((id) => save.members[id].level);
    const avg = Math.round(levels.reduce((a, b) => a + b, 0) / Math.max(1, levels.length));
    const where = WORLD.map.nodes[j.node]?.name ?? '?';
    return `${chapterName(j.chapter).split(' · ')[0]} · ${j.day}일째 · ${where} · 평균 Lv${avg} · ${formatMoney(j.money)} · 식량 ${j.food}`;
  }

  private async startNew(n: number, exists: boolean): Promise<void> {
    if (exists) {
      const ok = await openDialog({ title: `${n}번 칸 덮어쓰기`, message: '이 칸의 기록이 지워집니다. 새로 시작할까요?', ok: '새로 시작' });
      if (ok === null) return;
    }
    const name = await openDialog({ title: '일행 이름', message: '슬롯에 붙일 이름(같은 기기를 여럿이 쓸 때 구분용).', input: { value: `켈리 일행 ${n}`, maxLength: 16 } });
    if (name === null) return;
    setActiveSlot(n);
    storeSave(newSave(name.trim() || `켈리 일행 ${n}`));
    goJourney(this);
  }

  private openSlot(n: number): void {
    setActiveSlot(n);
    goJourney(this);
  }

  private async rename(n: number): Promise<void> {
    const save = normalize(readSlot(n));
    const name = await openDialog({ title: '이름 바꾸기', input: { value: save.name, maxLength: 16 } });
    if (name === null || !name.trim()) return;
    save.name = name.trim();
    writeSlot(n, save);
    this.redraw();
  }

  private async exportCode(n: number): Promise<void> {
    await openDialog({
      title: `${n}번 칸 저장 코드`,
      message: '이 글자를 복사해 다른 기기(PC ↔ 태블릿)의 「코드 불러오기」에 붙여 넣으면 그대로 이어집니다.',
      input: { value: encodeSave(readSlot(n)), multiline: true, readOnly: true },
      copy: true,
      cancel: null,
      ok: '닫기',
    });
  }

  private async importCode(n: number, exists: boolean): Promise<void> {
    const code = await openDialog({
      title: `${n}번 칸에 코드 불러오기`,
      message: exists ? '이 칸의 기록은 코드의 기록으로 바뀝니다.' : '다른 기기에서 내보낸 저장 코드를 붙여 넣으세요.',
      input: { value: '', multiline: true, placeholder: 'KELLY2.…' },
      ok: '불러오기',
    });
    if (code === null) return;
    const raw = decodeSave(code);
    if (!raw) {
      this.note = '코드가 맞지 않는다 — 잘리지 않았는지 확인하세요';
      this.redraw();
      return;
    }
    const save = normalize(raw);
    writeSlot(n, save);
    this.note = `${n}번 칸에 ${josa(`「${save.name}」`, '을')} 불러왔다`;
    this.redraw();
  }

  private async remove(n: number): Promise<void> {
    const ok = await openDialog({ title: `${n}번 칸 지우기`, message: '지운 기록은 되돌릴 수 없습니다.', ok: '지우기' });
    if (ok === null) return;
    deleteSlot(n);
    this.redraw();
  }
}
