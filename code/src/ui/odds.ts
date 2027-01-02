import { halPun } from './josa';

/**
 * 확률 숫자(「N할」)는 니카가 출전해 있을 때만 보인다(니카 = 확률을 읽는다). 없으면 말로 짐작한다.
 * 술법 자체의 성질(「공격이 3할 빗나간다」 같은 효과)은 규칙이라 그대로 적는다 — 여기는 해 봐야 아는 것(성공 · 오자 · 사고 · 습격)만.
 */

/** 될 확률을 말로: 높음 · 반반 · 낮음 */
export function roughOdds(p: number): string {
  return p >= 0.6 ? '높음' : p >= 0.3 ? '반반' : '낮음';
}

/** 나쁜 일이 날 확률을 말로: 잦음 · 가끔 · 드묾 */
export function roughRisk(p: number): string {
  return p >= 0.3 ? '잦음' : p >= 0.15 ? '가끔' : '드묾';
}

/** 될 확률: 니카가 있으면 할·푼, 없으면 말 */
export function oddsLabel(p: number, exact: boolean): string {
  return exact ? halPun(p) : roughOdds(p);
}

/** 나쁜 일이 날 확률(오자 · 사고): 니카가 있으면 할·푼, 없으면 말 */
export function riskLabel(p: number, exact: boolean): string {
  return exact ? halPun(p) : roughRisk(p);
}
