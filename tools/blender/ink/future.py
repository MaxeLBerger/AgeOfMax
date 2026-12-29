"""Zukunft im Tusche-Bilderbuch-Look: Laserinfanterie, Plasmaschuetze, Kampfmech, Titan.

blender -b --factory-startup -P tools/blender/ink/future.py -- --out DIR --unit mech
        [--size 512] [--frames 0-27 | 0,4,12] [--save datei.blend]

Bildfolge, Koordinaten und Ablauf wie in stone.py.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modern  # noqa: E402
from castle import CREW, ring, sun_sign  # noqa: E402
from human import Human  # noqa: E402
from inkkit import Inker, Part, V, flat, frame, ik, resample, rng, toon  # noqa: E402
from renaissance import facing, sheet  # noqa: E402
from stone import BASE, PXU, add, main, smear, step, tumble  # noqa: E402

UNITS = {
    "laser-soldier": dict(speed=48, ms=700, scale=0.50, kind="biped"),
    "plasma-trooper": dict(speed=42, ms=780, scale=0.50, kind="biped"),
    "mech": dict(speed=34, ms=900, scale=0.57, kind="mechanical-biped"),
    "super-heavy": dict(speed=31, ms=980, scale=0.57, kind="biped"),
}


def cycle(unit):
    u = UNITS[unit]
    return u["speed"] * u["ms"] / 1000 / (u["scale"] * PXU)


def palette(faction, unit):
    P = faction == "player"
    kit = modern.palette(faction, "grenadier")
    skin = {"laser-soldier": ("#8e4a3a", "#c98058", "#eaae80"), "plasma-trooper": ("#a85a44", "#e29a70", "#f8c398"),
            "mech": ("#5d2f28", "#935238", "#c07c52")}.get(unit, ("#a85a44", "#e29a70", "#f8c398"))
    hair = {"laser-soldier": ("#6a2560", "#b5489a", "#ec86c4"), "plasma-trooper": ("#3a2a26", "#6b4a3a", "#9c7558"),
            "mech": ("#17131d", "#2c2430", "#51424e")}.get(unit, ("#17131d", "#2c2430", "#51424e"))
    if not P:
        skin = ("#4c2c2f", "#7c4c44", "#a57060") if unit == "mech" else ("#85504a", "#bb8069", "#d9a78b")
        hair = ("#6e6a74", "#b2adb2", "#e4dfdb") if unit == "laser-soldier" else ("#141019", "#2a2029", "#4f3b44")
    kit.update({
        "skin": toon("Haut", *skin, 0.05, 5), "hair": toon("Haar", *hair, 0.10, 9),
        "shell": toon("Keramik", *(("#9a94a6", "#e3dedb", "#fffdf6") if P else ("#25212b", "#4b4451", "#8a808c")), 0.06, 4),
        "suit": toon("Anzug", *(("#2a3150", "#465379", "#8090b8") if P else ("#1b1820", "#35303a", "#665d69")), 0.08, 6),
        "glowc": flat("Energie", "#6ff0e2" if P else "#ff8a3c"), "glowl": flat("Energiekern", "#f0fffb" if P else "#fff0c4"),
        "plas": flat("Plasma", "#b07cff" if P else "#ff4f9a"), "plasl": flat("Plasmakern", "#f3e6ff" if P else "#ffe0ee"),
        "off": flat("Erloschen", "#4a4a58" if P else "#3a2a2c"),
    })
    if unit == "super-heavy":  # Roboter: der Koerper unter den Platten ist Stahl
        kit["skin"] = kit["suit"]
    return kit


# =============================================================== Bauteile
def zap(done, c, d, s=1.0, late=False, key="glowc", core="glowl"):
    """Energieblitz: Stern mit Ring; late zeigt Ring und Funken."""
    c, d = V(c), V(d).normalized()
    up = V((-d.z, 0, d.x)).normalized()
    if not late:
        f = Part("Energiestern", key, 0.013, shadow=False)
        for i in range(8):
            a = math.pi / 4 * i
            l = (0.40 if i == 0 else 0.20 if i % 2 == 0 else 0.13) * s
            e = d * math.cos(a) + up * math.sin(a)
            f.lock(c + d * 0.06 * s, c + d * 0.06 * s + e * l, 0.060 * s, (0, 0, 0), 0.6, (0, 1, 0), 0.3)
        done(f)
        k = Part("Sternkern", core, 0, shadow=False)
        k.ell(c + d * 0.06 * s + V((0, -0.09, 0)), 0.070 * s)
        k.lock(c + d * 0.06 * s + V((0, -0.09, 0)), c + d * 0.34 * s + V((0, -0.09, 0)), 0.034 * s, (0, 0, 0), 0.6, (0, 1, 0), 0.3)
        done(k)
        return
    r = Part("Energiering", key, 0.010, shadow=False)
    o = c + d * 0.14 * s
    side = V((0, 1, 0))
    r.tube(ring(lambda a: o + up * math.cos(a) * 0.15 * s + side * math.sin(a) * 0.15 * s, 24), [0.018 * s] * 25, 1, d, 8)
    for a, l in ((0.5, 0.30), (-0.4, 0.34), (0.05, 0.40)):
        e = d * math.cos(a) + up * math.sin(a)
        r.ell(c + e * l * s, 0.024 * s)
    done(r)


def plating(hu, pad="team", pad_r=0.05, chest=0.034):
    """Raumanzug: dunkle Unterlage, Keramikbrust, Schulterschalen, Arm- und Knieschalen."""
    c, h, CR, s = hu.c, hu.h, hu.CR, hu.s
    hu.trousers("suit", 0.018, 0.9)
    hu.sleeves("suit", 0.018, 0.9)
    belly = Part("Bauchring", "suit", 0.020, remesh=0.018, smooth=5)
    belly.ell((c(0, 0, -0.25) + h(0.02, 0, 0.18)) / 2, tuple(x + 0.02 for x in s["belly"]), CR)
    belly.ell(c(-0.02, 0, -0.04), tuple(x + 0.012 for x in s["chest"]), CR)
    hu.done(belly)
    b = Part("Brustschale", "shell", 0.026, remesh=0.017, smooth=5)
    q = s["chest"]
    b.ell(c(-0.01, 0, 0.08), (q[0] + chest, q[1] + chest * 0.9, q[2] * 0.80), CR)
    b.ell(c(0.05, 0, 0.0), (q[0] * 0.86, q[1] * 0.80, q[2] * 0.72), CR)
    hu.done(b)
    p = Part("Schulterschalen", pad, 0.022)
    rim = Part("Schulterrand", "gold", 0.010)
    g = Part("Armschalen", "shell", 0.018)
    for sg, n in ((-1, "r"), (1, "l")):
        sh, el, ha = hu.arms[n]
        r = s["delt"] + pad_r
        o = sh + CR @ V((0, sg * 0.02, 0.02))
        ax = (CR @ V((0, sg * 0.55, 0.85))).normalized()
        e1 = ax.orthogonal().normalized()
        e2 = ax.cross(e1)

        def cup(u, v, o=o, ax=ax, e1=e1, e2=e2, r=r):
            a, w = 2 * math.pi * u, 0.08 + 1.50 * v
            return o + ax * math.cos(w) * r + (e1 * math.cos(a) + e2 * math.sin(a)) * math.sin(w) * r * 1.04
        sheet(p, cup, 28, 8, 0.026)
        rim.tube([cup(i / 28, 1.0) for i in range(29)], [0.015] * 29, 1, ax, 8)
        d = (ha - el).normalized()
        w = s["fore"]
        g.tube([el.lerp(ha, t) for t in (0.22, 0.25, 0.60, 0.80, 0.83)], [w[1] + 0.020, w[1] + 0.036, w[1] + 0.030, w[2] + 0.036, w[2] + 0.018], 1, d.orthogonal(), 18)
    hu.done(p)
    hu.done(rim)
    hu.done(g)
    kn = Part("Knieschalen", pad, 0.016)
    for n in "rl":
        k = hu.legs[n][1]
        kn.ell(k + V((0.035, 0, 0)), (s["calf"][0] + 0.022, s["calf"][0] + 0.026, s["calf"][0] + 0.036))
    hu.done(kn)


def glow_rings(hu, key="glowc", t=0.45):
    r = Part("Leuchtringe", key, 0.006, shadow=False)
    for n in "rl":
        _, el, ha = hu.arms[n]
        d = (ha - el).normalized()
        o = el.lerp(ha, t)
        w = hu.s["fore"][1] + 0.040
        r.tube([o - d * 0.016, o, o + d * 0.016], [w, w + 0.006, w], 1, d.orthogonal(), 18)
    hu.done(r)


def frame_of(axis):
    axis = V(axis).normalized()
    up = V((-axis.z, 0, axis.x)).normalized()
    side = axis.cross(up)
    return axis, up, side, Matrix((axis, -side, up)).transposed()


def laser_rifle(hu, origin, axis, lit=True):
    """Schlankes Keramikgewehr mit leuchtendem Kristalllauf."""
    axis, up, side, rot = frame_of(axis)
    q = lambda t, z=0.0, y=0.0: origin + axis * t + up * z + V((0, y, 0))
    g = Part("Lasergehaeuse", "shell", 0.017)
    g.tube(*resample([q(-0.40, -0.05), q(-0.37, -0.04), q(-0.16, 0.02), q(0.02, 0.05), q(0.28, 0.055), q(0.36, 0.055)], [0.055, 0.080, 0.058, 0.078, 0.070, 0.045], 5), 0.62, side, 16)
    g.lock(q(-0.03, 0.02), q(-0.08, -0.13), 0.044, (0, 0, 0), 0.7, side, 0.6)
    hu.done(g)
    f = Part("Laserflosse", "team", 0.012)
    f.lock(q(0.06, 0.10), q(-0.20, 0.185), 0.070, up * 0.02, 0.3, side, 0.4)
    f.tube([q(0.20, 0.055), q(0.21, 0.055), q(0.25, 0.055), q(0.26, 0.055)], [0.076, 0.084, 0.084, 0.074], 0.8, side, 16)
    hu.done(f)
    r = Part("Laserschienen", "gun", 0.012)
    for z in (0.105, 0.005):
        r.tube([q(0.30, z), q(0.72, z), q(0.76, z + (0.012 if z > 0.05 else -0.012))], [0.020, 0.018, 0.020], 1, up, 10)
    hu.done(r)
    c = Part("Laserkristall", "glowc" if lit else "off", 0.008, shadow=False)
    c.tube([q(0.32, 0.055), q(0.36, 0.055), q(0.66, 0.055), q(0.74, 0.055)], [0.022, 0.032, 0.026, 0.004], 1, up, 12)
    c.ell(q(0.10, 0.055, -0.052), (0.045, 0.012, 0.020), rot)
    hu.done(c)
    return q(0.78, 0.055)


def plasma_gun(hu, origin, axis, charge=0.0, lit=True):
    """Bauchiger Plasmawerfer: Kugelkammer zwischen drei Klauen."""
    axis, up, side, rot = frame_of(axis)
    q = lambda t, z=0.0, y=0.0: origin + axis * t + up * z + V((0, y, 0))
    b = Part("Werfer", "gun", 0.018)
    b.tube([q(t, 0.06) for t in (-0.34, -0.32, -0.16, -0.14, 0.38, 0.40)], [0.070, 0.095, 0.105, 0.120, 0.115, 0.095], 1, up, 22)
    b.lock(q(-0.03, -0.02), q(-0.08, -0.17), 0.050, (0, 0, 0), 0.7, side, 0.6)
    hu.done(b)
    t = Part("Werfermantel", "shell", 0.014)
    t.tube([q(x, 0.06) for x in (0.13, 0.14, 0.31, 0.32)], [0.124, 0.145, 0.145, 0.124], 1, up, 24)
    hu.done(t)
    g = Part("Werferringe", "gold", 0.010)
    for x in (-0.24, 0.10, 0.39):
        g.tube([q(x - 0.018, 0.06), q(x, 0.06), q(x + 0.018, 0.06)], [0.105, 0.124, 0.105], 1, up, 22)
    hu.done(g)
    o = q(0.55, 0.06)
    p = Part("Plasmakugel", "plas" if lit else "off", 0.012, shadow=False)
    r = 0.105 + 0.045 * charge
    p.ell(o, r)
    hu.done(p)
    if lit:
        k = Part("Plasmalicht", "plasl", 0, shadow=False)
        k.ell(o - V(hu.view) * r * 0.92 + up * r * 0.30 - axis * r * 0.25, r * 0.36)
        hu.done(k)
    cl = Part("Klauen", "shell", 0.013)
    for a in (0.5, 2.6, 4.71):
        e = up * math.sin(a) + side * math.cos(a)
        cl.tube(*resample([q(0.36, 0.06) + e * 0.11, q(0.50, 0.06) + e * 0.180, q(0.65, 0.06) + e * 0.155, q(0.74, 0.06) + e * 0.08], [0.034, 0.032, 0.024, 0.006], 5), 0.8, None, 10)
    hu.done(cl)
    return q(0.74, 0.06)


# ================================================================ Figuren
def laser_soldier(kit, root, view, p):
    """Laserinfanteristin: wippender pinker Schopf, offener Keramikhelm mit Finnen, Raketenrucksack."""
    p = dict(p)
    ax = V(p["gun"]).normalized()
    if p.get("support"):
        p["hand_l"] = tuple(V(p["hand_r"]) + ax * p["support"] + V((0, 0.02, 0.02)))
    hu = Human(kit, root, view, p,
               dict(chest=(0.165, 0.215, 0.210), belly=(0.135, 0.165, 0.21), pelvis=(0.165, 0.215, 0.155), pecs=0, traps=0.5,
                    neck=(0.080, 0.074), shoulder=0.262, delt=0.098, upper=(0.074, 0.076, 0.058), fore=(0.060, 0.070, 0.048),
                    arm=(0.35, 0.34), leg=(0.405, 0.390), thigh=(0.124, 0.104, 0.074), calf=(0.072, 0.082, 0.056), foot=1.02, hip=0.108, hand=0.88, boots=True, glove="suit"),
               dict(size=0.98, jaw=0.80, nose=0.55, brow=0.70, ear=0.4, eye=1.28, lash=1.0, chin=0.8))
    c, k, h, KR = hu.c, hu.k, hu.h, hu.KR
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.8, dead)
    if rage > 0.85:
        hu.mouth(-0.125, 0.5, 0.190, 3)
    else:
        ink = Inker(hu.head_ob, view, kit, root)
        ink.stroke([k(0.20, -0.070, -0.100), k(0.24, -0.02, -0.112), k(0.22, 0.045, -0.100)], 0.012)
        ink.done()
    # Raketenrucksack
    jp = Part("Raketenrucksack", "shell", 0.018)
    ex = Part("Duesen", "gun", 0.013)
    fin = Part("Rucksackflossen", "team", 0.014)
    for s in (-1, 1):
        jp.tube([c(-0.27, s * 0.11, z) for z in (0.27, 0.25, 0.16, -0.10, -0.16)], [0.025, 0.065, 0.098, 0.098, 0.070], 1, None, 18)
        ex.tube([c(-0.27, s * 0.11, z) for z in (-0.15, -0.17, -0.25, -0.26)], [0.050, 0.060, 0.080, 0.070], 1, None, 16)
        fin.lock(c(-0.32, s * 0.15, 0.06), c(-0.52, s * 0.28, -0.20), 0.100, (0, 0, 0.02), 0.22, hu.CR @ V((0, 1, 0)), 0.5)
    hu.done(jp)
    hu.done(ex)
    hu.done(fin)
    if not dead:
        l = 0.16 + 0.10 * abs(bob) + 0.12 * max(0, sway)
        for key, w, m in (("glowc", 0.050, 1.0), ("glowl", 0.024, 0.6)):
            f = Part("Duesenflamme", key, 0.009 if key == "glowc" else 0, shadow=False)
            for s in (-1, 1):
                o = c(-0.27, s * 0.11, -0.255) + (V((0, 0, 0)) if m == 1 else V(view) * -0.05)
                f.lock(o, o + V((-0.05 - 0.10 * sway, 0, -l * m)), w, (0, 0, 0), 0.9, None, 0.4)
            hu.done(f)
    plating(hu, "team", 0.040, 0.026)
    hu.boots("shell", 0.40, "team")
    glow_rings(hu)
    hu.belt(0.205, 0.250, 0.125, 0.034, "leather")
    bk = Part("Schnalle", "gold", 0.010)
    bk.box(h(0.215, -0.02, 0.125), (0.03, 0.09, 0.07), hu.HR)
    hu.done(bk)
    n = (hu.CR @ V((0.62, -0.78, 0.10))).normalized()
    sun_sign(hu.done, facing(n, c(0.142, -0.190, 0.085)), 0.080)
    # Haar: hoher Schopf durch die Helmoeffnung, Pony
    hr = Part("Schopf", "hair", 0.016)
    for i in range(7):
        a = (i - 3) * 0.16
        o = k(-0.10, a * 0.25, 0.27)
        hr.lock(o, k(-0.42 - 0.03 * (i % 3), a * 0.9, 0.32 - 0.07 * i) + V((-0.10 * sway, 0, 0.10 * bob)), 0.080, KR @ V((-0.02, 0, 0.13)), 0.65, None, 0.45)
    for y, tz in ((-0.150, -0.06), (-0.10, 0.07), (-0.04, 0.10), (0.03, 0.105), (0.09, 0.07)):
        hr.lock(k(0.12, y * 0.8, 0.225), k(0.225 - abs(y) * 0.4, y * 1.3, tz), 0.048, KR @ V((0.05, 0, 0.02)), 0.6, KR @ V((1, 0, 0.3)))
    hu.done(hr)
    hm = Part("Helm", "shell", 0.020, remesh=0.015, smooth=4, shadow=False)
    hm.ell(k(-0.060, 0, 0.10), (0.215, 0.222, 0.210), KR)
    hm.limb([k(-0.05, 0, 0.0), k(-0.05, 0, -0.10)], [0.195, 0.165])
    hu.done(hm)
    ear = Part("Helmmuscheln", "team", 0.014)
    for s in (-1, 1):
        ear.tube([k(-0.03, s * y, 0.045) for y in (0.19, 0.20, 0.262, 0.272)], [0.080, 0.098, 0.090, 0.070], 1, KR @ V((1, 0, 0)), 20)
        ear.lock(k(-0.04, s * 0.245, 0.09), k(-0.26, s * 0.262, 0.31), 0.052, KR @ V((0, 0, 0.02)), 0.3, KR @ V((0, 1, 0)), 0.3)
    hu.done(ear)
    dot = Part("Helmlicht", "off" if dead else "glowc", 0, shadow=False)
    dot.ell(k(-0.03, -0.272, 0.045), (0.036, 0.010, 0.036), KR)
    hu.done(dot)
    col = Part("Halsring", "shell", 0.013)
    col.tube(ring(lambda a: c(math.cos(a) * 0.135 + 0.01, math.sin(a) * 0.150, 0.262 - 0.02 * math.cos(a))), [0.036] * 29, 0.9, (0, 0, 1), 10)
    hu.done(col)

    tip = laser_rifle(hu, hu.arms["r"][2] + V((0, 0, 0.02)), ax, not dead)
    hu.grip("r", V((-ax.z, 0, ax.x)) + ax * 0.35, 0.030)
    if p.get("support"):
        hu.grip("l", ax, 0.045)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("blast"):
        zap(hu.done, tip, ax, 0.72, p["blast"] == "late")
    return tip


def plasma_trooper(kit, root, view, p):
    """Plasmaschuetze: gemuetlicher Tueftler mit Vollbart unter der Glaskugel, Plasmatanks auf dem Ruecken."""
    p = dict(p)
    ax = V(p["gun"]).normalized()
    if p.get("support"):
        p["hand_l"] = tuple(V(p["hand_r"]) + ax * p["support"] + V((0, 0.04, -0.03)))
    hu = Human(kit, root, view, p,
               dict(chest=(0.250, 0.320, 0.250), belly=(0.285, 0.310, 0.25), pelvis=(0.225, 0.270, 0.18), pecs=0, traps=0.8,
                    neck=(0.13, 0.12), shoulder=0.375, delt=0.140, upper=(0.112, 0.118, 0.090), fore=(0.095, 0.110, 0.076),
                    arm=(0.35, 0.34), leg=(0.360, 0.340), thigh=(0.160, 0.140, 0.102), calf=(0.100, 0.110, 0.080), foot=1.12, hip=0.150, hand=1.08, boots=True, glove="leather"),
               dict(size=0.90, jaw=1.0, nose=1.25, brow=1.15, ear=0.9, eye=1.12))
    c, k, h, CR, KR = hu.c, hu.k, hu.h, hu.CR, hu.KR
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    lit = not dead
    hu.body()
    hu.head(rage * 0.8, dead)
    if rage > 0.6:
        hu.mouth(-0.130, 0.6 * rage, 0.205, 3)
    # Plasmatanks
    pk = Part("Tankgestell", "gun", 0.016)
    pk.box(c(-0.30, 0, 0.0), (0.12, 0.46, 0.44), CR)
    hu.done(pk)
    gl = Part("Plasmatanks", "plas" if lit else "off", 0.012, shadow=False)
    cp = Part("Tankkappen", "shell", 0.014)
    bub = Part("Blasen", "plasl", 0, shadow=False)
    for s in (-1, 1):
        o = lambda z, x=0.0, y=0.0: c(-0.42 + x, s * 0.14 + y, z)
        gl.tube([o(z) for z in (-0.16, -0.15, 0.21, 0.22)], [0.095, 0.105, 0.105, 0.095], 1, None, 20)
        cp.tube([o(z) for z in (0.20, 0.21, 0.27, 0.32, 0.34)], [0.112, 0.124, 0.120, 0.070, 0.030], 1, None, 20)
        cp.tube([o(z) for z in (-0.26, -0.24, -0.16, -0.15)], [0.090, 0.118, 0.124, 0.112], 1, None, 20)
        if lit:
            for i, (y, z) in enumerate(((-0.03, -0.08), (0.03, 0.03), (-0.02, 0.13))):
                bub.ell(o(z + 0.03 * math.sin(i * 2 + 5 * sway), 0, y) - V(view) * 0.100, 0.021 + 0.006 * (i % 2))
    hu.done(gl)
    hu.done(cp)
    if lit:
        hu.done(bub)
    plating(hu, "team", 0.046, 0.034)
    hu.boots("shell", 0.36, "team")
    hu.belt(0.318, 0.350, 0.120, 0.044)
    pou = Part("Werkzeugtaschen", "leather", 0.014)
    for a in (-1.9, -1.25, -0.6):
        o = h(math.cos(a) * 0.335, math.sin(a) * 0.365, 0.05)
        pou.box(o, (0.09, 0.13, 0.15), hu.HR @ Matrix.Rotation(a, 3, "Z"))
    hu.done(pou)
    wr = Part("Schraubenschluessel", "gold", 0.010)
    o = h(-0.05, -0.40, 0.08)
    wr.tube([o, o + V((0.01, 0, -0.18))], [0.020, 0.020], 0.7, None, 8)
    wr.ell(o + V((0, 0, 0.02)), (0.046, 0.022, 0.040))
    hu.done(wr)
    n = (CR @ V((0.62, -0.78, 0.12))).normalized()
    sun_sign(hu.done, facing(n, c(0.195, -0.243, 0.085)), 0.095)
    # Vollbart und Haarkranz
    bd, r = Part("Vollbart", "hair", 0.014), rng(11)
    for i in range(13):
        a = -1.55 + 3.1 * i / 12
        o = k(0.05 + 0.11 * math.cos(a), math.sin(a) * 0.150, -0.075)
        bd.lock(o, k(0.10 + 0.13 * math.cos(a), math.sin(a) * 0.165, -0.215 - 0.035 * math.cos(a)), 0.058, KR @ V((0.03, 0, 0)), 0.7)
    for s in (-1, 1):
        bd.lock(k(0.245, s * 0.004, -0.062), k(0.150, s * 0.175, -0.095), 0.044, KR @ V((0.03, 0, 0.012)), 0.75)
    for i in range(12):
        a = 1.15 + (2 * math.pi - 2.3) * i / 11
        o = k(-0.03 + 0.165 * math.cos(a), 0.165 * math.sin(a), 0.07)
        bd.lock(o, o + KR @ V((0.07 * math.cos(a) - 0.02, 0.06 * math.sin(a), 0.08 + 0.03 * (i % 2))), 0.058, (0, 0, 0), 0.65)
    hu.done(bd)
    # Lupenbrille auf der Stirn
    gg = Part("Lupenbrille", "gold", 0.010)
    for y in (-0.066, 0.066):
        gg.tube(ring(lambda w: k(0.180, y + math.cos(w) * 0.052, 0.170 + math.sin(w) * 0.046), 18), [0.017] * 19, 1, KR @ V((1, 0, 0)), 8)
    hu.done(gg)
    gs = Part("Lupenglas", "glass", 0, shadow=False)
    for y in (-0.066, 0.066):
        gs.ell(k(0.176, y, 0.170), (0.014, 0.048, 0.042), KR)
    hu.done(gs)
    # Glaskugel: Halsring, Kontur quer zur Kamera und Glanzlichter
    nr = Part("Halsring", "gold", 0.014)
    nr.tube(ring(lambda a: c(math.cos(a) * 0.215 + 0.03, math.sin(a) * 0.225, 0.245 - 0.02 * math.cos(a))), [0.044] * 29, 0.9, (0, 0, 1), 10)
    hu.done(nr)
    vw = V(view).normalized()
    e1 = V((0, 0, 1)).cross(vw).normalized()
    e2 = vw.cross(e1)
    if e2.z < 0:
        e2 = -e2
    o, R = k(0.02, 0, 0.05), 0.345
    dm = Part("Glaskugel", "glass", 0.008, shadow=False)
    dm.tube(ring(lambda a: o + e1 * math.cos(a) * R + e2 * math.sin(a) * R, 44), [0.012] * 45, 1, vw, 8)
    hu.done(dm)
    sh = Part("Glanzlicht", "glowl" if lit else "glass", 0, shadow=False)
    ls = 1 if e1.x < 0 else -1
    f = o - vw * 0.36
    arc = [f + e1 * ls * math.cos(a) * R * 0.86 + e2 * math.sin(a) * R * 0.86 for a in (0.50 + 0.75 * i / 8 for i in range(9))]
    sh.tube(arc, [0.003, 0.012, 0.018, 0.020, 0.020, 0.018, 0.014, 0.010, 0.003], 1, vw, 8)
    a = 0.30
    sh.ell(f + e1 * ls * math.cos(a) * R * 0.86 + e2 * math.sin(a) * R * 0.86, 0.016)
    hu.done(sh)

    hr = hu.arms["r"][2]
    tip = plasma_gun(hu, hr + V((0, 0, 0.02)), ax, p.get("charge", 0.15), lit)
    hose = Part("Schlauch", "suit", 0.011)
    a, b = c(-0.40, -0.17, -0.22), hr - ax * 0.32 + V((0, 0, 0.05))
    hose.tube(*resample([a, a + V((-0.02, -0.16, -0.16)), a.lerp(b, 0.6) + V((0, -0.16, -0.26 + 0.04 * bob)), b - ax * 0.10, b], [0.030] * 5, 7), 1, None, 10)
    hu.done(hose)
    hu.grip("r", V((-ax.z, 0, ax.x)) + ax * 0.35, 0.034)
    if p.get("support"):
        hu.grip("l", ax, 0.090)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("blast"):
        zap(hu.done, tip, ax, 0.95, p["blast"] == "late", "plas", "plasl")
    return tip


def mech(kit, root, view, p):
    """Kampfmech: Eierkopf auf Vogelbeinen, zwei Laserarme; die Pilotin sitzt oben in der offenen Kanzel."""
    done = lambda part: part.build(root, kit)
    sway, bob, dead = p["sway"], p["bounce"], p.get("dead", False)
    lamp = "off" if dead else "glowc"
    B = frame(p["body"], p["pitch"], p.get("twist", 0), p.get("roll", 0))
    b, BR = lambda *q: B @ V(q), B.to_3x3()

    def leg(sg, n):
        FR = Matrix.Rotation(math.radians(p[f"foot_{n}_pitch"]), 3, "Y")
        ft = V(p["foot_" + n])
        hip = b(-0.04, sg * 0.33, -0.33)
        kn, an = ik(hip, ft + FR @ V((-0.05, 0, 0.20)), 0.50, 0.50, (-1 + 0.6 * p.get("fold", 0), sg * 0.05, 0.1 + 1.3 * p.get("fold", 0)))
        f = lambda *q: ft + FR @ V(q)
        hy = Part("Hydraulik", "gun", 0.014)
        hy.limb([hip, kn], [0.085, 0.070])
        hy.limb([kn, an], [0.070, 0.062])
        m = hip.lerp(kn, 0.25) + V((0.13, 0, 0.0))
        hy.tube([m, kn.lerp(an, 0.55) + V((0.05, 0, 0))], [0.030, 0.026], 1, None, 10)
        hy.ell(an, 0.085)
        done(hy)
        sh = Part("Beinschalen", "shell", 0.020)
        d = (kn - hip).normalized()
        sh.tube([hip.lerp(kn, t) for t in (0.10, 0.14, 0.45, 0.80, 0.84)], [0.12, 0.155, 0.150, 0.115, 0.09], 0.9, V((0, 1, 0)), 20)
        sh.tube([kn.lerp(an, t) for t in (0.20, 0.24, 0.55, 0.86, 0.90)], [0.085, 0.115, 0.125, 0.105, 0.08], 0.9, V((0, 1, 0)), 20)
        done(sh)
        jt = Part("Gelenke", "gold", 0.014)
        for o, r in ((kn, 0.105), (hip, 0.125)):
            jt.tube([o + V((0, y, 0)) for y in (-0.15, -0.14, 0.14, 0.15)], [r * 0.82, r, r, r * 0.82], 1, V((1, 0, 0)), 20)
        done(jt)
        ft_ = Part("Fuss", "team", 0.020, remesh=0.018, smooth=4)
        ft_.ell(f(0.0, 0, 0.095), (0.17, 0.135, 0.095), FR)
        for y in (-0.085, 0.085):
            ft_.limb([f(0.08, y * 0.6, 0.075), f(0.27, y * 1.35, 0.055)], [0.070, 0.055])
        ft_.limb([f(-0.08, 0, 0.075), f(-0.22, 0, 0.052)], [0.065, 0.050])
        done(ft_)
        cl = Part("Krallen", "gun", 0.012)
        for y in (-0.085, 0.085):
            cl.lock(f(0.29, y * 1.42, 0.060), f(0.41, y * 1.60, 0.020), 0.046, (0, 0, 0.02), 0.8)
        done(cl)

    def arm(sg):
        A = B @ Matrix.Translation(V((0.04, sg * 0.60, -0.10))) @ Matrix.Rotation(math.radians(p["aim"]) - math.radians(p["pitch"]), 4, "Y")
        a, AR = lambda *q: A @ V(q), A.to_3x3()
        rec = p.get("recoil", 0.0)
        ax_ = Part("Armachse", "gun", 0.014)
        ax_.tube([b(0.0, sg * 0.40, 0.06), a(0, 0, 0.02)], [0.085, 0.085], 1, None, 14)
        done(ax_)
        bar = Part("Laserrohr", "gun", 0.015)
        for z in (0.055, -0.055):
            bar.tube([a(x - rec, 0, z) for x in (0.20, 0.55, 0.56, 0.64, 0.65)], [0.036, 0.034, 0.046, 0.046, 0.036], 1, AR @ V((0, 0, 1)), 14)
        done(bar)
        gl = Part("Rohrkristall", lamp, 0.008, shadow=False)
        gl.tube([a(x - rec, 0, 0) for x in (0.24, 0.30, 0.52, 0.60)], [0.030, 0.042, 0.036, 0.010], 1, AR @ V((0, 0, 1)), 12)
        done(gl)
        pod = Part("Armgehaeuse", "shell", 0.021)
        pod.tube([a(x - rec * 0.4, 0, 0) for x in (-0.28, -0.26, -0.14, 0.20, 0.27, 0.28)], [0.080, 0.115, 0.150, 0.150, 0.110, 0.080], 1, AR @ V((0, 0, 1)), 22)
        done(pod)
        bd = Part("Armringe", "gold", 0.010)
        for x in (-0.13, 0.19):
            bd.tube([a(x - 0.018 - rec * 0.4, 0, 0), a(x - rec * 0.4, 0, 0), a(x + 0.018 - rec * 0.4, 0, 0)], [0.148, 0.164, 0.148], 1, AR @ V((0, 0, 1)), 22)
        done(bd)
        sd = Part("Schulterschild", "team", 0.018)
        c0 = b(-0.02, sg * 0.66, 0.16)

        def cup(u, v):
            w, q = 2 * math.pi * u, 0.05 + 1.25 * v
            return c0 + BR @ V((math.cos(w) * math.sin(q) * 0.225, sg * (math.cos(q) * 0.16 - 0.06), math.sin(w) * math.sin(q) * 0.225))
        sheet(sd, cup, 28, 7, 0.026)
        done(sd)
        if sg < 0:
            sun_sign(done, facing(BR @ V((0.05, -1, 0.05)), c0 + BR @ V((0, -0.128, 0))), 0.125)
        return a(0.66 - rec, 0, 0), AR @ V((1, 0, 0))

    leg(1, "l")
    arm(1)
    # Rumpf
    hips = Part("Becken", "gun", 0.018)
    hips.tube([b(-0.04, y, -0.33) for y in (-0.30, -0.28, 0.28, 0.30)], [0.10, 0.125, 0.125, 0.10], 1, V((1, 0, 0)), 20)
    hips.tube([b(-0.02, 0, z) for z in (-0.40, -0.38, -0.22)], [0.16, 0.20, 0.24], 1, None, 22)
    done(hips)
    body = Part("Rumpf", "shell", 0.028, remesh=0.020, smooth=5)
    body.ell(b(0, 0, 0.0), (0.46, 0.41, 0.35), BR)
    body.ell(b(0.10, 0, -0.06), (0.42, 0.36, 0.27), BR)
    done(body)
    belly = Part("Farbguertel", "team", 0.014)
    belly.tube(ring(lambda w: b(0.035 + math.cos(w) * 0.475, math.sin(w) * 0.412, -0.115), 40), [0.040] * 41, 0.6, BR @ V((0, 0, 1)), 10)
    done(belly)
    eye = Part("Scheinauge", "gold", 0.013)
    for y in (-0.17, 0.17):
        n = V((0.93, y * 1.6, 0.12)).normalized()
        o = b(0.445, y, 0.075)
        M = facing(BR @ n, o)
        eye.tube(ring(lambda w: M @ V((0.02, math.cos(w) * 0.098, math.sin(w) * 0.098)), 22), [0.024] * 23, 1, BR @ n, 8)
    done(eye)
    le = Part("Augenlicht", lamp, 0, shadow=False)
    li = Part("Augenkern", "off" if dead else "glowl", 0, shadow=False)
    for y in (-0.17, 0.17):
        n = V((0.93, y * 1.6, 0.12)).normalized()
        M = facing(BR @ n, b(0.445, y, 0.075))
        le.ell(M.translation, (0.030, 0.088, 0.088), M.to_3x3())
        li.ell(M @ V((0.022, 0, 0.012)), (0.020, 0.044, 0.044), M.to_3x3())
    done(le)
    done(li)
    gr = Part("Kuehlergrill", "line", 0, shadow=False)
    for i in range(4):
        y = -0.105 + i * 0.07
        gr.tube([b(0.505, y, -0.185), b(0.470, y, -0.255)], [0.012] * 2, 1, None, 6)
    done(gr)
    ex = Part("Auspuffrohre", "gun", 0.014)
    for y in (-0.16, 0.16):
        ex.tube(*resample([b(-0.36, y, 0.02), b(-0.50, y, 0.06), b(-0.54, y, 0.26)], [0.055, 0.058, 0.050], 6), 1, None, 14)
        ex.tube([b(-0.54, y, z) for z in (0.24, 0.25, 0.31, 0.32)], [0.058, 0.070, 0.070, 0.058], 1, None, 14)
    done(ex)
    if p.get("fume") is not None:
        f = Part("Dampf", "smoke", 0.011, remesh=0.016, smooth=2, shadow=False)
        for i in range(2):
            u = (p["fume"] + i * 0.5) % 1
            f.ell(b(-0.54, -0.16, 0.36) + V((-0.16 * u, 0, 0.26 * u)), 0.030 + 0.050 * math.sin(math.pi * min(1, u * 1.1)))
        done(f)

    # ------------------------------------------------------------- Pilotin
    sc = 0.66
    O = B @ Matrix.Translation(V((-0.08, 0, -0.38 - p.get("duck", 0.0)))) @ Matrix.Diagonal((sc, sc, sc, 1))
    seat = bpy.data.objects.new("Pilotin", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    seat.matrix_local = O
    vr = (O.to_3x3().inverted() @ V(view)).normalized()
    cp = {**PILOT, **p["crew"]}
    hu = Human({**kit, "ink_scale": 1.35}, seat, vr, cp,
               dict(chest=(0.165, 0.205, 0.200), belly=(0.140, 0.165, 0.20), pelvis=(0.15, 0.18, 0.14), pecs=0, traps=0.5,
                    neck=(0.080, 0.074), shoulder=0.245, delt=0.098, upper=(0.074, 0.076, 0.060), fore=(0.062, 0.072, 0.050),
                    arm=(0.35, 0.34), leg=(0.28, 0.26), thigh=(0.10, 0.09, 0.07), calf=(0.07, 0.07, 0.05), foot=0.7, hip=0.09, hand=0.95, boots=True, glove="leather"),
               dict(size=1.14, jaw=0.82, nose=0.62, brow=0.75, ear=0.9, eye=1.30, lash=1.0, chin=0.7))
    c, K, KR = hu.c, hu.k, hu.KR
    hu.body()
    hu.head(cp["rage"] * 0.8, dead)
    if cp["rage"] > 0.6:
        hu.mouth(-0.140, 0.5 * cp["rage"], 0.205, 3)
    elif not dead:
        ink = Inker(hu.head_ob, vr, {**kit, "ink_scale": 1.35}, seat)
        ink.stroke([K(0.22, -0.085, -0.105), K(0.27, -0.02, -0.135), K(0.24, 0.055, -0.105)], 0.014)
        ink.done()
    hu.sleeves("team", 0.024, 0.86)
    hu.tunic("team", 0.026, 0.06, 1.05)
    cl = Part("Pelzkragen", "lace", 0.014)
    r = rng(3)
    for i in range(16):
        w = 2 * math.pi * i / 16
        o = c(math.cos(w) * 0.11, math.sin(w) * 0.13, 0.255)
        cl.lock(o, c(math.cos(w) * 0.23, math.sin(w) * 0.27, 0.190 + r.uniform(-0.02, 0.02)), 0.056, hu.CR @ V((0, 0, 0.05)), 0.6, hu.CR @ V((0, 0, 1)), 0.5)
    hu.done(cl)
    hr = Part("Wuschelkopf", "hair", 0.018, remesh=0.018, smooth=3)
    r = rng(21)
    hr.ell(K(-0.06, 0, 0.13), (0.215, 0.220, 0.200), KR)
    for _ in range(30):
        w, u = r.uniform(-math.pi, math.pi), r.uniform(-0.15, 1)
        q = math.sqrt(1 - u * u)
        d = V((math.cos(w) * q, math.sin(w) * q, u))
        if d.x > 0.62 and d.z < 0.55:
            continue
        hr.ell(K(-0.05 + d.x * 0.225, d.y * 0.235, 0.135 + d.z * 0.215), r.uniform(0.070, 0.095))
    for s in (-1, 1):
        o = V((-0.15 - 0.03 * sway, s * 0.215, 0.36 + 0.02 * bob))
        hr.ell(K(*o), 0.120)
        for i in range(8):
            w = i * 0.785
            hr.ell(K(*(o + V((math.cos(w) * 0.085, 0, math.sin(w) * 0.085)))), 0.062)
    hu.done(hr)
    bn = Part("Haarband", "gold", 0.012)
    bn.tube([K(0.02 + 0.03 * math.sin(w), math.cos(w) * 0.275, 0.06 + math.sin(w) * 0.305) for w in (math.pi * i / 20 for i in range(21))], [0.030] * 21, 0.6, KR @ V((1, 0, 0)), 8)
    hu.done(bn)
    hu.fist("r", dead)
    hu.fist("l", dead)
    # Kanzelrand, Windschutz
    rim = Part("Kanzelrand", "gold", 0.016)
    rim.tube(ring(lambda w: b(-0.05 + math.cos(w) * 0.285, math.sin(w) * 0.265, 0.285), 32), [0.036] * 33, 1, BR @ V((0, 0, 1)), 10)
    done(rim)
    ws = Part("Windschutz", "glass", 0.013, shadow=False)
    sheet(ws, lambda u, v: (lambda w: b(-0.05 + math.cos(w) * (0.29 + 0.06 * v), math.sin(w) * (0.27 + 0.05 * v), 0.29 + 0.13 * v * (1 - 0.4 * abs(2 * u - 1) ** 3)))(-1.15 + 2.3 * u), 20, 4, 0.016)
    done(ws)
    leg(-1, "r")
    tip, d = arm(-1)
    if p.get("blast"):
        zap(done, tip, d, 1.0, p["blast"] == "late")
    if p.get("wreck"):
        w = p["wreck"]
        m = Part("Russwolke", "soot", 0.017, remesh=0.022, smooth=2, shadow=False)
        o, k_ = b(-0.46, 0.05, 0.10), 0.55 + 0.45 * w
        for x, z_, q in ((-0.02, 0.05, 0.12), (-0.14, 0.20, 0.16), (-0.04, 0.38, 0.17), (-0.20, 0.52, 0.15), (-0.08, 0.68, 0.12), (-0.22, 0.80, 0.08)):
            if z_ < w * 0.9:
                m.ell(o + V((x, 0.20, z_)), q * k_)
        done(m)
    return tip


def titan(kit, root, view, p):
    """Titan: haushoher Ruestungsroboter mit Sonnenreaktor und Energiehammer."""
    p = dict(p)
    ax = V(p["hammer"]).normalized()
    if p.get("support"):
        p["hand_l"] = tuple(V(p["hand_r"]) + ax * p["support"])
    dead, sway, bob, rage = p.get("dead", False), p["sway"], p["bounce"], p["rage"]
    lamp, core = ("off", "off") if dead else ("glowc", "glowl")
    hu = Human(kit, root, view, p,
               dict(chest=(0.31, 0.42, 0.31), belly=(0.235, 0.28, 0.24), pelvis=(0.245, 0.31, 0.18), pecs=0, traps=0.9,
                    neck=(0.14, 0.12), shoulder=0.545, delt=0.165, upper=(0.125, 0.130, 0.110), fore=(0.115, 0.135, 0.110),
                    arm=(0.42, 0.40), leg=(0.405, 0.385), thigh=(0.165, 0.155, 0.125), calf=(0.130, 0.140, 0.110), foot=1.45, hip=0.215, hand=1.42, boots=True, glove="gun"))
    c, k, h, CR, KR, HR = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.HR
    hu.body()
    # Beine
    th = Part("Oberschenkelschalen", "shell", 0.024)
    sh = Part("Schienbeinschalen", "shell", 0.024)
    kn = Part("Kniebuckel", "gold", 0.017)
    for sg, n in ((-1, "r"), (1, "l")):
        hip, kn_, an, FR = hu.legs[n]
        d = (kn_ - hip).normalized()
        th.tube([hip.lerp(kn_, t) for t in (0.22, 0.26, 0.55, 0.88, 0.92)], [0.16, 0.205, 0.210, 0.180, 0.15], 0.95, V((0, 1, 0)), 22)
        sh.tube([kn_.lerp(an, t) for t in (0.12, 0.16, 0.50, 0.84, 0.88)], [0.14, 0.175, 0.190, 0.215, 0.18], 0.95, V((0, 1, 0)), 22)
        kn.ell(kn_ + V((0.07, 0, 0.01)), (0.125, 0.130, 0.130))
        f = lambda x, y, z: an + FR @ V((x, y, z - 0.12))
        bt = Part("Plattfuss", "team", 0.022, remesh=0.020, smooth=5)
        bt.box(f(0.07, 0, 0.085), (0.48, 0.31, 0.15), FR)
        bt.box(f(0.24, 0, 0.065), (0.28, 0.34, 0.11), FR)
        bt.ell(f(0.02, 0, 0.15), (0.20, 0.16, 0.09), FR)
        hu.done(bt)
    hu.done(th)
    hu.done(sh)
    hu.done(kn)
    # Lendenplatten
    lp = Part("Lendenplatten", "team", 0.018)
    for a in (-2.5, -1.57, -0.72, 0.0, 0.72):
        o = h(math.cos(a) * 0.275, math.sin(a) * 0.335, 0.03)
        N = HR @ V((math.cos(a), math.sin(a), 0.22)) + V((-0.25 * sway, 0, 0))
        w = 0.125 if a else 0.115
        lp.plate(facing(N, o), [(-w, 0.10), (w, 0.10), (w * 1.12, -0.12), (0, -0.21), (-w * 1.12, -0.12)], 0.035, 0.02)
    hu.done(lp)
    hu.belt(0.285, 0.335, 0.140, 0.050, "gold")
    # Brustpanzer mit Reaktor
    b = Part("Brustpanzer", "shell", 0.030, remesh=0.020, smooth=5)
    b.ell(c(0.02, 0, 0.09), (0.365, 0.455, 0.265), CR)
    b.ell(c(0.07, 0, -0.03), (0.310, 0.365, 0.235), CR)
    b.ell(c(-0.16, 0, 0.14), (0.27, 0.36, 0.25), CR)
    hu.done(b)
    rg = Part("Reaktorring", "gold", 0.015)
    M = facing(CR @ V((0.95, -0.24, 0.14)), c(0.355, -0.10, 0.05))
    rg.tube(ring(lambda a: M @ V((0.02, math.cos(a) * 0.150, math.sin(a) * 0.150)), 28), [0.034] * 29, 1, M.to_3x3() @ V((1, 0, 0)), 10)
    hu.done(rg)
    rc = Part("Reaktor", lamp, 0, shadow=False)
    rc.ell(M.translation, (0.040, 0.135, 0.135), M.to_3x3())
    hu.done(rc)
    sun_sign(hu.done, M @ Matrix.Translation(V((0.045, 0, 0))), 0.105, core)
    pk = Part("Schlote", "gun", 0.016)
    for y in (-0.20, 0.20):
        pk.tube([c(-0.36, y, z) for z in (0.0, 0.02, 0.44, 0.45, 0.52, 0.53)], [0.075, 0.090, 0.085, 0.105, 0.105, 0.085], 1, None, 16)
    hu.done(pk)
    # Schultern, Arme
    pads, rim = Part("Schulterkuppeln", "team", 0.026), Part("Schulterringe", "gold", 0.015)
    g = Part("Fauststulpen", "shell", 0.024)
    gr = Part("Stulpenlicht", lamp, 0.008, shadow=False)
    for sg, n in ((-1, "r"), (1, "l")):
        s0, el, ha = hu.arms[n]
        o = s0 + CR @ V((0, sg * 0.03, 0.06))
        up = (CR @ V((0, sg * 0.50, 0.87))).normalized()
        e1 = (CR @ V((1, 0, 0))).normalized()
        e2 = up.cross(e1)

        def cup(u, v, o=o, up=up, e1=e1, e2=e2):
            a, w = 2 * math.pi * u, 0.06 + 1.45 * v
            return o + up * math.cos(w) * 0.255 + (e1 * math.cos(a) * 1.08 + e2 * math.sin(a)) * math.sin(w) * 0.265
        sheet(pads, cup, 32, 9, 0.036)
        rim.tube([cup(i / 32, 1.0) for i in range(33)], [0.028] * 33, 1, up, 10)
        d = (ha - el).normalized()
        g.tube([el.lerp(ha, t) for t in (0.02, 0.06, 0.45, 0.80, 0.84)], [0.13, 0.170, 0.185, 0.205, 0.17], 1, d.orthogonal(), 22)
        q = el.lerp(ha, 0.55)
        gr.tube([q - d * 0.022, q, q + d * 0.022], [0.190, 0.198, 0.192], 1, d.orthogonal(), 22)
        if sg < 0:
            nn = (up * 0.45 + V(view) * -1.0).normalized()
            sun_sign(hu.done, facing(nn, o + nn * 0.292), 0.120)
    for part in (pads, rim, g, gr):
        hu.done(part)
    # Kopf: kantiger Helm mit gluehendem Blick und Kamm
    nk = Part("Kragen", "gun", 0.016)
    nk.tube(ring(lambda a: c(math.cos(a) * 0.20 + 0.04, math.sin(a) * 0.23, 0.325), 26), [0.055] * 27, 0.9, (0, 0, 1), 10)
    hu.done(nk)
    hd = Part("Titanhelm", "shell", 0.024, remesh=0.016, smooth=4)
    hd.ell(k(0, 0, 0.07), (0.225, 0.205, 0.205), KR)
    hd.box(k(0.055, 0, -0.045), (0.30, 0.31, 0.22), KR)
    hu.done(hd)
    fc = Part("Gesichtsfeld", "suit", 0.012)
    fc.box(k(0.195, 0, 0.045), (0.075, 0.30, 0.115), KR)
    hu.done(fc)
    ey = Part("Titanaugen", lamp, 0, shadow=False)
    for s in (-1, 1):
        a, b_ = k(0.240, s * 0.030, 0.020), k(0.238, s * 0.125, 0.050 + 0.040 * rage)
        ey.tube([a, a.lerp(b_, 0.5) + KR @ V((0.004, 0, 0.006)), b_], [0.014, 0.027, 0.020], 0.8, KR @ V((1, 0, 0)), 8)
        ey.tube([k(0.12 - 0.03, s * 0.160, 0.050 + 0.04 * rage), k(0.20, s * 0.160, 0.040 + 0.03 * rage)], [0.018, 0.020], 1, None, 8)
    hu.done(ey)
    br = Part("Stirnplatte", "team", 0.016)
    br.box(k(0.180, 0, 0.140), (0.135, 0.37, 0.070), KR @ Matrix.Rotation(math.radians(10), 3, "Y"))
    hu.done(br)
    jw = Part("Kiefergitter", "line", 0, shadow=False)
    for i in range(5):
        y = -0.088 + i * 0.044
        jw.tube([k(0.215, y, -0.060), k(0.210, y, -0.125)], [0.010] * 2, 1, None, 6)
    hu.done(jw)
    cr = Part("Kamm", "team", 0.018)
    cr.plate(hu.K @ Matrix.Translation(V((-0.03, 0.02, 0.28))) @ Matrix.Rotation(-math.pi / 2, 4, "Z"),
             [(0.20, -0.04), (0.12, 0.09), (-0.06, 0.15), (-0.25, 0.10), (-0.21, -0.02), (-0.10, -0.08), (0.05, -0.10)], 0.045, 0.01)
    hu.done(cr)
    er = Part("Ohrscheiben", "gold", 0.013)
    for s in (-1, 1):
        er.tube([k(-0.02, s * y, 0.05) for y in (0.19, 0.20, 0.245, 0.25)], [0.075, 0.090, 0.082, 0.060], 1, KR @ V((1, 0, 0)), 18)
    hu.done(er)
    # Hammer
    hr = hu.arms["r"][2]
    q = lambda t: hr + ax * t
    st = Part("Hammerstiel", "gun", 0.017)
    st.tube([q(t) for t in (-0.36, -0.35, 0.60)], [0.040, 0.046, 0.044], 1, None, 14)
    hu.done(st)
    kb = Part("Stielknauf", "gold", 0.013)
    kb.ell(q(-0.37), 0.072)
    kb.tube([q(t) for t in (0.44, 0.46, 0.54, 0.55)], [0.060, 0.075, 0.075, 0.060], 1, None, 14)
    hu.done(kb)
    side = V(p.get("face", (0, 0, -1)))
    side = (side - ax * side.dot(ax)).normalized()
    third = ax.cross(side)
    rot = Matrix((side, third, ax)).transposed()
    hc = q(0.74)
    hm = Part("Hammerkopf", "shell", 0.026)
    hm.tube([hc + side * t for t in (-0.27, -0.25, -0.10, 0.10, 0.25, 0.27)], [0.150, 0.185, 0.170, 0.170, 0.185, 0.150], 1, ax, 8)
    hu.done(hm)
    hb = Part("Hammerband", "team", 0.014)
    hb.tube([hc + side * t for t in (-0.075, -0.070, 0.070, 0.075)], [0.180, 0.196, 0.196, 0.180], 1, ax, 8)
    hu.done(hb)
    he = Part("Hammerringe", "gold", 0.012)
    for s in (-1, 1):
        he.tube([hc + side * s * t for t in (0.150, 0.155, 0.195, 0.200)], [0.176, 0.194, 0.194, 0.176], 1, ax, 8)
    hu.done(he)
    hg = Part("Hammerlicht", lamp, 0.010, shadow=False)
    for s in (-1, 1):
        hg.tube([hc + side * s * t for t in (0.262, 0.300, 0.305)], [0.135, 0.120, 0.09], 1, ax, 8)
    hu.done(hg)
    hu.grip("r", ax, 0.034)
    if p.get("support"):
        hu.grip("l", ax, 0.034)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    if p.get("shock"):  # Einschlag: Energiewelle und Erdbrocken
        late = p["shock"] == "late"
        o = V((hc.x + 0.02, -0.20, 0.05))
        w = Part("Schockwelle", "glowc", 0.012, shadow=False)
        for a, l in ((0.18, 0.30), (0.62, 0.32), (1.15, 0.30), (2.0, 0.28), (2.55, 0.34), (2.95, 0.36)):
            e = V((math.cos(a), 0, math.sin(a)))
            w.lock(o + e * (0.24 if late else 0.10), o + e * (l * (1.0 if late else 1.25) + 0.08), 0.040 if late else 0.075, (0, 0, 0), 0.6, (0, 1, 0), 0.35)
        hu.done(w)
        st = Part("Brocken", "leather", 0.012)
        r = rng(4)
        for i in range(6):
            a = 0.35 + i * 0.46
            l = (0.34 if not late else 0.46) * r.uniform(0.8, 1.15)
            st.ell(o + V((math.cos(a) * l, -0.08, math.sin(a) * l + 0.03)), r.uniform(0.026, 0.045))
        hu.done(st)
    return hc


BUILD = {"laser-soldier": laser_soldier, "plasma-trooper": plasma_trooper, "mech": mech, "super-heavy": titan}

# ================================================================= Posen
STAND = {
    "laser-soldier": {**BASE, "pelvis": (0, 0, 0.875), "chest": (0.05, 0, 1.32), "chest_pitch": 9, "chest_twist": 12, "head": (0.15, -0.01, 1.73), "head_pitch": 0,
                      "hand_r": (0.24, -0.32, 1.10), "elbow_r": (-0.7, -0.7, -0.4), "gun": (0.93, 0.18, -0.10), "support": 0.36, "elbow_l": (-0.1, 0.7, -0.9),
                      "foot_r": (-0.17, -0.12, 0), "foot_l": (0.19, 0.12, 0)},
    "plasma-trooper": {**BASE, "pelvis": (0, 0, 0.785), "chest": (0.03, 0, 1.26), "chest_pitch": 5, "chest_twist": 12, "head": (0.09, -0.02, 1.70), "head_pitch": 0,
                       "hand_r": (0.16, -0.46, 1.00), "elbow_r": (-0.7, -0.7, -0.4), "gun": (0.95, 0.14, 0.06), "support": 0.24, "elbow_l": (-0.1, 0.8, -0.8),
                       "foot_r": (-0.18, -0.18, 0), "foot_l": (0.21, 0.18, 0)},
    "super-heavy": {**BASE, "pelvis": (0, 0, 0.880), "chest": (0.05, 0, 1.38), "chest_pitch": 8, "chest_twist": 8, "head": (0.17, -0.02, 1.90), "head_pitch": 0, "head_twist": 10,
                    "hand_r": (0.32, -0.56, 0.94), "elbow_r": (-0.7, -0.6, 0.0), "hammer": (0.76, 0.34, 0.52), "support": 0.40, "elbow_l": (-0.2, 0.9, -0.3),
                    "foot_r": (-0.20, -0.25, 0), "foot_l": (0.24, 0.25, 0)},
}
PILOT = {**CREW, "pelvis": (0, 0, 0.72), "chest": (0.02, 0, 1.13), "chest_pitch": 6, "chest_twist": 14, "head": (0.09, -0.02, 1.52), "head_pitch": 0,
         "hand_r": (0.34, -0.32, 1.08), "elbow_r": (-0.4, -1, 0.2), "hand_l": (0.34, 0.30, 1.08), "elbow_l": (-0.4, 1, 0.2), "foot_r": (-0.02, -0.08, 0.05), "foot_l": (0.02, 0.08, 0.05)}
MECH = dict(body=(0, 0, 1.28), pitch=3, aim=-2, sway=0.1, bounce=0.0, foot_r=(-0.16, -0.33, 0), foot_r_pitch=0, foot_l=(0.18, 0.33, 0), foot_l_pitch=0, crew={})


def walk(unit, i):
    ph = i / 8
    s, co, L = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph), cycle(unit)
    down = math.cos(4 * math.pi * (ph - 0.06))
    flow = dict(sway=0.45 + 0.35 * math.sin(4 * math.pi * ph), bounce=0.5 * math.cos(4 * math.pi * (ph - 0.18)))
    big = unit in ("mech", "super-heavy")
    rx, rz, rp = step(ph, L, lift=0.17 if big else 0.115, roll=18 if big else 30)
    lx, lz, lp = step(ph + 0.5, L, lift=0.17 if big else 0.115, roll=18 if big else 30)
    if unit == "mech":
        return {**MECH, **flow, "body": (0.01, -0.05 * s, 1.275 - 0.035 * down), "pitch": 4 + 1.5 * down, "roll": 3.0 * s, "twist": -4 * co, "aim": -2 + 2 * co, "fume": ph,
                "foot_r": (rx, -0.33, rz), "foot_r_pitch": rp, "foot_l": (lx, 0.33, lz), "foot_l_pitch": lp,
                "crew": dict(flow, chest=(0.03, 0.03 * s, 1.13 + 0.02 * down), head=(0.11, 0.03 * s, 1.52 + 0.025 * down), head_roll=-3 * s)}
    b = STAND[unit]
    amp, w = {"laser-soldier": (0.80, 0.065), "plasma-trooper": (1.0, 0.11), "super-heavy": (0.95, 0.22)}[unit]
    z = -0.032 * down * amp
    p = {**b, **flow, "pelvis": add(b["pelvis"], 0, -0.03 * s * amp, z), "pelvis_twist": -9 * co * amp,
         "chest": add(b["chest"], 0.02, -0.02 * s * amp, z * 1.2), "chest_pitch": b["chest_pitch"] + 3 + 2 * down,
         "chest_twist": b["chest_twist"] + 6 * co * amp, "chest_roll": 3 * s * amp,
         "head": add(b["head"], 0.03, 0, z * 0.9), "head_pitch": b["head_pitch"] + 2 - 3 * down, "head_twist": 8 - 3 * co,
         "foot_r": (rx, -w, rz), "foot_r_pitch": rp, "foot_l": (lx, w, lz), "foot_l_pitch": lp,
         "hand_r": add(b["hand_r"], -0.02 * co, 0, z)}
    if unit == "super-heavy":
        p["hammer"] = add(b["hammer"], 0, 0, 0.05 * s)
    else:
        p["gun"] = add(b["gun"], 0, 0, 0.03 * s)
    return p


AIM = dict(foot_l=(0.30, 0.13, 0), foot_r=(-0.24, -0.13, 0))
WIDE = dict(foot_l=(0.32, 0.19, 0), foot_r=(-0.24, -0.19, 0))
STOMP = dict(foot_l=(0.44, 0.25, 0), foot_r=(-0.28, -0.25, 0))
LUNGE = dict(foot_l=(0.44, 0.25, 0), foot_r=(-0.34, -0.25, 0.10), foot_r_pitch=24)
SWING = {
    # Anlegen, Kristall laedt, Schuss (12), abfedern
    "laser-soldier": [
        dict(chest_twist=16, hand_r=(0.23, -0.33, 1.24), gun=(0.97, 0.18, 0.02), rage=0.5),
        dict(AIM, pelvis=(-0.01, 0, 0.84), chest=(0.05, 0, 1.28), chest_pitch=11, chest_twist=22, head=(0.17, -0.07, 1.68), head_pitch=5, hand_r=(0.18, -0.30, 1.37), gun=(0.98, 0.15, 0.03), rage=0.7),
        dict(AIM, pelvis=(-0.01, 0, 0.82), chest=(0.06, 0, 1.26), chest_pitch=12, chest_twist=24, head=(0.18, -0.08, 1.66), head_pitch=6, hand_r=(0.18, -0.30, 1.37), gun=(0.99, 0.14, 0.02), rage=0.8),
        dict(AIM, pelvis=(0, 0, 0.81), chest=(0.07, 0, 1.25), chest_pitch=13, chest_twist=24, head=(0.19, -0.08, 1.65), head_pitch=6, hand_r=(0.19, -0.30, 1.37), gun=(0.99, 0.14, 0.01), rage=0.8),
        dict(AIM, pelvis=(-0.04, 0, 0.81), chest=(-0.01, 0, 1.26), chest_pitch=4, chest_twist=26, head=(0.10, -0.07, 1.67), head_pitch=1, hand_r=(0.09, -0.31, 1.40), gun=(0.98, 0.14, 0.09), rage=1.0, sway=0.8, bounce=0.6, blast="now"),
        dict(AIM, pelvis=(-0.03, 0, 0.82), chest=(0.01, 0, 1.27), chest_pitch=6, chest_twist=25, head=(0.12, -0.07, 1.67), head_pitch=3, hand_r=(0.12, -0.31, 1.38), gun=(0.98, 0.14, 0.06), rage=0.6, sway=0.3, blast="late"),
        dict(pelvis=(0, 0, 0.85), chest=(0.05, 0, 1.30), chest_pitch=10, chest_twist=18, head=(0.16, -0.04, 1.70), hand_r=(0.21, -0.32, 1.28), gun=(0.98, 0.17, 0.0), rage=0.4, sway=-0.1, foot_l=(0.25, 0.12, 0)),
        dict(chest_twist=14, hand_r=(0.23, -0.32, 1.17), gun=(0.95, 0.18, -0.05), rage=0.3, sway=-0.1),
    ],
    # Stemmen, Kugel laden, Wurf (12), Rueckstoss auffangen
    "plasma-trooper": [
        dict(chest_pitch=8, hand_r=(0.24, -0.44, 1.04), charge=0.4, rage=0.4),
        dict(WIDE, pelvis=(-0.03, 0, 0.76), chest=(0.02, 0, 1.23), chest_pitch=10, chest_twist=18, head=(0.11, -0.03, 1.66), head_pitch=4, hand_r=(0.18, -0.44, 1.08), gun=(0.97, 0.14, 0.05), charge=0.8, rage=0.5),
        dict(WIDE, pelvis=(-0.05, 0, 0.74), chest=(0.01, 0, 1.21), chest_pitch=12, chest_twist=20, head=(0.11, -0.03, 1.64), head_pitch=5, hand_r=(0.14, -0.44, 1.08), gun=(0.97, 0.14, 0.08), charge=1.2, rage=0.6),
        dict(WIDE, pelvis=(-0.05, 0, 0.73), chest=(0.02, 0, 1.20), chest_pitch=14, chest_twist=20, head=(0.12, -0.03, 1.63), head_pitch=5, hand_r=(0.14, -0.44, 1.08), gun=(0.97, 0.14, 0.09), charge=1.6, rage=0.7),
        dict(WIDE, pelvis=(-0.08, 0, 0.75), chest=(-0.08, 0, 1.22), chest_pitch=-4, chest_twist=24, head=(-0.02, -0.03, 1.66), head_pitch=-5, hand_r=(0.06, -0.45, 1.12), gun=(0.95, 0.14, 0.22), charge=-1.0, rage=1.0, sway=0.9, bounce=0.7, blast="now"),
        dict(WIDE, pelvis=(-0.07, 0, 0.75), chest=(-0.05, 0, 1.22), chest_pitch=0, chest_twist=22, head=(0.01, -0.03, 1.66), head_pitch=-2, hand_r=(0.10, -0.45, 1.09), gun=(0.96, 0.14, 0.15), charge=-1.0, rage=0.6, sway=0.3, blast="late"),
        dict(pelvis=(-0.02, 0, 0.77), chest=(0.01, 0, 1.25), chest_pitch=4, chest_twist=16, hand_r=(0.20, -0.44, 1.03), charge=-0.6, rage=0.3, sway=-0.1, foot_l=(0.26, 0.18, 0)),
        dict(charge=-0.2, sway=-0.1, rage=0.3),
    ],
    # Ausholen ueber die Schulter, Schwung, Einschlag (12), Hammer loesen
    "super-heavy": [
        dict(pelvis=(-0.03, 0, 0.87), chest=(0.0, 0, 1.38), chest_pitch=2, chest_twist=22, hand_r=(0.18, -0.62, 1.12), hammer=(0.42, 0.10, 0.90), rage=0.5),
        dict(STOMP, pelvis=(-0.09, 0, 0.85), chest=(-0.10, 0, 1.36), chest_pitch=-6, chest_twist=30, head=(0.02, -0.02, 1.88), hand_r=(-0.02, -0.66, 1.44), hammer=(-0.45, 0.05, 0.90), support=0.30, rage=0.8, sway=-0.2),
        dict(STOMP, pelvis=(-0.12, 0, 0.84), chest=(-0.15, 0, 1.35), chest_pitch=-10, chest_twist=32, head=(-0.04, -0.02, 1.87), head_pitch=-5, hand_r=(-0.02, -0.62, 1.58), hammer=(-0.80, 0.05, 0.52), support=0.26, rage=1.0, sway=-0.3),
        dict(STOMP, pelvis=(0.03, 0, 0.84), chest=(0.10, 0, 1.36), chest_pitch=10, chest_twist=12, head=(0.23, -0.02, 1.87), hand_r=(0.42, -0.48, 1.54), hammer=(0.34, 0.05, 0.86), support=0.26, rage=1.0, sway=0.6, bounce=0.5, face=(1, 0, 0),
             smear=[(-0.62, -0.60, 1.90), (-0.40, -0.60, 2.20), (-0.02, 0.10, 2.30), (0.46, 0.10, 2.26)], smear_w=[0.004, 0.10, 0.15, 0.13]),
        dict(LUNGE, pelvis=(0.10, 0, 0.76), chest=(0.24, 0, 1.18), chest_pitch=28, chest_twist=-6, head=(0.45, -0.02, 1.63), head_pitch=12, hand_r=(0.56, -0.34, 0.76), hammer=(0.80, 0.02, -0.56), support=-0.24, rage=1.0, sway=0.9, bounce=0.4,
             smear=[(0.70, 0.30, 2.20), (1.08, 0.30, 1.95), (1.24, 0.20, 1.35), (1.12, 0.10, 0.45)], smear_w=[0.004, 0.09, 0.14, 0.12], shock="now"),
        dict(LUNGE, pelvis=(0.10, 0, 0.75), chest=(0.24, 0, 1.16), chest_pitch=29, chest_twist=-6, head=(0.45, -0.02, 1.61), head_pitch=10, hand_r=(0.56, -0.34, 0.75), hammer=(0.80, 0.02, -0.56), support=-0.24, rage=0.8, sway=0.2, shock="late"),
        dict(LUNGE, pelvis=(0.05, 0, 0.81), chest=(0.18, 0, 1.28), chest_pitch=20, chest_twist=0, head=(0.35, -0.02, 1.77), hand_r=(0.54, -0.46, 0.80), hammer=(0.96, 0.15, 0.05), support=0.30, rage=0.4, sway=-0.2),
        dict(pelvis=(0, 0, 0.86), chest=(0.08, 0, 1.36), chest_pitch=11, hand_r=(0.38, -0.53, 0.90), hammer=(0.85, 0.28, 0.32), rage=0.3, sway=-0.1),
    ],
}
MGO = dict(foot_r=(-0.22, -0.33, 0), foot_l=(0.26, 0.33, 0))
POINT = dict(hand_r=(0.66, -0.36, 1.24), elbow_r=(-0.2, -1, -0.3), chest_pitch=12, chest=(0.05, 0, 1.12), rage=0.9)
MECH_ATTACK = [
    dict(MGO, body=(0, 0, 1.25), pitch=5, aim=-1, crew=dict(rage=0.5)),
    dict(MGO, body=(-0.01, 0, 1.21), pitch=6, aim=-1, crew=POINT),
    dict(MGO, body=(-0.01, 0, 1.19), pitch=7, aim=-1, crew=POINT),
    dict(MGO, body=(0.0, 0, 1.18), pitch=8, aim=-1, crew=POINT),
    dict(MGO, body=(-0.09, 0, 1.23), pitch=-6, aim=-5, recoil=0.13, sway=0.9, bounce=0.7, blast="now", crew=dict(chest=(-0.04, 0, 1.13), chest_pitch=-8, head=(-0.02, -0.02, 1.53), rage=1.0, sway=0.8, bounce=0.6)),
    dict(MGO, body=(-0.06, 0, 1.22), pitch=-2, aim=-3, recoil=0.07, sway=0.4, blast="late", crew=dict(chest=(-0.01, 0, 1.13), chest_pitch=-2, head=(0.04, -0.02, 1.53), rage=0.8)),
    dict(MGO, body=(-0.02, 0, 1.24), pitch=4, aim=-2, recoil=0.02, sway=-0.2, crew=dict(rage=0.3)),
    dict(body=(0, 0, 1.27), pitch=3, sway=-0.1),
]


def reaction(unit, i):
    if unit == "mech":
        if i < 20:
            a = (0.65, 1.0, 0.6, 0.25)[i - 16]
            return {**MECH, **MGO, "body": (-0.10 * a, 0, 1.26 - 0.04 * a), "pitch": 3 - 13 * a, "roll": 4 * a, "twist": -9 * a, "aim": -2 + 10 * a, "sway": 0.8 * a, "bounce": 0.6 * a,
                    "crew": dict(chest=(0.02 - 0.10 * a, 0, 1.13), chest_pitch=6 - 22 * a, head=(0.09 - 0.20 * a, -0.02, 1.52), head_pitch=-12 * a,
                                 hand_r=(0.34, -0.36, 1.08 + 0.34 * a), hand_l=(0.34, 0.36, 1.08 + 0.30 * a), rage=0.35 + 0.6 * a)}, Matrix()
        j = i - 20
        t = (0.10, 0.28, 0.52, 0.80, 1.0, 0.94, 1.0, 1.0)[j]
        q = max(0, (t - 0.3) / 0.7)
        return {**MECH, "foot_r": (-0.20 - 0.06 * t, -0.33 - 0.06 * t, 0), "foot_l": (0.24 + 0.06 * t, 0.33 + 0.06 * t, 0), "body": (-0.06 + 0.10 * t, 0, 1.26 - 0.46 * t * t), "pitch": -8 * (1 - t) + 15 * t, "fold": t,
                "roll": 5 * (1 - t) + 6 * t, "twist": -8, "aim": -2 + 34 * t, "sway": 0.7 * (1 - t), "bounce": 0.6 * (1 - t), "wreck": min(1, 0.2 + 0.12 * j), "dead": i >= 23,
                "crew": dict(chest=(-0.05 * (1 - q) + 0.14 * q, 0, 1.13 - 0.04 * q), chest_pitch=-12 * (1 - q) + 42 * q, head=(-0.06 + 0.42 * q, -0.03, 1.52 - 0.22 * q), head_pitch=-10 + 46 * q,
                             hand_r=(0.32 + 0.12 * q, -0.36, 1.36 - 0.46 * q), hand_l=(0.32 + 0.12 * q, 0.36, 1.32 - 0.42 * q), rage=0.9 if i < 23 else 0.2)}, Matrix()
    b, zp = STAND[unit], STAND[unit]["pelvis"][2]
    key = "hammer" if unit == "super-heavy" else "gun"
    b = {**b, "hand_l": tuple(V(b["hand_r"]) + V(b[key]).normalized() * b["support"] + V((0, 0.02, 0))), "support": None}
    p, F, mix = tumble(b, i)
    if i < 20:
        return p, F
    rest = {"laser-soldier": (0.40, -0.28, 0.85), "plasma-trooper": (0.45, -0.28, 0.80), "super-heavy": (0.72, -0.22, 0.45)}[unit]
    p.update({key: mix(b[key], rest), "hand_l": mix(p["hand_l"], (0.16, 0.62 if unit == "super-heavy" else 0.48, zp + 0.22)), "charge": -1.0})
    lift = {"laser-soldier": 0.12, "plasma-trooper": 0.20, "super-heavy": 0.16}[unit]
    return p, Matrix.Translation(V((0, 0, lift * min(1, (i - 19) / 6)))) @ F


def pose(unit, i):
    if i < 8:
        return walk(unit, i), Matrix()
    if i < 16:
        if unit == "mech":
            return {**MECH, **MECH_ATTACK[i - 8]}, Matrix()
        return {**STAND[unit], **SWING[unit][i - 8]}, Matrix()
    return reaction(unit, i)


if __name__ == "__main__":
    main(BUILD, palette, pose, {})
