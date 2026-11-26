/**
 * 곡 악보. 성부마다 글자 한 줄: 「음이름[:길이]」를 빈칸으로 잇는다.
 *  - 음이름: C4, F#3, Bb2 … (A4 = 440Hz)   - 쉼표: -   - 마디 구분 | 는 읽을 때 무시
 *  - 길이: 칸 수(기본 1). 한 박 = Song.div 칸
 *  - 타악 성부: k 북, s 작은북, h 닫힌 심벌, o 열린 심벌
 * 성부 길이가 짧으면 그 성부만 따로 되풀이된다(예: 2마디 북 무늬 × 4).
 */
import type { Tone } from './synth';

export const BGM_KEYS = ['title', 'journey', 'town', 'battle', 'boss', 'event'] as const;
export type BgmKey = (typeof BGM_KEYS)[number];
/** 한 번만 울리는 징글(playJingle 전용) */
export const JINGLE_KEYS = ['victory'] as const;
export type JingleKey = (typeof JINGLE_KEYS)[number];

export type Inst = Omit<Tone, 'freq' | 'to' | 'slide' | 'at' | 'len'>;
export type Track =
  /** gate: 음 길이 중 실제로 누르는 비율(기본 0.9, 작을수록 스타카토) */
  | { inst: Inst; seq: string; gate?: number }
  /** drums: 타악 음량 배율 */
  | { drums: number; seq: string };

export interface Song {
  bpm: number;
  /** 한 박을 몇 칸으로 나누나(2 = 8분음표, 4 = 16분음표) */
  div: number;
  loop: boolean;
  tracks: Track[];
}

const SEMITONE: Record<string, number> = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 };

