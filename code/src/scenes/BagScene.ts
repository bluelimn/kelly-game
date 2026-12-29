import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { COLORS } from '../config';
import { bagRecipes, craft, craftedThisStep, craftOutputText, craftRoom, eatHen, equipGear, formatMoney, HENS, useOutside } from '../game/journey';
import { hpOf, isJoined, itemStatsFor, joinedIds, loadSave, maxHpOf, storeSave, type SaveData } from '../game/progress';
import { WORLD } from '../game/world';
import { addButton } from '../ui/button';
import { openDialog } from '../ui/dom';
import { fitsMember } from '../ui/gear';
import { josa } from '../ui/josa';
import { drawJourneyBar } from '../ui/journey';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

const KIND_NAMES = { consumable: '소모품', material: '재료', supply: '보급', equipment: '장비' } as const;
const STAT_NAMES: Record<string, string> = { hp: 'HP', atk: '공격', def: '방어', mag: '술력', spd: '속도' };
const signed = (v: number) => (v > 0 ? `+${v}` : `${v}`);

/** 가방: 가진 물건과 설명. 회복약은 동료에게 먹이고, 장비는 여기서 바로 입힌다. 길 어디서나 제조한다(한 칸 걸을 때마다 동료마다 한 번). */
export class BagScene extends Phaser.Scene {
  private back: { scene: string; data?: object } = { scene: 'Map' };
  private save!: SaveData;
  private selected: string | null = null;
  /** 오른쪽 칸에 「제조」를 보이는 중 */
  private crafting = false;
  private layer!: Phaser.GameObjects.Container;
  private note = '';

  constructor() {
    super('Bag');
  }

  init(data: { back?: { scene: string; data?: object } }): void {
    this.back = data?.back ?? { scene: 'Map' };
    this.selected = null;
    this.crafting = false;
    this.note = '';
  }

  create(): void {
    fitCamera(this);
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    addText(this, 12, 4, '가방', { color: COLORS.accent, bold: true });
    this.layer = this.add.container(0, 0);
    this.redraw();
    addButton(this, 50, 258, '돌아가기', () => this.scene.start(this.back.scene, this.back.data), { width: 80, height: 18 });
  }

  private redraw(): void {
    this.layer.removeAll(true);
    this.save = loadSave();
    const L = this.layer;
    drawJourneyBar(this, this.save, L);
    const items = Object.entries(this.save.journey.items).filter(([, n]) => n > 0);
    if (this.selected && !items.some(([id]) => id === this.selected)) this.selected = null;
    this.selected ??= items[0]?.[0] ?? null;

    L.add(addPanel(this, 8, 22, 200, 226, 0.9));
    if (!items.length) L.add(addText(this, 16, 30, '비어 있다', { size: 'small', color: COLORS.dim }));
    items.slice(0, 12).forEach(([id, n], i) => {
      const def = GAME_DATA.items[id];
      L.add(
        addButton(this, 108, 34 + i * 17, def.name, () => ((this.selected = id), (this.crafting = false), (this.note = ''), this.redraw()), {
          width: 192,
          height: 15,
          size: 'small',
          align: 'left',
          right: `×${n}`,
          highlight: id === this.selected && !this.crafting,
        }),
      );
    });
    if (bagRecipes(this.save).length) {
      L.add(addButton(this, 150, 258, '제조', () => ((this.crafting = !this.crafting), (this.note = ''), this.redraw()), { width: 92, height: 18, size: 'small', highlight: this.crafting }));
    }
    // 닭 금고(니카의 잔액): 원금을 먹는다 — 이자가 끊긴다
    const hens = this.save.journey.hens ?? 0;
    if (hens > 0) {
      L.add(addButton(this, 248, 258, `닭 잡기 (닭 ${hens})`, () => void this.eatHen(), { width: 92, height: 18, size: 'small' }));
    }

    L.add(addPanel(this, 214, 22, 258, 226, 0.9));
    if (this.crafting) this.drawCraft();
    else if (this.selected) this.detail(this.selected);
    if (this.note) L.add(addText(this, 222, 232, this.note, { size: 'small', color: COLORS.accent }).setWordWrapWidth(244, true));
  }

