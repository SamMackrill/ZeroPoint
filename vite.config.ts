import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { devPort } from './scripts/dev-port.mjs';
// Two pages: the laboratory (index.html) and the book companion (book/index.html, src/book).
export default defineConfig({ plugins: [react()], base: './', build: { chunkSizeWarningLimit: 700, rollupOptions: { input: { index: 'index.html', book: 'book/index.html' } } }, server: { host: '127.0.0.1', port: devPort(), strictPort: true }, test: { include: ['tests/**/*.test.{ts,tsx}'], isolate: false, setupFiles: ['tests/ui/setup.ts'] } });
