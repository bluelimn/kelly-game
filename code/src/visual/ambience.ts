/**
 * 배경별 분위기(설계서 20.2 · 20.5): 시간대(인물 색 · 가장자리 어둡기), 떠다니는 입자, 불빛 자리, 앞쪽 테, 구름 그림자.
 * 그림 파일을 새로 만들지 않는다 — 입자 · 빛 · 테는 visual/fx.ts 가 코드로 그린다. 좌표는 480×270 배경 기준.
 */
export type Mood = 'day' | 'swamp' | 'dusk' | 'night' | 'inside' | 'ash' | 'fog';
export type Particle = 'pollen' | 'leaves' | 'fireflies' | 'mist' | 'embers' | 'ash' | 'dust' | 'fog' | 'rain';
export type Foreground = 'grass' | 'reeds' | 'wheat' | 'branches' | 'rocks';

export interface Light {
  x: number;
  y: number;
  /** 빛 동그라미 반지름(px) */
  r: number;
  color: number;
  /** 등불 · 촛불처럼 깜박인다 */
  flicker?: boolean;
}

export interface Ambience {
  mood: Mood;
  particles: Particle[];
  fg?: Foreground;
  /** 낮 들판 위를 지나가는 구름 그림자 */
  clouds?: boolean;
  lights?: Light[];
}

/** 시간대마다: 인물에 곱하는 색, 가장자리 어둡기(0~1), 원근 흐림 세기(0~1) */
export const MOODS: Record<Mood, { tint: number; vignette: number; tilt: number }> = {
  day: { tint: 0xffffff, vignette: 0.32, tilt: 1 },
  swamp: { tint: 0xdce8e2, vignette: 0.5, tilt: 1 },
  dusk: { tint: 0xffe2cc, vignette: 0.45, tilt: 0.9 },
  night: { tint: 0xb4bedc, vignette: 0.62, tilt: 0.7 },
  inside: { tint: 0xffe9d2, vignette: 0.5, tilt: 0.6 },
  ash: { tint: 0xece8e2, vignette: 0.42, tilt: 0.9 },
  fog: { tint: 0xe2e6ea, vignette: 0.38, tilt: 1 },
};

const LAMP = 0xffb060;
const CANDLE = 0xffd08a;
const MOON = 0xc8d8ff;
const SUN = 0xffa050;

