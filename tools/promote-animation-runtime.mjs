/** Promote one completely verified animation contract; keep every replaced file for rollback. */
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const stage = path.join(root, 'art/blender/candidates/animation-v3/runtime-stage');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const relative = value => path.relative(root, value).replaceAll('\\', '/');
const inside = (parent, target) => target === parent || target.startsWith(parent + path.sep);
const demand = (value, message) => { if (!value) throw Error('PROMOTION_REFUSED: ' + message); };
function beneath(parent, name) {
  const target = path.resolve(parent, name);
  demand(target !== parent && inside(parent, target), 'Path leaves its directory: ' + name);
  return target;
}
async function noLinks(target) {
  demand(inside(root, target), 'Path leaves the repository.');
  for (let cursor = target; cursor !== path.dirname(root); cursor = path.dirname(cursor)) {
    try { demand(!(await fs.lstat(cursor)).isSymbolicLink(), 'Symlink: ' + cursor); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    if (cursor === root) break;
  }
}
const watched = new Map();
async function read(target, expected) {
  await noLinks(target);
  const bytes = await fs.readFile(target), digest = sha(bytes);
  if (expected) demand(digest === expected, 'Changed input: ' + relative(target));
  demand(!watched.has(target) || watched.get(target) === digest, 'Concurrent edit: ' + relative(target));
  watched.set(target, digest);
  return bytes;
}
async function json(target) { return JSON.parse((await read(target)).toString('utf8')); }
async function recheck() {
  for (const [target, expected] of watched) {
    await noLinks(target);
    demand(sha(await fs.readFile(target)) === expected, 'Input changed before promotion: ' + relative(target));
  }
}
async function main() {
  demand(process.argv.slice(2).every(value => ['--apply', '--check-only'].includes(value))
    && !(process.argv.includes('--apply') && process.argv.includes('--check-only')), 'Use --check-only or --apply.');
  const manifestPath = path.join(stage, 'runtime-assets-manifest.json');
  const manifest = await json(manifestPath);
  const changesPath = path.join(stage, 'manifest.json');
  await read(changesPath, manifest.codeManifestSha256);
  const changes = await json(changesPath);
  const qa = await json(path.join(stage, 'qa-validation.json'));
  demand(manifest.status === 'prepared_not_promoted' && manifest.runtimeAssetCount === 72
    && manifest.unitTypes === 20 && manifest.sheetCount === 40, 'Incomplete runtime manifest.');
  demand(qa.passed === true && qa.runtimeAssetsManifestSha256 === watched.get(manifestPath), 'Missing QA of this exact runtime.');
  for (const name of ['unitTests', 'sourceTypes', 'qaTypes', 'lint', 'browserTests', 'build', 'visualReview', 'manualPlaythrough'])
    demand(qa.checks?.[name]?.passed === true, 'Missing passed check: ' + name);
  demand(qa.checks.unitTests.tests >= 172 && qa.checks.browserTests.tests >= 47, 'Incomplete test suites.');
  demand(qa.checks.manualPlaythrough.earnedEpochs === 5 && qa.checks.manualPlaythrough.gameOver === true
    && qa.checks.manualPlaythrough.restartPassed === true, 'A complete earned match and restart are required.');
  for (const [name, digest] of Object.entries(qa.evidenceHashes ?? {})) await read(beneath(stage, name), digest);
  demand(Object.keys(qa.evidenceHashes ?? {}).length >= 3, 'Missing QA evidence hashes.');
  for (const [name, digest] of Object.entries(manifest.inputHashes)) await read(beneath(root, name), digest);
  for (const [name, digest] of Object.entries(manifest.stagedTreeHashes)) await read(beneath(stage, name), digest);
  for (const [name, digest] of Object.entries(manifest.generatedFileHashes)) await read(beneath(stage, name), digest);
  for (const [name, digest] of Object.entries(qa.stagedBuildHashes ?? {})) await read(beneath(stage, name), digest);
  demand(Object.keys(qa.stagedBuildHashes ?? {}).length >= 74, 'Missing complete production build evidence.');

  const pending = new Map();
  async function add(name, bytes, beforeDigest) {
    demand(!pending.has(name), 'Duplicate destination: ' + name);
    const target = beneath(root, name); await noLinks(target);
    let previous = null;
    try { previous = await read(target, beforeDigest); }
    catch (error) { if (error.code !== 'ENOENT') throw error; demand(!beforeDigest, 'Missing original: ' + name); }
    if (previous && sha(previous) === sha(bytes)) return;
    pending.set(name, { target, bytes, previous, sha256: sha(bytes), beforeSha256: previous ? sha(previous) : null });
  }
  for (const change of changes.changed) {
    await add(change.file, await read(beneath(stage, change.file), change.stagedSha256), change.beforeSha256);
  }
  await add('e2e/unit-animation.spec.ts', await read(path.join(stage, 'e2e/unit-animation.spec.ts'),
    manifest.stagedTreeHashes['e2e/unit-animation.spec.ts']));
  for (const [name, asset] of Object.entries(manifest.assets))
    await add('public/assets/reborn/' + name, await read(beneath(stage, 'public/assets/reborn/' + name), asset.sha256));
  demand(Object.keys(manifest.approvedSources).length === 40, 'Missing Blender sources.');
  for (const [key, source] of Object.entries(manifest.approvedSources)) {
    demand(/^[a-z0-9-]+$/.test(key), 'Invalid source identifier.');
    await add('art/blender/unit-' + key + '.blend', await read(beneath(root, source.reexportCopy), source.sha256));
  }
  const pixelPath = beneath(root, manifest.pixelValidationReport.file);
  const pixel = JSON.parse((await read(pixelPath, manifest.pixelValidationReport.sha256)).toString());
  const portraitReport = await json(path.join(root, 'art/blender/candidates/animation-v3/complete-reexport/portrait-validation.json'));
  demand(portraitReport.passed === true && portraitReport.portraitCount === 40 && Object.keys(portraitReport.portraits).length === 40, 'Missing independent forty-portrait check.');
  const ids = (await json(path.join(root, 'data/units.json'))).map(unit => unit.id);
  for (const faction of ['player', 'enemy']) {
    const suffix = faction === 'enemy' ? '-enemy' : '';
    const units = [];
    for (const id of ids) {
      const record = pixel.sheets[id + suffix];
      demand(record.passed && record.frames.length === 16, 'Missing pixel evidence: ' + id + suffix);
      units.push({ id, faction, frames: 16, frameWidth: 256, frameHeight: 256, file: 'units' + suffix + '/' + id + '.png',
        anchor: [.5, .92], animationLayoutVersion: 3, walk: [0,1,2,3,4,5,6,7], attack: [8,9,10,11,12,13,14,15],
        contactFrame: 12, attackFrameDurationMs: 40, contactDelayMs: 160, direction: 'right',
        frameBounds: record.frames.map(frame => frame.bounds.actual.alphaBounds),
        distinctFrames: new Set(record.frames.map(frame => frame.pixelSha256)).size });
      const portrait = 'portraits' + suffix + '/' + id + '.png';
      const portraitProof = portraitReport.portraits[id + suffix];
      const portraitPath = path.join(root, 'art/blender/candidates/animation-v3/complete-reexport/exports', portrait);
      demand(portraitProof.passed === true && portraitProof.rgbaIdentical === true
        && path.resolve(portraitProof.portraitFile) === portraitPath
        && portraitProof.sheetSha256 === record.sha256, 'Portrait is not verified against the approved frame zero: ' + id + suffix);
      await add('public/assets/reborn/' + portrait, await read(portraitPath, portraitProof.portraitSha256));
    }
    const metadata = { source: 'Original editable Blender 4.5.13 scenes in art/blender', animationLayoutVersion: 3, units,
      backgrounds: Object.fromEntries(['stone','castle','renaissance','modern','future'].map(id => [id, 'backgrounds/' + id + '.png'])),
      baseSize: [512,512], towerSize: [256,256], weaponSockets: 'weapon-sockets.json', gaitMetadata: 'gait-metadata.json' };
    await add('public/assets/reborn/manifest' + suffix + '.json', Buffer.from(JSON.stringify(metadata, null, 2) + '\n'));
  }
  const promotionMarker = path.join(root, 'art/blender/candidates/animation-v3/promotion.json');
  await noLinks(promotionMarker);
  try { await fs.access(promotionMarker); demand(false, 'A previous promotion record already exists.'); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
  await recheck();
  const summary = { status: 'verified_not_applied', files: pending.size, frames: 16, sources: 40, runtimeAssets: 72 };
  if (!process.argv.includes('--apply')) { console.log(JSON.stringify(summary, null, 2)); return; }

  const transaction = beneath(root, '.cache/animation-promotion/' + new Date().toISOString().replace(/[:.]/g, '-') + '-' + crypto.randomUUID());
  await noLinks(transaction); await fs.mkdir(transaction, { recursive: true });
  const entries = [];
  for (const [name, item] of pending) {
    const prepared = beneath(transaction, 'pending/' + name), backup = beneath(transaction, 'previous/' + name);
    await fs.mkdir(path.dirname(prepared), { recursive: true });
    await fs.writeFile(prepared, item.bytes, { flag: 'wx' });
    if (item.previous) {
      await fs.mkdir(path.dirname(backup), { recursive: true });
      await fs.writeFile(backup, item.previous, { flag: 'wx' });
      demand(sha(await fs.readFile(backup)) === item.beforeSha256, 'Backup mismatch: ' + name);
    }
    entries.push({ name, target: item.target, prepared, backup, sha256: item.sha256, beforeSha256: item.beforeSha256 });
  }
  const record = { version: 1, status: 'ready', createdAt: new Date().toISOString(), transaction: relative(transaction),
    qaSha256: watched.get(path.join(stage, 'qa-validation.json')), runtimeAssetsManifestSha256: watched.get(manifestPath),
    files: entries.map(({ name, sha256, beforeSha256 }) => ({ file: name, sha256, beforeSha256 })),
    note: 'Local source and art promotion. Build and serve the validated package separately; no GitHub push or deployment.' };
  await fs.writeFile(path.join(transaction, 'transaction.json'), JSON.stringify(record, null, 2));
  await recheck();
  const installed = [];
  let markerInstalled = false, markerSha256;
  async function recordTransaction() {
    const temporary = path.join(transaction, 'transaction.writing.json');
    await fs.writeFile(temporary, JSON.stringify(record, null, 2));
    await fs.rename(temporary, path.join(transaction, 'transaction.json'));
  }
  try {
    for (const entry of entries) {
      await noLinks(entry.target);
      await fs.mkdir(path.dirname(entry.target), { recursive: true });
      try {
        const current = await fs.readFile(entry.target);
        demand(entry.beforeSha256 !== null && sha(current) === entry.beforeSha256, 'Destination changed immediately before write: ' + entry.name);
      } catch (error) { if (error.code !== 'ENOENT') throw error; demand(entry.beforeSha256 === null, 'Original disappeared: ' + entry.name); }
      await fs.rename(entry.prepared, entry.target); installed.push(entry);
      demand(sha(await fs.readFile(entry.target)) === entry.sha256, 'Installed hash mismatch: ' + entry.name);
    }
    record.status = 'promoted'; record.finishedAt = new Date().toISOString();
    const markerBytes = Buffer.from(JSON.stringify(record, null, 2)); markerSha256 = sha(markerBytes);
    const preparedMarker = path.join(transaction, 'promotion.writing.json');
    await fs.writeFile(preparedMarker, markerBytes, { flag: 'wx' });
    try { await fs.access(promotionMarker); demand(false, 'A promotion marker appeared before publication.'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    await fs.rename(preparedMarker, promotionMarker); markerInstalled = true;
    await recordTransaction();
  } catch (error) {
    const rollbackErrors = [];
    if (markerInstalled) {
      try {
        demand(sha(await fs.readFile(promotionMarker)) === markerSha256, 'Promotion marker changed during rollback.');
        await fs.rename(promotionMarker, path.join(transaction, 'rolled-back-promotion.json'));
      } catch (markerError) { rollbackErrors.push({ file: relative(promotionMarker), error: String(markerError) }); }
    }
    for (const entry of installed.reverse()) {
      try {
        demand(sha(await fs.readFile(entry.target)) === entry.sha256, 'Concurrent change during rollback: ' + entry.name);
        const rejected = beneath(transaction, 'rolled-back/' + entry.name);
        await fs.mkdir(path.dirname(rejected), { recursive: true });
        await fs.rename(entry.target, rejected);
        if (entry.beforeSha256) {
          await fs.copyFile(entry.backup, entry.target);
          demand(sha(await fs.readFile(entry.target)) === entry.beforeSha256, 'Restored hash differs: ' + entry.name);
        }
      } catch (rollbackError) { rollbackErrors.push({ file: entry.name, error: String(rollbackError) }); }
    }
    record.status = rollbackErrors.length ? 'rollback_incomplete' : 'rolled_back';
    record.error = String(error); record.rollbackErrors = rollbackErrors;
    try { await recordTransaction(); }
    catch (recordError) { console.error('Could not persist rollback record:', String(recordError)); }
    console.error(JSON.stringify({ status: record.status, transaction: relative(transaction), rollbackErrors }));
    throw error;
  }
  console.log(JSON.stringify({ ...summary, status: 'promoted', backup: relative(transaction) }, null, 2));
}
main().catch(error => { console.error(error.stack ?? String(error)); process.exitCode = 1; });
