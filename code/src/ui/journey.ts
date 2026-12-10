import * as Phaser from 'phaser';
import { COLORS, GAME_WIDTH } from '../config';
import { formatBarley, formatMoney, stepsLeft, stepsPerDay, weatherName } from '../game/journey';
import { convoyActive, isStarving, loadSave, refugeesActive, type SaveData } from '../game/progress';
import { WORLD } from '../game/world';
import { addButton } from './button';
import { addText } from './text';

/** 이 장들에서는(드란 — 할름) 위쪽 띠에 보리를 늘 보인다. 그 밖에는 보리가 있을 때만. */
const BARLEY_CHAPTERS = [11, 12];

/** 오늘 걸음: 「걸음 3/4」, 다 걸었으면 「강행군 1」, 그것도 없으면 「지침 — 쉬어야 한다」 */
export function stepsLabel(save: SaveData): { text: string; color: string } {
  const left = stepsLeft(save);
  if (left.normal) return { text: `걸음 ${left.normal}/${stepsPerDay(save)}${refugeesActive(save) ? ' · 화덕의 걸음' : ''}`, color: COLORS.silver };
  if (left.forced) return { text: `강행군 ${left.forced}`, color: COLORS.accent };
  return { text: '지침 — 쉬어야 한다', color: COLORS.bad };
}

/** 여정 화면 위쪽 띠: 날짜·날씨·돈·식량·걸음. 식량이 없으면 빨갛게 「굶주림」. 드란(11·12장)이나 보리가 있으면 보리도. 호송 의뢰 동안은 「세 끼」와 수레 수, 닭 금고가 있으면 닭 수. */
export function drawJourneyBar(scene: Phaser.Scene, save: SaveData, layer?: Phaser.GameObjects.Container): void {
  const j = save.journey;
  const barley = j.barley > 0 || BARLEY_CHAPTERS.includes(j.chapter) ? [formatBarley(j.barley)] : [];
  const convoy = convoyActive(save);
  const carts = convoy && j.carts !== null ? [`수레 ${j.carts}`] : [];
  const hens = j.hens !== null ? [`닭 ${j.hens}`] : [];
  const parts = [`${j.day}일째`, weatherName(save), formatMoney(j.money), ...barley, ...carts, ...hens];
  const text = addText(scene, GAME_WIDTH - 6, 4, parts.join(' · '), { size: 'small', color: COLORS.silver, originX: 1 });
  const foodText = convoy ? `식량 ${j.food} · 세 끼` : isStarving(save) ? '식량 0 — 굶주림!' : `식량 ${j.food}`;
  const food = addText(scene, text.x - Math.ceil(text.width) - 10, 4, foodText, {
    size: 'small',
    color: !convoy && isStarving(save) ? COLORS.bad : COLORS.good,
    originX: 1,
  });
  const st = stepsLabel(save);
  const steps = addText(scene, food.x - Math.ceil(food.width) - 10, 4, st.text, { size: 'small', color: st.color, originX: 1 });
  const bg = scene.add.rectangle(steps.x - Math.ceil(steps.width) - 6, 1, GAME_WIDTH, 16, 0x0d0f1a, 0.75).setOrigin(0);
  bg.setDepth(text.depth - 1);
  layer?.add([bg, steps, food, text]);
}

/** 여정에서 돌아갈 화면: 마을에 있으면 마을, 아니면 지도. */
export function journeyTarget(save: SaveData = loadSave()): { scene: string; data?: object } {
  const node = WORLD.map.nodes[save.journey.node];
  return node?.type === 'town' && node.town ? { scene: 'Town', data: { town: node.town } } : { scene: 'Map' };
}

/** 여정으로 돌아간다: 마을에 있으면 마을 화면, 아니면 지도. */
export function goJourney(scene: Phaser.Scene): void {
  const to = journeyTarget();
  scene.scene.start(to.scene, to.data);
}

/** 여정 화면 아래 공통 단추: 동료·술법 / 편성 / 가방 / 장부 / 도감 / 저장 / 타이틀. back 은 돌아올 화면. */
export function drawJourneyNav(scene: Phaser.Scene, back: { scene: string; data?: object }, y = 259): void {
  const items: Array<[string, () => void]> = [
    ['동료 · 술법', () => scene.scene.start('Party', { back })],
    ['편성', () => scene.scene.start('Formation', { back })],
    ['가방', () => scene.scene.start('Bag', { back })],
    ['장부', () => scene.scene.start('Ledger', { back })],
    ['도감', () => scene.scene.start('Ledger', { back, bestiary: true })],
    ['저장 · 슬롯', () => scene.scene.start('Slots', { mode: 'manage', back })],
    ['타이틀', () => scene.scene.start('Title')],
  ];
  items.forEach(([label, onTap], i) => addButton(scene, 36 + i * 68, y, label, onTap, { width: 64, height: 16, size: 'small' }));
}