/** 전투 배경(encounters.json bg) · 마을 그림(town.*) */
export const BG_AMBIENCE: Record<string, Ambience> = {
  'bg.field': { mood: 'day', particles: ['pollen'], fg: 'grass', clouds: true },
  'town.tarsil': { mood: 'ash', particles: ['dust'] },
  'bg.ruins': { mood: 'dusk', particles: ['ash'], fg: 'rocks' },
  'bg.ruins_dusk': { mood: 'dusk', particles: ['embers'], fg: 'rocks', lights: [{ x: 240, y: 112, r: 150, color: SUN }] },
  'bg.forest': { mood: 'swamp', particles: ['fireflies', 'mist'], fg: 'branches' },
  'bg.swamp': { mood: 'swamp', particles: ['fireflies', 'mist'], fg: 'reeds' },
  'bg.ford': { mood: 'swamp', particles: ['mist'], fg: 'reeds' },
  'bg.front': { mood: 'dusk', particles: ['ash', 'embers'], fg: 'rocks', lights: [{ x: 240, y: 118, r: 170, color: 0xff7a3a }] },
  'bg.corridor': { mood: 'ash', particles: ['ash'] },
  'bg.alley': {
    mood: 'night',
    particles: ['dust'],
    lights: [
      { x: 96, y: 80, r: 34, color: LAMP, flicker: true },
      { x: 226, y: 96, r: 40, color: LAMP, flicker: true },
      { x: 334, y: 80, r: 34, color: LAMP, flicker: true },
    ],
  },
  'bg.warehouse': {
    mood: 'inside',
    particles: ['dust'],
    lights: [
      { x: 102, y: 62, r: 46, color: LAMP, flicker: true },
      { x: 380, y: 62, r: 46, color: LAMP, flicker: true },
    ],
  },
  'bg.cellar': {
    mood: 'inside',
    particles: ['dust'],
    lights: [
      { x: 160, y: 148, r: 30, color: CANDLE, flicker: true },
      { x: 318, y: 148, r: 30, color: CANDLE, flicker: true },
    ],
  },
  'bg.granary': {
    mood: 'inside',
    particles: ['dust'],
    lights: [
      { x: 100, y: 44, r: 40, color: 0xfff0c0 },
      { x: 240, y: 44, r: 40, color: 0xfff0c0 },
      { x: 380, y: 44, r: 40, color: 0xfff0c0 },
    ],
  },
  'bg.mill': { mood: 'day', particles: ['pollen'], fg: 'reeds', clouds: true },
  'bg.mud_road': { mood: 'swamp', particles: ['rain', 'mist'], fg: 'grass' },
  'bg.ferry': { mood: 'swamp', particles: ['mist'], fg: 'reeds' },
  'bg.oldroad': { mood: 'swamp', particles: ['mist'], fg: 'reeds' },
  'bg.mora': { mood: 'swamp', particles: ['mist', 'fireflies'], fg: 'reeds' },
  'bg.ash_creek': { mood: 'day', particles: ['leaves'], fg: 'grass', clouds: true },
  'bg.pit': { mood: 'ash', particles: ['dust'], fg: 'rocks' },
  'bg.root': {
    mood: 'night',
    particles: ['fireflies'],
    fg: 'branches',
    lights: [
      { x: 292, y: 92, r: 22, color: LAMP, flicker: true },
      { x: 330, y: 86, r: 22, color: LAMP, flicker: true },
      { x: 366, y: 96, r: 22, color: LAMP, flicker: true },
      { x: 410, y: 90, r: 22, color: LAMP, flicker: true },
    ],
  },
  'bg.ravine': { mood: 'day', particles: ['mist'], fg: 'rocks', clouds: true },
  'town.roen': { mood: 'day', particles: ['pollen'], fg: 'wheat', clouds: true },
  'town.sylvain': { mood: 'swamp', particles: ['fireflies', 'mist'], fg: 'reeds' },
  'bg.dran_mist': { mood: 'fog', particles: ['fog'], fg: 'grass' },
  'bg.north_tower': { mood: 'day', particles: ['leaves'], fg: 'grass', clouds: true },
  'bg.dran_path': { mood: 'day', particles: ['leaves'], fg: 'grass', clouds: true },
  'bg.bend_night': {
    mood: 'night',
    particles: ['dust'],
    fg: 'rocks',
    lights: [
      { x: 420, y: 26, r: 40, color: MOON },
      { x: 296, y: 84, r: 16, color: LAMP, flicker: true },
      { x: 400, y: 86, r: 16, color: LAMP, flicker: true },
    ],
  },
  'bg.dran_gap': { mood: 'day', particles: ['leaves'], fg: 'rocks', clouds: true },
  'town.harlm': { mood: 'day', particles: ['leaves'], fg: 'wheat', clouds: true },
  'bg.dike': { mood: 'day', particles: ['pollen'], fg: 'wheat', clouds: true },
  'bg.weir_mill': { mood: 'day', particles: ['pollen'], fg: 'reeds', clouds: true },
  'bg.market': { mood: 'day', particles: ['dust'], clouds: true },
  'bg.depot_alley': {
    mood: 'night',
    particles: ['dust'],
    lights: [
      { x: 262, y: 18, r: 34, color: MOON },
      { x: 98, y: 28, r: 30, color: LAMP, flicker: true },
      { x: 214, y: 82, r: 30, color: LAMP, flicker: true },
    ],
  },
  'bg.willow_well': { mood: 'day', particles: ['leaves'], fg: 'grass', clouds: true, lights: [{ x: 430, y: 50, r: 60, color: 0xfff0c8 }] },
  'bg.reed_dusk': { mood: 'dusk', particles: ['pollen'], fg: 'reeds', lights: [{ x: 350, y: 76, r: 90, color: SUN }] },
  // 15 · 16장(하렌 하류): 밤비의 판자 다리 · 돌다리 합류점 · 해 뜨기 전 패인 길 · 동틀 녘 모래밭 · 해 질 녘 버드나무 둑
  'bg.plank_bridge': {
    mood: 'night',
    particles: ['rain'],
    fg: 'reeds',
    lights: [
      { x: 392, y: 70, r: 26, color: LAMP, flicker: true },
      { x: 436, y: 74, r: 26, color: LAMP, flicker: true },
      { x: 70, y: 96, r: 30, color: 0xfff6e0 },
    ],
  },
  'bg.confluence': { mood: 'day', particles: ['mist'], fg: 'reeds', clouds: true },
  'bg.sunken_road': { mood: 'dusk', particles: ['dust'], fg: 'rocks', lights: [{ x: 240, y: 60, r: 70, color: 0xffd8a0 }, { x: 240, y: 168, r: 22, color: LAMP, flicker: true }] },
  'bg.sand_flat': { mood: 'day', particles: ['mist'], fg: 'reeds', lights: [{ x: 380, y: 40, r: 80, color: 0xfff0c8 }] },
  'bg.far_willows': { mood: 'dusk', particles: ['embers'], fg: 'grass', lights: [{ x: 360, y: 70, r: 90, color: SUN }, { x: 150, y: 170, r: 30, color: LAMP, flicker: true }] },
  // 17 · 18 · 19장(관문 넷): 해 질 녘 산사태 · 등불 헛간 · 한낮 밀밭 · 세관 마당 · 빗속 여울 · 횃불 통과로 · 아침 고개 · 해 질 녘 관문
  'bg.slide_gate': { mood: 'dusk', particles: ['dust'], fg: 'rocks', lights: [{ x: 380, y: 60, r: 80, color: SUN }, { x: 430, y: 110, r: 16, color: LAMP, flicker: true }] },
  'bg.grain_barn': { mood: 'night', particles: ['dust'], lights: [{ x: 240, y: 150, r: 36, color: LAMP, flicker: true }, { x: 120, y: 40, r: 26, color: 0xfff0c8 }] },
  'bg.wheat_lane': { mood: 'day', particles: ['pollen'], fg: 'wheat', clouds: true, lights: [{ x: 400, y: 30, r: 70, color: 0xfff0c8 }] },
  'bg.customs_yard': { mood: 'day', particles: ['dust'], clouds: true },
  'bg.rain_ford': { mood: 'fog', particles: ['rain'], fg: 'reeds' },
  'bg.pass_cart': {
    mood: 'night',
    particles: ['embers'],
    lights: [
      { x: 90, y: 90, r: 26, color: LAMP, flicker: true },
      { x: 250, y: 84, r: 26, color: LAMP, flicker: true },
      { x: 410, y: 92, r: 26, color: LAMP, flicker: true },
    ],
  },
  'bg.saddle_pass': { mood: 'day', particles: ['leaves'], fg: 'grass', clouds: true },
  'bg.arbein_gate': { mood: 'dusk', particles: ['dust'], fg: 'grass', lights: [{ x: 380, y: 70, r: 90, color: SUN }] },
};

