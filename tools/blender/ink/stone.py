"""Steinzeit im Tusche-Bilderbuch-Look: Keulenkrieger, Speerwaechter, Steinschleuder, Dinosaurierreiter.

blender -b --factory-startup -P tools/blender/ink/stone.py -- --out DIR --unit clubman
        [--size 512] [--frames 0-27 | 0,4,12] [--save datei.blend]

Bilder 0-7 Gang, 8-15 Angriff (Treffer 12), 16-19 Treffer, 20-27 Tod.
Beide Fraktionen entstehen aus demselben Aufbau; nur die Farben wechseln.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from human import Human  # noqa: E402
from inkkit import (Inker, Part, V, clear_figure, flat, frame, ik, resample,  # noqa: E402
                    reset, rng, stage, toon)

YAW, ORTHO, PXU = 34, 2.9, 256 / 2.9
Y0 = Matrix.Rotation(-math.radians(YAW), 4, "Z")
WORLD_VIEW = V((0, 1, 0))
# Anzeigegroesse im Spiel und Dauer eines Gangzyklus; daraus folgt die Schrittlaenge.
UNITS = {
    "clubman": dict(speed=40, ms=800, scale=0.50, kind="biped"),
    "spearman": dict(speed=38, ms=840, scale=0.50, kind="biped"),
    "slinger": dict(speed=36, ms=740, scale=0.50, kind="biped"),
    "dino-rider": dict(speed=58, ms=860, scale=0.55, kind="mounted"),
}


def cycle(unit):
    u = UNITS[unit]
    return u["speed"] * u["ms"] / 1000 / (u["scale"] * PXU)


def palette(faction, unit):
    P = faction == "player"
    team = ("#14585c", "#22958f", "#4fc7b4") if P else ("#7a1524", "#c92f35", "#f0664f")
    skin = {"clubman": ("#a8573f", "#dd9160", "#f4b884"), "spearman": ("#5d2f28", "#935238", "#bf7a50"),
            "slinger": ("#b0644a", "#e6a06f", "#fac896"), "dino-rider": ("#7d412f", "#b87047", "#dc9a68")}[unit]
    hair = {"clubman": ("#43161a", "#7c2c1e", "#b04a26"), "spearman": ("#17131d", "#2c2430", "#51424e"),
            "slinger": ("#8a531f", "#cf9136", "#f3c869"), "dino-rider": ("#2b1a1c", "#4d3129", "#7a5138")}[unit]
    if not P:  # Gegner: aschfahle Haut, rabenschwarzes Haar, roter Schurz
        skin = {"clubman": ("#85504a", "#bb8069", "#d9a78b"), "spearman": ("#4c2c2f", "#7c4c44", "#a57060"),
                "slinger": ("#8f5a50", "#c79078", "#e4b89c"), "dino-rider": ("#663b36", "#9a6552", "#c08d73")}[unit]
        hair = ("#141019", "#2a2029", "#4f3b44")
    pelt = ("#3b2119", "#6b412a", "#94633c") if P else ("#4a1018", "#8c2329", "#bd4238")
    fur = ("#54331f", "#8f5f36", "#c0915a") if P else ("#33272a", "#5e4a47", "#8b7467")
    dino = ("#1f4a35", "#3f8a4d", "#86bf5c") if P else ("#5a1c22", "#ad4128", "#e2793a")
    belly = ("#a88b56", "#e3cf8c", "#f8edbb") if P else ("#a8784d", "#e6bd82", "#f9dfae")
    return {
        "skin": toon("Haut", *skin, 0.05, 5), "hair": toon("Haar", *hair, 0.10, 9),
        "fur": toon("Fell", *fur, 0.16, 11), "pelt": toon("Schurz", *pelt, 0.16, 11),
        "leather": toon("Leder", "#371c17", "#633322", "#8d5230", 0.10, 9),
        "bone": toon("Knochen", "#b08e68", "#ead6ab", "#fff5d8", 0.08, 8),
        "wood": toon("Holz", "#4c2a20", "#8c5732", "#bd8449", 0.14, 10),
        "stone": toon("Stein", "#494a55", "#81848a", "#b9bbb4", 0.14, 9),
        "flint": toon("Feuerstein", "#1f2430", "#434c5e", "#8f9fae", 0.12, 7),
        "hide": toon("Tierhaut", "#8f6640", "#cfa26a", "#efcf97", 0.12, 7),
        "team": toon("Teamfarbe", *team, 0.10, 8),
        "dino": toon("Echsenhaut", *dino, 0.08, 4), "belly": toon("Echsenbauch", *belly, 0.06, 4),
        "stripe": flat("Streifen", "#1c3f3d" if P else "#4d1626"),
        "eye": flat("Auge", "#fff8e6"), "dinoeye": flat("Echsenauge", "#ffd84a"),
        "paint": flat("Bemalung", team[1]), "line": flat("Linie", "#2a1518"),
        "ink": flat("Tusche", "#1d1216", ink=True), "mouth": flat("Mund", "#3d0f16"),
        "tongue": flat("Zunge", "#c4504f"), "smear": flat("Wischspur", "#fff0c4"),
    }


def smear(hu, pts, widths):
    pts, wid = resample(pts, widths, 8)
    part = Part("Wischspur", "smear", 0, shadow=False)
    part.tube(pts, wid, 0.12, V((0, 1, 0)))
    hu.done(part)


# ================================================================ Figuren
def clubman(kit, root, view, p):
    hu = Human(kit, root, view, p)
    c, k, h, CR, HR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.HR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage, dead)
    if rage > 0.5:
        hu.mouth(size=rage)
    beard, r = Part("Bart", "hair", 0.017), rng(5)
    for ring, (n, spread, z0, ln, wd) in enumerate(((9, 1.0, -0.10, 0.27, 0.075), (8, 0.85, -0.13, 0.33, 0.078),
                                                    (6, 0.6, -0.14, 0.40, 0.080))):
        for i in range(n):
            t = (i / (n - 1) * 2 - 1) * spread
            a = t * 1.75
            rad = 0.13 + ring * 0.026
            x, y = math.cos(a) * rad + 0.045, math.sin(a) * rad * 1.12
            zz = z0 + 0.13 * abs(t) ** 1.6
            l = ln * (1 - 0.45 * abs(t)) * r.uniform(0.9, 1.12)
            beard.lock(k(x, y, zz), k(x * 1.22 + 0.02, y * 0.86, zz - l) + back * (0.13 * sway + 0.03),
                       wd * (1 - 0.2 * abs(t)), KR @ V((0.035, 0.02 * t, 0)), 0.6, KR @ V((math.cos(a), math.sin(a), 0)))
    hu.done(beard)
    tache = Part("Schnurrbart", "hair", 0.014)
    for s in (-1, 1):
        for q, (yy, zz, ww) in enumerate(((0.185, -0.17, 0.046), (0.15, -0.21, 0.036))):
            tache.lock(k(0.262, s * 0.006, -0.066 - q * 0.012), k(0.15, s * yy, zz), ww, KR @ V((0.045, 0, 0.03)), 0.7)
    hu.done(tache)
    hu.locks(42, 11, (0.17, 0.30), (0.050, 0.074),
             lambda d: d * 0.55 + V((-0.75, 0, 0.30 if d.z > 0.2 else -0.55)), lambda d: d.x > 0.38 and d.z < 0.62)
    bone = Part("Haarknochen", "bone", 0.016, remesh=0.011, smooth=3)
    a, b = k(-0.13, -0.27, 0.27), k(-0.13, 0.27, 0.33)
    bone.limb([a, b], [0.026, 0.026])
    for e in (a, b):
        bone.ell(e + KR @ V((0.034, 0, 0.012)), 0.043)
        bone.ell(e + KR @ V((-0.030, 0, -0.014)), 0.043)
    hu.done(bone)

    fur, r = Part("Fellkragen", "fur", 0.019), rng(3)
    for rad, z, ln, n in ((0.43, 0.20, 0.27, 19), (0.35, 0.29, 0.25, 16), (0.25, 0.35, 0.21, 12)):
        for i in range(n):
            a = -math.pi + 2 * math.pi * (i + r.uniform(-0.25, 0.25)) / n
            front = math.cos(a)
            if front > 0.50:
                continue
            o = V((front * rad * 0.62 - 0.04, math.sin(a) * rad * 1.08, z))
            out = V((front * 0.5, math.sin(a) * 0.62, -0.72)).normalized()
            fur.lock(c(*o), c(*(o + out * ln * r.uniform(0.85, 1.25))) + back * 0.08 * sway + V((0, 0, 0.05 * bob)),
                     r.uniform(0.078, 0.10), CR @ V((front * 0.05, math.sin(a) * 0.07, 0.05)), 0.5,
                     CR @ V((front, math.sin(a), 0.5)))
    fur.ell(c(-0.13, 0, 0.23), (0.19, 0.36, 0.13), CR)
    for s, n in ((-1, "r"), (1, "l")):
        sh, el, _ = hu.arms[n]
        lift = V((0, 0, 0.32 * max(0.0, el.z - sh.z)))  # Fell hebt sich mit dem Arm
        fur.ell(c(*(V((-0.035, s * 0.40, 0.215)) + lift)), (0.205, 0.185, 0.175), CR)
        for i in range(11):
            a = 2 * math.pi * i / 11
            o = V((math.cos(a) * 0.17, s * 0.44 + math.sin(a) * 0.11, 0.27)) + lift
            d = V((math.cos(a) * 0.55, s * 0.55 + math.sin(a) * 0.25, -0.75)).normalized()
            fur.lock(c(*o), c(*(o + d * r.uniform(0.30, 0.38))) + back * 0.08 * sway, 0.082,
                     CR @ (V((d.x, d.y, 0.3)) * 0.075), 0.5, CR @ V((d.x, d.y, 0.4)))
    hu.done(fur)
    scarf = Part("Halstuch", "team", 0.019, remesh=0.013, smooth=4)
    ring = [c(math.cos(a) * 0.215 + 0.05, math.sin(a) * 0.235, 0.275 - 0.105 * math.cos(a) + 0.012 * math.sin(a * 5))
            for a in (2 * math.pi * i / 24 for i in range(25))]
    scarf.tube(ring, [0.062 + 0.012 * math.sin(i * 1.9) for i in range(25)], 0.85)
    scarf.ell(c(0.245, -0.10, 0.165), (0.06, 0.066, 0.06), CR)
    hu.done(scarf)
    tails = Part("Tuchzipfel", "team", 0.017)
    tails.lock(c(0.255, -0.10, 0.15), c(0.30, -0.16, -0.13) + V((-0.12 * sway, 0, 0.05 * bob)), 0.075, (0.04, 0, 0), 0.35, CR @ V((1, 0, 0)))
    tails.lock(c(0.255, -0.12, 0.15), c(0.22, -0.27, -0.07) + V((-0.16 * sway, 0, 0.06 * bob)), 0.065, (0.04, 0, 0), 0.35, CR @ V((1, -0.5, 0)))
    hu.done(tails)
    hu.skirt(((0.275, 0.02, 0.36, 17), (0.30, 0.07, 0.24, 15)))
    hu.belt()
    skull = Part("Schnalle", "bone", 0.014, remesh=0.010, smooth=3)
    skull.ell(h(0.31, -0.02, 0.135), (0.045, 0.085, 0.070), HR)
    skull.ell(h(0.32, -0.02, 0.070), (0.036, 0.050, 0.042), HR)
    hu.done(skull)
    holes = Part("Schaedelaugen", "line", 0, shadow=False)
    for s in (-1, 1):
        holes.ell(h(0.352, -0.02 + s * 0.034, 0.130), (0.012, 0.019, 0.021), HR)
    hu.done(holes)
    fangs = Part("Zahnkette", "bone", 0.010)
    for a in (-1.35, -1.05, -0.75, -0.45, 0.3, 0.55):
        q = V((math.cos(a) * 0.315, math.sin(a) * 0.348, 0.105))
        fangs.lock(h(*q), h(q.x * 1.05, q.y * 1.05, 0.0), 0.021, (0, 0, 0), 0.8)
    hu.done(fangs)
    hu.wraps()
    hu.cuffs()

    axis, ha = V(p["club"]).normalized(), hu.arms["r"][2]
    q = lambda t: ha + axis * t
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    around = lambda w: side * math.cos(w) + other * math.sin(w)
    club = Part("Keule", "wood", 0.026, remesh=0.015, smooth=4)
    club.tube(*resample([q(t) for t in (-0.20, -0.12, 0.10, 0.32, 0.54, 0.76, 0.88, 0.93)],
                        [0.066, 0.050, 0.054, 0.086, 0.150, 0.196, 0.172, 0.085], 5))
    club.ell(q(-0.20), 0.066)
    club.ell(q(0.90), 0.10)
    for t, a, rr in ((0.44, 0.6, 0.060), (0.62, 2.6, 0.075), (0.70, 4.6, 0.080), (0.80, 1.2, 0.075), (0.56, 5.6, 0.060)):
        club.ell(q(t) + around(a) * 0.135, rr)
    hu.done(club)
    spikes = Part("Steinsplitter", "stone", 0.015)
    for t, a in ((0.60, 0.1), (0.76, 0.9), (0.64, 1.7), (0.80, 2.4), (0.60, 3.3), (0.76, 4.0), (0.62, 4.9), (0.80, 5.5)):
        spikes.lock(q(t) + around(a) * 0.12, q(t + 0.02) + around(a) * 0.31, 0.054, (0, 0, 0), 0.8)
    hu.done(spikes)
    bind = Part("Keulenbindung", "leather", 0.012)
    for t in (0.20, 0.245, 0.29):
        bind.tube([q(t - 0.02), q(t), q(t + 0.02)], [0.070, 0.079, 0.074], 1, side)
    hu.done(bind)
    hu.grip("r", axis)
    hu.fist("l")
    hu.muscles()
    hu.cheek_paint()
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return q(0.95)


def spear(hu, ha, axis, front, rear, key="flint"):
    axis = V(axis).normalized()
    q = lambda t: ha + axis * t
    side = axis.orthogonal().normalized()
    shaft = Part("Schaft", "wood", 0.018)
    n = 14
    pts = [q(-rear + (front + rear) * i / n) + side * 0.010 * math.sin(i * 1.7) for i in range(n + 1)]
    shaft.tube(pts, [0.028 + 0.004 * math.sin(i * 2.3) for i in range(n + 1)], 1, side, 12)
    hu.done(shaft)
    tip = Part("Spitze", "flint" if key == "flint" else key, 0.018)
    tip.lock(q(front - 0.07), q(front + 0.36), 0.088, (0, 0, 0), 0.38, axis.cross(V((0, 1, 0))) + V((0, 0.35, 0)), 0.36)
    hu.done(tip)
    bind = Part("Spitzenbindung", "leather", 0.011)
    for t in (0.0, 0.035, 0.07):
        bind.tube([q(front - t - 0.015), q(front - t), q(front - t + 0.015)], [0.044, 0.050, 0.044], 1, side, 12)
    hu.done(bind)
    f = Part("Speerfedern", "team", 0.013)
    base = q(front - 0.12)
    for a in (-0.5, 0.3, 1.1):
        d = (V((-0.55, 0, -0.75)) + side * a * 0.35).normalized()
        f.lock(base, base + d * 0.24 + V((-0.12 * hu.p["sway"], 0, 0)), 0.042, side * 0.02, 0.35, (0, 1, 0))
    hu.done(f)
    return q(front + 0.36)


def spearman(kit, root, view, p):
    """Speerwaechterin: gross, schlank, aufrecht, Federkamm und bemalter Fellschild."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.185, 0.245, 0.235), belly=(0.165, 0.20, 0.23), pelvis=(0.18, 0.235, 0.17), pecs=0, traps=0.62,
                    neck=(0.090, 0.082), shoulder=0.285, delt=0.112, upper=(0.088, 0.092, 0.068), fore=(0.068, 0.080, 0.052),
                    arm=(0.36, 0.35), leg=(0.455, 0.44), thigh=(0.148, 0.128, 0.082), calf=(0.080, 0.092, 0.056),
                    foot=0.82, hip=0.115, hand=0.80),
               dict(size=0.86, jaw=0.78, nose=0.52, brow=0.62, ear=0.75, eye=1.18, lash=1.0, chin=0.85))
    c, k, h, CR, HR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.HR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage, dead)
    if rage > 0.5:
        hu.mouth(-0.105, 0.62 * rage, 0.195)
    else:
        ink = Inker(hu.head_ob, view, kit, root)
        ink.stroke([k(0.22, -0.055, -0.108), k(0.24, -0.01, -0.100), k(0.22, 0.04, -0.106)], 0.012)
        ink.done()
    # glatter Haarhelm, langer Zopf, Federkamm
    hair = Part("Haar", "hair", 0.018, remesh=0.013, smooth=5)
    z = 0.86
    hair.ell(k(-0.055, 0, 0.105), (0.212 * z, 0.205 * z, 0.19 * z), KR)
    for s in (-1, 1):
        hair.limb([k(0.07, s * 0.165, 0.10), k(0.03, s * 0.195, -0.04), k(0.01, s * 0.18, -0.16)], [0.06, 0.050, 0.022])
    hu.done(hair)
    braid = Part("Zopf", "hair", 0.016)
    root_, swing = k(-0.24, -0.02, 0.10), V((-0.22 * sway, 0, 0.06 * bob))
    pts, _ = resample([root_, root_ + V((-0.13, -0.05, -0.12)) + swing * 0.3, root_ + V((-0.17, -0.09, -0.42)) + swing * 0.7,
                       root_ + V((-0.14, -0.12, -0.72)) + swing * 1.2], [1] * 4, 3)
    for i, q in enumerate(pts):
        braid.ell(q + V((0, 0.022 * (-1) ** i, 0)), (0.062 - i * 0.002, 0.056, 0.058))
    hu.done(braid)
    band = Part("Zopfband", "team", 0.012)
    band.ell(pts[-1] - V((0, 0, 0.03)), (0.052, 0.052, 0.035))
    band.lock(pts[-1], pts[-1] + V((-0.05, -0.02, -0.17)) + swing * 0.3, 0.05, (0, 0, 0), 0.6)
    hu.done(band)
    crest = Part("Federkamm", "team", 0.017)
    for i in range(7):
        a = math.radians(-8 + i * 23)
        d = V((math.cos(a + 0.55), 0, math.sin(a + 0.55)))
        o = V((-0.055, 0, 0.115)) + d * 0.17
        l = 0.34 - 0.022 * abs(i - 2.5)
        crest.lock(k(*o), k(*(o + d * l)) + back * 0.09 * (sway + 0.4), 0.062, KR @ V((-0.03, 0, 0)), 0.30, KR @ V((0, 1, 0)), 0.55)
    hu.done(crest)
    tips = Part("Federspitzen", "bone", 0.011)
    for i in range(7):
        a = math.radians(-8 + i * 23)
        d = V((math.cos(a + 0.55), 0, math.sin(a + 0.55)))
        o = V((-0.055, 0, 0.115)) + d * 0.15
        tips.lock(k(*(o + V((0, -0.03, 0)))), k(*(o + d * 0.17 + V((0, -0.035, 0)))) + back * 0.04 * (sway + 0.4), 0.034, (0, 0, 0), 0.3, KR @ V((0, 1, 0)), 0.5)
    hu.done(tips)
    hoop = Part("Stirnband", "leather", 0.012)
    hoop.tube([k(math.cos(a) * 0.222 - 0.045, math.sin(a) * 0.213, 0.150 + 0.03 * math.cos(a)) for a in (2 * math.pi * i / 28 for i in range(29))],
              [0.026] * 29, 0.6, KR @ V((1, 0, 0)))
    hu.done(hoop)

    top = Part("Fellwams", "pelt", 0.020, remesh=0.016, smooth=5)
    top.ell(c(-0.025, 0, 0.0), (0.212, 0.262, 0.235), CR)
    for s in (-1, 1):
        top.ell(c(0.125, s * 0.095, 0.0), (0.115, 0.115, 0.105), CR)
    top.ell((c(0, 0, -0.25) + h(0.02, 0, 0.18)) / 2, (0.182, 0.215, 0.20), CR)
    hu.done(top)
    strap = Part("Schulterfell", "fur", 0.016)
    r = rng(4)
    for i in range(12):
        t = i / 11
        o = V((0.06 + 0.12 * math.sin(t * 3.1), 0.24 - 0.50 * t, 0.17 + 0.10 * math.sin(t * math.pi)))
        d = V((0.25, 0.15 * (0.5 - t), -1)).normalized()
        strap.lock(c(*o), c(*(o + d * r.uniform(0.15, 0.21))), 0.060, CR @ V((0.05, 0, 0.02)), 0.5, CR @ V((1, 0, 0.3)))
    for i in range(10):
        a = math.pi * (0.55 + 0.9 * i / 9)
        o = V((math.cos(a) * 0.17 - 0.03, math.sin(a) * 0.24, 0.23))
        strap.lock(c(*o), c(*(o + V((math.cos(a) * 0.11, math.sin(a) * 0.12, -0.24)))), 0.072, (0, 0, 0), 0.5, CR @ V((math.cos(a), math.sin(a), 0.4)))
    hu.done(strap)
    neck = Part("Zahnkette", "bone", 0.010)
    for a in (-1.1, -0.65, -0.2, 0.25, 0.7):
        o = V((math.cos(a) * 0.165 + 0.02, math.sin(a) * 0.17, 0.215))
        neck.lock(c(*o), c(o.x * 1.25, o.y * 1.15, 0.10), 0.024, (0, 0, 0), 0.8)
    hu.done(neck)
    hu.skirt(((0.225, 0.03, 0.40, 13), (0.245, 0.08, 0.25, 12)), width=(0.070, 0.088))
    hu.belt(0.232, 0.268, 0.135, 0.044)
    sash = Part("Schaerpe", "team", 0.015)
    sash.lock(h(0.245, -0.06, 0.14), h(0.31, -0.08, -0.36) + V((-0.2 * sway, 0, 0.05 * bob)), 0.085, (0.03, 0, 0), 0.25, HR @ V((1, 0, 0)), 0.6)
    hu.done(sash)
    hu.wraps(r=0.074)
    hu.cuffs("fur", 0.074, ((0.46, 9, 0.22), (0.32, 9, 0.18)), 0.050)

    sx = V(p["spear"]).normalized()
    tip = spear(hu, hu.arms["r"][2], sx, p.get("front", 1.02), p.get("rear", 0.86))
    hu.grip("r", sx, 0.032)
    # Schild: ovale Tierhaut mit Teamfarbe, haengt am linken Unterarm
    ha = hu.arms["l"][2]
    n = V(p["shield"]).normalized()
    M = Matrix.Translation(ha + n * 0.135) @ n.to_track_quat("X", "Z").to_matrix().to_4x4()
    m3 = M.to_3x3()
    if not dead:
        hu.fist("l")
    sh = Part("Schild", "hide", 0.026, remesh=0.017, smooth=5)
    sh.ell(M.translation, (0.055, 0.29, 0.44), m3)
    hu.done(sh)
    rim = Part("Schildrand", "wood", 0.016)
    rim.tube([M @ V((0.0, math.cos(a) * 0.285, math.sin(a) * 0.435)) for a in (2 * math.pi * i / 36 for i in range(37))], [0.034] * 37, 1, m3 @ V((1, 0, 0)), 10)
    hu.done(rim)
    face = Part("Schildbild", "team", 0, shadow=False)
    face.ell(M @ V((0.034, 0, 0)), (0.030, 0.205, 0.335), m3)
    hu.done(face)
    mark = Part("Schildzeichen", "eye", 0, shadow=False)
    spiral = []
    for i in range(34):
        a, rr = i * 0.36, 0.018 + i * 0.0042
        spiral.append(M @ V((0.068 - rr * 0.10, math.cos(a) * rr, math.sin(a) * rr * 1.45)))
    mark.tube(spiral, [0.019] * 34, 0.6, m3 @ V((1, 0, 0)), 8)
    hu.done(mark)
    danglers = Part("Schildfedern", "bone", 0.011)
    for y in (-0.10, 0.0, 0.10):
        o = M @ V((0.02, y, -0.42))
        danglers.lock(o, o + V((-0.10 * sway, 0, -0.20)), 0.040, (0, 0, 0), 0.35, m3 @ V((1, 0, 0)))
    hu.done(danglers)
    ink = Inker(hu.head_ob, view, kit, root, "paint")
    ink.stroke([k(0.24, -0.02, 0.012), k(0.17, -0.11, 0.0 - 0.02), k(0.06, -0.17, -0.02)], 0.022, 0.001)
    ink.done()
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return tip


