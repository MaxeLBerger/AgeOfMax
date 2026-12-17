import { defineConfig } from 'vite';

const portIndex = process.argv.indexOf('--port');
const port = portIndex < 0 ? 5190 : Number(process.argv[portIndex + 1]);
if (!Number.isInteger(port) || port < 1024 || port > 65535) throw new Error('Invalid QA server port.');

// Concurrent QA and playtest servers must not rebuild the same dependency cache.
export default defineConfig({
  base: '/',
  cacheDir: '.cache/vite-qa/' + port,
  resolve: { preserveSymlinks: true },
  server: { host: '127.0.0.1', port, strictPort: true, open: false, hmr: false },
});
