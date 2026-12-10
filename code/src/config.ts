export const GAME_WIDTH = 480;
export const GAME_HEIGHT = 270;

export const VERSION = '시험판 v0.15';

/**
 * 시험용 기능(타이틀의 전투 시험·개발 확인, 동료 화면의 시험용 레벨업 등)을 보이는가.
 * 개발 서버(npm run dev)에서는 늘 보이고, 배포판에서는 주소 끝에 ?dev 를 붙였을 때만 보인다(태블릿 확인용).
 */
export const DEV_MODE: boolean =
  import.meta.env.DEV || (typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev'));

export const COLORS = {
  bg: '#0d0f1a',
  text: '#e8e6dc',
  silver: '#b8c0cc',
  dim: '#7a8196',
  accent: '#e8b95f',
  good: '#7ee08a',
  bad: '#ff7a6b',
  strong: '#ffe066',
  shadow: '#05060c',
  navy: 0x1f2a4a,
  navyLight: 0x3a4c80,
  silverHex: 0xb8c0cc,
  border: 0x3a4566,
  disabled: 0x161a26,
  partyChip: 0x24345e,
  enemyChip: 0x5a2430,
  accentHex: 0xe8b95f,
} as const;
