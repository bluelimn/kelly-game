import { defineConfig } from 'vitest/config';

// 전투 엔진처럼 화면과 무관한 규칙만 테스트한다(PWA 플러그인 없이 가볍게 돈다).
export default defineConfig({
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
