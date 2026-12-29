"""Packt die gerenderten Bilder einer Epoche in die Laufzeit-Assets.

python -P -X utf8 tools/blender/ink/export_epoch.py EPOCHE RENDERORDNER KULISSENORDNER
Danach: python -P -X utf8 tools/blender/encode_runtime_images.py

RENDERORDNER: Ausgabe von <epoche>.py (512er Einzelbilder je Einheit und Fraktion, dazu die Waffenpunkte).
KULISSENORDNER: Ausgabe von <epoche>_props.py, dazu far.png und near.png aus wide_background.py.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "public/assets/reborn"
HERE = Path(__file__).resolve().parent


def unit_spec(epoch):
    """UNITS aus dem Epochenskript lesen, ohne Blender zu importieren."""
    tree = ast.parse((HERE / f"{epoch}.py").read_text(encoding="utf8"))
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "UNITS")
    return {ast.literal_eval(k): {kw.arg: ast.literal_eval(kw.value) for kw in v.keywords}
            for k, v in zip(node.value.keys, node.value.values)}


def small(path, size):
    """Verkleinern mit vormultipliziertem Alpha, sonst entstehen dunkle Raender."""
    im = Image.open(path).convert("RGBA").convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
    return Image.composite(im, Image.new("RGBA", im.size, (0, 0, 0, 0)), im.getchannel("A").point(lambda a: 255 if a > 3 else 0))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf8"))


def write(name, data, indent=2):
    (OUT / name).write_text(json.dumps(data, indent=indent, ensure_ascii=False) + "\n", encoding="utf8")


def main():
    epoch, renders, props = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    gait, react, sockets = read("gait-metadata.json"), read("reaction-metadata.json"), read("weapon-sockets.json")
    manifests = {"": read("manifest.json"), "-enemy": read("manifest-enemy.json")}
    source = hashlib.sha256(b"".join((HERE / f).read_bytes() for f in ("inkkit.py", "human.py", "stone.py", f"{epoch}.py"))).hexdigest()
    for unit, spec in unit_spec(epoch).items():
        for side in ("", "-enemy"):
            frames = [small(renders / (unit + side) / f"{i:02d}.png", 256) for i in range(28)]
            clipped = [i for i, f in enumerate(frames)
                       if (b := f.getchannel("A").getbbox()) and (b[0] < 1 or b[1] < 1 or b[2] > 255 or b[3] > 255)]
            if clipped:
                raise SystemExit(f"{unit}{side}: Bilder {clipped} beruehren den Rand")
            for folder, part in (("units", frames[:16]), ("reactions", frames[16:])):
                sheet = Image.new("RGBA", (256 * len(part), 256))
                for i, f in enumerate(part):
                    sheet.paste(f, (256 * i, 0))
                sheet.save(OUT / (folder + side) / f"{unit}.png")
            frames[0].save(OUT / ("portraits" + side) / f"{unit}.png")
            file = f"reactions{side}/{unit}.png"
            react["units"][unit]["enemy" if side else "player"] = dict(file=file, sourceSha256=source, sha256=sha(OUT / file))
            row = next(u for u in manifests[side]["units"] if u["id"] == unit)
            row["frameBounds"] = [list(f.getchannel("A").getbbox()) for f in frames[:16]]
            row["distinctFrames"] = len({f.tobytes() for f in frames[:16]})
        points = json.loads((renders / f"{unit}-sockets-0.json").read_text(encoding="utf8"))
        sockets[unit] = [points[str(i)] for i in range(16)]
        gait["units"][unit].update(referenceDisplayScale=spec["scale"], nominalCycleDurationMs=spec["ms"],
                                   cycleDistancePixels=round(spec["speed"] * spec["ms"] / 1000, 6))
    write("gait-metadata.json", gait)
    write("reaction-metadata.json", react)
    write("weapon-sockets.json", sockets)
    write("manifest.json", manifests[""])
    write("manifest-enemy.json", manifests["-enemy"])
    small(props / "base-player.png", 512).save(OUT / f"bases/{epoch}.png")
    small(props / "base-enemy.png", 512).save(OUT / f"bases-enemy/{epoch}.png")
    for i in (1, 2, 3):
        small(props / f"tower-{i}-player.png", 256).save(OUT / f"towers/{epoch}-{i}.png")
        small(props / f"tower-{i}-enemy.png", 256).save(OUT / f"towers-enemy/{epoch}-{i}.png")
    battlefield(epoch, props)


def battlefield(epoch, folder):
    """far.png und near.png aus wide_background.py: ferne Kulisse und lange Kampfbahn."""
    (OUT / "foregrounds").mkdir(exist_ok=True)
    Image.open(folder / "far.png").convert("RGB").save(OUT / f"backgrounds/{epoch}.png")
    Image.open(folder / "near.png").convert("RGBA").save(OUT / f"foregrounds/{epoch}.png")


if __name__ == "__main__":
    main()
