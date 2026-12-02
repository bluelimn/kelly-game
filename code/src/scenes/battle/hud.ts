import * as Phaser from 'phaser';
import type { Battle } from '../../battle/engine';
import type { Combatant } from '../../battle/types';
import { COLORS } from '../../config';
import { addText } from '../../ui/text';
import { PANEL_Y, PARTY_W, PARTY_X } from './layout';

const MAX_ORDER_X = 450;

/** 화면 위쪽 행동 순서 막대: 이번 라운드 → 다음 라운드(청구서 도착 포함). */
export function drawOrderBar(scene: Phaser.Scene, layer: Phaser.GameObjects.Container, battle: Battle): void {
  layer.removeAll(true);
  const preview = battle.orderPreview();
  let x = 4;

  const label = (text: string, color: string) => {
    const t = addText(scene, x, 3, text, { size: 'small', color });
    layer.add(t);
    x += Math.ceil(t.width) + 4;
  };
  const chip = (text: string, fill: number, color: string, alpha: number, border?: number) => {
    if (x > MAX_ORDER_X) return;
    const t = addText(scene, x + 3, 3, text, { size: 'small', color, shadow: false });
    const r = scene.add.rectangle(x, 2, Math.ceil(t.width) + 6, 13, fill, alpha).setOrigin(0);
    if (border !== undefined) r.setStrokeStyle(1, border);
    layer.add([r, t]);
    x += Math.ceil(t.width) + 8;
  };
  const unitChip = (c: Combatant, dim: boolean, current: boolean) => {
    const broken = battle.isBroken(c);
    chip(
      broken ? `${c.short}×` : c.short,
      c.side === 'party' ? COLORS.partyChip : COLORS.enemyChip,
      broken || dim ? COLORS.dim : COLORS.text,
      dim ? 0.55 : 0.95,
      current ? COLORS.accentHex : undefined,
    );
  };

  label(`R${battle.round}`, COLORS.accent);
  if (preview.current) {
    const c = battle.byId(preview.current);
    if (c.hp > 0) unitChip(c, false, true);
  }
  for (const id of preview.now) unitChip(battle.byId(id), false, false);
  label('│다음', COLORS.dim);
  for (const b of preview.nextBills) {
    chip(`청구:${battle.byId(b.who).short}`, 0x4a3a18, COLORS.accent, 0.95, COLORS.accentHex);
  }
  for (const id of preview.next) unitChip(battle.byId(id), true, false);
}

/** 동료마다 고유 자원: 지팡이·시약/혹·예물·침식/식량·부른 요괴. 숲으로 간 동료(고슈 — 늑대)는 「숲으로」. */
function resourceLine(battle: Battle, c: Combatant): string {
  if (c.away === 'gone') return '숲으로 — 돌아오지 않는다';
  if ('staff' in c.resources) return `지팡이 ${c.resources.staff}${c.cracked ? ' 금' : ''}`;
  if ('reagent' in c.resources) return `시약 ${c.resources.reagent} 혹${c.lumps}`;
  if ('offering' in c.resources) return `예물 ${c.resources.offering}${c.offeringDebt ? ' 외상' : ''}`;
  if ('paper' in c.resources) return `종이 ${c.resources.paper}`;
  if (c.erodes) return `침식 ${c.erosion} 식량 ${battle.food}`;
  if (c.skills.some((s) => battle.data.skills[s]?.summon)) {
    const names = battle.summoned.map((id) => Object.values(battle.data.skills).find((s) => s.summon === id)?.name ?? id);
    return `요괴 ${names.length ? names.join('·') : '—'}`;
  }
  return '';
}

/** 하단 오른쪽 동료 상태: 이름·HP·자원·상태·청구서. hpOf 는 연출 중에 보여 줄 HP(엔진은 이미 끝 상태). */
export function drawPartyPanel(
  scene: Phaser.Scene,
  layer: Phaser.GameObjects.Container,
  battle: Battle,
  hpOf: (c: Combatant) => number,
): void {
  layer.removeAll(true);
  const statuses = battle.data.statuses;
  battle.party.forEach((c, i) => {
    const x = PARTY_X + 4;
    const y = PANEL_Y + 4 + i * 17;
    const hp = hpOf(c);
    const ko = hp <= 0;
    if (battle.pendingActor?.id === c.id) {
      layer.add(scene.add.rectangle(PARTY_X + 1, y - 1, PARTY_W - 2, 16, COLORS.partyChip, 0.9).setOrigin(0));
    }
    layer.add(addText(scene, x, y + 2, c.name, { size: 'small', color: ko ? COLORS.dim : COLORS.text }));

    // 열 감각을 잃으면(린의 청구서) 제 HP가 보이지 않는다.
    const hidden = !ko && battle.hasFlag(c, 'hideHp');
    const ratio = hp / c.maxHp;
    const barColor = ratio > 0.5 ? 0x6ccf7a : ratio > 0.25 ? 0xe8c25f : 0xe0604f;
    layer.add(scene.add.rectangle(x + 40, y + 6, 44, 4, 0x2a2f44).setOrigin(0));
    if (!hidden) layer.add(scene.add.rectangle(x + 40, y + 6, Math.round(44 * ratio), 4, barColor).setOrigin(0));
    layer.add(
      addText(scene, x + 88, y + 2, hidden ? `??/${c.maxHp}` : `${hp}/${c.maxHp}`, {
        size: 'small',
        color: ko ? COLORS.dim : hidden ? COLORS.bad : COLORS.silver,
      }),
    );

    const resource = resourceLine(battle, c);
    const res = addText(scene, x + 134, y + 2, resource, { size: 'small', color: c.cracked ? COLORS.bad : COLORS.silver });
    layer.add(res);

    const tags: Array<{ text: string; color: string }> = [];
    for (const s of c.statuses) {
      const def = statuses[s.id];
      const count = s.stacks && s.stacks > 1 ? `${s.stacks}` : s.rounds < 99 ? `${s.rounds}` : '';
      tags.push({ text: `${def.short}${count}`, color: def.bad ? COLORS.bad : COLORS.good });
    }
    if (c.painDebt > 0) tags.push({ text: `아픔${c.painDebt}`, color: COLORS.bad });
    for (const b of c.bills) {
      tags.push({ text: `▷${statuses[b.status].short}${b.arriveRound - battle.round}`, color: COLORS.accent });
    }
    let tx = Math.max(x + 200, res.x + Math.ceil(res.width) + 6);
    for (let k = 0; k < tags.length; k++) {
      if (tx > PARTY_X + PARTY_W - 22) {
        layer.add(addText(scene, tx, y + 2, `+${tags.length - k}`, { size: 'small', color: COLORS.dim }));
        break;
      }
      const t = addText(scene, tx, y + 2, tags[k].text, { size: 'small', color: tags[k].color });
      layer.add(t);
      tx += Math.ceil(t.width) + 4;
    }
  });
}
