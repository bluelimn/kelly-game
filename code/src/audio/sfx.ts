/** 효과음 — 키마다 Tone 몇 개를 겹치거나 이어 붙여 만든다. */
import { existingGraph, readyGraph } from './context';
import { getSoundSettings } from './settings';
import { playTone, type Tone, type Wave } from './synth';

export const SFX_KEYS = [
  'ui.tap', 'ui.back', 'ui.page', 'ui.coin', 'ui.buy', 'ui.error',
  'walk.step', 'map.alarm',
  'staff.hit', 'staff.strong', 'staff.crack',
  'blast.small', 'blast.mid', 'blast.big',
  'barrier', 'curse', 'backfire',
  'element.water', 'element.fire', 'element.wind', 'element.earth',
  'summon', 'bill.arrive', 'heal', 'buff', 'debuff', 'miss', 'break', 'ko', 'pacify', 'flee',
  'levelup', 'lucky', 'item', 'steal', 'gamble.dice',
] as const;
export type SfxKey = (typeof SFX_KEYS)[number];

export interface SfxOptions {
  /** 음높이 배율(1 = 그대로, 2 = 한 옥타브 위) */
  pitch?: number;
  /** 음량 배율(0..2) */
  volume?: number;
}

const MAX_VOICES = 12;
/** 같은 효과음이 이 간격(초)보다 촘촘하면 하나로 친다 */
const MIN_GAP = 0.025;

type Opt = Omit<Tone, 'wave' | 'freq'>;
const mk = (wave: Wave) => (freq: number, o: Opt = {}): Tone => ({ wave, freq, ...o });
const sq = mk('square');
const pu = mk('pulse');
const tri = mk('triangle');
const saw = mk('saw');
const sin = mk('sine');
const nz = mk('noise');

/** 「띠링」 — 낮은 음을 잠깐 누르고 4도 위로 뛴다 */
const coin = (at: number, f: number, vol = 0.22): Tone[] => [
  sq(f, { at, decay: 0.01, sustain: 1, len: 0.05, release: 0.01, vol }),
  sq(f * 4 / 3, { at: at + 0.055, decay: 0.28, vol }),
];
const buzz = (at: number): Tone[] => [
  sq(196, { at, decay: 0.01, sustain: 1, len: 0.09, release: 0.02, vol: 0.2 }),
  saw(201, { at, decay: 0.01, sustain: 1, len: 0.09, release: 0.02, vol: 0.12, cutoff: 1200 }),
];
const notes = (wave: Wave, freqs: number[], gap: number, o: Opt): Tone[] =>
  freqs.map((f, i) => mk(wave)(f, { ...o, at: (o.at ?? 0) + i * gap }));
const clicks = (times: number[], freqs: number[], vol: number): Tone[] =>
  times.map((at, i) => nz(freqs[i % freqs.length], { filter: 'bandpass', q: 5, at, decay: 0.018, vol }));

