import { defineConfig, type Plugin } from 'vite';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { parseReactionMetadata, REACTION_LAYOUT } from './src/game/unitReactionLayout';
import { parseGaitMetadata, UNIT_ANIMATION_LAYOUT } from './src/game/unitAnimation';

/** Ship only files consumed by BootScene; Blender sources and intermediate frames stay local. */
function runtimeArt(): Plugin {
  return {
    name: 'age-of-max-runtime-art',
    apply: 'build',
    generateBundle() {
      const units = JSON.parse(readFileSync(resolve('data/units.json'), 'utf8')) as Array<{ id: string }>;
      const epochs = JSON.parse(readFileSync(resolve('data/epochs.json'), 'utf8')) as Array<{ id: string }>;
      const files = [
        ...units.flatMap(unit => ['units/' + unit.id + '.png', 'units-enemy/' + unit.id + '.png']),
        ...epochs.flatMap(epoch => ['backgrounds/' + epoch.id + '.png', 'foregrounds/' + epoch.id + '.png', 'bases/' + epoch.id + '.png', 'bases-enemy/' + epoch.id + '.png',
          ...[1, 2, 3].map(tower => 'towers/' + epoch.id + '-' + tower + '.png')]),
        ...units.flatMap(unit => ['reactions/' + unit.id + '.png', 'reactions-enemy/' + unit.id + '.png']),
        'weapon-sockets.json', 'gait-metadata.json', 'reaction-metadata.json',
      ];
      const encoded = JSON.parse(readFileSync(resolve('public/assets/reborn/runtime-images.json'), 'utf8')) as {
        passed: boolean; encoding: string; images: Record<string, { file: string; sourceSha256: string; sha256: string; width: number; height: number; rgbaIdentical: boolean }>
      };
      if (!encoded.passed || encoded.encoding !== 'webp-lossless-exact') throw new Error('Run tools/blender/encode_runtime_images.py before building.');
      const reactions = parseReactionMetadata(JSON.parse(readFileSync(resolve('public/assets/reborn/reaction-metadata.json'), 'utf8')));
      const sha = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex');
      for (const file of files) {
        const path = resolve('public/assets/reborn', file);
        let source: Buffer;
        try { source = readFileSync(path); }
        catch { throw new Error('The Blender export is incomplete: ' + path); }
        if (source.length < 100) throw new Error('The Blender export is empty: ' + path);
        if (file.startsWith('reactions')) {
          const id = file.split('/')[1].replace(/\.png$/, '');
          const side = file.startsWith('reactions-enemy/') ? 'enemy' : 'player';
          if (reactions.units[id][side].sha256 !== sha(source)) throw new Error('Reaction export does not match its source manifest: ' + file);
        }
        if (file === 'gait-metadata.json') parseGaitMetadata(JSON.parse(source.toString('utf8')));
        if (file.endsWith('.png')) {
          const expected = file.startsWith('units') ? [256 * UNIT_ANIMATION_LAYOUT.frameCount, 256]
            : file.startsWith('reactions') ? [REACTION_LAYOUT.frameWidth * REACTION_LAYOUT.frameCount, REACTION_LAYOUT.frameHeight]
            : file.startsWith('backgrounds') ? [1600, 900] : file.startsWith('foregrounds') ? [3240, 800] : file.startsWith('bases') ? [512, 512] : [256, 256];
          if (source.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a'
            || source.readUInt32BE(16) !== expected[0] || source.readUInt32BE(20) !== expected[1]
            || source.subarray(-12, -4).toString('hex') !== '0000000049454e44')
            throw new Error('The Blender export has an incompatible image contract: ' + path);
        }
        if (file.endsWith('.png')) {
          const proof = encoded.images[file];
          const webpFile = file.replace(/\.png$/, '.webp');
          if (!proof || proof.file !== webpFile || proof.sourceSha256 !== sha(source) || !proof.rgbaIdentical
            || proof.width !== source.readUInt32BE(16) || proof.height !== source.readUInt32BE(20))
            throw new Error('Production image is stale: ' + file + '. Run tools/blender/encode_runtime_images.py.');
          const webp = readFileSync(resolve('public/assets/reborn', webpFile));
          if (sha(webp) !== proof.sha256 || webp.subarray(0, 4).toString() !== 'RIFF' || webp.subarray(8, 12).toString() !== 'WEBP')
            throw new Error('Production image is corrupt: ' + webpFile);
          this.emitFile({ type: 'asset', fileName: 'assets/reborn/' + webpFile, source: webp });
        } else {
          this.emitFile({ type: 'asset', fileName: 'assets/reborn/' + file, source });
        }
      }
    },
  };
}

export default defineConfig(({ command, mode }) => ({
  // Default keeps the GitHub Pages path. Set VITE_BASE=/ for a root-hosted origin (for example ageofmax.nogames32.com).
  base: process.env.VITE_BASE ?? (mode === 'production' ? '/AgeOfMax/' : '/'),
  // Dev still serves live exports. Production explicitly emits its complete runtime contract.
  publicDir: command === 'build' ? false : 'public',
  plugins: [runtimeArt()],
  resolve: { preserveSymlinks: true },
  server: { port: 5173, open: true },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    rollupOptions: { output: { manualChunks: { phaser: ['phaser'] } } },
    sourcemap: mode !== 'production',
  },
}));
