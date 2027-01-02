import { fitScale } from '../assets';
import * as Phaser from 'phaser';
import { GAME_DATA } from '../battle/data';
import { ELEMENT_NAMES, lumpPenalty } from '../battle/engine';
import { slotsAt, statsAt } from '../battle/growth';
import type { SkillDef } from '../battle/types';
import { COLORS, DEV_MODE } from '../config';
import { equipGear, unequipGear, type Result } from '../game/journey';
import { portraitKey } from '../game/story';
import {
  devLevelUp,
  devRemoveLumps,
  bodyLine,
  bodyBonus,
  expToNext,
  hpOf,
  inFront,
  isJoined,
  itemStatsFor,
  joinedIds,
  knownSkills,
  loadSave,
  maxHpOf,
  memberSprite,
  newSave,
  skillList,
  storeSave,
  storySkillKey,
  toggleEquip,
  type GearSlot,
  type SaveData,
} from '../game/progress';
import { addButton } from '../ui/button';
import { openDialog } from '../ui/dom';
import { halPun, josa } from '../ui/josa';
import { riskLabel } from '../ui/odds';
import { fitsMember } from '../ui/gear';
import { addPanel } from '../ui/panel';
import { addText } from '../ui/text';
import { fitCamera } from '../viewport';

const SLOT_NAMES: Record<GearSlot, string> = { weapon: '무기', armor: '옷', accessory: '장신구' };
const STAT_NAMES: Record<string, string> = { hp: 'HP', atk: '공격', def: '방어', mag: '술력', spd: '속도' };

const statLine = (stats: Partial<Record<string, number>> | undefined) =>
  Object.entries(stats ?? {})
    .map(([k, v]) => `${STAT_NAMES[k] ?? k}${v! > 0 ? '+' : ''}${v}`)
    .join(' ');

/**
 * 동료·술법: 레벨·경험치·능력치를 보고, 익힌 술법 중 전투에 가져갈 것을 장착 칸 수만큼 고른다.
 * 「장비」 탭에서는 가방의 무기·옷·장신구를 입힌다(켈리의 무기는 지팡이뿐).
 */
export class PartyScene extends Phaser.Scene {
  private save!: SaveData;
  private memberId = 'kelly';
  private layer!: Phaser.GameObjects.Container;
  private note = '';
  private tab: 'skills' | 'gear' = 'skills';
  private backTo: { scene: string; data?: object } = { scene: 'Title' };

  constructor() {
    super('Party');
  }

  init(data: { back?: { scene: string; data?: object } }): void {
    this.backTo = data?.back ?? { scene: 'Title' };
  }

  create(): void {
    fitCamera(this);
    this.save = loadSave();
    if (!isJoined(this.save, this.memberId)) this.memberId = 'kelly';
    this.tab = 'skills';
    this.note = '술법을 누르면 장착하거나 뺀다. 장착한 술법만 전투에 가져간다.';
    this.cameras.main.setBackgroundColor(COLORS.bg);
    this.cameras.main.fadeIn(200, 0, 0, 0);
    addText(this, 12, 8, '동료 · 술법', { color: COLORS.accent, bold: true });
    this.layer = this.add.container(0, 0);
    this.redraw();

    addButton(this, 46, 255, '돌아가기', () => this.scene.start(this.backTo.scene, this.backTo.data), { width: 80, height: 18 });
    if (!DEV_MODE) return;
    addButton(this, 140, 255, '시험용: 혹 떼기', () => this.devLumps(), { width: 92, height: 18, size: 'small' });
    addButton(this, 236, 255, '시험용: Lv +1', () => this.devLevel([this.memberId]), { width: 92, height: 18, size: 'small' });
    addButton(this, 332, 255, '시험용: 전원 Lv +1', () => this.devLevel(joinedIds(this.save)), {
      width: 92,
      height: 18,
      size: 'small',
    });
    addButton(this, 428, 255, '이 칸 처음부터', () => void this.reset(), { width: 80, height: 18, size: 'small' });
  }

  private redraw(): void {
    this.layer.removeAll(true);
    const ids = joinedIds(this.save);
    // 동료가 일곱 이상이면 단추를 좁히고, 그래도 좁으면 레벨은 빼고 이름만 적는다.
    const step = Math.min(60, Math.floor(390 / ids.length));
    ids.forEach((id, i) => {
      const m = this.save.members[id];
      const name = GAME_DATA.characters[id].name;
      this.layer.add(
        addButton(this, 116 + i * step, 15, step >= 55 ? `${name} Lv${m.level}` : name, () => this.select(id), {
          width: step - 3,
          height: 18,
          size: 'small',
          highlight: id === this.memberId,
        }),
      );
    });
    this.drawInfo();
    this.layer.add(addPanel(this, 174, 30, 298, 212, 0.9));
    this.layer.add(addButton(this, 404, 41, '술법', () => this.switchTab('skills'), { width: 40, height: 14, size: 'small', highlight: this.tab === 'skills' }));
    this.layer.add(addButton(this, 446, 41, '장비', () => this.switchTab('gear'), { width: 40, height: 14, size: 'small', highlight: this.tab === 'gear' }));
    if (this.tab === 'skills') this.drawSkills();
    else this.drawGear();
  }

