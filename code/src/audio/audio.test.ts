import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

function fakeStorage(init: Record<string, string> = {}): Storage {
  const m = new Map(Object.entries(init));
  return {
    get length() {
      return m.size;
    },
    clear: () => m.clear(),
    getItem: (k) => m.get(k) ?? null,
    key: (i) => [...m.keys()][i] ?? null,
    removeItem: (k) => void m.delete(k),
    setItem: (k, v) => void m.set(k, String(v)),
  };
}

async function load(store: Storage) {
  vi.resetModules();
  vi.stubGlobal('localStorage', store);
  return import('./index');
}

describe('소리 모듈(AudioContext 없는 node)', () => {
  let store: Storage;
  beforeEach(() => {
    store = fakeStorage();
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('오디오가 없어도 모든 호출이 조용히 지나간다', async () => {
    const a = await load(store);
    expect(() => {
      a.installAudioUnlock()();
      for (const k of a.SFX_KEYS) a.playSfx(k, { pitch: 1.5, volume: 0.5 });
      for (const k of a.BGM_KEYS) a.playBgm(k);
      a.playBgm(null);
      a.playJingle('victory');
      a.stopAll();
    }).not.toThrow();
    await expect(a.unlockAudio()).resolves.toBe(false);
    expect(a.isAudioReady()).toBe(false);
  });

  it('설정은 kelly-sound 에 저장되고 다시 불러온다', async () => {
    let a = await load(store);
    expect(a.getSoundSettings()).toEqual({ muted: false, bgm: 0.5, sfx: 0.7 });
    expect(a.toggleMuted()).toBe(true);
    a.setVolume('bgm', 0.2);
    a.setVolume('sfx', 5);
    a.setVolume('sfx', Number.NaN);
    expect(JSON.parse(store.getItem('kelly-sound')!)).toEqual({ muted: true, bgm: 0.2, sfx: 1 });

    a = await load(store);
    expect(a.getSoundSettings()).toEqual({ muted: true, bgm: 0.2, sfx: 1 });
    a.setMuted(false);
    expect(a.getSoundSettings().muted).toBe(false);

    a = await load(fakeStorage({ 'kelly-sound': '{broken' }));
    expect(a.getSoundSettings()).toEqual({ muted: false, bgm: 0.5, sfx: 0.7 });
  });
});

describe('악보', () => {
  it('모든 음표를 읽을 수 있고, 되풀이 곡은 8~16마디로 성부 길이가 맞물린다', async () => {
    const { SONGS, DRUMS, noteFreq, parseSeq } = await import('./music');
    for (const [key, song] of Object.entries(SONGS)) {
      const lens = song.tracks.map((t) => {
        const { events, steps } = parseSeq(t.seq);
        for (const e of events) {
          const ok = 'drums' in t ? e.token in DRUMS : noteFreq(e.token) > 0;
          expect(ok, `${key}: ${e.token}`).toBe(true);
        }
        return steps;
      });
      const longest = Math.max(...lens);
      if (!song.loop) continue;
      const bars = longest / (song.div * 4);
      expect(bars, key).toBeGreaterThanOrEqual(8);
      expect(bars, key).toBeLessThanOrEqual(16);
      for (const l of lens) expect(longest % l, `${key} 성부 길이 ${l}`).toBe(0);
    }
    expect(noteFreq('A4')).toBeCloseTo(440);
    expect(noteFreq('C4')).toBeCloseTo(261.63, 1);
  });
});