def slinger(kit, root, view, p):
    """Steinschleuder: schlaksiger Bengel, Segelohren, Strohhaar, Beutel voller Steine."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.175, 0.225, 0.20), belly=(0.16, 0.19, 0.20), pelvis=(0.17, 0.21, 0.15), pecs=0, traps=0.6,
                    neck=(0.080, 0.075), shoulder=0.255, delt=0.098, upper=(0.074, 0.076, 0.060), fore=(0.060, 0.070, 0.048),
                    arm=(0.34, 0.33), leg=(0.36, 0.35), thigh=(0.118, 0.100, 0.074), calf=(0.072, 0.080, 0.050),
                    foot=1.02, hip=0.105, hand=0.92),
               dict(size=1.08, jaw=0.86, nose=0.78, brow=0.85, ear=1.55, eye=1.28, chin=0.75))
    c, k, h, CR, HR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.HR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage, dead)
    ink = Inker(hu.head_ob, view, kit, root)
    if rage > 0.5:
        hu.mouth(-0.118, 0.7 * rage, 0.20, 2)
    else:  # freches Grinsen
        ink.stroke([k(0.12, -0.15, -0.075), k(0.21, -0.075, -0.125), k(0.24, 0.02, -0.105)], 0.013)
    for y, zz in ((-0.115, -0.022), (-0.135, -0.045), (-0.150, -0.018)):
        ink.stroke([k(0.15, y - 0.008, zz), k(0.15, y, zz + 0.004), k(0.15, y + 0.008, zz)], 0.0085)
    ink.done()
    hu.locks(46, 23, (0.15, 0.27), (0.046, 0.066),
             lambda d: d + V((-0.18, 0, 0.42 if d.z > 0 else -0.35)), lambda d: d.x > 0.45 and d.z < 0.55)
    fringe, r = Part("Pony", "hair", 0.014), rng(9)
    for i in range(6):
        y = -0.15 + i * 0.058
        fringe.lock(k(0.10, y, 0.255), k(0.225 - abs(y) * 0.35, y * 1.12 - 0.03, 0.115 + r.uniform(-0.02, 0.03)), 0.046, KR @ V((0.05, 0, 0.02)), 0.6, KR @ V((1, 0, 0.3)))
    for s in (-1, 1):
        for x, l in ((0.085, 0.15), (0.045, 0.20), (0.0, 0.17)):
            fringe.lock(k(x, s * 0.178, 0.16), k(x + 0.02, s * 0.205, 0.13 - l), 0.040, KR @ V((0, s * 0.02, 0)), 0.55, KR @ V((0, s, 0)))
    hu.done(fringe)
    band = Part("Stirnband", "team", 0.014)
    band.tube([k(math.cos(a) * 0.236 - 0.030, math.sin(a) * 0.222, 0.165 + 0.015 * math.cos(a)) for a in (2 * math.pi * i / 28 for i in range(29))],
              [0.036] * 29, 0.6, KR @ V((1, 0, 0)))
    for dz, l in ((-0.10, 0.30), (0.04, 0.36)):
        o = k(-0.26, -0.03, 0.165)
        band.lock(o, o + back * l * (0.6 + 0.4 * sway) + V((0, -0.03, dz - 0.10 + 0.08 * bob)), 0.050, (0, 0, 0.03), 0.3, (0, 1, 0.3), 0.5)
    hu.done(band)

    vest = Part("Weste", "fur", 0.019, remesh=0.016, smooth=4)
    vest.ell(c(-0.045, 0, 0.0), (0.185, 0.250, 0.225), CR)
    vest.ell((c(-0.05, 0, -0.25) + h(-0.03, 0, 0.18)) / 2, (0.165, 0.21, 0.19), CR)
    hu.done(vest)
    trim, r = Part("Westenfransen", "fur", 0.015), rng(6)
    for i in range(14):
        a = math.pi * 2 * i / 14
        o = V((math.cos(a) * 0.16 - 0.04, math.sin(a) * 0.235, -0.16))
        trim.lock(c(*o), c(o.x * 1.15, o.y * 1.12, -0.36 - r.uniform(0, 0.05)) + V((-0.06 * sway, 0, 0)), 0.060, (0, 0, 0), 0.5, CR @ V((math.cos(a), math.sin(a), 0)))
    for s in (-1, 1):
        for i in range(7):
            a = 2 * math.pi * i / 7
            o = V((math.cos(a) * 0.09 - 0.03, s * (0.27 + 0.05 * math.sin(a)), 0.20))
            trim.lock(c(*o), c(*(o + V((math.cos(a) * 0.09, s * 0.12, -0.14)))), 0.054, CR @ V((0, s * 0.03, 0.03)), 0.5, CR @ V((math.cos(a), s, 0.4)))
    hu.done(trim)
    hu.skirt(((0.205, 0.0, 0.27, 12), (0.225, 0.05, 0.19, 11)), width=(0.066, 0.082))
    hu.belt(0.215, 0.248, 0.11, 0.036)
    bag = Part("Steinbeutel", "leather", 0.020, remesh=0.014, smooth=5)
    o = h(0.05, -0.29, -0.03) + V((-0.05 * sway, 0, 0.02 * bob))
    bag.ell(o, (0.125, 0.095, 0.125))
    bag.ell(o + V((0, 0, 0.10)), (0.105, 0.080, 0.045))
    hu.done(bag)
    peb = Part("Kiesel", "stone", 0.012)
    for x, y, zz, rr in ((-0.045, -0.01, 0.145, 0.050), (0.045, -0.02, 0.15, 0.046), (0.0, 0.03, 0.17, 0.048)):
        peb.ell(o + V((x, y, zz)), (rr, rr * 0.9, rr * 0.8))
    hu.done(peb)
    cord = Part("Beutelriemen", "leather", 0.010)
    cord.tube(*resample([c(0.02, 0.21, 0.19), c(0.16, 0.05, 0.10), c(0.17, -0.10, -0.08), o + V((0, 0, 0.13))], [0.020] * 4, 8), 0.6)
    hu.done(cord)
    hu.wraps("r", (0.55, 0.66, 0.77), 0.068)
    hu.wraps("l", (0.62, 0.74), 0.068, "team")
    wrap = Part("Fusslappen", "leather", 0.013)
    for n in ("r", "l"):
        _, kn, an, _ = hu.legs[n]
        d = (an - kn).normalized()
        for t in (0.45, 0.60, 0.75, 0.90):
            q = kn.lerp(an, t)
            wrap.tube([q - d * 0.030, q, q + d * 0.030], [0.078, 0.086, 0.076], 1, d.orthogonal())
    hu.done(wrap)

    # Schleuder: zwei Schnuere von der Hand zur Lederschlaufe mit Stein
    ha = hu.arms["r"][2]
    pouch = ha + V(p["sling"])
    slack = V(p.get("slack", (0, 0, 0)))
    rope = Part("Schnuere", "leather", 0.010)
    for off in (-0.022, 0.022):
        a, b = ha + V((0, off, 0)), pouch + V((off * 1.6, off, 0.02))
        rope.tube(*resample([a, a.lerp(b, 0.5) + slack, b], [0.014, 0.013, 0.014], 6), 1, None, 8)
    hu.done(rope)
    lap = Part("Schlaufe", "leather", 0.014)
    lap.ell(pouch, (0.095, 0.070, 0.060))
    hu.done(lap)
    if p.get("loaded", True):
        rock = Part("Schleuderstein", "stone", 0.017)
        rock.ell(pouch + V((0.005, -0.02, 0.040)), (0.078, 0.072, 0.070))
        hu.done(rock)
    axis = V(p["sling"]).normalized() if V(p["sling"]).length > 0.01 else V((0, 0, 1))
    hu.grip("r", axis.cross(V((0, 1, 0))).normalized() if abs(axis.y) < 0.9 else V((1, 0, 0)), 0.022)
    hu.fist("l", p.get("open", False))
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return pouch


def dino_rider(kit, root, view, p):
    """Raptor mit Streifen und Federkamm; darauf ein kleiner Haeuptling mit Schaedelhelm."""
    done = lambda part: part.build(root, kit)
    b, pitch = V(p["d_body"]), p["d_pitch"]
    B = frame(b, pitch, p.get("d_twist", 0), p.get("d_roll", 0))
    f = lambda *a: B @ V(a)
    BR = B.to_3x3()
    sway, bob, jaw = p["sway"], p["bounce"], p["jaw"]
    hx, hz, hp = p["d_head"]
    head = V((b.x + hx, 0, hz))
    N = frame(head, hp, p.get("d_look", 6))
    k, NR = lambda *a: N @ V(a), N.to_3x3()
    t1, t2 = p["tail"]
    tail = [f(-0.42, 0, 0.0), f(-0.78, 0.10 * t1, 0.04 + 0.35 * t2), f(-1.14, 0.26 * t1, 0.12 + 0.8 * t2), f(-1.36, 0.36 * t1, 0.22 + 1.1 * t2)]
    skin = Part("Echse", "dino", 0.032, remesh=0.021, smooth=7)
    skin.tube(*resample([*tail[::-1], f(-0.08, 0, 0.0), f(0.28, 0, 0.03), f(0.46, 0, 0.16), head + NR @ V((-0.20, 0, -0.10)), k(-0.05, 0, 0)],
                        [0.018, 0.070, 0.135, 0.225, 0.325, 0.285, 0.205, 0.160, 0.15], 7), 0.92)
    legs = {}
    for s, n in ((-1, "r"), (1, "l")):
        hip = f(-0.12, s * 0.18, -0.09)
        ft = V(p["d_foot_" + n])
        q = Matrix.Rotation(math.radians(p[f"d_foot_{n}_pitch"]), 3, "Y")
        an = ft + q @ V((-0.15, 0, 0.27))
        kn, an = ik(hip, an, 0.40, 0.36, (1, s * 0.35, 0.2))
        legs[n] = (hip, kn, an, ft, q)
        skin.limb([hip, hip.lerp(kn, 0.45), kn], [0.190, 0.180, 0.108])
        skin.limb([kn, kn.lerp(an, 0.3), an], [0.108, 0.098, 0.060])
        skin.limb([an, ft + q @ V((0, 0, 0.055))], [0.062, 0.060])
        for y, x in ((-0.085, 0.17), (0.0, 0.22), (0.085, 0.17)):
            skin.limb([ft + q @ V((0, 0, 0.055)), ft + q @ V((x, y, 0.040))], [0.056, 0.038])
        sh = f(0.40, s * 0.17, -0.06)
        el = sh + BR @ V((-0.05, s * 0.06, -0.17))
        ha = el + BR @ V((0.16, -s * 0.01, -0.02 + 0.06 * bob))
        skin.limb([sh, el], [0.075, 0.048])
        skin.limb([el, ha], [0.046, 0.036])
        legs[n] += (ha,)
    done(skin)
    skull = Part("Echsenkopf", "dino", 0.028, remesh=0.017, smooth=5)
    skull.ell(k(0.02, 0, 0.03), (0.215, 0.150, 0.155), NR)
    skull.limb([k(0.10, 0, 0.0), k(0.40, 0, -0.035)], [0.120, 0.082])
    for s in (-1, 1):
        skull.limb([k(0.01, s * 0.105, 0.150), k(0.20, s * 0.085, 0.095)], [0.045, 0.034])
        skull.ell(k(0.43, s * 0.040, 0.015), (0.045, 0.034, 0.036), NR)
    skull_ob = done(skull)
    J = N @ Matrix.Translation(V((0.0, 0, -0.085))) @ Matrix.Rotation(math.radians(8 + jaw * 34), 4, "Y")
    low = Part("Unterkiefer", "dino", 0.024, remesh=0.017, smooth=4)
    low.limb([J @ V((0.0, 0, 0)), J @ V((0.20, 0, -0.010)), J @ V((0.375, 0, 0.005))], [0.090, 0.070, 0.050])
    done(low)
    gum = Part("Rachen", "mouth", 0, shadow=False)
    gum.limb([k(0.06, 0, -0.085), k(0.12, 0, -0.10) * 0.5 + (J @ V((0.14, 0, 0.03))) * 0.5], [0.088, 0.085])
    done(gum)
    if jaw > 0.3:
        tongue = Part("Zunge", "tongue", 0.008, shadow=False)
        tongue.limb([J @ V((0.08, 0, 0.055)), J @ V((0.30, 0, 0.055))], [0.040, 0.028])
        done(tongue)
    teeth = Part("Zaehne", "bone", 0.009)
    for s in (-1, 1):
        for i in range(6):
            x = 0.15 + i * 0.053
            teeth.lock(k(x, s * (0.098 - i * 0.007), -0.085 - 0.004 * i), k(x + 0.008, s * (0.098 - i * 0.007), -0.085 - 0.075 + 0.006 * i), 0.022, (0, 0, 0), 0.8)
            if i < 5 and jaw > 0.3:
                teeth.lock(J @ V((x - 0.01, s * (0.060 - i * 0.005), 0.030)), J @ V((x - 0.01, s * (0.060 - i * 0.005), 0.095)), 0.017, (0, 0, 0), 0.8)
    for n in ("r", "l"):
        _, _, _, ft, q, ha = legs[n]
        for y, x in ((-0.085, 0.17), (0.0, 0.22), (0.085, 0.17)):
            teeth.lock(ft + q @ V((x + 0.01, y, 0.052)), ft + q @ V((x + 0.115, y * 1.15, 0.012)), 0.034, q @ V((0.01, 0, 0.022)), 0.8)
        for y in (-0.03, 0.03):
            teeth.lock(ha + V((0, y, 0)), ha + V((0.075, y * 1.4, -0.055)), 0.022, (0.02, 0, 0.01), 0.8)
    done(teeth)
    if p.get("dead"):
        ink = Inker(skull_ob, view, kit, root)
        ink.stroke([k(0.06, -0.2, 0.095), k(0.10, -0.2, 0.065), k(0.14, -0.2, 0.035)], 0.017)
        ink.stroke([k(0.06, -0.2, 0.035), k(0.10, -0.2, 0.065), k(0.14, -0.2, 0.095)], 0.017)
        ink.done()
    else:
        lid, eye, pup = Part("Echsenlid", "line", 0, shadow=False), Part("Echsenauge", "dinoeye", 0, shadow=False), Part("Schlitz", "line", 0, shadow=False)
        for s in (-1, 1):
            lid.ell(k(0.100, s * 0.108, 0.070), (0.064, 0.036, 0.055), NR)
            eye.ell(k(0.106, s * 0.120, 0.065), (0.050, 0.034, 0.042), NR)
            pup.ell(k(0.118, s * 0.146, 0.064), (0.013, 0.013, 0.034), NR)
        for part in (lid, eye, pup):
            done(part)
    belly = Part("Bauch", "belly", 0, remesh=0.021, smooth=6)
    belly.tube(*resample([f(-0.60, 0, -0.045), f(-0.08, 0, -0.050), f(0.27, 0, -0.030), f(0.47, 0, 0.10), head + NR @ V((-0.17, 0, -0.145))],
                         [0.13, 0.292, 0.262, 0.180, 0.120], 6), 0.90)
    done(belly)
    body = bpy.data.objects["Echse"]
    ink = Inker(body, view, kit, root, "stripe")
    for x, l, w in ((-1.18, 0.10, 0.020), (-1.00, 0.13, 0.026), (-0.80, 0.18, 0.032), (-0.60, 0.22, 0.036), (0.32, 0.20, 0.032), (0.46, 0.16, 0.028)):
        if x < -0.42:
            i = (-0.42 - x) / 1.04 * 3
            j = min(2, int(i))
            o = tail[j].lerp(tail[j + 1], i - j) + V((0, 0, 0.20 - 0.17 * i / 3))
        else:
            o = f(x, 0, 0.29 + (x - 0.3) * 0.5)
        ink.stroke([o + V((0.02, 0, 0.0)), o + V((-0.015, 0, -l * 0.5)), o + V((0.03, 0, -l))], w, 0.002)
    for n in ("r",):
        hip, kn, *_ = legs[n]
        for t in (0.15, 0.42, 0.68):
            q = hip.lerp(kn, t)
            ink.stroke([q + V((-0.17, 0, 0.07)), q + V((-0.09, 0, 0.0)), q + V((-0.01, 0, 0.015))], 0.026, 0.002)
    ink.done()
    ink = Inker(skull_ob, view, kit, root)
    ink.stroke([k(0.425, -0.1, 0.028), k(0.445, -0.1, 0.018), k(0.455, -0.1, 0.002)], 0.012)
    ink.done()
    crest = Part("Kamm", "team", 0.018)
    for i in range(6):
        t = i / 5
        o = k(0.05 - 0.20 * t, 0, 0.175 - 0.10 * t * t)
        d = NR @ V((-0.45 - 0.5 * t, 0, 0.85 - 0.5 * t)).normalized()
        crest.lock(o - d * 0.04, o + d * (0.27 - 0.05 * abs(i - 2)) + V((-0.08 * sway, 0, 0.05 * bob)), 0.052, (0, 0, 0.02), 0.30, (0, 1, 0), 0.5)
    e, d = tail[3], (tail[3] - tail[2]).normalized()
    for a in (-0.45, -0.15, 0.15, 0.45):
        crest.lock(e - d * 0.10, e + d * 0.26 + V((0, a * 0.12, a * 0.42)), 0.055, (0, 0, 0), 0.35, (0, 1, 0), 0.5)
    done(crest)
    spikes = Part("Rueckenzacken", "bone", 0.013)
    for i in range(6):
        q = i / 5
        o = f(-0.46, 0, 0.21).lerp(tail[2] + V((0, 0, 0.09)), q)
        spikes.lock(o - V((0, 0, 0.03)), o + V((-0.07, 0, 0.125 - 0.05 * q)), 0.046 - 0.014 * q, (0, 0, 0), 0.6)
    done(spikes)
    blanket = Part("Satteldecke", "team", 0.020)
    blanket.tube([f(x, 0, 0.012 + 0.02 * x) for x in (-0.24, -0.22, -0.05, 0.10, 0.12)], [0.355, 0.368, 0.370, 0.362, 0.350], 0.93, None, 36)
    done(blanket)
    border = Part("Deckenrand", "bone", 0.010)
    for x, rr in ((-0.215, 0.370), (0.095, 0.364)):
        border.tube([f(x + g, 0, 0.012 + 0.02 * x) for g in (-0.016, 0, 0.016)], [rr, rr + 0.012, rr], 0.93, None, 36)
    done(border)
    saddle = Part("Sattelfell", "fur", 0.017)
    r = rng(14)
    saddle.ell(f(-0.05, 0, 0.32), (0.21, 0.21, 0.085), BR)
    for i in range(16):
        a = 2 * math.pi * i / 16
        o = V((math.cos(a) * 0.16 - 0.05, math.sin(a) * 0.17, 0.345))
        saddle.lock(f(*o), f(o.x + math.cos(a) * 0.12, o.y + math.sin(a) * 0.15, 0.20 - r.uniform(0, 0.05)), 0.062, BR @ V((math.cos(a) * 0.03, math.sin(a) * 0.05, 0.02)), 0.5, BR @ V((math.cos(a), math.sin(a), 0.4)))
    done(saddle)

    # ------------------------------------------------------ Reiter (kleiner)
    sc = 0.66
    seat = bpy.data.objects.new("Reiter", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    S = B @ Matrix.Translation(V((-0.03, 0, 0.42))) @ Matrix.Rotation(-math.radians(pitch * 0.7), 4, "Y") @ Matrix.Diagonal((sc, sc, sc, 1)) @ Matrix.Translation(V((0, 0, -0.74)))
    seat.matrix_local = S
    kit2 = {**kit, "ink_scale": 1.25}
    vr = (S.to_3x3().inverted() @ V(view)).normalized()
    rp = {**RIDER, **p["rider"]}
    hu = Human(kit2, seat, vr, rp,
               dict(chest=(0.215, 0.285, 0.23), belly=(0.215, 0.25, 0.21), pelvis=(0.19, 0.23, 0.16), pecs=0.8, traps=0.75,
                    neck=(0.11, 0.10), shoulder=0.32, delt=0.135, upper=(0.105, 0.112, 0.080), fore=(0.082, 0.102, 0.066),
                    arm=(0.32, 0.31), leg=(0.32, 0.30), thigh=(0.145, 0.130, 0.090), calf=(0.088, 0.096, 0.064), foot=0.9, hip=0.14, hand=0.95),
               dict(size=1.08, jaw=0.95, nose=1.15, brow=0.9, ear=0.9, eye=1.05))
    c, K, h, CR, HR, KR = hu.c, hu.k, hu.h, hu.CR, hu.HR, hu.KR
    hu.body()
    hu.head(rp["rage"], p.get("dead", False))
    if rp["rage"] > 0.5:
        hu.mouth(-0.135, 0.8 * rp["rage"], 0.21)
    goatee = Part("Kinnbart", "hair", 0.015)
    for y in (-0.10, -0.05, 0.0, 0.05, 0.10):
        goatee.lock(K(0.17, y, -0.15), K(0.22, y * 0.5, -0.38 + abs(y)) + V((-0.12 * sway, 0, 0)), 0.050, KR @ V((0.03, 0, 0)), 0.6)
    hu.done(goatee)
    hair = Part("Nackenhaar", "hair", 0.016)
    for i in range(11):
        a = math.pi * (0.45 + 1.1 * i / 10)
        o = V((math.cos(a) * 0.17 - 0.04, math.sin(a) * 0.17, 0.04))
        hair.lock(K(*o), K(o.x * 1.35 - 0.05, o.y * 1.25, -0.28) + V((-0.16 * sway, 0, 0.05 * bob)), 0.062, (0, 0, 0), 0.6, KR @ V((math.cos(a), math.sin(a), 0)))
    hu.done(hair)
    helm = Part("Schaedelhelm", "bone", 0.021, remesh=0.014, smooth=4)
    helm.ell(K(-0.035, 0, 0.165), (0.235, 0.225, 0.165), KR)
    helm.limb([K(0.10, 0, 0.215), K(0.33, 0, 0.160)], [0.115, 0.062])
    for s in (-1, 1):
        helm.ell(K(0.05, s * 0.19, 0.11), (0.09, 0.040, 0.075), KR)
    hu.done(helm)
    hole = Part("Helmaugen", "line", 0, shadow=False)
    for s in (-1, 1):
        hole.ell(K(0.155, s * 0.115, 0.245), (0.046, 0.026, 0.034), KR)
        hole.ell(K(0.375, s * 0.030, 0.185), (0.014, 0.013, 0.013), KR)
    hu.done(hole)
    horn = Part("Hoerner", "bone", 0.017)
    for s in (-1, 1):
        horn.tube(*resample([K(-0.04, s * 0.17, 0.25), K(-0.02, s * 0.33, 0.33), K(0.06, s * 0.39, 0.50)], [0.062, 0.046, 0.006], 6))
    hu.done(horn)
    scarf = Part("Kragen", "team", 0.016)
    r = rng(2)
    for i in range(16):
        a = 2 * math.pi * i / 16
        o = V((math.cos(a) * 0.15 + 0.01, math.sin(a) * 0.19, 0.25))
        scarf.lock(c(*o), c(o.x * 1.75, o.y * 1.65, 0.04 - r.uniform(0, 0.05)) + V((-0.08 * sway, 0, 0.03 * bob)), 0.068, CR @ V((math.cos(a) * 0.04, math.sin(a) * 0.05, 0.03)), 0.35, CR @ V((math.cos(a), math.sin(a), 0.5)), 0.5)
    hu.done(scarf)
    hu.skirt(((0.235, 0.03, 0.24, 14), (0.25, 0.07, 0.17, 12)), width=(0.066, 0.082))
    hu.belt(0.245, 0.272, 0.115, 0.042)
    hu.wraps(r=0.085)
    hu.cuffs("fur", 0.082, ((0.40, 9, 0.19),), 0.052)
    tip = spear(hu, hu.arms["r"][2], rp["spear"], 1.10, 0.62, "bone")
    hu.grip("r", rp["spear"], 0.032)
    hu.fist("l")
    rein = Part("Zuegel", "leather", 0.010)
    a = S @ hu.arms["l"][2]
    for s in (-1, 1):
        e = k(0.16, s * 0.105, -0.06)
        rein.tube(*resample([a, a.lerp(e, 0.5) - V((0, 0, 0.09)), e], [0.014] * 3, 8), 1, None, 8)
    done(rein)
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return S @ tip


BUILD = {"clubman": clubman, "spearman": spearman, "slinger": slinger, "dino-rider": dino_rider}

# ================================================================= Posen
BASE = dict(pelvis_pitch=6, pelvis_twist=0, chest_pitch=14, chest_twist=4, chest_roll=0, head_pitch=2, head_twist=8, head_roll=0,
            elbow_r=(-0.5, -0.5, -0.8), elbow_l=(-0.7, 0.5, 0.1), foot_r_pitch=0, foot_l_pitch=0, sway=0.0, bounce=0.0, rage=0.35)
STAND = {
    "clubman": {**BASE, "pelvis": (0, 0, 0.74), "chest": (0.07, 0, 1.24), "head": (0.24, -0.02, 1.70),
                "hand_r": (0.36, -0.52, 1.02), "club": (-0.80, -0.30, 0.72), "hand_l": (0.22, 0.52, 0.80),
                "foot_r": (-0.20, -0.20, 0), "foot_l": (0.24, 0.20, 0)},
    "spearman": {**BASE, "pelvis": (0, 0, 0.97), "chest": (0.04, 0, 1.43), "chest_pitch": 5, "chest_twist": 10,
                 "head": (0.12, -0.01, 1.86), "head_pitch": 0, "hand_r": (0.20, -0.42, 1.16), "spear": (0.13, -0.05, 1.0),
                 "hand_l": (0.36, 0.30, 1.14), "elbow_l": (-0.4, 0.8, -0.5), "shield": (0.80, -0.42, 0.05),
                 "foot_r": (-0.16, -0.13, 0), "foot_l": (0.17, 0.13, 0), "front": 0.98, "rear": 1.02},
    "slinger": {**BASE, "pelvis": (0, 0, 0.77), "chest": (0.10, 0, 1.13), "chest_pitch": 20, "head": (0.24, -0.02, 1.50),
                "hand_r": (0.30, -0.40, 0.92), "sling": (0.03, -0.02, -0.42), "hand_l": (0.30, 0.34, 0.86),
                "foot_r": (-0.18, -0.13, 0), "foot_l": (0.20, 0.13, 0)},
}
RIDER = {**BASE, "pelvis": (0, 0, 0.74), "chest": (0.05, 0, 1.14), "chest_pitch": 10, "chest_twist": 14, "head": (0.14, -0.01, 1.54),
         "hand_r": (0.22, -0.48, 1.12), "spear": (0.42, -0.06, 0.90), "hand_l": (0.46, 0.10, 1.00),
         "foot_r": (0.16, -0.46, 0.14), "foot_l": (0.16, 0.46, 0.14), "knee_r": (1, -0.7, 0.4), "knee_l": (1, 0.7, 0.4)}
DINO = dict(d_body=(0.0, 0, 1.00), d_pitch=-4, d_head=(0.74, 1.56, 6), tail=(0.0, 0.0), jaw=0.05, sway=0.1, bounce=0.0,
            d_foot_r=(-0.16, -0.20, 0), d_foot_l=(0.20, 0.20, 0), d_foot_r_pitch=0, d_foot_l_pitch=0, rider={})
STANCE = 0.6


def add(v, *d):
    return tuple(a + b for a, b in zip(v, d))


def step(phase, length, toe=0.27, lift=0.115, roll=30):
    """Fuss relativ zur Huefte: am Boden gleitet er exakt mit dem Weg zurueck."""
    reach = length * STANCE / math.cos(math.radians(YAW)) / 2
    phase %= 1
    if phase < STANCE:
        t = phase / STANCE
        pitch = -14 * max(0, 1 - t * 5) + roll * max(0, (t - 0.72) / 0.28)
        return reach * (1 - 2 * t), toe * math.sin(math.radians(max(0, pitch))), pitch
    t = (phase - STANCE) / (1 - STANCE)
    e = t * t * (3 - 2 * t)
    return (-reach + 2 * reach * e, lift * math.sin(math.pi * t) + toe * 0.5 * (1 - t) ** 2,
            roll * (1 - t) ** 2 - 14 * t ** 2 + 14 * math.sin(math.pi * t))


def walk(unit, i):
    ph, L = i / 8, cycle(unit)
    s, co = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)
    down = math.cos(4 * math.pi * (ph - 0.06))
    flow = dict(sway=0.45 + 0.35 * math.sin(4 * math.pi * ph), bounce=0.5 * math.cos(4 * math.pi * (ph - 0.18)))
    if unit == "dino-rider":
        rx, rz, rp = step(ph, L, 0.20, 0.17, 34)
        lx, lz, lp = step(ph + 0.5, L, 0.20, 0.17, 34)
        z = -0.035 * down
        return {**DINO, **flow, "d_body": (0, 0, 1.0 + z), "d_pitch": -4 + 1.5 * s, "d_twist": 5 * co, "jaw": 0.08,
                "d_head": (0.76 + 0.03 * co, 1.56 + z * 0.3, 6 + 3 * down), "tail": (0.55 * s, 0.05 * down),
                "d_foot_r": (rx - 0.02, -0.16, rz), "d_foot_r_pitch": rp, "d_foot_l": (lx - 0.02, 0.16, lz), "d_foot_l_pitch": lp,
                "rider": dict(chest=(0.05 + 0.03 * down, 0, 1.14), chest_pitch=10 + 4 * down, head=(0.14 + 0.03 * down, -0.01, 1.54),
                              hand_r=(0.22, -0.48, 1.12 - 0.04 * down), sway=flow["sway"], bounce=flow["bounce"])}
    b = STAND[unit]
    rx, rz, rp = step(ph, L)
    lx, lz, lp = step(ph + 0.5, L)
    amp, w = {"clubman": (1.0, 0.11), "spearman": (0.62, 0.075), "slinger": (1.15, 0.085)}[unit]
    z = -0.032 * down * amp
    p = {**b, **flow, "pelvis": add(b["pelvis"], 0, -0.03 * s * amp, z), "pelvis_twist": -9 * co * amp,
         "chest": add(b["chest"], 0.02, -0.02 * s * amp, z * 1.2), "chest_pitch": b["chest_pitch"] + 3 + 2 * down,
         "chest_twist": b["chest_twist"] + 9 * co * amp, "chest_roll": 3 * s * amp,
         "head": add(b["head"], 0.03, 0, z * 0.9), "head_pitch": b["head_pitch"] + 2 - 3 * down, "head_twist": 8 - 3 * co,
         "foot_r": (rx, -w, rz), "foot_r_pitch": rp, "foot_l": (lx, w, lz), "foot_l_pitch": lp}
    if unit == "clubman":
        p.update(hand_r=(0.35 - 0.05 * co, -0.52, 1.02 + z * 1.6), club=(-0.80, -0.30, 0.72 + 0.05 * down),
                 hand_l=(0.20 + 0.27 * co, 0.50, 0.83 + 0.07 * abs(co) + z))
    elif unit == "spearman":
        p.update(hand_r=(0.20 - 0.07 * co, -0.42, 1.16 + z), spear=(0.13 - 0.05 * co, -0.05, 1.0),
                 hand_l=(0.36 + 0.05 * co, 0.30, 1.14 + z))
    else:
        p.update(hand_r=(0.18 - 0.22 * co, -0.38, 0.92 + 0.05 * abs(co) + z), sling=(-0.06 - 0.12 * s, -0.02, -0.40),
                 hand_l=(0.20 + 0.26 * co, 0.34, 0.90 + 0.06 * abs(co) + z))
    return p


FEET = dict(foot_r=(-0.24, -0.20, 0), foot_l=(0.28, 0.20, 0))
SWING = {
    "clubman": [
        dict(pelvis=(-0.05, 0, 0.71), chest=(-0.04, 0, 1.21), chest_pitch=2, chest_twist=22, head=(0.14, -0.02, 1.68),
             head_pitch=-2, hand_r=(-0.10, -0.62, 1.42), club=(-0.85, -0.20, 0.35), hand_l=(0.42, 0.42, 1.02), sway=-0.2, rage=0.5, **FEET),
        dict(pelvis=(-0.09, 0, 0.73), chest=(-0.12, 0, 1.24), chest_pitch=-8, chest_twist=30, head=(0.06, -0.02, 1.71),
             head_pitch=-10, hand_r=(-0.22, -0.52, 1.80), club=(-0.80, 0.05, 0.38), hand_l=(0.48, 0.40, 1.25), sway=-0.4,
             bounce=0.5, rage=0.8, foot_r=FEET["foot_r"], foot_l=(0.30, 0.20, 0.06), foot_l_pitch=-18),
        dict(pelvis=(-0.02, 0, 0.77), chest=(-0.03, 0, 1.29), chest_pitch=-4, chest_twist=20, head=(0.16, -0.02, 1.75),
             head_pitch=-12, hand_r=(0.02, -0.42, 1.90), club=(-0.80, 0.05, 0.34), hand_l=(0.46, 0.42, 1.18), sway=-0.1,
             bounce=0.9, rage=1.0, foot_l=(0.36, 0.20, 0.10), foot_l_pitch=-14, foot_r=FEET["foot_r"], foot_r_pitch=16),
        dict(pelvis=(0.09, 0, 0.73), chest=(0.20, 0, 1.24), chest_pitch=22, chest_twist=-6, head=(0.40, -0.02, 1.64),
             head_pitch=8, hand_r=(0.62, -0.30, 1.66), club=(0.62, 0.0, 0.62), hand_l=(0.10, 0.62, 1.05), sway=0.9,
             bounce=0.6, rage=1.0, foot_l=(0.44, 0.20, 0), foot_r_pitch=26, foot_r=(-0.24, -0.20, 0.10),
             smear=[(-0.62, -0.30, 2.30), (-0.05, -0.30, 2.46), (0.60, -0.30, 2.42), (1.12, -0.30, 2.16)], smear_w=[0.004, 0.055, 0.13, 0.17]),
        dict(pelvis=(0.12, 0, 0.62), chest=(0.32, 0, 1.03), chest_pitch=44, chest_twist=-16, head=(0.55, -0.02, 1.38),
             head_pitch=16, hand_r=(0.72, -0.16, 0.74), club=(0.80, 0.0, -0.32), hand_l=(-0.08, 0.68, 1.12), sway=0.4,
             bounce=-0.8, rage=1.0, foot_l=(0.46, 0.20, 0), foot_r_pitch=30, foot_r=(-0.24, -0.20, 0.13),
             smear=[(0.72, -0.24, 2.10), (1.12, -0.24, 1.72), (1.38, -0.24, 1.22), (1.46, -0.24, 0.74)], smear_w=[0.004, 0.06, 0.12, 0.16]),
        dict(pelvis=(0.12, 0, 0.60), chest=(0.32, 0, 1.00), chest_pitch=46, chest_twist=-18, head=(0.55, -0.02, 1.36),
             head_pitch=14, hand_r=(0.70, -0.16, 0.68), club=(0.80, 0.0, -0.36), hand_l=(-0.06, 0.66, 1.02),
             bounce=-0.3, rage=0.8, foot_l=(0.46, 0.20, 0), foot_r_pitch=28, foot_r=(-0.24, -0.20, 0.12)),
        dict(pelvis=(0.06, 0, 0.68), chest=(0.19, 0, 1.15), chest_pitch=28, chest_twist=-4, head=(0.38, -0.02, 1.57),
             head_pitch=6, hand_r=(0.56, -0.46, 0.90), club=(0.80, -0.30, 0.10), hand_l=(0.10, 0.58, 0.88), sway=-0.3,
             rage=0.45, foot_l=(0.36, 0.20, 0), foot_r=(-0.24, -0.20, 0.03), foot_r_pitch=9),
        dict(pelvis=(0.02, 0, 0.73), chest=(0.10, 0, 1.22), chest_pitch=17, chest_twist=2, head=(0.27, -0.02, 1.68),
             hand_r=(0.42, -0.54, 1.08), club=(-0.42, -0.42, 0.90), hand_l=(0.20, 0.52, 0.82), sway=-0.1, **FEET),
    ],
    # Speer senken, zurueckziehen, Ausfallschritt mit gestrecktem Stoss, zurueck
    "spearman": [
        dict(pelvis=(-0.04, 0, 0.93), chest=(-0.02, 0, 1.38), chest_twist=26, head=(0.08, -0.01, 1.82), hand_r=(-0.02, -0.44, 1.30),
             spear=(0.62, -0.02, 0.62), front=0.92, rear=0.80, hand_l=(0.46, 0.22, 1.20), sway=-0.1, rage=0.5),
        dict(pelvis=(-0.10, 0, 0.88), chest=(-0.12, 0, 1.33), chest_twist=42, chest_pitch=2, head=(0.00, -0.01, 1.76), hand_r=(-0.32, -0.40, 1.34),
             spear=(1, 0.02, 0.10), front=1.02, rear=0.62, hand_l=(0.44, 0.20, 1.18), sway=-0.4, rage=0.7),
        dict(pelvis=(-0.12, 0, 0.86), chest=(-0.16, 0, 1.31), chest_twist=48, chest_pitch=0, head=(-0.02, -0.01, 1.75), head_pitch=-4,
             hand_r=(-0.42, -0.38, 1.36), spear=(1, 0.02, 0.02), front=1.02, rear=0.56, hand_l=(0.42, 0.20, 1.16), sway=-0.5, rage=1.0,
             foot_l=(0.24, 0.13, 0.07), foot_l_pitch=-16),
        dict(pelvis=(0.10, 0, 0.82), chest=(0.18, 0, 1.24), chest_twist=0, chest_pitch=22, head=(0.36, -0.01, 1.64), head_pitch=6,
             hand_r=(0.40, -0.34, 1.26), spear=(1, 0.03, -0.03), front=0.76, rear=0.86, hand_l=(0.12, 0.42, 1.10), shield=(0.55, 0.45, 0.05),
             sway=0.8, rage=1.0, foot_l=(0.46, 0.13, 0.03), foot_l_pitch=-8, foot_r=(-0.30, -0.13, 0.05), foot_r_pitch=16),
        dict(pelvis=(0.18, 0, 0.72), chest=(0.34, 0, 1.10), chest_twist=-20, chest_pitch=34, head=(0.55, -0.01, 1.47), head_pitch=10,
             hand_r=(0.82, -0.20, 1.12), spear=(1, 0.03, -0.05), front=0.52, rear=1.08, hand_l=(-0.10, 0.50, 1.06), elbow_l=(-0.6, 0.6, -0.4), shield=(-0.2, 0.9, 0.05),
             sway=0.9, bounce=-0.5, rage=1.0, foot_l=(0.62, 0.13, 0), foot_r=(-0.38, -0.13, 0.12), foot_r_pitch=30,
             smear=[(0.10, 0.30, 1.24), (0.60, 0.30, 1.20), (1.10, 0.30, 1.14), (1.45, 0.30, 1.10)], smear_w=[0.004, 0.09, 0.14, 0.05]),
        dict(pelvis=(0.17, 0, 0.73), chest=(0.32, 0, 1.11), chest_twist=-18, chest_pitch=32, head=(0.53, -0.01, 1.49), head_pitch=8,
             hand_r=(0.78, -0.22, 1.12), spear=(1, 0.03, -0.05), front=0.54, rear=1.06, hand_l=(-0.08, 0.50, 1.06), elbow_l=(-0.6, 0.6, -0.4), shield=(-0.1, 0.9, 0.05),
             sway=0.2, rage=0.7, foot_l=(0.60, 0.13, 0), foot_r=(-0.36, -0.13, 0.10), foot_r_pitch=26),
        dict(pelvis=(0.08, 0, 0.86), chest=(0.14, 0, 1.30), chest_twist=4, chest_pitch=16, head=(0.28, -0.01, 1.72),
             hand_r=(0.34, -0.40, 1.16), spear=(0.80, 0.0, 0.42), front=0.80, rear=0.90, hand_l=(0.20, 0.42, 1.12), shield=(0.6, 0.2, 0.05),
             sway=-0.3, rage=0.4, foot_l=(0.38, 0.13, 0), foot_r=(-0.24, -0.13, 0.03), foot_r_pitch=9),
        dict(pelvis=(0.02, 0, 0.95), chest=(0.06, 0, 1.41), chest_pitch=8, head=(0.16, -0.01, 1.84), hand_r=(0.24, -0.42, 1.15),
             spear=(0.34, -0.03, 0.92), front=0.95, rear=0.98, hand_l=(0.32, 0.34, 1.13), sway=-0.1),
    ],
    # Schleuder kreist ueber dem Kopf, Wurf auf Bild 12
    "slinger": [
        dict(chest=(0.04, 0, 1.13), chest_pitch=10, chest_twist=20, head=(0.18, -0.02, 1.51), hand_r=(0.06, -0.46, 1.30), sling=(-0.42, -0.10, -0.06),
             hand_l=(0.44, 0.24, 1.10), sway=-0.1, rage=0.4),
        dict(pelvis=(-0.03, 0, 0.75), chest=(-0.02, 0, 1.13), chest_pitch=2, chest_twist=28, head=(0.12, -0.02, 1.52), head_pitch=-4, hand_r=(-0.04, -0.40, 1.68),
             sling=(-0.44, 0.0, 0.18), hand_l=(0.50, 0.22, 1.26), sway=-0.3, rage=0.6),
        dict(pelvis=(-0.05, 0, 0.77), chest=(-0.05, 0, 1.15), chest_pitch=-2, chest_twist=30, head=(0.10, -0.02, 1.54), head_pitch=-8, hand_r=(0.00, -0.34, 1.76),
             sling=(0.34, 0.0, 0.34), hand_l=(0.52, 0.20, 1.34), open=True, sway=0.2, bounce=0.5, rage=0.8, foot_l=(0.26, 0.13, 0.08), foot_l_pitch=-16,
             smear=[(-0.50, -0.26, 1.98), (-0.20, -0.26, 2.24), (0.22, -0.26, 2.20)], smear_w=[0.004, 0.055, 0.085]),
        dict(pelvis=(-0.02, 0, 0.77), chest=(0.00, 0, 1.15), chest_pitch=4, chest_twist=20, head=(0.16, -0.02, 1.53), head_pitch=-6, hand_r=(-0.10, -0.40, 1.66),
             sling=(-0.42, 0.0, 0.10), hand_l=(0.50, 0.24, 1.28), open=True, sway=0.4, bounce=0.6, rage=1.0, foot_l=(0.34, 0.13, 0.05), foot_l_pitch=-12),
        dict(pelvis=(0.10, 0, 0.70), chest=(0.24, 0, 1.03), chest_pitch=32, chest_twist=-18, head=(0.44, -0.02, 1.37), head_pitch=2, hand_r=(0.52, -0.40, 1.62),
             sling=(0.42, 0.0, 0.16), loaded=False, hand_l=(-0.06, 0.42, 1.00), open=True, sway=0.9, bounce=-0.4, rage=1.0,
             foot_l=(0.40, 0.13, 0), foot_r=(-0.24, -0.13, 0.12), foot_r_pitch=30,
             smear=[(-0.40, 0.2, 2.12), (0.10, 0.2, 2.26), (0.62, 0.2, 2.16), (1.0, 0.2, 1.84)], smear_w=[0.004, 0.06, 0.09, 0.07]),
        dict(pelvis=(0.11, 0, 0.68), chest=(0.27, 0, 1.00), chest_pitch=38, chest_twist=-24, head=(0.48, -0.02, 1.33), head_pitch=0, hand_r=(0.66, -0.12, 1.02),
             sling=(0.30, 0.02, -0.26), loaded=False, hand_l=(-0.10, 0.44, 1.02), open=True, sway=0.4, rage=0.7,
             foot_l=(0.40, 0.13, 0), foot_r=(-0.24, -0.13, 0.12), foot_r_pitch=30),
        dict(pelvis=(0.05, 0, 0.74), chest=(0.18, 0, 1.08), chest_pitch=28, chest_twist=-10, head=(0.35, -0.02, 1.43), hand_r=(0.48, -0.26, 0.86),
             sling=(0.10, 0.0, -0.40), loaded=False, hand_l=(0.10, 0.38, 0.92), sway=-0.2, foot_l=(0.28, 0.13, 0), foot_r=(-0.20, -0.13, 0.03), foot_r_pitch=9),
        dict(pelvis=(0.02, 0, 0.77), chest=(0.12, 0, 1.12), chest_pitch=22, head=(0.27, -0.02, 1.49), hand_r=(0.36, -0.36, 0.90),
             sling=(0.04, -0.02, -0.42), hand_l=(0.24, 0.34, 0.88), sway=-0.1),
    ],
}
DINO_ATTACK = [
    dict(d_body=(-0.06, 0, 0.97), d_pitch=-8, d_head=(0.62, 1.60, 0), jaw=0.3, tail=(0.1, -0.06), sway=-0.1,
         rider=dict(hand_r=(0.00, -0.50, 1.30), spear=(0.75, -0.05, 0.50), chest_twist=24)),
    dict(d_body=(-0.14, 0, 0.96), d_pitch=-15, d_head=(0.52, 1.66, -8), jaw=0.7, tail=(0.2, -0.12), sway=-0.3, bounce=0.4,
         rider=dict(hand_r=(-0.22, -0.46, 1.48), spear=(1, 0, 0.16), chest_twist=34, chest_pitch=0, rage=0.8)),
    dict(d_body=(-0.14, 0, 1.00), d_pitch=-20, d_head=(0.50, 1.74, -14), jaw=1.0, tail=(0.2, -0.15), sway=-0.2, bounce=0.8,
         rider=dict(hand_r=(-0.30, -0.42, 1.52), spear=(1, 0, 0.04), chest_twist=38, chest_pitch=-2, rage=1.0)),
    dict(d_body=(0.06, 0, 0.96), d_pitch=0, d_head=(0.76, 1.50, 8), jaw=1.0, tail=(-0.1, 0.05), sway=0.7, bounce=0.3,
         d_foot_l=(0.34, 0.20, 0.03), rider=dict(hand_r=(0.36, -0.40, 1.36), spear=(1, 0, -0.12), chest_twist=6, chest_pitch=22, chest=(0.12, 0, 1.12), head=(0.26, -0.01, 1.48), rage=1.0)),
    dict(d_body=(0.16, 0, 0.88), d_pitch=9, d_head=(0.80, 1.22, 16), jaw=0.55, tail=(-0.2, 0.14), sway=0.8, bounce=-0.6,
         d_foot_l=(0.42, 0.20, 0), d_foot_r=(-0.24, -0.20, 0.05), d_foot_r_pitch=18,
         rider=dict(hand_r=(0.66, -0.26, 1.18), spear=(1, 0, -0.42), chest_twist=-14, chest_pitch=34, chest=(0.18, 0, 1.08), head=(0.36, -0.01, 1.41), rage=1.0),
         smear=[(0.40, 0.5, 2.25), (1.10, 0.5, 2.10), (1.36, 0.5, 1.66), (1.50, 0.5, 1.20)], smear_w=[0.004, 0.06, 0.10, 0.08]),
    dict(d_body=(0.15, 0, 0.88), d_pitch=8, d_head=(0.79, 1.20, 18), jaw=0.05, tail=(-0.2, 0.12), sway=0.3,
         d_foot_l=(0.42, 0.20, 0), d_foot_r=(-0.24, -0.20, 0.04), d_foot_r_pitch=16,
         rider=dict(hand_r=(0.62, -0.28, 1.16), spear=(1, 0, -0.42), chest_twist=-10, chest_pitch=30, chest=(0.16, 0, 1.09), head=(0.33, -0.01, 1.43), rage=0.7)),
    dict(d_body=(0.07, 0, 0.94), d_pitch=2, d_head=(0.78, 1.40, 12), jaw=0.05, tail=(0.0, 0.05), sway=-0.2, d_foot_l=(0.30, 0.20, 0),
         rider=dict(hand_r=(0.40, -0.40, 1.12), spear=(0.85, -0.03, 0.25), chest_twist=4, chest_pitch=18)),
    dict(d_body=(0.02, 0, 0.99), d_pitch=-3, d_head=(0.75, 1.53, 7), jaw=0.05, sway=-0.1),
]


def tumble(b, i):
    """Treffer und Sturz eines Fusskaempfers aus der Grundhaltung b: Pose, Sturzmatrix, Mischfunktion."""
    hit = i < 20
    b = dict(b)
    if hit:
        a, ang = (0.65, 1.0, 0.6, 0.25)[i - 16], 0
    else:
        j = i - 20
        a = (0.9, 1.2, 1.0, 0.8, 0.5, 0.15, 0.1, 0.0)[j]
        ang = (7, 17, 32, 52, 73, 90, 86, 89)[j]
    p = {**b, "pelvis": add(b["pelvis"], -0.05 * a, 0, -0.05 * a), "chest": add(b["chest"], -0.17 * a, 0, -0.03 * a),
         "chest_pitch": b["chest_pitch"] - 24 * a, "chest_twist": b["chest_twist"] - 16 * a, "head": add(b["head"], -0.30 * a, 0, -0.05 * a),
         "head_pitch": b["head_pitch"] - 16 * a, "hand_l": add(b["hand_l"], 0.14 * a, 0.12 * a, 0.26 * a), "sway": 0.9 * a, "bounce": 0.7 * a,
         "rage": 0.35 + 0.6 * min(1, a), "open": True}
    if hit:
        return p, Matrix(), None
    q = min(1, ang / 85)          # Uebergang in die liegende Haltung
    mix = lambda u, w: tuple(x + (y - x) * q for x, y in zip(u, w))
    zc, zp = b["chest"][2], b["pelvis"][2]
    p.update(chest=mix(p["chest"], (-0.02, 0, zc)), chest_pitch=p["chest_pitch"] * (1 - q), head=mix(p["head"], (0.02, -0.03, b["head"][2] + 0.02)),
             head_pitch=p["head_pitch"] * (1 - q) - 8 * q, pelvis=mix(p["pelvis"], (0, 0, zp)), pelvis_pitch=0,
             foot_r=mix(b["foot_r"], (0.10, -0.20, 0.04)), foot_l=mix(b["foot_l"], (0.30, 0.20, 0.20)), foot_r_pitch=-20 * q, foot_l_pitch=10 * q,
             hand_l=mix(p["hand_l"], (0.02, 0.62, zc + 0.10)), hand_r=mix(p["hand_r"], (-0.12, -0.58, zc - 0.10)),
             elbow_l=(0.2, 0.9, -0.3), rage=0.9 if ang < 60 else 0.2, dead=ang > 60)
    th = math.radians(ang)
    F = Matrix.Translation(V((1.20 * math.sin(th), 0, 0.33 * math.sin(th)))) @ Matrix.Rotation(-th, 4, "Y")
    return p, F, mix


def reaction(unit, i):
    """16-19 Treffer, 20-27 Tod. Liefert Pose und Sturzmatrix."""
    hit = i < 20
    if unit == "dino-rider":
        if hit:
            a = (0.65, 1.0, 0.6, 0.25)[i - 16]
            return {**DINO, "d_body": (-0.12 * a, 0, 1.0 - 0.06 * a), "d_pitch": -4 - 9 * a, "d_head": (0.74 - 0.20 * a, 1.56 + 0.05 * a, 6 - 22 * a),
                    "jaw": 0.8 * a, "tail": (0.4 * a, -0.10 * a), "sway": 0.8 * a, "bounce": 0.5 * a,
                    "rider": dict(chest=(0.05 - 0.14 * a, 0, 1.14), chest_pitch=10 - 26 * a, head=(0.14 - 0.24 * a, -0.01, 1.54 - 0.03 * a),
                                  head_pitch=2 - 14 * a, hand_l=(0.40, 0.2, 1.0 + 0.2 * a), rage=0.35 + 0.6 * a)}, Matrix()
        t = (0.12, 0.30, 0.52, 0.74, 0.92, 1.0, 0.97, 1.0)[i - 20]
        flop = max(0, (t - 0.3) / 0.7)
        F = Matrix.Translation(V((0.10 * t, 0, 0.0)))
        return {**DINO, "d_body": (-0.02, 0, 1.0 - 0.67 * t), "d_pitch": -10 + 12 * t, "d_roll": 26 * flop,
                "d_head": (0.70 + 0.12 * flop, 1.62 - 1.45 * flop ** 1.3, -14 + 22 * flop), "jaw": 0.9 - 0.55 * flop, "tail": (0.3 + 0.4 * flop, 0.05 - 0.17 * flop),
                "sway": 0.8 * (1 - t), "bounce": 0.6 * (1 - t), "dead": i >= 23,
                "d_foot_r": (-0.10 + 0.42 * flop, -0.24 - 0.16 * flop, 0.02), "d_foot_l": (0.22 + 0.22 * flop, 0.22, 0.0),
                "rider": dict(chest=(0.05 - 0.10 * (1 - flop) + 0.30 * flop, -0.02 * flop, 1.14 - 0.20 * flop), chest_pitch=-10 + 62 * flop, chest_roll=8 * flop,
                              head=(0.02 + 0.68 * flop, -0.04 * flop, 1.54 - 0.50 * flop), head_pitch=-10 + 62 * flop, hand_l=(0.40, 0.30, 1.05 - 0.45 * flop),
                              hand_r=(0.26 + 0.28 * flop, -0.50, 1.12 - 0.52 * flop), spear=(0.42 + 0.6 * flop, -0.25 * flop, 0.90 - 0.92 * flop), rage=0.9 if i < 23 else 0.2)}, F
    b, zp = STAND[unit], STAND[unit]["pelvis"][2]
    p, F, mix = tumble(b, i)
    if hit:
        return p, F
    if unit == "clubman":
        p["club"] = mix(b["club"], (-0.08, -0.45, 0.70))
    if unit == "spearman":
        p.update(spear=mix(b["spear"], (-0.06, -0.10, 1.0)), front=0.62, rear=1.10, hand_l=mix(p["hand_l"], (0.12, 0.40, zp + 0.10)), shield=mix(b["shield"], (0.95, 0.2, 0.1)))
    if unit == "slinger":
        p["sling"] = mix(b["sling"], (-0.08, -0.14, 0.38))
    return p, F


def pose(unit, i):
    if i < 8:
        return walk(unit, i), Matrix()
    if i < 16:
        if unit == "dino-rider":
            a = DINO_ATTACK[i - 8]
            return {**DINO, **a}, Matrix()
        return {**STAND[unit], **SWING[unit][i - 8]}, Matrix()
    return reaction(unit, i)


def build(unit, kit, i, pose, builders, shift=0.0):
    p, F = pose(unit, i)
    root = bpy.data.objects.new(unit, None)
    bpy.context.collection.objects.link(root)
    if shift:
        F = Matrix.Translation(V((shift, 0, 0))) @ F
    M = Y0 @ F
    root.matrix_world = M
    view = (M.to_3x3().inverted() @ WORLD_VIEW).normalized()
    tip = M @ builders[unit](kit, root, view, p)
    return [round(128 + tip.x * PXU, 3), round(256 * 0.92 - tip.z * PXU, 3)]


def main(builders, palette, pose, shifts):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--unit", required=True, choices=list(builders))
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--frames", default="0-27")
    ap.add_argument("--factions", default="player,enemy")
    ap.add_argument("--save")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    reset()
    sc = stage(a.size, ORTHO)
    sides = a.factions.split(",")
    kits = {s: palette(s, a.unit) for s in sides}
    todo = []
    for part in a.frames.split(","):
        lo, _, hi = part.partition("-")
        todo += range(int(lo), int(hi or lo) + 1)
    sockets = {}
    for f in todo:
        clear_figure()
        sockets[f] = build(a.unit, kits[sides[0]], f, pose, builders, shifts.get(a.unit, 0))
        for s in sides:
            for ob in bpy.data.objects:
                if ob.type == "MESH":
                    ob.data.materials[0] = kits[s][ob["farbe"]]
            d = os.path.join(os.path.abspath(a.out), a.unit + ("-enemy" if s == "enemy" else ""))
            os.makedirs(d, exist_ok=True)
            sc.render.filepath = os.path.join(d, f"{f:02d}.png")
            bpy.ops.render.render(write_still=True)
    with open(os.path.join(a.out, f"{a.unit}-sockets-{todo[0]}.json"), "w") as fh:
        json.dump(sockets, fh)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)


if __name__ == "__main__":
    # der lange Schwanz des Raptors braucht links Platz
    main(BUILD, palette, pose, {"dino-rider": 0.15})