  private switchTab(tab: 'skills' | 'gear'): void {
    this.tab = tab;
    this.note = tab === 'gear' ? '장비를 누르면 입히거나 벗긴다. 장비는 마을 대장간에서 산다.' : '술법을 누르면 장착하거나 뺀다. 장착한 술법만 전투에 가져간다.';
    this.redraw();
  }

  private drawInfo(): void {
    const id = this.memberId;
    const def = GAME_DATA.characters[id];
    const m = this.save.members[id];
    const s = statsAt(def, m.level);
    const L = this.layer;
    L.add(addPanel(this, 8, 30, 160, 212, 0.9));
    // 초상화가 있으면 얼굴(보통 표정) 옆에 전투 그림을 작게, 없으면 전투 그림만 크게
    const portrait = portraitKey(id, this.save);
    const look = memberSprite(this.save, id);
    if (portrait && this.textures.exists(portrait)) {
      L.add(this.add.rectangle(64, 46, 52, 52, 0x1f2a4a, 1).setOrigin(0).setStrokeStyle(1, COLORS.border));
      L.add(fitScale(this.add.image(90, 96, portrait, 0)).setOrigin(0.5, 1));
      const small = fitScale(this.add.sprite(140, 96, look), 1.25).setOrigin(0.5, 1);
      if (this.anims.exists(`${look}.idle`)) small.play(`${look}.idle`);
      L.add(small);
    } else {
      const sprite = fitScale(this.add.sprite(88, 92, look), 2).setOrigin(0.5, 1);
      if (this.anims.exists(`${look}.idle`)) sprite.play(`${look}.idle`);
      L.add(sprite);
    }
    L.add(addText(this, 16, 36, def.name, { bold: true }));
    L.add(addText(this, 160, 37, `Lv ${m.level}`, { color: COLORS.strong, bold: true, originX: 1 }));

    const toNext = expToNext(m);
    const prev = GAME_DATA.levels.expTable[m.level - 1] ?? 0;
    const ratio = toNext === null ? 1 : (m.exp - prev) / Math.max(1, m.exp - prev + toNext);
    L.add(this.add.rectangle(16, 100, 144, 4, 0x2a2f44).setOrigin(0));
    L.add(this.add.rectangle(16, 100, Math.round(144 * ratio), 4, 0xe8b95f).setOrigin(0));
    L.add(
      addText(this, 16, 106, toNext === null ? `경험치 ${m.exp} · 최고 레벨` : `경험치 ${m.exp} · 다음까지 ${toNext}`, {
        size: 'small',
        color: COLORS.silver,
      }),
    );

    const slow = lumpPenalty(m.lumps);
    // 장비가 더하고 상처가 깎는 능력치 — 「(+3)」「(−5)」
    const bonus = bodyBonus(this.save, id);
    const plus = (k: keyof typeof bonus) => (bonus[k] ? ` (${bonus[k]! > 0 ? '+' : ''}${bonus[k]})` : '');
    const body = bodyLine(this.save, id);
    const rows: Array<[string, string, string?]> = [
      ['HP', `${hpOf(this.save, id)}/${maxHpOf(this.save, id)}${m.fatigue ? `  피로 ${m.fatigue}` : ''}`, m.fatigue ? COLORS.bad : undefined],
      ['공격', `${s.atk + (bonus.atk ?? 0)}${plus('atk')}`],
      ['방어', `${s.def + (bonus.def ?? 0)}${plus('def')}`],
      ['술력', `${s.mag + (bonus.mag ?? 0)}${plus('mag')}`],
      slow > 0
        ? ['속도', `${Math.max(1, s.spd + (bonus.spd ?? 0) - slow)}  (혹 ${m.lumps}개 −${slow})`, COLORS.bad]
        : ['속도', `${s.spd + (bonus.spd ?? 0)}${plus('spd')}`],
    ];
    if (body) rows.push([body.label, body.value, body.bad ? COLORS.bad : COLORS.silver]);
    // 몸 상태 줄이 있으면 줄 간격을 좁혀 아래 상성·장착 칸과 겹치지 않게
    const step = body ? 12 : 14;
    rows.forEach(([k, v, color], i) => {
      L.add(addText(this, 16, 124 + i * step, k, { size: 'small', color: COLORS.dim }));
      L.add(addText(this, 70, 124 + i * step, v, { size: 'small', color }));
    });
    const kindName = (k: string) => GAME_DATA.kinds[k as keyof typeof GAME_DATA.kinds].name;
    const strong = def.strongVs.map(kindName).join(', ');
    const weak = def.weakVs.map(kindName).join(', ');
    L.add(addText(this, 16, 196, strong ? `▲유리 ${strong}` : '상성 보통', { size: 'small', color: strong ? COLORS.good : COLORS.dim }));
    if (weak) L.add(addText(this, 16, 210, `▼불리 ${weak}`, { size: 'small', color: COLORS.bad }));
    L.add(addText(this, 16, 224, `장착 칸 ${slotsAt(def, m.level)}`, { size: 'small', color: COLORS.silver }));
  }

