import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import type { Plugin } from 'vite';
import { createReadStream } from 'node:fs';
import { devPort } from './scripts/dev-port.mjs';
import { labSource } from './scripts/vortex-lab.mjs';
// Two pages: the laboratory (index.html) and the book companion (book/index.html, src/book).
// The build copies the Vortex lab beside them. While developing, serve it from where it is made.
const types: Record<string, string> = { html: 'text/html; charset=utf-8', webp: 'image/webp' };
const vortexLab: Plugin = { name: 'vortex-lab', configureServer(server) {
  server.middlewares.use('/vortex-lab', (request, response, next) => {
    const name = (request.url ?? '/').split(/[?#]/)[0]!.slice(1) || 'index.html', type = types[name.split('.').pop()!];
    const source = type && /^\w[\w.-]*$/.test(name) ? labSource(name) : undefined;
    if (!source) return next();
    response.setHeader('Content-Type', type!); createReadStream(source).pipe(response);
  });
} };
export default defineConfig({ plugins: [react(), vortexLab], base: './', build: { chunkSizeWarningLimit: 700, rollupOptions: { input: { index: 'index.html', book: 'book/index.html' } } }, server: { host: '127.0.0.1', port: devPort(), strictPort: true }, test: { include: ['tests/**/*.test.{ts,tsx}'], isolate: false, setupFiles: ['tests/ui/setup.ts'] } });