/** 마을 거리(towns.json 마을 id) — 비는 날씨로 따로 더한다 */
export const STREET_AMBIENCE: Record<string, Ambience> = {
  tarsil: { mood: 'ash', particles: ['dust'] },
  roen: { mood: 'day', particles: ['pollen'] },
  sylvain: { mood: 'swamp', particles: ['fireflies', 'mist'] },
  soare: { mood: 'swamp', particles: ['mist'] },
  upper: { mood: 'swamp', particles: ['mist'] },
  harlm: { mood: 'day', particles: ['leaves'] },
  roen_edge: { mood: 'day', particles: ['pollen'] },
  market: { mood: 'day', particles: ['dust'] },
  depot: { mood: 'day', particles: ['dust'] },
  haren_ferry: { mood: 'swamp', particles: ['mist'] },
  grain_gate: { mood: 'dusk', particles: ['dust'] },
  customs: { mood: 'day', particles: ['dust'] },
  shore_village: { mood: 'fog', particles: ['mist'] },
};

const FALLBACK: Ambience = { mood: 'day', particles: [] };

export function bgAmbience(key: string): Ambience {
  return BG_AMBIENCE[key] ?? FALLBACK;
}

export function streetAmbience(town: string): Ambience {
  return STREET_AMBIENCE[town] ?? FALLBACK;
}
