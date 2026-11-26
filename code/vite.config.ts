import { defineConfig } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';
import { fileURLToPath } from 'node:url';

// 게임 그림(img/)과 데이터(data/)는 code/ 바깥 프로젝트 폴더에 있으므로 개발 서버가 읽을 수 있게 허용한다.
const projectRoot = fileURLToPath(new URL('..', import.meta.url));

export default defineConfig({
  base: './',
  server: {
    fs: { allow: [projectRoot] },
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 2000,
  },
  plugins: [
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icons/favicon.png', 'icons/apple-touch-icon.png', 'licenses/*'],
      manifest: {
        name: '물리법사 켈리 — 때리는 편이 싸다',
        short_name: '물리법사 켈리',
        description: '대가가 없는 보상은 없다. 도트 턴제 RPG 시험판.',
        lang: 'ko',
        display: 'fullscreen',
        orientation: 'landscape',
        background_color: '#0d0f1a',
        theme_color: '#0d0f1a',
        start_url: './',
        scope: './',
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icons/icon-512-maskable.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,png,woff2,json,txt}'],
        maximumFileSizeToCacheInBytes: 8 * 1024 * 1024,
      },
    }),
  ],
});