const SFX: Record<SfxKey, Tone[]> = {
  'ui.tap': [pu(1320, { to: 1500, decay: 0.035, vol: 0.22 })],
  'ui.back': [pu(880, { to: 520, decay: 0.08, vol: 0.22 })],
  'ui.page': [sq(784, { decay: 0.03, vol: 0.12 })],
  'ui.coin': coin(0, 988),
  'ui.buy': [
    nz(6000, { filter: 'highpass', decay: 0.03, vol: 0.25 }),
    ...notes('square', [1047, 1319, 1568], 0.05, { at: 0.03, decay: 0.05, vol: 0.16 }),
    sq(2093, { at: 0.18, decay: 0.3, vol: 0.18 }),
  ],
  'ui.error': [...buzz(0), ...buzz(0.13)],

  'walk.step': [nz(500, { to: 180, decay: 0.06, vol: 0.2 }), tri(110, { to: 70, decay: 0.04, vol: 0.16 })],
  'map.alarm': [
    saw(520, { to: 1400, decay: 0.01, sustain: 1, len: 0.06, release: 0.01, vol: 0.16 }),
    sq(1568, { at: 0.07, decay: 0.05, sustain: 0.7, len: 0.22, release: 0.12, vol: 0.2, vib: 14, vibDepth: 0.015 }),
    pu(1976, { at: 0.07, decay: 0.05, sustain: 0.7, len: 0.22, release: 0.12, vol: 0.12, duty: 0.125 }),
  ],

  'staff.hit': [
    tri(240, { to: 70, decay: 0.09, vol: 0.55 }),
    nz(1400, { to: 300, decay: 0.05, vol: 0.4 }),
    nz(900, { filter: 'bandpass', q: 4, decay: 0.025, vol: 0.35 }),
  ],
  'staff.strong': [
    tri(180, { to: 40, decay: 0.2, vol: 0.7, crush: 6 }),
    sq(110, { to: 50, decay: 0.12, vol: 0.18 }),
    nz(1000, { to: 120, decay: 0.18, vol: 0.55 }),
    nz(700, { filter: 'bandpass', q: 3, decay: 0.04, vol: 0.4 }),
  ],
  'staff.crack': [
    ...clicks([0, 0.035, 0.06, 0.1], [3200, 2600, 3600, 2200], 0.4),
    nz(4000, { filter: 'highpass', decay: 0.02, vol: 0.3 }),
    saw(420, { to: 140, decay: 0.15, vol: 0.1, cutoff: 1800 }),
  ],

  'blast.small': [nz(3000, { to: 300, decay: 0.28, vol: 0.5 }), sq(140, { to: 45, decay: 0.12, vol: 0.2 })],
  'blast.mid': [
    nz(2600, { to: 150, decay: 0.55, vol: 0.65 }),
    tri(100, { to: 32, decay: 0.4, vol: 0.6, crush: 8 }),
    nz(1800, { at: 0.06, to: 200, decay: 0.3, vol: 0.35, vib: 18, vibDepth: 0.3 }),
  ],
  'blast.big': [
    nz(5000, { filter: 'highpass', decay: 0.08, vol: 0.3 }),
    nz(3500, { to: 80, decay: 1.1, vol: 0.8, vib: 9, vibDepth: 0.25 }),
    saw(80, { to: 25, decay: 0.8, vol: 0.3, cutoff: 600 }),
    tri(60, { to: 28, decay: 1.0, vol: 0.7 }),
    nz(1500, { at: 0.12, to: 90, decay: 0.9, vol: 0.5 }),
  ],

  barrier: [
    tri(784, { to: 1568, slide: 0.18, decay: 0.25, vol: 0.22 }),
    ...notes('sine', [2093, 2637, 3136], 0.05, { at: 0.05, attack: 0.02, decay: 0.55, vol: 0.13, vib: 7, vibDepth: 0.008 }),
  ],
  curse: [
    saw(220, { to: 165, attack: 0.04, decay: 0.1, sustain: 0.8, len: 0.45, release: 0.15, vol: 0.16, vib: 6, vibDepth: 0.05, cutoff: 1400 }),
    saw(233, { to: 175, attack: 0.04, decay: 0.1, sustain: 0.8, len: 0.45, release: 0.15, vol: 0.16, vib: 5.3, vibDepth: 0.05, cutoff: 1400 }),
    sq(110, { to: 82, attack: 0.04, decay: 0.1, sustain: 0.8, len: 0.45, release: 0.15, vol: 0.08, vib: 4, vibDepth: 0.06 }),
  ],
  backfire: [
    tri(300, { to: 1000, decay: 0.01, sustain: 1, len: 0.1, release: 0.02, vol: 0.3 }),
    saw(520, { at: 0.11, to: 110, decay: 0.08, sustain: 0.7, len: 0.35, release: 0.1, vol: 0.15, vib: 9, vibDepth: 0.06, cutoff: 1600 }),
    saw(554, { at: 0.11, to: 117, decay: 0.08, sustain: 0.7, len: 0.35, release: 0.1, vol: 0.15, cutoff: 1600 }),
    nz(800, { at: 0.11, to: 200, decay: 0.2, vol: 0.3 }),
  ],

  'element.water': [
    ...[420, 560, 380, 700].map((f, i) => sin(f, { at: [0, 0.07, 0.13, 0.19][i], to: f * 2.6, decay: 0.07, vol: 0.3 })),
    nz(1400, { to: 600, attack: 0.03, decay: 0.35, vol: 0.16 }),
  ],
  'element.fire': [
    nz(400, { to: 3000, slide: 0.15, attack: 0.06, decay: 0.45, vol: 0.5, vib: 16, vibDepth: 0.35 }),
    saw(90, { to: 180, attack: 0.05, decay: 0.4, vol: 0.14, cutoff: 700 }),
    nz(5000, { filter: 'highpass', at: 0.1, decay: 0.25, vol: 0.12, vib: 23, vibDepth: 0.5 }),
  ],
  'element.wind': [
    nz(500, { filter: 'bandpass', q: 1.2, to: 2400, slide: 0.35, attack: 0.15, decay: 0.45, vol: 0.7, vib: 3, vibDepth: 0.2 }),
    nz(2000, { filter: 'bandpass', q: 2, at: 0.25, to: 700, attack: 0.1, decay: 0.4, vol: 0.45 }),
  ],
  'element.earth': [
    tri(90, { to: 38, decay: 0.5, vol: 0.75, crush: 4 }),
    nz(450, { to: 90, decay: 0.5, vol: 0.55, vib: 11, vibDepth: 0.3 }),
    ...clicks([0.09, 0.17, 0.24], [1400, 1100, 1700], 0.35),
  ],

  summon: [
    tri(160, { to: 55, decay: 0.09, vol: 0.6 }),
    nz(600, { decay: 0.06, vol: 0.45 }),
    sq(262, { at: 0.1, to: 1047, slide: 0.45, attack: 0.02, decay: 0.1, sustain: 0.7, len: 0.45, release: 0.1, vol: 0.12, vib: 8, vibDepth: 0.02 }),
    ...notes('triangle', [523, 659, 784, 1047], 0.07, { at: 0.25, decay: 0.2, vol: 0.25 }),
    sin(2093, { at: 0.5, attack: 0.02, decay: 0.5, vol: 0.12, vib: 6, vibDepth: 0.01 }),
  ],
  'bill.arrive': [
    nz(4500, { filter: 'highpass', decay: 0.012, vol: 0.25 }),
    sq(2400, { decay: 0.008, vol: 0.14 }),
    nz(2600, { filter: 'bandpass', q: 7, at: 0.075, decay: 0.015, vol: 0.35 }),
    sq(1500, { at: 0.075, decay: 0.01, vol: 0.15 }),
  ],
  heal: [
    ...notes('triangle', [523, 659, 784, 1047], 0.07, { decay: 0.35, vol: 0.28 }),
    sin(2093, { at: 0.2, attack: 0.03, decay: 0.5, vol: 0.1, vib: 9, vibDepth: 0.01 }),
  ],
  buff: [
    ...notes('pulse', [440, 554, 659], 0.05, { decay: 0.1, vol: 0.18 }),
    pu(880, { at: 0.15, decay: 0.25, vol: 0.2, vib: 10, vibDepth: 0.01 }),
  ],
  debuff: [
    ...notes('pulse', [659, 523, 440, 349], 0.06, { decay: 0.12, vol: 0.18 }),
    saw(660, { to: 165, decay: 0.35, vol: 0.07, vib: 10, vibDepth: 0.04, cutoff: 1200 }),
  ],
  miss: [nz(2200, { filter: 'bandpass', q: 1.2, to: 500, attack: 0.03, decay: 0.18, vol: 0.55 })],
  break: [
    nz(600, { to: 100, decay: 0.12, vol: 0.5 }),
    nz(3500, { filter: 'highpass', decay: 0.3, vol: 0.4 }),
    ...[2637, 3136, 2349, 3520, 2794].map((f, i) => mk(i % 2 ? 'sine' : 'square')(f, { at: 0.02 + i * 0.04, decay: 0.07, vol: 0.1 })),
  ],
  ko: [
    tri(130, { to: 40, decay: 0.35, vol: 0.75 }),
    nz(320, { to: 80, decay: 0.3, vol: 0.6 }),
    sq(330, { to: 82, decay: 0.3, vol: 0.1 }),
  ],
  pacify: [
    sin(1319, { attack: 0.01, decay: 0.8, vol: 0.28 }),
    sin(2638, { attack: 0.01, decay: 0.4, vol: 0.05 }),
    sin(1047, { at: 0.16, attack: 0.01, decay: 0.9, vol: 0.26 }),
    tri(523, { at: 0.16, decay: 0.6, vol: 0.1 }),
  ],
  flee: [
    ...[0, 1, 2, 3, 4, 5].map((i) => nz(1600 - i * 120, { filter: 'bandpass', q: 1.5, at: i * 0.045, decay: 0.025, vol: 0.5 })),
    sq(900, { to: 250, decay: 0.3, vol: 0.07 }),
  ],

  levelup: [
    ...notes('pulse', [523, 659, 784], 0.06, { decay: 0.06, vol: 0.18 }),
    sq(1047, { at: 0.18, decay: 0.1, sustain: 0.7, len: 0.35, release: 0.15, vol: 0.18, vib: 10, vibDepth: 0.015 }),
    pu(1319, { at: 0.18, decay: 0.1, sustain: 0.7, len: 0.35, release: 0.15, vol: 0.12, duty: 0.125 }),
    pu(1568, { at: 0.18, decay: 0.1, sustain: 0.7, len: 0.35, release: 0.15, vol: 0.1, duty: 0.125 }),
  ],
  lucky: [
    ...[988, 1047, 1175, 1319, 1175, 1319, 1480, 1568].flatMap((f, i) => coin(i * 0.055, f, 0.15)),
    sin(2637, { at: 0.5, attack: 0.02, decay: 0.6, vol: 0.12, vib: 8, vibDepth: 0.01 }),
  ],
  item: [
    nz(3000, { filter: 'bandpass', q: 2, decay: 0.06, vol: 0.15 }),
    sin(320, { to: 900, decay: 0.05, vol: 0.35 }),
    tri(520, { at: 0.07, to: 380, decay: 0.06, vol: 0.25 }),
    tri(470, { at: 0.13, to: 340, decay: 0.06, vol: 0.22 }),
  ],
  steal: [
    nz(800, { filter: 'bandpass', q: 3, to: 3200, decay: 0.08, vol: 0.2 }),
    sq(700, { at: 0.04, to: 1700, decay: 0.06, vol: 0.14 }),
    nz(5000, { filter: 'highpass', at: 0.1, decay: 0.015, vol: 0.14 }),
  ],
  'gamble.dice': [
    ...clicks([0, 0.035, 0.07, 0.12, 0.15, 0.2, 0.26, 0.33], [2000, 3100, 2500, 3400, 2200, 2900, 2600, 3200], 0.35),
    tri(420, { at: 0.4, decay: 0.04, vol: 0.3 }),
    nz(1200, { at: 0.4, decay: 0.03, vol: 0.25 }),
    tri(380, { at: 0.48, decay: 0.04, vol: 0.25 }),
  ],
};