  /** 닭 한 마리를 잡는다(식량 +3) — 오벨이 먼저 묻는다 */
  private async eatHen(): Promise<void> {
    const ok = await openDialog({
      title: '닭 잡기',
      message: `오벨 「원금을 먹으면 이자가 끊깁니다.」\n닭 한 마리를 잡아 식량 +${HENS.eat} — 야영한 새벽의 달걀(이자)이 그만큼 준다.`,
      ok: '잡는다',
      cancel: '그만두기',
    });
    if (ok === null) return;
    const r = eatHen(this.save);
    if (r.ok) storeSave(this.save);
    this.note = r.ok ? (r.note ?? '') : (r.reason ?? '');
    this.redraw();
  }

  /** 제조(길 어디서나): 한 칸 걸을 때마다 바르트 · 켈리 · 유안 · 린이 한 번씩. 방수 먹임은 마을 조합대에서만. */
  private drawCraft(): void {
    const L = this.layer;
    L.add(addText(this, 222, 28, '제조', { color: COLORS.accent }));
    L.add(addText(this, 222, 44, '길에서는 한 칸 걸을 때마다 동료마다 한 번 — 마을 조합대에서는 몇 번이든. 재료는 채집 · 전리품으로.', { size: 'tiny', color: COLORS.silver }).setWordWrapWidth(244, true));
    const items = this.save.journey.items;
    const recipes = bagRecipes(this.save);
    const crafters = [...new Set(recipes.map((id) => WORLD.recipes[id].by))];
    let y = 66;
    for (const by of crafters) {
      const done = craftedThisStep(this.save, by);
      const name = GAME_DATA.characters[by].name;
      L.add(addText(this, 222, y, done ? `${name} — 이번 걸음에 만들었다(한 칸 걸으면 다시)` : `${name} — 이번 걸음에 한 번 만들 수 있다`, { size: 'small', color: done ? COLORS.dim : COLORS.accent }));
      y += 12;
      for (const id of recipes.filter((r) => WORLD.recipes[r].by === by)) {
        const r = WORLD.recipes[id];
        const inputs = Object.entries(r.inputs).map(([it, n]) => `${GAME_DATA.items[it].name} ${items[it] ?? 0}/${n}`).join(', ');
        const out = craftOutputText(id);
        const room = craftRoom(this.save, id);
        const short = Object.entries(r.inputs).some(([it, n]) => (items[it] ?? 0) < n);
        L.add(
          addButton(this, 343, y + 8, `${r.name}: ${inputs} → ${out}`, () => this.doCraft(id, out), {
            width: 248,
            height: 15,
            size: 'small',
            align: 'left',
            right: done ? '했음' : room.ok ? '만들기' : room.reason?.includes('가득') ? '가득' : '자리 없음',
            disabled: done || !room.ok || short,
            onDisabledTap: () => this.doCraft(id, out),
          }),
        );
        y += 17;
      }
      y += 1;
    }
    const station = Object.values(WORLD.recipes).filter((r) => r.station && isJoined(this.save, r.by) && (!r.joined || isJoined(this.save, r.joined)));
    if (station.length) L.add(addText(this, 222, y + 2, `${station.map((r) => r.name).join(' · ')}: 마을 조합대(약품 솥)에서만 만든다`, { size: 'tiny', color: COLORS.dim }).setWordWrapWidth(244, true));
  }

  private doCraft(id: string, out: string): void {
    const r = craft(this.save, id, { bag: true });
    if (r.ok) storeSave(this.save);
    this.note = r.ok ? `${GAME_DATA.characters[WORLD.recipes[id].by].name}: ${josa(out, '을')} 만들었다` : (r.reason ?? '');
    this.redraw();
  }

  private detail(id: string): void {
    const L = this.layer;
    const def = GAME_DATA.items[id];
    L.add(addText(this, 222, 28, def.name, { color: COLORS.accent }));
    L.add(addText(this, 464, 31, `${KIND_NAMES[def.kind]}${def.sell ? ` · 팔면 ${formatMoney(def.sell)}` : ''}`, { size: 'small', color: COLORS.dim, originX: 1 }));
    L.add(addText(this, 222, 46, def.desc, { size: 'small', color: COLORS.silver }).setWordWrapWidth(244, true));

    if (def.slot) {
      this.drawEquipTargets(id);
      return;
    }
    if (def.battle?.effect !== 'heal') {
      const where = def.battle ? '전투의 「도구」에서 쓴다' : def.kind === 'material' ? '제조(아래 단추) · 의뢰 납품에 쓰거나 시장에 판다' : '';
      if (where) L.add(addText(this, 222, 90, where, { size: 'small', color: COLORS.dim }));
      return;
    }
    L.add(addText(this, 222, 90, '누구에게 먹일까?', { size: 'small', color: COLORS.dim }));
    joinedIds(this.save).forEach((m, i) => {
      const hp = hpOf(this.save, m);
      const max = maxHpOf(this.save, m);
      L.add(
        addButton(this, 343, 110 + i * 18, GAME_DATA.characters[m].name, () => this.use(id, m), {
          width: 240,
          height: 16,
          size: 'small',
          align: 'left',
          right: `HP ${hp}/${max}`,
          disabled: hp >= max,
          onDisabledTap: () => this.use(id, m),
        }),
      );
    });
  }

