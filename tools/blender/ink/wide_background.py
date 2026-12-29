"""Breite Schlachtfelder: ferne Kulisse und lange Vordergrundebene getrennt gerendert.

blender -b --factory-startup -P tools/blender/ink/wide_background.py -- --epoch stone --out DIR

far.png   1600 x 900: Himmel, Berge, Stadt (alles hinter dem mittleren Huegel).
near.png  3240 x 800, durchsichtig: Huegel, Wiese, Weg, Baeume auf 32,4 Einheiten = 2592 Weltpunkten.
Die Szene wird zweimal nebeneinander gebaut; Hoehenlinien laufen an der Naht weich ineinander,
Baeume, Felsen und Blumen der rechten Haelfte sind neu gewuerfelt.
"""
import argparse
import importlib
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inkkit  # noqa: E402
import stone_props  # noqa: E402
from inkkit import stage  # noqa: E402
from stone_props import sm  # noqa: E402

FAR = 5.04   # alles dahinter gehoert zur fernen Ebene
HALF = 8.0   # halbe Breite einer Szene
WIDE = 16.2  # halbe Breite der Karte


def reset():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def depth(ob):
    v = ob.data.vertices
    return sum(p.co.y for p in v) / max(1, len(v)) if ob.type == "MESH" else 0


def is_far(ob):
    return not ob.get("nah") and depth(ob) > FAR


def segment(mod, side, seed):
    """Baut eine Haelfte; side -1 links, 1 rechts."""
    plain = stone_props.ridge

    def ridge(kit, name, fn, y, key, line=None, w=0.018, n=260, **_):
        if y > FAR:
            return plain(kit, name, fn, y, key, line, w, n=n)
        # fn gilt im Szenenmass; an der Naht (Welt x=0) geht die linke in die rechte Linie ueber
        def blended(u):
            world = u + side * HALF
            t = sm(world, -1.6, 1.6)
            return fn(world + HALF) * (1 - t) + fn(world - HALF) * t
        x0, x1 = (-HALF - 0.4, HALF + 0.004) if side < 0 else (-HALF - 0.004, HALF + 0.4)
        return plain(kit, name, blended, y, key, line, w, x0, x1, n=n)

    def on_hill(build):
        """Hallen auf dem mittleren Huegel gehoeren mit Schornstein und Rauch in die nahe Ebene."""
        def wrapped(*args, **kw):
            known = set(bpy.data.objects)
            build(*args, **kw)
            for ob in set(bpy.data.objects) - known:
                ob["nah"] = True
        return wrapped

    before = set(bpy.data.objects)
    saved = {}
    if hasattr(mod, "factory"):
        saved[(mod, "factory")] = mod.factory
        mod.factory = on_hill(mod.factory)
    for m in {mod, stone_props, *(sys.modules[k] for k in list(sys.modules) if k.endswith("_props"))}:
        for name, new in (("ridge", ridge), ("rng", lambda s: random.Random(f"{s}:{seed}") if seed else random.Random(s))):
            if hasattr(m, name):
                saved[(m, name)] = getattr(m, name)
                setattr(m, name, new)
    try:
        mod.background()
    finally:
        for (m, name), old in saved.items():
            setattr(m, name, old)
    return [ob for ob in bpy.data.objects if ob not in before]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epoch", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    os.makedirs(a.out, exist_ok=True)
    mod = importlib.import_module(a.epoch + "_props")
    reset()
    stage(1600, 16)
    sc = bpy.context.scene

    def shot(name, width, height, ortho, z):
        sc.camera.data.ortho_scale = ortho
        sc.camera.location = (0, -10, z)
        sc.render.resolution_x, sc.render.resolution_y = width, height
        sc.render.filepath = os.path.join(os.path.abspath(a.out), name + ".png")
        bpy.ops.render.render(write_still=True)

    left = segment(mod, -1, 0)
    far = [ob for ob in left if is_far(ob)]
    near = [ob for ob in left if ob not in far]
    for ob in near:
        ob.hide_render = True
    shot("far", 1600, 900, 16, 4.5)
    for ob in far:
        ob.hide_render = True
    for ob in near:
        ob.hide_render = False
        ob.location.x -= HALF
    right = segment(mod, 1, 7)
    for ob in right:
        if is_far(ob):
            ob.hide_render = True
        else:
            ob.location.x += HALF
    # 100 Bildpunkte je Einheit, von Boden 0 bis Hoehe 8
    shot("near", 3240, 800, 2 * WIDE, 4)


main()