  private drawSkills(): void {
    const id = this.memberId;
    const def = GAME_DATA.characters[id];
    const m = this.save.members[id];
    const known = knownSkills(this.save, id);
    const slots = slotsAt(def, m.level);
    const L = this.layer;
    L.add(addText(this, 182, 36, `술법 — 장착 ${m.equipped.length}/${slots}`, { color: COLORS.accent }));

    // 레벨로 익히는 술법 + 이야기·계약으로 얻은 술법. 바르트를 만나기 전 켈리는 「폭파」 하나뿐이다.
    const all = skillList(this.save, id);
    const rowH = Math.min(18, Math.floor(150 / all.length));
    all.forEach(([skillId, lv], i) => {
      const sk = GAME_DATA.skills[skillId];
      const equipped = m.equipped.includes(skillId);
      const isKnown = known.includes(skillId);
      const mark = equipped ? '● ' : isKnown ? '○ ' : '';
      const story = storySkillKey(skillId);
      const label = isKnown ? `${mark}${sk.name}${sk.summon && lv === null ? ' (계약)' : ''}` : story ? `이야기 ${sk.name}` : `Lv${lv} ${sk.name}`;
      L.add(
        addButton(this, 323, 60 + i * rowH, label, () => this.toggle(skillId), {
          width: 288,
          height: rowH - 2,
          size: 'small',
          align: 'left',
          right: isKnown ? this.costLabel(sk) : '아직 익히지 않았다',
          disabled: !isKnown,
          highlight: equipped,
          onDisabledTap: () => this.show(`${sk.name} — ${story ? '이야기에서 배운다(6장)' : `Lv${lv}에 익힌다`}. ${sk.desc}`),
        }),
      );
    });

    const desc = addText(this, 182, 60 + all.length * rowH + 4, this.note, { size: 'small', color: COLORS.silver });
    desc.setWordWrapWidth(282, true);
    L.add(desc);
  }

  private drawGear(): void {
    const id = this.memberId;
    const m = this.save.members[id];
    const L = this.layer;
    L.add(addText(this, 182, 36, '장비', { color: COLORS.accent }));
    (Object.keys(SLOT_NAMES) as GearSlot[]).forEach((slot, i) => {
      const item = m.gear[slot];
      const kellyStaff = id === 'kelly' && slot === 'weapon';
      const label = `${SLOT_NAMES[slot]}: ${kellyStaff ? '지팡이(바꿀 수 없다)' : item ? `${fitsMember(item, id) ? '★' : ''}${GAME_DATA.items[item].name}` : '—'}`;
      L.add(
        addButton(this, 323, 60 + i * 18, label, () => this.gear(unequipGear(this.save, id, slot), `${item ? josa(GAME_DATA.items[item].name, '을') : ''} 벗겨 가방에 넣었다`), {
          width: 288,
          height: 16,
          size: 'small',
          align: 'left',
          right: item ? `${statLine(itemStatsFor(item, id))} · 벗기기` : '',
          disabled: !item,
        }),
      );
    });

    const owned = Object.entries(this.save.journey.items).filter(([it, n]) => n > 0 && GAME_DATA.items[it]?.slot);
    L.add(addText(this, 182, 116, owned.length ? '가방의 장비 — 누르면 입힌다 · ★ 잘 맞는 동료' : '가방에 장비가 없다 — 마을 대장간에서 산다', { size: 'small', color: COLORS.dim }));
    owned.slice(0, 5).forEach(([it, n], i) => {
      const def = GAME_DATA.items[it];
      const blocked = def.notFor?.includes(id);
      const fit = fitsMember(it, id);
      L.add(
        addButton(this, 323, 136 + i * 18, `${fit ? '★' : ''}[${SLOT_NAMES[def.slot!]}] ${def.name} ×${n}`, () => this.gear(equipGear(this.save, id, it), `${josa(def.name, '을')} 입혔다`), {
          width: 288,
          height: 16,
          size: 'small',
          align: 'left',
          right: blocked ? '쓸 수 없다' : statLine(itemStatsFor(it, id)),
          disabled: blocked,
          highlight: fit && !blocked,
          onDisabledTap: () => this.gear(equipGear(this.save, id, it)),
        }),
      );
    });
    const desc = addText(this, 182, 228, this.note, { size: 'small', color: COLORS.silver });
    desc.setWordWrapWidth(282, true);
    L.add(desc);
  }

