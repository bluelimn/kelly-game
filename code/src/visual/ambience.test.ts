import { describe, expect, it } from 'vitest';
import { BGM_KEYS } from '../audio/music';
import { GAME_DATA } from '../battle/data';
import { GAME_HEIGHT, GAME_WIDTH } from '../config';
import { battleBgm, journeyBgm, townBgm } from '../game/bgm';
import { WORLD } from '../game/world';
import { BG_AMBIENCE, STREET_AMBIENCE } from './ambience';

describe('업그레이드 — 분위기 · 곡 데이터', () => {
  it('모든 전투 배경 · 마을 거리에 분위기가 있고, 불빛은 화면 안에 있다', () => {
    for (const [id, e] of Object.entries(GAME_DATA.encounters)) expect(BG_AMBIENCE[e.bg], `${id} ${e.bg}`).toBeDefined();
    for (const id of Object.keys(WORLD.towns)) expect(STREET_AMBIENCE[id], id).toBeDefined();
    for (const [key, a] of Object.entries(BG_AMBIENCE)) {
      for (const l of a.lights ?? []) expect(l.x >= 0 && l.x <= GAME_WIDTH && l.y >= 0 && l.y <= GAME_HEIGHT, key).toBe(true);
    }
  });

  it('마을 · 조우 · 장마다 트는 곡이 실제로 있는 곡이다', () => {
    const keys = BGM_KEYS as readonly string[];
    for (const id of Object.keys(WORLD.towns)) expect(keys, id).toContain(townBgm(id));
    for (const [id, e] of Object.entries(GAME_DATA.encounters)) expect(keys, id).toContain(battleBgm(id, !!e.noEscape));
    for (let ch = 0; ch <= 15; ch++) expect(keys, `${ch}장`).toContain(journeyBgm(ch));
  });
});
