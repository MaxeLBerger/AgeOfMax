"""Compare all forty completed regular animation exports with approved candidate sheets.

No Blender/GPU work and no source/public mutation. A completed render-validation.json
is mandatory. RGB may differ by one quantization level; alpha must match exactly.
--check-ready only reports the gate state and never writes an acceptance report.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'art/blender/candidates/animation-v3'
STAGE = BASE / 'complete-reexport'
RENDER_REPORT = STAGE / 'render-validation.json'
APPROVAL = BASE / 'accepted-families.json'
PREFLIGHT = STAGE / 'preflight.json'
OUTPUT = STAGE / 'pixel-validation.json'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
PNG_END = b'\x00\x00\x00\x00IEND\xaeB`\x82'
THRESHOLDS = {'rgbMaxDelta': 1, 'alphaMaxDelta': 0, 'clipAlphaThreshold': 12, 'edgeMarginPixels': 2}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def resolve(path):
    candidate = Path(path)
    candidate = (candidate if candidate.is_absolute() else ROOT / candidate).resolve()
    candidate.relative_to(ROOT.resolve())
    return candidate


def ready_gate():
    if not RENDER_REPORT.is_file():
        return None, ['Completed render-validation.json is not present.']
    try:
        report = read(RENDER_REPORT)
        errors = []
        required = {'passed': True, 'renderedFrames': 640, 'teamSheets': 40,
                    'gaitUnits': 20, 'socketUnits': 20, 'sourceAndPublicUnchanged': True}
        for name, value in required.items():
            if report.get(name) != value:
                errors.append(f'Render report requires {name}={value!r}.')
        for field in ['files', 'references']:
            if not isinstance(report.get(field), dict) or len(report[field]) != 40:
                errors.append(f'Render report requires forty {field}.')
        if not isinstance(report.get('watchedHashes'), dict) or not report['watchedHashes']:
            errors.append('Render report has no watched source hashes.')
        for filename in report.get('files', {}):
            if not resolve(filename).is_file():
                errors.append('Missing regular sheet: ' + filename)
        for entry in report.get('references', {}).values():
            if not resolve(entry['file']).is_file():
                errors.append('Missing reference sheet: ' + entry['file'])
        return report, errors
    except (OSError, ValueError, KeyError, TypeError) as error:
        return None, ['Unreadable or invalid render gate: ' + str(error)]


def load_sheet(path):
    raw = Path(path).read_bytes()
    if not raw.startswith(PNG_SIGNATURE) or not raw.endswith(PNG_END):
        raise ValueError('Missing PNG signature or complete IEND trailer: ' + str(path))
    if len(raw) < 26 or raw[24] != 8 or raw[25] != 6:
        raise ValueError('Expected an eight-bit RGBA PNG: ' + str(path))
    with Image.open(path) as image:
        image.verify()
    with Image.open(path) as image:
        if image.size != (4096, 256) or image.mode != 'RGBA':
            raise ValueError(f'Expected RGBA 4096x256, found {image.mode} {image.size}: {path}')
        return image.copy()


def nonzero_count(channel):
    return sum(channel.histogram()[1:])


def frame_metrics(reference, actual):
    """All-pixel comparison, including RGB under transparent alpha; no blur or masking."""
    if reference.size != actual.size or reference.mode != 'RGBA' or actual.mode != 'RGBA':
        raise ValueError('Frame inputs must be equal-sized RGBA images.')
    difference = ImageChops.difference(reference, actual)
    channels = difference.split()
    rgb_maximum = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
    alpha = channels[3]
    rgb_max = max(channel.getextrema()[1] for channel in channels[:3])
    alpha_max = alpha.getextrema()[1]
    stats = ImageStat.Stat(difference)
    alpha_equal = alpha_max == 0
    bounds = {}
    for label, frame in [('reference', reference), ('actual', actual)]:
        a = frame.getchannel('A')
        visible = a.point(lambda value: 255 if value > THRESHOLDS['clipAlphaThreshold'] else 0).getbbox()
        margin = THRESHOLDS['edgeMarginPixels']
        safe = bool(visible and visible[0] >= margin and visible[1] >= margin
                    and visible[2] <= frame.width - margin and visible[3] <= frame.height - margin)
        bounds[label] = {'alphaBounds': a.getbbox(), 'visibleBounds': visible, 'clipSafe': safe}
    return {'passed': rgb_max <= 1 and alpha_equal and all(b['clipSafe'] for b in bounds.values()),
            'rgbMaxDelta': rgb_max, 'rgbMeanDelta': sum(stats.mean[:3]) / 3,
            'rgbChangedPixels': nonzero_count(rgb_maximum),
            'rgbPixelsOverTolerance': sum(rgb_maximum.histogram()[2:]),
            'alphaIdentical': alpha_equal, 'alphaMaxDelta': alpha_max,
            'alphaMeanDelta': stats.mean[3], 'alphaChangedPixels': nonzero_count(alpha),
            'rgbaChangedPixels': nonzero_count(ImageChops.lighter(rgb_maximum, alpha)),
            'bounds': bounds}


def write_report(report):
    temporary = OUTPUT.with_suffix('.writing.json')
    temporary.write_text(json.dumps(report, indent=2), encoding='utf-8')
    os.replace(temporary, OUTPUT)


def compare(render):
    errors = []
    approval = read(APPROVAL)
    preflight = read(PREFLIGHT)
    expected_units = {unit['id'] for unit in read(ROOT / 'data/units.json')}
    ids = [unit for family in approval['families'] for unit in family['units']]
    if len(ids) != 20 or len(set(ids)) != 20 or set(ids) != expected_units:
        raise ValueError('Exactly twenty unique approved unit types must match data/units.json.')
    if preflight.get('passed') is not True or preflight.get('references') != render['references']:
        raise ValueError('Completed render references differ from the passed preflight.')
    if preflight.get('watchedHashes') != render['watchedHashes']:
        raise ValueError('Completed render source hashes differ from the passed preflight.')
    expected_keys = {uid + suffix for uid in ids for suffix in ['', '-enemy']}
    if set(render['references']) != expected_keys:
        raise ValueError('The render reference set does not match both teams of every approved type.')
    actual_files = {str(resolve(path)): info for path, info in render['files'].items()}
    expected_files = {str((STAGE / 'exports' / ('units' + suffix) / (uid + '.png')).resolve())
                      for uid in ids for suffix in ['', '-enemy']}
    if set(actual_files) != expected_files:
        raise ValueError('The completed render does not contain the exact forty expected output paths.')
    watched = {str(resolve(path)): expected for path, expected in render['watchedHashes'].items()}
    watched_errors = []
    for filename, expected in watched.items():
        if not Path(filename).is_file() or digest(filename) != expected:
            watched_errors.append('Watched source/public hash changed: ' + filename)
    errors.extend(watched_errors)
    report = {'version': 1, 'passed': False, 'status': 'complete',
              'createdAt': datetime.now(timezone.utc).isoformat(),
              'scope': 'All forty regular sheets compared with their approved family references, without rerendering.',
              'thresholds': THRESHOLDS, 'teamSheets': 40, 'framesCompared': 0,
              'renderReport': {'file': str(RENDER_REPORT.resolve()), 'sha256': digest(RENDER_REPORT)},
              'preflightReport': {'file': str(PREFLIGHT.resolve()), 'sha256': digest(PREFLIGHT)},
              'approval': {'file': str(APPROVAL.resolve()), 'sha256': digest(APPROVAL)},
              'watchedInputsUnchanged': not watched_errors, 'sheets': {}, 'errors': errors}
    for family in approval['families']:
        directory = BASE / family['name']
        for uid in family['units']:
            for suffix in ['', '-enemy']:
                key = uid + suffix
                source = (directory / key / f'unit-{key}.blend').resolve()
                copied = (STAGE / 'sources' / source.name).resolve()
                reference = (directory / key / f'{key}-16.png').resolve()
                actual = (STAGE / 'exports' / ('units' + suffix) / f'{uid}.png').resolve()
                record = {'passed': False, 'unit': uid, 'faction': 'enemy' if suffix else 'player',
                          'family': family['name'], 'file': str(actual), 'sha256': None,
                          'referenceFile': str(reference), 'referenceSha256': None,
                          'sourceFile': str(source), 'sourceSha256': None,
                          'copiedSourceFile': str(copied), 'copiedSourceSha256': None,
                          'dimensions': None, 'referenceDimensions': None,
                          'alphaIdentical': False, 'rgbMaxDelta': None, 'frames': [], 'errors': []}
                report['sheets'][key] = record
                try:
                    for field, path in [('sha256', actual), ('referenceSha256', reference),
                                        ('sourceSha256', source), ('copiedSourceSha256', copied)]:
                        record[field] = digest(path)
                    accepted_hash = family['sources'][source.relative_to(ROOT).as_posix()]
                    for filename, field in [(source, 'sourceSha256'), (copied, 'copiedSourceSha256')]:
                        if record[field] != accepted_hash or watched.get(str(filename)) != accepted_hash:
                            record['errors'].append('Approved or copied source hash mismatch: ' + str(filename))
                    expected_reference = render['references'][key]
                    if resolve(expected_reference['file']) != reference or expected_reference['sha256'] != record['referenceSha256']:
                        record['errors'].append('Candidate reference hash/path mismatch.')
                    if actual_files[str(actual)]['sha256'] != record['sha256'] or actual_files[str(actual)]['bytes'] != actual.stat().st_size:
                        record['errors'].append('Regular sheet hash/size differs from the completed render report.')
                    reference_image, actual_image = load_sheet(reference), load_sheet(actual)
                    record['dimensions'], record['referenceDimensions'] = list(actual_image.size), list(reference_image.size)
                    reference_hashes, actual_hashes = [], []
                    for index in range(16):
                        box = (index * 256, 0, (index + 1) * 256, 256)
                        reference_frame, actual_frame = reference_image.crop(box), actual_image.crop(box)
                        reference_hashes.append(hashlib.sha256(reference_frame.tobytes()).hexdigest())
                        actual_hashes.append(hashlib.sha256(actual_frame.tobytes()).hexdigest())
                        metrics = frame_metrics(reference_frame, actual_frame)
                        metrics.update({'index': index, 'clip': 'walk' if index < 8 else 'attack',
                                        'referencePixelSha256': reference_hashes[-1], 'pixelSha256': actual_hashes[-1]})
                        record['frames'].append(metrics)
                        report['framesCompared'] += 1
                        if not metrics['passed']:
                            record['errors'].append(f'Frame {index}: RGB max {metrics["rgbMaxDelta"]}, alpha differences {metrics["alphaChangedPixels"]}, clipping safe {all(b["clipSafe"] for b in metrics["bounds"].values())}.')
                    record.update({'alphaIdentical': all(frame['alphaIdentical'] for frame in record['frames']),
                                   'rgbMaxDelta': max(frame['rgbMaxDelta'] for frame in record['frames']),
                                   'rgbMeanDelta': sum(frame['rgbMeanDelta'] for frame in record['frames']) / 16,
                                   'rgbChangedPixels': sum(frame['rgbChangedPixels'] for frame in record['frames']),
                                   'alphaChangedPixels': sum(frame['alphaChangedPixels'] for frame in record['frames']),
                                   'distinctWalkFrames': len(set(actual_hashes[:8])), 'distinctAttackFrames': len(set(actual_hashes[8:])),
                                   'referenceDistinctWalkFrames': len(set(reference_hashes[:8])), 'referenceDistinctAttackFrames': len(set(reference_hashes[8:]))})
                    if any(record[field] != 8 for field in ['distinctWalkFrames', 'distinctAttackFrames', 'referenceDistinctWalkFrames', 'referenceDistinctAttackFrames']):
                        record['errors'].append('Both sheets must contain eight distinct walk and eight distinct attack frames.')
                    record['passed'] = not record['errors']
                except (OSError, ValueError, KeyError, TypeError) as error:
                    record['errors'].append(str(error))
    # Recheck the bound inputs after pixel decoding so a concurrent change cannot receive acceptance.
    bound = dict(watched)
    for record in report['sheets'].values():
        for filename, field in [('file', 'sha256'), ('referenceFile', 'referenceSha256')]:
            if record[field]:
                bound[record[filename]] = record[field]
    for field in ['renderReport', 'preflightReport', 'approval']:
        bound[report[field]['file']] = report[field]['sha256']
    for filename, expected in bound.items():
        if not Path(filename).is_file() or digest(filename) != expected:
            report['errors'].append('Bound file changed while comparing: ' + filename)
            report['watchedInputsUnchanged'] = False
    failures = [key for key, record in report['sheets'].items() if not record['passed']]
    if failures:
        report['errors'].append('Failed sheets: ' + ', '.join(failures))
    report['passed'] = not report['errors'] and len(report['sheets']) == 40 and report['framesCompared'] == 640
    report['rgbMaxDelta'] = max((record['rgbMaxDelta'] for record in report['sheets'].values() if record['rgbMaxDelta'] is not None), default=None)
    report['alphaIdentical'] = all(record['alphaIdentical'] for record in report['sheets'].values())
    write_report(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-ready', action='store_true', help='Check completion only; never write a pixel-validation report.')
    args = parser.parse_args()
    render, gate_errors = ready_gate()
    if args.check_ready or gate_errors:
        print(json.dumps({'ready': not gate_errors, 'compared': False, 'errors': gate_errors}, indent=2))
        return 2 if gate_errors else 0
    try:
        report = compare(render)
    except (OSError, ValueError, KeyError, TypeError) as error:
        report = {'version': 1, 'passed': False, 'status': 'invalid_input', 'teamSheets': 0,
                  'framesCompared': 0, 'sheets': {}, 'errors': [str(error)]}
        write_report(report)
    print(json.dumps({name: report.get(name) for name in ['passed', 'teamSheets', 'framesCompared', 'rgbMaxDelta', 'alphaIdentical', 'errors']}, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