  private gear(r: Result, okNote = ''): void {
    if (r.ok) storeSave(this.save);
    this.note = r.ok ? okNote : (r.reason ?? '');
    this.redraw();
  }

  private toggle(skillId: string): void {
    const sk = GAME_DATA.skills[skillId];
    const r = toggleEquip(this.save, this.memberId, skillId);
    if (r.ok) {
      storeSave(this.save);
      const on = this.save.members[this.memberId].equipped.includes(skillId);
      this.note = `${sk.name} ${on ? '장착' : '해제'} — ${sk.desc}`;
    } else {
      this.note = `${sk.name} — ${r.reason}. ${sk.desc}`;
    }
    this.redraw();
  }

  private show(text: string): void {
    this.note = text;
    this.redraw();
  }

  private select(id: string): void {
    this.memberId = id;
    this.note =
      this.tab === 'gear' ? '장비를 누르면 입히거나 벗긴다. 장비는 마을 대장간에서 산다.' : '술법을 누르면 장착하거나 뺀다. 장착한 술법만 전투에 가져간다.';
    this.redraw();
  }

  private devLevel(ids: string[]): void {
    const ups = ids.flatMap((id) => devLevelUp(this.save, id));
    storeSave(this.save);
    if (!ups.length) this.note = '이미 최고 레벨이다.';
    else if (ups.length > 1) {
      const learned = ups.flatMap((u) => u.newSkills.map((s) => GAME_DATA.skills[s].name));
      this.note = `시험용 레벨업: ${ups.length}명이 한 단계씩 올랐다${learned.length ? ` · 새 술법: ${learned.join(', ')}` : ''}`;
    } else {
      const up = ups[0];
      const names = up.newSkills.map((s) => GAME_DATA.skills[s].name);
      this.note = `시험용 레벨업: Lv${up.from} → Lv${up.to}${names.length ? ` · 새 술법: ${names.join(', ')}` : ''}`;
    }
    this.redraw();
  }

  private devLumps(): void {
    const removed = devRemoveLumps(this.save, this.memberId);
    storeSave(this.save);
    const name = GAME_DATA.characters[this.memberId].name;
    this.note = removed
      ? `시험용: ${name}의 혹 ${removed}개를 뗐다. 정식판에서는 마을 의원에서 돈을 내고 떼고, 뗀 혹은 시약으로 돌아온다.`
      : `${name}에게는 뗄 혹이 없다.`;
    this.redraw();
  }

  private async reset(): Promise<void> {
    const ok = await openDialog({
      title: '이 칸 처음부터',
      message: `「${this.save.name}」의 레벨·돈·의뢰·여정이 모두 처음으로 돌아갑니다(프롤로그부터).`,
      ok: '처음부터',
    });
    if (ok === null) return;
    this.save = newSave(this.save.name);
    storeSave(this.save);
    this.memberId = 'kelly';
    this.note = '처음으로 돌아갔다. 켈리 혼자, 북부전선 막사에서 다시 시작한다.';
    this.redraw();
  }

  private costLabel(sk: SkillDef): string {
    const parts: string[] = [];
    if (sk.gauge) parts.push('눈금');
    if (sk.measure) parts.push('계량');
    if (sk.summon) parts.push('요괴');
    if (sk.humansOnly) parts.push('사람만');
    if (sk.elements) parts.push(sk.elements.map((e) => ELEMENT_NAMES[e]).join('+'));
    if (sk.cost?.staff !== undefined) parts.push('지팡이');
    if (sk.cost?.reagent) parts.push(`시약 ${sk.cost.reagent}`);
    if (sk.cost?.offering) parts.push(`예물 ${sk.cost.offering}`);
    if (sk.cost?.food) parts.push(`식량 ${sk.cost.food}`);
    if (sk.cost?.erosion) parts.push(`침식+${sk.cost.erosion}`);
    if (sk.cost?.paper) parts.push(`종이 ${sk.cost.paper}`);
    // 유안의 오자: 니카가 출전해 있으면 할·푼, 아니면 말로. 되돌아옴은 니카 제 술법이라 니카가 늘 안다.
    if (sk.talisman?.alt) parts.push(`오자 ${riskLabel(sk.talisman.misfire, inFront(this.save, 'nika'))}`);
    if (sk.cost?.hpPct) parts.push(`HP ${Math.round(sk.cost.hpPct * 100)}%`);
    if (sk.effect.backfire) parts.push(`되돌아옴 ${halPun(sk.effect.backfire)}`);
    if (sk.bill || sk.bills) parts.push('청구');
    return parts.join(' · ');
  }
}
