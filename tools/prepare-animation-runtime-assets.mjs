/**
 * Assemble the complete, approved animation runtime in its isolated source stage.
 * Run after stage-animation-runtime.mjs and the regular 640-frame Blender export.
 * No root public/, canonical Blender source, dist/, or staged source/test is changed.
 */
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { inflateSync } from 'node:zlib';
import { isDeepStrictEqual } from 'node:util';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const base = path.join(root, 'art/blender/candidates/animation-v3');
const stage = path.join(base, 'runtime-stage');
const reexport = path.join(base, 'complete-reexport');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const forward = value => value.replaceAll('\\', '/');
const relative = value => forward(path.relative(root, value));
const invariant = (condition, message) => { if (!condition) throw new Error('ANIMATION_RUNTIME_NOT_READY: ' + message); };
const inside = (parent, target) => target === parent || target.startsWith(parent + path.sep);
const same = (first, second, message) => invariant(isDeepStrictEqual(first, second), message);
const inputHashes = new Map();

function beneath(parent, name) {
  invariant(typeof name === 'string' && name.length > 0, 'An empty path is not allowed.');
  const resolved = path.resolve(parent, name);
  invariant(inside(parent, resolved) && resolved !== parent, 'Path escapes its expected directory: ' + name);
  return resolved;
}
async function noLinks(target) {
  invariant(inside(root, target), 'A path escapes the repository: ' + target);
  let cursor = target;
  while (cursor !== path.dirname(root)) {
    try { invariant(!(await fs.lstat(cursor)).isSymbolicLink(), 'A symbolic link is not an allowed input/output: ' + cursor); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    if (cursor === root) break;
    cursor = path.dirname(cursor);
  }
}
async function read(target) {
  await noLinks(target);
  const content = await fs.readFile(target);
  const digest = sha(content);
  invariant(!inputHashes.has(target) || inputHashes.get(target) === digest, 'Input changed while preparing: ' + relative(target));
  inputHashes.set(target, digest);
  return content;
}
async function json(target) { return JSON.parse((await read(target)).toString('utf8').replace(/^\uFEFF/, '')); }
async function filesUnder(directory) {
  await noLinks(directory);
  const result = [];
  for (const entry of await fs.readdir(directory, { withFileTypes: true })) {
    const target = path.join(directory, entry.name);
    invariant(!entry.isSymbolicLink(), 'Symbolic link in source/asset tree: ' + target);
    if (entry.isDirectory()) result.push(...await filesUnder(target));
    else { invariant(entry.isFile(), 'Unexpected file kind: ' + target); result.push(target); }
  }
  return result.sort();
}
function keys(value, expected, label) {
  invariant(value && typeof value === 'object' && !Array.isArray(value), label + ' must be an object.');
  same(Object.keys(value).sort(), [...expected].sort(), label + ' has missing or extra entries.');
}
function hashValue(value, label) {
  invariant(typeof value === 'string' && /^[a-f0-9]{64}$/.test(value), label + ' is not a SHA-256 digest.');
  return value;
}
async function expectedHash(target, expected) {
  invariant(sha(await read(target, false)) === hashValue(expected, relative(target)), 'Hash mismatch: ' + relative(target));
}
function normalizedEntries(object, label) {
  invariant(object && typeof object === 'object' && !Array.isArray(object), label + ' must be an object.');
  const entries = new Map();
  for (const [name, value] of Object.entries(object)) {
    invariant(path.isAbsolute(name), label + ' requires absolute recorded paths.');
    const target = path.resolve(name);
    invariant(inside(root, target) && !entries.has(target), label + ' contains an outside or duplicated path.');
    entries.set(target, value);
  }
  return entries;
}

// PNG structure, chunk CRCs and complete zlib stream are checked before copying.
const crcTable = Array.from({ length: 256 }, (_, index) => {
  let value = index;
  for (let bit = 0; bit < 8; bit++) value = (value >>> 1) ^ ((value & 1) ? 0xedb88320 : 0);
  return value >>> 0;
});
function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
  return (crc ^ 0xffffffff) >>> 0;
}
export function validatePng(bytes, width, height, label, requireAlpha = false) {
  invariant(bytes.length >= 45 && bytes.subarray(0, 8).toString('hex') === '89504e470d0a1a0a', label + ': invalid PNG signature.');
  let offset = 8, header, ended = false;
  const compressed = [];
  while (offset < bytes.length) {
    invariant(offset + 12 <= bytes.length, label + ': truncated PNG chunk.');
    const size = bytes.readUInt32BE(offset), end = offset + size + 12;
    invariant(end <= bytes.length, label + ': truncated PNG payload.');
    const type = bytes.toString('ascii', offset + 4, offset + 8);
    invariant(crc32(bytes.subarray(offset + 4, end - 4)) === bytes.readUInt32BE(end - 4), label + ': bad ' + type + ' CRC.');
    if (offset === 8) invariant(type === 'IHDR', label + ': IHDR must be first.');
    if (type === 'IHDR') {
      invariant(!header && size === 13, label + ': malformed IHDR.');
      header = bytes.subarray(offset + 8, end - 4);
      invariant(header.readUInt32BE(0) === width && header.readUInt32BE(4) === height, label + ': unexpected dimensions.');
      invariant(header[8] === 8 && [2, 6].includes(header[9]) && header[10] === 0 && header[11] === 0 && header[12] === 0,
        label + ': expected an 8-bit, noninterlaced RGB/RGBA render.');
      if (requireAlpha) invariant(header[9] === 6, label + ': unit sheets require RGBA.');
    } else if (type === 'IDAT') compressed.push(bytes.subarray(offset + 8, end - 4));
    else if (type === 'IEND') { invariant(size === 0 && end === bytes.length, label + ': invalid PNG end.'); ended = true; }
    offset = end;
  }
  invariant(header && ended && compressed.length > 0, label + ': incomplete PNG.');
  const stride = width * (header[9] === 6 ? 4 : 3) + 1;
  const pixels = inflateSync(Buffer.concat(compressed), { maxOutputLength: stride * height });
  invariant(pixels.length === stride * height, label + ': incomplete decoded pixel data.');
  for (let row = 0; row < height; row++) invariant(pixels[row * stride] <= 4, label + ': invalid row filter.');
}
function validateSockets(value, ids, label) {
  keys(value, ids, label);
  for (const id of ids) invariant(Array.isArray(value[id]) && value[id].length === 16 && value[id].every(point =>
    Array.isArray(point) && point.length === 2 && point.every(n => typeof n === 'number' && Number.isFinite(n) && n >= 0 && n <= 256)),
  label + ': expected sixteen physical [x,y] samples for ' + id);
}
function shellPath(value) {
  invariant(!/["`$%!&|<>;\r\n]/.test(value), 'Executable/config path contains unsupported shell characters.');
  return '"' + forward(value) + '"';
}
async function verifyInputsUnchanged() {
  for (const [target, digest] of inputHashes) {
    await noLinks(target);
    invariant(sha(await fs.readFile(target)) === digest, 'Input changed before/during isolated assembly: ' + relative(target));
  }
}

export async function prepare({ checkOnly = false } = {}) {
  await noLinks(stage);
  const definitions = await json(path.join(root, 'data/units.json'));
  const epochs = await json(path.join(root, 'data/epochs.json'));
  const ids = definitions.map(unit => unit.id), epochIds = epochs.map(epoch => epoch.id);
  invariant(ids.length === 20 && new Set(ids).size === 20 && ids.every(id => /^[a-z0-9-]+$/.test(id)), 'Expected twenty unique unit IDs.');
  invariant(epochIds.length === 5 && new Set(epochIds).size === 5 && epochIds.every(id => /^[a-z0-9-]+$/.test(id)), 'Expected five unique epochs.');
  const approval = await json(path.join(base, 'accepted-families.json'));
  invariant(Array.isArray(approval.families), 'Missing family approval list.');
  const approvedIds = approval.families.flatMap(family => family.units ?? []);
  invariant(approval.approvedUnits === 20 && approval.requiredUnits === 20 && approval.requiredSheets === 40
    && approvedIds.length === 20 && new Set(approvedIds).size === 20 && ids.every(id => approvedIds.includes(id)),
  'All twenty approved unit types are required; missing: ' + ids.filter(id => !approvedIds.includes(id)).join(', '));

  const codeManifest = await json(path.join(stage, 'manifest.json'));
  invariant(codeManifest.status === 'prepared_only_not_applied' && Array.isArray(codeManifest.changed) && codeManifest.changed.length >= 13,
    'Missing complete staged code manifest. Run stage-animation-runtime.mjs first.');
  invariant(path.resolve(codeManifest.stage) === stage, 'Code manifest points at a different stage.');
  const changes = new Map();
  for (const entry of codeManifest.changed) {
    invariant(!changes.has(entry.file), 'Duplicate staged change: ' + entry.file);
    const original = beneath(root, entry.file), target = beneath(stage, entry.file);
    await expectedHash(original, entry.beforeSha256);
    await expectedHash(target, entry.stagedSha256);
    changes.set(entry.file, entry);
  }
  for (const essential of ['src/scenes/BootScene.ts', 'src/scenes/BattleScene.ts', 'vite.config.ts', 'e2e/check-assets.ts'])
    invariant(changes.has(essential), 'Missing staged contract change: ' + essential);
  const stagedTrees = {};
  // Detect old unmodified copies too, while preserving extra local stage tests.
  for (const directory of ['src', 'data', 'e2e']) {
    for (const original of await filesUnder(path.join(root, directory))) {
      const name = relative(original), target = beneath(stage, name);
      const expected = changes.get(name)?.stagedSha256 ?? sha(await read(original, false));
      await expectedHash(target, expected);
    }
    for (const target of await filesUnder(path.join(stage, directory))) {
      await read(target, false); stagedTrees[forward(path.relative(stage, target))] = inputHashes.get(target);
    }
  }
  const stagedTest = path.join(stage, 'e2e/unit-animation.spec.ts');
  invariant(stagedTrees['e2e/unit-animation.spec.ts'], 'Missing prepared local animation browser tests.');
  await read(path.join(stage, 'tsconfig.json'));

  // Execute only the trusted, hash-checked local pure TypeScript validator.
  const helper = path.join(stage, 'src/game/unitAnimation.ts');
  const helperRequire = createRequire(helper);
  const ts = helperRequire('typescript');
  const compiled = ts.transpileModule((await read(helper)).toString('utf8'), {
    fileName: helper, reportDiagnostics: true,
    compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS, esModuleInterop: true },
  });
  invariant(!compiled.diagnostics?.some(item => item.category === ts.DiagnosticCategory.Error), 'The staged gait validator cannot transpile.');
  const module = { exports: {} };
  new Function('require', 'module', 'exports', compiled.outputText)(helperRequire, module, module.exports);
  const { parseGaitMetadata, UNIT_ANIMATION_LAYOUT: layout } = module.exports;
  invariant(typeof parseGaitMetadata === 'function' && layout.frameCount === 16 && layout.contactFrame === 12 && layout.contactDelayMs === 160,
    'The staged TypeScript animation contract is incompatible.');

  const preflight = await json(path.join(reexport, 'preflight.json'));
  const render = await json(path.join(reexport, 'render-validation.json'));
  invariant(preflight.passed === true && preflight.unitTypes === 20 && preflight.teamSources === 40 && preflight.socketsPerType === 16
    && preflight.sourceAndPublicUnchanged === true, 'The complete source preflight has not passed.');
  invariant(render.passed === true && render.renderedFrames === 640 && render.teamSheets === 40 && render.gaitUnits === 20
    && render.socketUnits === 20 && render.sourceAndPublicUnchanged === true && Number.isInteger(render.samples) && render.samples >= 48,
  'A complete regular 640-frame reexport with at least48samples is required.');
  const pixelReportPath = path.join(reexport, 'pixel-validation.json');
  const pixels = await json(pixelReportPath);
  invariant(pixels.version === 1 && pixels.passed === true && pixels.teamSheets === 40 && pixels.framesCompared === 640
    && pixels.watchedInputsUnchanged === true && Array.isArray(pixels.errors) && pixels.errors.length === 0,
    'A complete independent40sheet/640frame pixel comparison must pass.');
  same(pixels.thresholds, {rgbMaxDelta:1,alphaMaxDelta:0,clipAlphaThreshold:12,edgeMarginPixels:2}, 'Pixel comparison thresholds must require exact alpha, RGB delta at most1, visible alpha above12, and a2pixel margin.');
  invariant(path.resolve(pixels.renderReport.file) === path.join(reexport, 'render-validation.json')
    && pixels.renderReport.sha256 === inputHashes.get(path.join(reexport, 'render-validation.json')),
    'Pixel comparison refers to a different regular render report.');
  invariant(path.resolve(pixels.approval.file) === path.join(base, 'accepted-families.json')
    && pixels.approval.sha256 === inputHashes.get(path.join(base, 'accepted-families.json')),
    'Pixel comparison refers to a different family approval list.');
  const exportedFiles = normalizedEntries(render.files, 'Regular export files');
  const watches = [normalizedEntries(preflight.watchedHashes, 'Preflight source hashes'), normalizedEntries(render.watchedHashes, 'Render source hashes')];
  invariant(exportedFiles.size === 40, 'The regular render report must contain exactly40sheets.');
  const keys40 = ids.flatMap(id => [id, id + '-enemy']);
  keys(preflight.references, keys40, 'Preflight references'); keys(render.references, keys40, 'Render references');
  keys(pixels.sheets, keys40, 'Pixel comparison sheets');
  const gaits = parseGaitMetadata(await json(path.join(reexport, 'exports/gait-metadata.json')));
  same(gaits, parseGaitMetadata(preflight.gaitMetadata), 'Exported and preflight gait metadata differ.');
  const sockets = await json(path.join(reexport, 'exports/weapon-sockets.json'));
  validateSockets(sockets, ids, 'Exported weapon sockets');
  const approvedSources = {}, familyGaits = {}, referenceSheets = {};
  const assets = new Map();
  async function asset(name, original, width, height, alpha = false) {
    const content = await read(original);
    if (width) validatePng(content, width, height, name, alpha);
    invariant(!assets.has(name), 'Duplicate runtime asset: ' + name);
    assets.set(name, { content, source: relative(original), sha256: sha(content), bytes: content.length });
  }
  for (const family of approval.families) {
    invariant(typeof family.name === 'string' && /^[a-z0-9-]+$/.test(family.name), 'Unsafe family directory name.');
    const directory = beneath(base, family.name);
    const partial = await json(path.join(directory, 'gait-metadata.partial.json'));
    keys(partial, family.units, 'Family gait metadata: ' + family.name);
    const familySockets = await json(path.join(directory, 'weapon-sockets.json'));
    validateSockets(familySockets, family.units, 'Family sockets: ' + family.name);
    const sourceNames = family.units.flatMap(id => ['', '-enemy'].map(suffix => relative(path.join(directory, id + suffix, 'unit-' + id + suffix + '.blend'))));
    keys(family.sources, sourceNames, 'Approved family sources: ' + family.name);
    for (const id of family.units) {
      familyGaits[id] = partial[id];
      for (let frame = 0; frame < 16; frame++) for (let axis = 0; axis < 2; axis++)
        invariant(Math.abs(familySockets[id][frame][axis] - sockets[id][frame][axis]) <= 0.001001, 'Regular marker differs from approved family: ' + id);
      for (const suffix of ['', '-enemy']) {
        const key = id + suffix;
        const original = path.join(directory, key, 'unit-' + key + '.blend');
        const copiedSource = path.join(reexport, 'sources', 'unit-' + key + '.blend');
        const digest = hashValue(family.sources[relative(original)], key);
        await expectedHash(original, digest); await expectedHash(copiedSource, digest);
        for (const watched of watches) invariant(watched.get(original) === digest && watched.get(copiedSource) === digest, 'Missing approved source provenance: ' + key);
        approvedSources[key] = { original: relative(original), reexportCopy: relative(copiedSource), sha256: digest };
        const reference = path.join(directory, key, key + '-16.png');
        const referenceBytes = await read(reference);
        validatePng(referenceBytes, 4096, 256, 'Approved ' + key, true);
        for (const report of [preflight, render]) {
          invariant(path.resolve(report.references[key].file) === reference && report.references[key].sha256 === sha(referenceBytes), 'Changed reviewed reference sheet: ' + key);
        }
        referenceSheets[key] = { file: relative(reference), sha256: sha(referenceBytes) };
        const name = 'units' + suffix + '/' + id + '.png';
        const exported = path.join(reexport, 'exports', name);
        const record = exportedFiles.get(exported);
        invariant(record && record.sha256 && Number.isInteger(record.bytes), 'Missing regular sheet record: ' + key);
        await asset(name, exported, 4096, 256, true);
        invariant(assets.get(name).sha256 === record.sha256 && assets.get(name).bytes === record.bytes, 'Regular sheet does not match its render report: ' + key);
        const compared = pixels.sheets[key];
        invariant(compared.passed === true && compared.alphaIdentical === true && typeof compared.rgbMaxDelta === 'number'
          && Number.isFinite(compared.rgbMaxDelta) && compared.rgbMaxDelta >= 0 && compared.rgbMaxDelta <= 1
          && compared.distinctWalkFrames === 8 && compared.distinctAttackFrames === 8
          && compared.referenceDistinctWalkFrames === 8 && compared.referenceDistinctAttackFrames === 8
          && Array.isArray(compared.frames) && compared.frames.length === 16
          && Array.isArray(compared.errors) && compared.errors.length === 0, 'Incomplete or failed sheet pixel comparison: ' + key);
        same(compared.dimensions, [4096,256], 'Wrong compared sheet dimensions: ' + key);
        same(compared.referenceDimensions, [4096,256], 'Wrong compared reference dimensions: ' + key);
        for (const [fileField, hashField, expectedPath, expectedDigest] of [
          ['file','sha256',exported,record.sha256], ['referenceFile','referenceSha256',reference,sha(referenceBytes)],
          ['sourceFile','sourceSha256',original,digest], ['copiedSourceFile','copiedSourceSha256',copiedSource,digest],
        ]) invariant(path.resolve(compared[fileField]) === expectedPath && compared[hashField] === expectedDigest,
          'Pixel comparison provenance differs for ' + key + ': ' + fileField);

      }
      invariant(assets.get('units/' + id + '.png').sha256 !== assets.get('units-enemy/' + id + '.png').sha256, 'Identical faction sheets: ' + id);
    }
  }
  same(gaits, parseGaitMetadata({ ...preflight.gaitMetadata, units: familyGaits }), 'Approved family gait data differ from the regular export.');
  // Re-check every protected file recorded by Blender, not merely report booleans.
  for (const watched of watches) for (const [target, digest] of watched) await expectedHash(target, digest);
  for (const epoch of epochIds) {
    await asset('backgrounds/' + epoch + '.png', path.join(root, 'public/assets/reborn/backgrounds', epoch + '.png'), 1600, 900);
    for (const folder of ['bases', 'bases-enemy']) await asset(folder + '/' + epoch + '.png', path.join(root, 'public/assets/reborn', folder, epoch + '.png'), 512, 512);
    for (let tower = 1; tower <= 3; tower++) await asset('towers/' + epoch + '-' + tower + '.png', path.join(root, 'public/assets/reborn/towers', epoch + '-' + tower + '.png'), 256, 256);
  }
  for (const name of ['gait-metadata.json', 'weapon-sockets.json']) await asset(name, path.join(reexport, 'exports', name));
  invariant(assets.size === 72, 'Expected exactly72runtimeassets.');
  const protectedProduction = {};
  for (const directory of ['public/assets/reborn', 'dist']) {
    try {
      for (const target of await filesUnder(path.join(root, directory))) {
        await read(target, false); protectedProduction[relative(target)] = inputHashes.get(target);
      }
    } catch (error) { if (!(directory === 'dist' && error.code === 'ENOENT')) throw error; }
  }
  for (const target of (await fs.readdir(path.join(root, 'art/blender'))).filter(name => name.endsWith('.blend'))) {
    const source = path.join(root, 'art/blender', target); await read(source, false); protectedProduction[relative(source)] = inputHashes.get(source);
  }
  invariant(Object.keys(protectedProduction).filter(name => name.startsWith('art/blender/') && name.endsWith('.blend')).length === 85,
    'Expected85preservedcanonicalBlendersources.');

  const generated = new Map();
  const addText = (name, content) => generated.set(name, Buffer.from(content));
  for (const name of ['index.html', 'package.json']) generated.set(name, await read(path.join(root, name)));
  for (const [name, source] of [['qa-snapshots/product-index.html', 'index.html'], ['qa-snapshots/playwright.config.ts', 'playwright.config.ts'],
    ['qa-snapshots/e2e-vite.config.ts', 'e2e/vite.config.ts'], ['qa-snapshots/root-tsconfig.json', 'tsconfig.json'], ['qa-snapshots/package.json', 'package.json'],
    ['qa-snapshots/jest.config.js', 'jest.config.js'], ['qa-snapshots/eslint.config.cjs', '.eslintrc.cjs']])
    generated.set(name, await read(path.join(root, source)));
  const stageLiteral = JSON.stringify(stage), rootLiteral = JSON.stringify(root);
  const viteCli = path.join(root, 'node_modules/vite/bin/vite.js'); await read(viteCli, false);
  const qaCommand = shellPath(process.execPath) + ' ' + shellPath(viteCli) + ' --config ' + shellPath(path.join(stage, 'vite.animation-qa.config.ts')) + ' --host127.0.0.1 --port5193 --strictPort';
  // Use separate switches for Vite/CAC instead of relying on concatenated option parsing.
  const command = qaCommand.replace('--host127.0.0.1', '--host 127.0.0.1').replace('--port5193', '--port 5193');
  addText('playwright.animation.config.ts', `import { defineConfig, devices } from '@playwright/test';\nimport { existsSync } from 'node:fs';\nimport { resolve } from 'node:path';\nconst stage = ${stageLiteral};\nprocess.chdir(stage);\nconst installedChrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe';\nconst executablePath = process.env.QA_BROWSER_PATH || (existsSync(installedChrome) ? installedChrome : undefined);\nexport default defineConfig({\n  testDir: resolve(stage, 'e2e'), outputDir: resolve(stage, 'test-results'),\n  fullyParallel: false, forbidOnly: !!process.env.CI, retries: process.env.CI ? 2 : 0, workers: 1, timeout:45000, expect:{ timeout:8000 },\n  globalSetup: resolve(stage, 'e2e/check-assets.ts'), reporter:'list',\n  use:{ baseURL:'http://127.0.0.1:5193', viewport:{width:1280,height:720}, trace:'on-first-retry', screenshot:'only-on-failure', launchOptions:{...(executablePath ? {executablePath} : {})} },\n  projects:[{name:'chromium',use:{...devices['Desktop Chrome']}}],\n  webServer:{command:${JSON.stringify(command)},cwd:stage,url:'http://127.0.0.1:5193',reuseExistingServer:false},\n});\n`);
  addText('vite.animation-qa.config.ts', `import { mergeConfig } from 'vite';\nimport { resolve } from 'node:path';\nimport currentQA from './e2e/vite.config';\nconst stage = ${stageLiteral}, root = ${rootLiteral};\nexport default mergeConfig(currentQA, {root:stage,base:'/',publicDir:resolve(stage,'public'),cacheDir:resolve(stage,'.cache/vite-qa'),server:{host:'127.0.0.1',port:5193,strictPort:true,open:false,hmr:false,fs:{allow:[stage,resolve(root,'node_modules')]}}});\n`);
  addText('tsconfig.qa.json', JSON.stringify({extends:'./tsconfig.json',include:['src/**/*.ts','e2e/**/*.ts','playwright.animation.config.ts','vite.animation-qa.config.ts'],exclude:['src/__tests__/**/*']}, null, 2) + '\n');
  // Validate generated TypeScript now, before any staging files are written.
  for (const [name, content] of generated) if (name.endsWith('.ts') && !name.startsWith('qa-snapshots/')) {
    const result = ts.transpileModule(content.toString(), {fileName:name,reportDiagnostics:true,compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}});
    invariant(!result.diagnostics?.some(item => item.category === ts.DiagnosticCategory.Error), 'Generated QA configuration has a syntax error: ' + name);
  }
  const existingPublic = path.join(stage, 'public');
  let priorManifest;
  let existing = [];
  try { existing = await filesUnder(existingPublic); } catch (error) { if (error.code !== 'ENOENT') throw error; }
  try { priorManifest = JSON.parse(await fs.readFile(path.join(stage, 'runtime-assets-manifest.json'), 'utf8')); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
  if (existing.length || priorManifest) {
    invariant(priorManifest?.status === 'prepared_not_promoted' && priorManifest.runtimeAssetCount === 72,
      'Existing stage public files lack the expected preparation manifest.');
    same(Object.keys(priorManifest.assets).sort(), [...assets.keys()].sort(), 'Existing prepared runtime uses a different asset set.');
    same(existing.map(file => forward(path.relative(existingPublic, file))).sort(), Object.keys(priorManifest.assets).map(name => 'assets/reborn/' + name).sort(),
      'Existing stage public contains missing or untracked files; refusing replacement.');
    for (const [name, record] of Object.entries(priorManifest.assets)) invariant(sha(await fs.readFile(beneath(existingPublic, 'assets/reborn/' + name))) === record.sha256,
      'Existing prepared runtime changed: ' + name);
  }
  await verifyInputsUnchanged();
  const summary = {status:checkOnly ? 'inputs_verified_no_files_written' : 'prepared_not_promoted',unitTypes:20,sheets:40,runtimeAssets:72,stage,localAnimationTestSha256:inputHashes.get(stagedTest)};
  if (checkOnly) return summary;

  // All contracts passed. Build privately, then replace only this stage's own
  // asset and generated entry/config files. Preserve a per-file rollback journal.
  const transaction = beneath(stage, '.runtime-assets-transactions/' + new Date().toISOString().replace(/[:.]/g, '-') + '-' + crypto.randomUUID());
  await noLinks(transaction); await fs.mkdir(transaction, {recursive:true});
  const pendingPublic = beneath(transaction, 'pending-public');
  for (const [name, record] of assets) {
    const target = beneath(pendingPublic, 'assets/reborn/' + name);
    await fs.mkdir(path.dirname(target), {recursive:true}); await fs.writeFile(target, record.content, {flag:'wx'});
    invariant(sha(await fs.readFile(target)) === record.sha256, 'Private asset copy differs: ' + name);
  }
  const assetRecords = Object.fromEntries([...assets].map(([name, {content, ...record}]) => [name, record]));
  const generatedHashes = Object.fromEntries([...generated].map(([name, content]) => [name, sha(content)]));
  const manifest = {version:1,status:'prepared_not_promoted',preparedAt:new Date().toISOString(),stage,root,transaction:relative(transaction),
    animationLayoutVersion:3,runtimeAssetCount:72,unitTypes:20,sheetCount:40,staticImageCount:30,renderedFrames:640,
    installation:'Atomic file replacements with per-file backups/rollback; ready manifest installed last. Not a multi-file filesystem transaction.',
    metadataValidator:{file:relative(helper),sha256:inputHashes.get(helper),implementation:'Hash-checked staged parseGaitMetadata transpiled with the locally installed TypeScript compiler.'},
    approvedSources,referenceSheets,assets:assetRecords,stagedTreeHashes:stagedTrees,generatedFileHashes:generatedHashes,
    pixelValidationReport:{file:relative(pixelReportPath),sha256:inputHashes.get(pixelReportPath),thresholds:pixels.thresholds},
    codeManifestSha256:inputHashes.get(path.join(stage,'manifest.json')),protectedProductionHashes:protectedProduction,
    inputHashes:Object.fromEntries([...inputHashes].map(([name,digest])=>[relative(name),digest])),
    qa:{port:5193,config:'playwright.animation.config.ts',cwd:stage,globalSetup:'e2e/check-assets.ts',nodeModulesCopied:false,productionIndexSnapshot:'qa-snapshots/product-index.html',rootQAConfigSnapshot:'qa-snapshots/playwright.config.ts'},
    verification:{allInputsValidated:true,completeRegularExport:true,all40SourceHashesMatchApproval:true,strictGaitMetadata:true,all20By16PhysicalSockets:true,pngDimensionsCrcAndPixelStreamsValid:true,independent640FramePixelComparisonPassed:true,sourceDataAndE2ECopiesCurrent:true,localAnimationTestsPreserved:true},
    next:'Run complete isolated browser/build/visual/playthrough QA. This preparation is not a production promotion or successful gameplay claim.'};
  generated.set('runtime-assets-manifest.json',Buffer.from(JSON.stringify(manifest,null,2)+'\n'));
  for (const [name, content] of generated) {
    const target=beneath(transaction,'pending-files/'+name);
    await fs.mkdir(path.dirname(target),{recursive:true}); await fs.writeFile(target,content,{flag:'wx'});
  }
  await verifyInputsUnchanged();
  const operations=[];
  async function renameWithRetry(from,to) {
    // Antivirus/indexing can retain a newly written Windows directory briefly.
    // Retry only transient sharing/access errors; never change the target scope.
    for(let attempt=0;;attempt++){
      try{return await fs.rename(from,to);}catch(error){
        if(!['EPERM','EBUSY','EACCES'].includes(error.code)||attempt>=7)throw error;
        await new Promise(resolve=>setTimeout(resolve,100*(attempt+1)));
      }
    }
  }
  async function replaceOne(target,pending,backup) {
    await noLinks(target);await noLinks(pending);await noLinks(backup);
    invariant(inside(stage,target)&&inside(transaction,pending)&&inside(transaction,backup),'Unsafe isolated commit path.');
    await fs.mkdir(path.dirname(target),{recursive:true});await fs.mkdir(path.dirname(backup),{recursive:true});
    const operation={target,backup,hadPrevious:false,installed:false};operations.push(operation);
    try {await renameWithRetry(target,backup);operation.hadPrevious=true;} catch(error){if(error.code!=='ENOENT')throw error;}
    await renameWithRetry(pending,target);operation.installed=true;
  }
  try {
    for(const name of assets.keys())await replaceOne(beneath(existingPublic,'assets/reborn/'+name),beneath(pendingPublic,'assets/reborn/'+name),beneath(transaction,'previous-public/assets/reborn/'+name));
    for(const name of generated.keys())await replaceOne(beneath(stage,name),beneath(transaction,'pending-files/'+name),beneath(transaction,'previous-files/'+name));
    for(const[name,record]of assets)invariant(sha(await fs.readFile(beneath(existingPublic,'assets/reborn/'+name)))===record.sha256,'Installed isolated asset differs: '+name);
    for(const[name,content]of generated)invariant(sha(await fs.readFile(beneath(stage,name)))===sha(content),'Installed isolated entry/config differs: '+name);
    await verifyInputsUnchanged();
  } catch(error) {
    for(const operation of operations.reverse()){
      if(operation.installed){const rejected=beneath(transaction,'rolled-back/'+forward(path.relative(stage,operation.target)));await fs.mkdir(path.dirname(rejected),{recursive:true});await renameWithRetry(operation.target,rejected);}
      if(operation.hadPrevious)await renameWithRetry(operation.backup,operation.target);
    }
    throw error;
  }
  return {...summary,manifest:relative(path.join(stage,'runtime-assets-manifest.json')),backup:relative(transaction)};
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    invariant(process.argv.slice(2).every(arg => arg === '--check-only'), 'Only the optional --check-only argument is supported.');
    console.log(JSON.stringify(await prepare({checkOnly:process.argv.includes('--check-only')}),null,2));
  } catch(error) { console.error(error.stack ?? String(error)); process.exitCode=1; }
}