import { readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';

/** Execute the game's actual validator through CommonJS so Node QA needs no JSON import attributes. */
function loadRuntimeValidator(filename: string, exportName: string): (input: unknown) => any {
  const helper = resolve('src/game/' + filename);
  const helperRequire = createRequire(helper);
  const ts = helperRequire('typescript') as typeof import('typescript');
  const compiled = ts.transpileModule(readFileSync(helper, 'utf8'), {
    fileName: helper, reportDiagnostics: true,
    compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS, esModuleInterop: true },
  });
  if (compiled.diagnostics?.some(item => item.category === ts.DiagnosticCategory.Error)) {
    throw new Error('The runtime gait validator cannot transpile for browser QA.');
  }
  const loaded = { exports: {} as Record<string, (input: unknown) => any> };
  new Function('require', 'module', 'exports', compiled.outputText)(helperRequire, loaded, loaded.exports);
  const parseGaitMetadata = loaded.exports[exportName];
  if (typeof parseGaitMetadata !== 'function') throw new Error('The runtime gait validator export is missing.');
  return parseGaitMetadata;
}

/** Do not launch an incomplete art build into a misleading wall of browser failures. */
export default function checkAssets(): void {
  const units: Array<{ id: string }> = JSON.parse(readFileSync(resolve('data/units.json'), 'utf8'));
  const epochs: Array<{ id: string }> = JSON.parse(readFileSync(resolve('data/epochs.json'), 'utf8'));
  const required = [
    ...units.flatMap(unit => ['units/' + unit.id + '.png', 'units-enemy/' + unit.id + '.png']),
    ...epochs.flatMap(epoch => ['backgrounds/' + epoch.id + '.png', 'foregrounds/' + epoch.id + '.png', 'bases/' + epoch.id + '.png', 'bases-enemy/' + epoch.id + '.png',
      ...[1, 2, 3].map(tower => 'towers/' + epoch.id + '-' + tower + '.png')]),
    ...units.flatMap(unit => ['reactions/' + unit.id + '.png', 'reactions-enemy/' + unit.id + '.png']),
    'weapon-sockets.json', 'gait-metadata.json', 'reaction-metadata.json',
  ];
  const missing = required.filter(file => {
    try { return statSync(resolve('public/assets/reborn', file)).size < 100; }
    catch { return true; }
  });
  if (missing.length) throw new Error('Blender assets are incomplete (' + missing.length + '/' + required.length
    + '). Finish the render/export before browser QA.\n' + missing.join('\n'));
  // Validate actual PNG headers and complete trailers independently of the art manifest.
  for (const file of required.filter(file => file.endsWith('.png'))) {
    const png = readFileSync(resolve('public/assets/reborn', file));
    const expected = file.startsWith('units') ? [4096, 256] : file.startsWith('reactions') ? [3072, 256] : file.startsWith('backgrounds') ? [1600, 900] : file.startsWith('foregrounds') ? [3240, 800] : file.startsWith('bases') ? [512, 512] : [256, 256];
    if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a'
      || png.readUInt32BE(16) !== expected[0] || png.readUInt32BE(20) !== expected[1]
      || png.subarray(-12, -4).toString('hex') !== '0000000049454e44') {
      throw new Error(file + ' must be a complete ' + expected.join('×') + ' PNG.');
    }
  }
  loadRuntimeValidator('unitAnimation.ts', 'parseGaitMetadata')(JSON.parse(readFileSync(resolve('public/assets/reborn/gait-metadata.json'), 'utf8')));
  const reactions = loadRuntimeValidator('unitReactionLayout.ts', 'parseReactionMetadata')(JSON.parse(readFileSync(resolve('public/assets/reborn/reaction-metadata.json'), 'utf8')));
  const encoding = JSON.parse(readFileSync(resolve('public/assets/reborn/runtime-images.json'), 'utf8'));
  const sha = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex');
  if (!encoding.passed || encoding.encoding !== 'webp-lossless-exact') throw new Error('Runtime image verification is missing.');
  for (const file of required.filter(file => file.endsWith('.png'))) {
    const png = readFileSync(resolve('public/assets/reborn', file)), proof = encoding.images[file];
    const output = file.replace(/\.png$/, '.webp');
    if (!proof || proof.file !== output || proof.sourceSha256 !== sha(png) || !proof.rgbaIdentical
      || proof.width !== png.readUInt32BE(16) || proof.height !== png.readUInt32BE(20)) throw new Error('Stale runtime image: ' + file);
    const webp = readFileSync(resolve('public/assets/reborn', output));
    if (sha(webp) !== proof.sha256 || webp.subarray(0,4).toString() !== 'RIFF' || webp.subarray(8,12).toString() !== 'WEBP') throw new Error('Corrupt runtime image: ' + output);
    if (file.startsWith('reactions')) {
      const id = file.split('/')[1].replace(/\.png$/, ''), side = file.startsWith('reactions-enemy/') ? 'enemy' : 'player';
      if (reactions.units[id][side].sha256 !== sha(png)) throw new Error('Reaction manifest mismatch: ' + file);
    }
  }
  const sockets = JSON.parse(readFileSync(resolve('public/assets/reborn/weapon-sockets.json'), 'utf8')) as Record<string, number[][]>;
  for (const { id } of units) {
    if (!Array.isArray(sockets[id]) || sockets[id].length !== 16
      || sockets[id].some(point => !Array.isArray(point) || point.length !== 2 || point.some(value => !Number.isFinite(value)))) {
      throw new Error('weapon-sockets.json must contain sixteen finite [x, y] points for ' + id + '.');
    }
    if (readFileSync(resolve('public/assets/reborn/units', id + '.png'))
      .equals(readFileSync(resolve('public/assets/reborn/units-enemy', id + '.png')))) {
      throw new Error(id + ' needs a distinct enemy material render.');
    }
  }
}