/** 'A4' → 440. 읽을 수 없으면 NaN */
export function noteFreq(name: string): number {
  const m = /^([A-G])([#b]?)(\d)$/.exec(name);
  if (!m) return NaN;
  const n = SEMITONE[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) + (Number(m[3]) - 4) * 12;
  return 440 * 2 ** (n / 12);
}

export interface NoteEvent {
  step: number;
  len: number;
  token: string;
}

export function parseSeq(seq: string): { events: NoteEvent[]; steps: number } {
  const events: NoteEvent[] = [];
  let step = 0;
  for (const word of seq.split(/\s+/)) {
    if (!word || word === '|') continue;
    const [token, l] = word.split(':');
    const len = l ? Number(l) : 1;
    if (!(len > 0)) continue;
    if (token !== '-') events.push({ step, len, token });
    step += len;
  }
  return { events, steps: step };
}

export const DRUMS: Record<string, Tone[]> = {
  k: [
    { wave: 'triangle', freq: 150, to: 42, decay: 0.13, vol: 0.7 },
    { wave: 'noise', freq: 900, to: 200, decay: 0.03, vol: 0.2 },
  ],
  s: [
    { wave: 'noise', freq: 4500, to: 1600, decay: 0.13, vol: 0.4 },
    { wave: 'triangle', freq: 240, to: 160, decay: 0.05, vol: 0.25 },
  ],
  h: [{ wave: 'noise', freq: 7000, filter: 'highpass', decay: 0.03, vol: 0.18 }],
  o: [{ wave: 'noise', freq: 6000, filter: 'highpass', decay: 0.16, vol: 0.15 }],
};

// ───────── 악보 줄이기 도우미 ─────────

const up = (note: string) => note.replace(/\d$/, (d) => String(Number(d) + 1));
/** 근음과 옥타브 위를 번갈아 n번(8분음표 몰아치기) */
const pump = (root: string, n = 8) => Array.from({ length: n }, (_, i) => (i % 2 ? up(root) : root)).join(' ');
/** 근음 - 옥타브 - 5도 - 옥타브 (통통 튀는 베이스, 한 음 2칸) */
const bounce = (root: string, fifth: string) => `${root}:2 ${up(root)}:2 ${fifth}:2 ${up(root)}:2`;
/** 엇박 화음 찌르기(8칸) */
const offbeat = (a: string, b: string) => `- ${a} - ${b} - ${a} - ${b}`;
/** 말굽 박자 「쿵 따다 쿵 따다」(8칸) */
const gallop = (root: string) => `${root}:2 ${root} ${root} ${root}:2 ${root} ${root}`;
/** 화음을 오르내리는 분산화음 n칸 */
const arp = (chord: string, n = 16) => {
  const c = chord.split(' ');
  const cycle = [...c, ...c.slice(1, -1).reverse()];
  return Array.from({ length: n }, (_, i) => cycle[i % cycle.length]).join(' ');
};

// ───────── 악기 ─────────

const LEAD: Inst = { wave: 'square', vol: 0.12, attack: 0.005, decay: 0.1, sustain: 0.55, release: 0.04 };
const PULSE: Inst = { wave: 'pulse', duty: 0.125, vol: 0.07, attack: 0.005, decay: 0.08, sustain: 0.5, release: 0.03 };
const BASS: Inst = { wave: 'triangle', vol: 0.32, attack: 0.004, decay: 0.05, sustain: 0.85, release: 0.03 };

// ───────── 곡 ─────────

export const SONGS: Record<BgmKey | JingleKey, Song> = {
  /** 쓸쓸한 행진곡 — 가단조, 작은북 톡톡 */
  title: {
    bpm: 84,
    div: 2,
    loop: true,
    tracks: [
      {
        inst: { ...LEAD, wave: 'pulse', duty: 0.25, decay: 0.15, sustain: 0.6, release: 0.08, vib: 5, vibDepth: 0.006 },
        gate: 0.92,
        seq: `A4:3 B4 C5:2 B4:2 | A4:2 E4:2 A4:4 | C5:3 D5 E5:2 D5:2 | C5:2 D5:2 B4:4 |
              E5:3 F5 E5:2 D5:2 | C5:3 D5 C5:2 B4:2 | A4:2 C5:2 B4:2 G#4:2 | A4:6 -:2`,
      },
      {
        inst: BASS,
        gate: 0.7,
        seq: `A2:2 E3:2 A2:2 E3:2 | A2:2 E3:2 A2:2 E2:2 | C3:2 G3:2 C3:2 G3:2 | G2:2 D3:2 E2:2 B2:2 |
              F2:2 C3:2 F2:2 C3:2 | C3:2 G3:2 G2:2 D3:2 | D3:2 A2:2 E2:2 E3:2 | A2:2 E3:2 A2:4`,
      },
      { drums: 0.5, seq: 'k:2 s s k:2 s:2 | k:2 s s k s s s' },
    ],
  },

  /** 걷는 박자, 가볍게 — 사장조(믹솔리디안), 통통 베이스 + 엇박 화음 */
  journey: {
    bpm: 104,
    div: 2,
    loop: true,
    tracks: [
      {
        inst: LEAD,
        gate: 0.8,
        seq: `D5 B4 G4 B4 D5:2 B4:2 | C5 A4 F4 A4 C5:2 A4:2 | B4 G4 B4 D5 G5:2 F5:2 | E5 D5 C5 A4 D5:4 |
              E5:2 G5:2 E5 D5 C5:2 | D5:2 B4:2 G4 A4 B4:2 | C5 D5 E5 G5 A5:2 G5:2 | F5 E5 D5 C5 A4:2 -:2`,
      },
      {
        inst: BASS,
        gate: 0.5,
        seq: [
          bounce('G2', 'D3'), bounce('F2', 'C3'), bounce('G2', 'D3'), bounce('D2', 'A2'),
          bounce('C3', 'G2'), bounce('G2', 'D3'), bounce('C3', 'G2'), bounce('F2', 'C3'),
        ].join(' | '),
      },
      {
        inst: PULSE,
        gate: 0.4,
        seq: [
          offbeat('B3', 'D4'), offbeat('A3', 'C4'), offbeat('B3', 'D4'), offbeat('F#3', 'A3'),
          offbeat('G3', 'C4'), offbeat('B3', 'D4'), offbeat('G3', 'C4'), offbeat('A3', 'C4'),
        ].join(' | '),
      },
      { drums: 0.45, seq: 'k - h - s - h h' },
    ],
  },

  /** 시장의 소란 — 라장조, 16분음표 분산화음이 쉬지 않는다 */
  town: {
    bpm: 120,
    div: 4,
    loop: true,
    tracks: [
      {
        inst: LEAD,
        gate: 0.75,
        seq: `A4:2 D5:2 F#5:2 E5:2 D5:2 E5:2 F#5:4 | G5:2 F#5:2 E5:2 D5:2 B4:4 D5:4 |
              C#5:2 E5:2 A5:2 G5:2 F#5:2 E5:2 C#5:4 | D5:4 F#5:2 A5:2 D6:4 -:4 |
              B4:2 D5:2 F#5:2 D5:2 B4:2 C#5:2 D5:4 | G4:2 B4:2 D5:2 B4:2 G5:4 F#5:4 |
              E5:2 G5:2 B5:2 G5:2 A5:2 G5:2 E5:2 C#5:2 | D5:4 A4:2 F#4:2 D4:4 -:4`,
      },
      {
        inst: { ...PULSE, vol: 0.05, sustain: 0.3 },
        gate: 0.6,
        seq: [
          arp('D4 F#4 A4 D5'), arp('D4 G4 B4 D5'), arp('C#4 E4 A4 C#5'), arp('D4 F#4 A4 D5'),
          arp('D4 F#4 B4 D5'), arp('D4 G4 B4 D5'), arp('E4 G4 B4 E5', 8), arp('C#4 E4 A4 C#5', 8), arp('D4 F#4 A4 D5'),
        ].join(' | '),
      },
      {
        inst: BASS,
        gate: 0.55,
        seq: [
          bounce('D2', 'A2'), bounce('D2', 'A2'), bounce('G2', 'D3'), bounce('G2', 'D3'),
          bounce('A2', 'E3'), bounce('A2', 'E3'), bounce('D2', 'A2'), bounce('D2', 'A2'),
          bounce('B1', 'F#2'), bounce('B1', 'F#2'), bounce('G2', 'D3'), bounce('G2', 'D3'),
          bounce('E2', 'B2'), bounce('A2', 'E2'), bounce('D2', 'A2'), bounce('D2', 'A2'),
        ].join(' | '),
      },
      { drums: 0.4, seq: 'k h h h s h h h k h k h s h h o' },
    ],
  },

  /** 빠르고 우당탕 — 마단조, 스타카토 선율 + 몰아치는 베이스, 끝마디 반음 계단 */
  battle: {
    bpm: 150,
    div: 2,
    loop: true,
    tracks: [
      {
        inst: { ...LEAD, decay: 0.06, sustain: 0.4 },
        gate: 0.45,
        seq: `E5 - E5 G5 - E5 B4 - | E5 - E5 G5 A5 G5 F#5 - | G5 - G5 E5 - C5 E5 G5 | F#5 - F#5 D5 - A4 D5 F#5 |
              B5 - A5 G5 F#5 E5 D#5 E5 | G5 F#5 E5 D#5 E5:2 B4:2 | C5 E5 G5 C6 D6 C6 B5 A5 | B5:2 A#5 B5 F#5:2 D#5:2`,
      },
      {
        inst: BASS,
        gate: 0.6,
        seq: [
          pump('E2'), pump('E2'), pump('C2'), pump('D2'),
          pump('E2'), pump('E2'), `${pump('C2', 4)} ${pump('D2', 4)}`, 'B1 B2 B1 B2 C3 C#3 D3 D#3',
        ].join(' | '),
      },
      {
        inst: { ...PULSE, duty: 0.25, vol: 0.05 },
        gate: 0.3,
        seq: [
          offbeat('G4', 'B4'), offbeat('G4', 'B4'), offbeat('E4', 'G4'), offbeat('F#4', 'A4'),
          offbeat('G4', 'B4'), offbeat('G4', 'B4'), '- E4 - G4 - F#4 - A4', offbeat('D#4', 'F#4'),
        ].join(' | '),
      },
      { drums: 0.45, seq: 'k h s h k k s h | k h s h k s s s' },
    ],
  },

  /** 무겁게 — 라단조, 낮은 톱니파 말굽 박자 + 느린 네모파 선율 */
  boss: {
    bpm: 96,
    div: 2,
    loop: true,
    tracks: [
      {
        inst: { wave: 'saw', vol: 0.2, cutoff: 700, q: 2, attack: 0.005, decay: 0.08, sustain: 0.6, release: 0.04 },
        gate: 0.8,
        seq: ['D2', 'D2', 'Bb1', 'A1', 'D2', 'G1', 'Eb2', 'A1'].map(gallop).join(' | '),
      },
      {
        inst: { ...LEAD, vol: 0.11, decay: 0.2, sustain: 0.7, release: 0.1, vib: 5, vibDepth: 0.006 },
        gate: 0.92,
        seq: `D4:4 F4:2 E4:2 | D4:2 C#4:2 D4:4 | F4:4 D4:2 Bb3:2 | A3:4 C#4:2 E4:2 |
              F4:4 A4:2 G4:2 | G4:2 F4:2 D4:2 Bb3:2 | Eb4:4 G4:2 Bb4:2 | A4:4 E4:2 C#4:2`,
      },
      {
        inst: { ...PULSE, duty: 0.25, vol: 0.05, attack: 0.08, sustain: 0.8, release: 0.2 },
        gate: 0.95,
        seq: 'F3:8 | E3:8 | F3:8 | E3:8 | A3:8 | Bb3:8 | G3:8 | C#4:8',
      },
      { drums: 0.5, seq: 'k - s - k k s - | k - s - k k s s' },
    ],
  },

  /** 느리게 — 가단조, 드문드문 세모파 선율(가브릴의 죽음·에필로그) */
  event: {
    bpm: 66,
    div: 2,
    loop: true,
    tracks: [
      {
        inst: { wave: 'triangle', vol: 0.3, attack: 0.02, decay: 0.3, sustain: 0.6, release: 0.3, vib: 4.5, vibDepth: 0.008 },
        gate: 0.95,
        seq: `E5:6 D5 C5 | C5:4 A4:4 | D5:3 E5 F5:2 E5:2 | E5:6 -:2 |
              A4:3 B4 C5:2 E5:2 | F5:4 E5:2 D5:2 | D5:2 C5:2 B4:2 G#4:2 | A4:8`,
      },
      {
        inst: { ...BASS, vol: 0.26, sustain: 0.7, release: 0.3 },
        gate: 0.95,
        seq: 'A2:8 | F2:8 | D2:8 | E2:8 | A2:8 | F2:8 | G2:4 E2:4 | A2:8',
      },
      {
        inst: { wave: 'sine', vol: 0.07, attack: 0.3, decay: 0.2, sustain: 0.8, release: 0.5 },
        gate: 0.95,
        seq: 'C4:8 | C4:8 | A3:8 | G#3:8 | C4:8 | A3:8 | B3:4 G#3:4 | A3:8',
      },
    ],
  },

  /** 짧은 승리 징글(약 2초, 되풀이 없음) */
  victory: {
    bpm: 140,
    div: 4,
    loop: false,
    tracks: [
      {
        inst: { ...LEAD, vol: 0.13, sustain: 0.7, release: 0.3, vib: 8, vibDepth: 0.01 },
        seq: 'E5 G5 C6:2 G5 C6:2 D6:2 E6:2 D6 E6:6',
      },
      { inst: { ...PULSE, vol: 0.08, sustain: 0.7, release: 0.3 }, seq: 'C5 E5 G5:2 E5 G5:2 B5:2 C6:2 B5 C6:6' },
      { inst: { ...BASS, release: 0.3 }, seq: 'C3:3 G2:3 C3:2 G2:2 C3:8' },
      { drums: 0.5, seq: 'k:2 s:2 k:2 s:2 k s s s k:6' },
    ],
  },
};
