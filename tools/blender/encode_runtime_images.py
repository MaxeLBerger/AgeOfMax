"""Encode lossless production images; Blender PNGs remain the editable export contract."""
import hashlib
import json
import os
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'public/assets/reborn'
REPORT = ASSETS / 'runtime-images.json'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    units = json.loads((ROOT / 'data/units.json').read_text(encoding='utf-8'))
    epochs = json.loads((ROOT / 'data/epochs.json').read_text(encoding='utf-8'))
    names = [f'{folder}/{unit["id"]}.png' for unit in units for folder in ('units', 'units-enemy')]
    for epoch in epochs:
        key = epoch['id']
        names += [f'backgrounds/{key}.png', f'foregrounds/{key}.png', f'bases/{key}.png', f'bases-enemy/{key}.png']
        names += [f'towers/{key}-{number}.png' for number in (1, 2, 3)]
    if (ASSETS / 'reaction-metadata.json').exists():
        names += [f'{folder}/{unit["id"]}.png' for unit in units for folder in ('reactions', 'reactions-enemy')]
    old = json.loads(REPORT.read_text(encoding='utf-8')) if REPORT.exists() else {}
    images = {}
    for name in names:
        source = ASSETS / name
        output_name = str(Path(name).with_suffix('.webp')).replace('\\', '/')
        output = ASSETS / output_name
        png = source.read_bytes()
        source_hash = digest(png)
        previous = old.get('images', {}).get(name)
        if previous and previous.get('sourceSha256') == source_hash and output.exists():
            encoded = output.read_bytes()
            if previous.get('sha256') == digest(encoded) and previous.get('rgbaIdentical') is True:
                images[name] = previous
                continue
        image = Image.open(source).convert('RGBA')
        temporary = output.with_suffix('.encoding.webp')
        image.save(temporary, format='WEBP', lossless=True, exact=True, method=6)
        decoded = Image.open(temporary).convert('RGBA')
        if image.size != decoded.size or image.tobytes() != decoded.tobytes():
            raise ValueError(f'Lossless image comparison failed: {name}')
        encoded = temporary.read_bytes()
        images[name] = dict(file=output_name, sourceSha256=source_hash, sha256=digest(encoded),
                            sourceBytes=len(png), bytes=len(encoded), width=image.width,
                            height=image.height, rgbaIdentical=True)
        os.replace(temporary, output)
    result = dict(version=1, encoding='webp-lossless-exact', passed=True, count=len(images),
                  sourceBytes=sum(item['sourceBytes'] for item in images.values()),
                  bytes=sum(item['bytes'] for item in images.values()), images=images)
    temporary = REPORT.with_suffix('.writing.json')
    temporary.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    os.replace(temporary, REPORT)
    print(json.dumps({key:value for key,value in result.items() if key != 'images'}, indent=2))

if __name__ == '__main__':
    main()