  private use(id: string, member: string): void {
    const r = useOutside(this.save, id, member);
    if (r.ok) storeSave(this.save);
    this.note = r.ok ? `${GAME_DATA.characters[member].name}의 상처를 돌봤다 — HP ${hpOf(this.save, member)}/${maxHpOf(this.save, member)}` : (r.reason ?? '');
    this.redraw();
  }

  /** 장비: 동료마다 지금 그 칸에 낀 것과, 바꾸면 달라지는 능력치를 보여 주고 누르면 바로 입힌다. */
  private drawEquipTargets(id: string): void {
    const L = this.layer;
    const def = GAME_DATA.items[id];
    const slot = def.slot!;
    L.add(addText(this, 222, 90, '누구에게 줄까? — 지금 낀 것 · 바뀌는 능력치', { size: 'small', color: COLORS.dim }));
    joinedIds(this.save).forEach((m, i) => {
      const name = GAME_DATA.characters[m].name;
      const cur = this.save.members[m].gear[slot];
      const kellyStaff = m === 'kelly' && slot === 'weapon';
      const fit = fitsMember(id, m);
      let right: string;
      let disabled = false;
      if (def.notFor?.includes(m)) {
        right = kellyStaff ? '무기는 지팡이뿐' : '쓸 수 없다';
        disabled = true;
      } else if (cur === id) {
        right = '이미 끼고 있다';
        disabled = true;
      } else {
        right = this.statChange(cur, id, m) || '능력치 그대로';
      }
      const now = kellyStaff ? '지팡이' : cur ? GAME_DATA.items[cur].name : '없음';
      L.add(
        addButton(this, 343, 110 + i * 18, `${fit ? '★' : ''}${name} · ${now}`, () => this.equip(id, m), {
          width: 248,
          height: 16,
          size: 'small',
          align: 'left',
          right,
          disabled,
          highlight: fit && !disabled,
          onDisabledTap: () => this.equip(id, m),
        }),
      );
    });
    L.add(addText(this, 222, 212, '★ 잘 맞는 동료 — 끼면 효과가 더 붙는다', { size: 'tiny', color: COLORS.dim }));
    L.add(addText(this, 222, 222, '벗기기는 「동료 · 술법」 → 장비 탭', { size: 'tiny', color: COLORS.dim }));
  }

  /** 「공격 +3→+6 속도 -1」: 이 동료가 지금 낀 것에서 새것으로 바꿀 때 달라지는 능력치(잘 맞는 동료면 ★ 몫까지) */
  private statChange(from: string | undefined, to: string, member: string): string {
    const a: Partial<Record<string, number>> = from ? itemStatsFor(from, member) : {};
    const b: Partial<Record<string, number>> = itemStatsFor(to, member);
    const keys = [...new Set([...Object.keys(a), ...Object.keys(b)])];
    return keys
      .filter((k) => (a[k] ?? 0) !== (b[k] ?? 0))
      .map((k) => `${STAT_NAMES[k]} ${a[k] ? `${signed(a[k]!)}→` : ''}${b[k] ? signed(b[k]!) : '0'}`)
      .join(' ');
  }

  private equip(id: string, member: string): void {
    const def = GAME_DATA.items[id];
    const old = this.save.members[member].gear[def.slot!];
    const r = equipGear(this.save, member, id);
    if (r.ok) {
      storeSave(this.save);
      const name = GAME_DATA.characters[member].name;
      const verb = { weapon: '들었다', armor: '입었다', accessory: '착용했다' }[def.slot!];
      this.note = `${josa(name, '이')} ${josa(def.name, '을')} ${verb}${old ? ` — ${josa(GAME_DATA.items[old].name, '은')} 가방으로` : ''}`;
    } else {
      this.note = r.reason ?? '';
    }
    this.redraw();
  }
}
