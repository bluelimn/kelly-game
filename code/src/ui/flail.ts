import type * as Phaser from 'phaser';
import { FLAIL, flailJudge, type FlailHit } from '../game/journey';
import { playTiming } from './laundry';

const RESULT_TEXT: Record<FlailHit, string> = {
  soft: `살살 — 이삭이 떨어졌다 (보리 ${FLAIL.pay}되)`,
  meal: '낟알째 가루 — 「그건 탈곡이 아니라 방아야」',
  snap: '끈이 끊어져 막대가 돌담 너머로 — 「…이따 주워 와」',
};

/**
 * 잉가네 마당 도리깨 탈곡(원작 ch55): 세 번 내리친다. 바늘이 1~2(살살)일 때 누르면 이삭이 떨어지고,
 * 3~4면 낟알째 가루, 5~6이면 끈이 끊어져 그날 탈곡이 끝난다. 그만두면 null.
 * 빨래터에서 「살짝」을 익혔으면(같은 손이다) 바늘이 아래쪽에 조금 더 머문다.
 */
export function playFlail(scene: Phaser.Scene, opts: { learned: boolean }): Promise<FlailHit[] | null> {
  return playTiming<FlailHit>(scene, {
    title: '잉가네 마당 — 「가장 살살」',
    intro: `볏단 ${FLAIL.strokes}번. 바늘이 1~2(살살)에 있을 때 도리깨를 내린다.\n3~4는 낟알째 가루, 5~6이면 끈이 끊어진다.\n켈리의 「가장 살살」은 남의 「세게」다.`,
    pay: `살살 한 번 보리 ${FLAIL.pay}되 · 셋 다 살살이면 +${FLAIL.allBonus}되 · 하루 한 번`,
    start: '도리깨를 든다',
    tries: FLAIL.strokes,
    goodMax: FLAIL.softMax,
    midMax: FLAIL.mealMax,
    goodLabel: '살살',
    hint: '바늘이 초록(1~2)에 있을 때\n화면을 누른다 (Space)',
    judge: flailJudge,
    grade: (h) => (h === 'soft' ? 'good' : h === 'meal' ? 'mid' : 'bad'),
    text: RESULT_TEXT,
    learned: opts.learned,
  });
}