/** 매번 똑같지 않게 음높이를 살짝 흔드는 정도 */
const JITTER: Partial<Record<SfxKey, number>> = {
  'walk.step': 0.1, 'staff.hit': 0.06, 'staff.strong': 0.04, 'blast.small': 0.05, miss: 0.1, ko: 0.04, 'ui.tap': 0.02,
};

interface Live {
  out: GainNode;
  srcs: AudioScheduledSourceNode[];
  end: number;
}

let live: Live[] = [];
const lastPlayed = new Map<SfxKey, number>();

function kill(v: Live, now: number): void {
  v.out.gain.setTargetAtTime(0, now, 0.008);
  for (const s of v.srcs) {
    try {
      s.stop(now + 0.04);
    } catch {
      // 이미 멈춘 소스
    }
  }
}

/** 효과음 한 번. 음소거거나 오디오가 아직 안 깨어났으면 아무것도 안 한다. 동시 12개를 넘으면 가장 오래된 것을 끊는다. */
export function playSfx(key: SfxKey, opts: SfxOptions = {}): void {
  const g = readyGraph();
  const tones = SFX[key];
  if (!g || !tones || getSoundSettings().muted) return;
  const { ctx } = g;
  const now = ctx.currentTime;
  if (now - (lastPlayed.get(key) ?? -1) < MIN_GAP) return;
  lastPlayed.set(key, now);

  live = live.filter((v) => v.end > now);
  while (live.length >= MAX_VOICES) kill(live.shift()!, now);

  const jitter = JITTER[key] ?? 0;
  const pitch = Math.min(4, Math.max(0.25, opts.pitch ?? 1)) * (1 + (Math.random() * 2 - 1) * jitter);
  const out = ctx.createGain();
  out.gain.value = Math.min(2, Math.max(0, opts.volume ?? 1));
  out.connect(g.sfx);

  const when = now + 0.005;
  const v: Live = { out, srcs: [], end: when };
  let last: AudioScheduledSourceNode | null = null;
  for (const t of tones) {
    const s = playTone(ctx, out, t, when, pitch);
    v.srcs.push(...s.srcs);
    if (s.end >= v.end && s.srcs.length) {
      v.end = s.end;
      last = s.srcs[0];
    }
  }
  last?.addEventListener('ended', () => out.disconnect(), { once: true });
  live.push(v);
}

/** 울리고 있는 효과음을 모두 끊는다. */
export function stopAllSfx(): void {
  const g = existingGraph();
  if (g) for (const v of live) kill(v, g.ctx.currentTime);
  live = [];
}
