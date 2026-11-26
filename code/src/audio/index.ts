/**
 * 소리 모듈 — 음원 파일 없이 Web Audio 로 효과음·배경음악을 그 자리에서 합성한다(설계서 13.3).
 *
 * 쓰는 법
 *  1. main.ts 에서 한 번: installAudioUnlock()
 *     태블릿 브라우저는 첫 터치 전에는 소리를 막는다. 첫 탭/키 입력 때 오디오를 깨우고, 앱이 가려지면 멈춘다.
 *     (타이틀 「시작」 탭 처리 안에서 unlockAudio() 를 직접 불러도 된다.)
 *  2. 장면 create() 에서 playBgm('town')
 *     같은 곡이면 끊김 없이 이어지고, 다른 곡이면 0.6초 크로스페이드, playBgm(null) 은 페이드아웃.
 *     오디오가 깨기 전에 불러도 곡을 기억했다가 깨는 순간 튼다.
 *  3. 효과음: playSfx('staff.hit'), playSfx('ui.coin', { pitch: 1.2, volume: 0.5 })
 *     막 불러도 된다(동시 12개 제한, 같은 소리 25ms 안 중복은 무시). 음소거·잠김 상태면 아무것도 안 한다.
 *  4. 전투 승리: playJingle('victory') — 배경음악을 내리고 징글만 울린다. 그 뒤 playBgm 한 곡은 징글이 끝나고 시작된다.
 *  5. 설정: getSoundSettings() / setMuted(b) / toggleMuted() / setVolume('bgm' | 'sfx', 0..1)
 *     localStorage 'kelly-sound' 에 저장된다. 음소거는 배경음악을 0으로 내릴 뿐 멈추지 않으므로 풀면 바로 다시 들린다.
 *  6. stopAll(): 모든 소리를 멈춘다.
 *
 * 키 목록: SFX_KEYS(효과음), BGM_KEYS(되풀이 곡), JINGLE_KEYS(한 번 울리는 곡).
 * AudioContext 가 없는 환경(테스트·node·아주 낡은 브라우저)에서는 모든 함수가 조용히 아무것도 하지 않는다.
 */
import { stopAllMusic } from './bgm';
import { stopAllSfx } from './sfx';

export { installAudioUnlock, isAudioReady, unlockAudio } from './context';
export { getSoundSettings, onSoundSettingsChange, setMuted, setVolume, toggleMuted } from './settings';
export type { SoundSettings, VolumeKind } from './settings';
export { playSfx, SFX_KEYS } from './sfx';
export type { SfxKey, SfxOptions } from './sfx';
export { currentBgm, playBgm, playJingle } from './bgm';
export { BGM_KEYS, JINGLE_KEYS } from './music';
export type { BgmKey, JingleKey } from './music';

/** 배경음악·징글·효과음을 모두 멈춘다(배경음악 기억도 지운다). */
export function stopAll(): void {
  stopAllMusic();
  stopAllSfx();
}
