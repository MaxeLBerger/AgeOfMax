"""Moderne im Tusche-Bilderbuch-Look: Infanterist, Grenadier, Scharfschuetzin, Kampfpanzer.

blender -b --factory-startup -P tools/blender/ink/modern.py -- --out DIR --unit rifleman
        [--size 512] [--frames 0-27 | 0,4,12] [--save datei.blend]

Bildfolge, Koordinaten und Ablauf wie in stone.py.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castle  # noqa: E402
from castle import CREW, ring, sun_sign  # noqa: E402
from human import Human  # noqa: E402
from inkkit import Inker, Part, V, flat, frame, resample, rng, toon  # noqa: E402
from renaissance import blast, facing, sheet  # noqa: E402
from stone import BASE, PXU, add, main, smear, step, tumble  # noqa: E402

UNITS = {
    "rifleman": dict(speed=44, ms=740, scale=0.50, kind="biped"),
    "grenadier": dict(speed=39, ms=800, scale=0.50, kind="biped"),
    "sniper": dict(speed=36, ms=780, scale=0.50, kind="biped"),
    # 578 ms: genau drei Kettenglieder je Zyklus, siehe LINK
    "tank": dict(speed=31, ms=578, scale=0.51, kind="wheel-or-track"),
}
LINK = 0.16                       # Laenge eines Kettenglieds
ROAD = 3 * LINK * 5 / (4 * math.pi)  # Laufrad mit 5 Schrauben: zwei Schraubenabstaende je Zyklus


def cycle(unit):
    u = UNITS[unit]
    return u["speed"] * u["ms"] / 1000 / (u["scale"] * PXU)


def palette(faction, unit):
    P = faction == "player"
    kit = castle.palette(faction, "swordsman")
    skin = {"rifleman": ("#5d2f28", "#935238", "#c07c52"), "sniper": ("#a05a45", "#d8986e", "#f3bf92"),
            "tank": ("#a8604a", "#e3a077", "#f9cba0")}.get(unit, ("#a85a44", "#e29a70", "#f8c398"))
    hair = {"rifleman": ("#17131d", "#2c2430", "#51424e"), "grenadier": ("#7a2c17", "#c4562a", "#ec8a4a"),
            "sniper": ("#1f1620", "#3a2a34", "#66495a"), "tank": ("#8f8a92", "#d8d3cc", "#fbf7ea")}[unit]
    if not P:
        skin = ("#4c2c2f", "#7c4c44", "#a57060") if unit == "rifleman" else ("#85504a", "#bb8069", "#d9a78b")
        hair = ("#54505a", "#8f8b90", "#c4bfba") if unit == "tank" else ("#141019", "#2a2029", "#4f3b44")
    kit.update({
        "skin": toon("Haut", *skin, 0.05, 5), "hair": toon("Haar", *hair, 0.10, 9),
        "khaki": toon("Khaki", *(("#6e5a38", "#b3995f", "#dcc88c") if P else ("#221c26", "#433a45", "#6f636c")), 0.09, 6),
        "canvas": toon("Zeltbahn", *(("#8a7350", "#cfb888", "#f0e0b4") if P else ("#33282f", "#5f4f55", "#8f7c7c")), 0.10, 7),
        "leaf": toon("Tarnlaub", *(("#38502c", "#688544", "#a3b862") if P else ("#3a1a22", "#6e2c33", "#a34c48")), 0.12, 7),
        "gun": toon("Waffenstahl", *(("#262b3a", "#4d566c", "#8d99ab") if P else ("#1b1a22", "#3b3843", "#73707b")), 0.08, 6, (0.20, 0.66)),
        "track": toon("Kette", *(("#28242c", "#4e4850", "#857d80") if P else ("#17141b", "#322d36", "#5f5860")), 0.10, 8),
        "rubber": toon("Gummi", "#1d181d", "#3a3238", "#61565b", 0.08, 8),
        "lace": toon("Tuch", *(("#b5a893", "#f3ead6", "#fffaf0") if P else ("#8d8087", "#cbbfc0", "#ebe2de")), 0.06, 7),
        "smoke": toon("Pulverdampf", "#c9b9a2", "#f1e6cf", "#fffaf0", 0.16, 4), "soot": toon("Russwolke", "#3a3034", "#5f5355", "#8a7b78", 0.16, 4),
        "fire": flat("Muendungsfeuer", "#ffb52e"), "ember": flat("Glut", "#fff0a8"), "glass": flat("Glas", "#bfe6e2" if P else "#f0a08a"),
    })
    return kit


# =============================================================== Bauteile
def crate(part, M, size):
    """Quader im Rahmen M; Kanten rundet der Remesh des Teils."""
    return part.box(M.translation, size, M.to_3x3())


def slab(part, M, pts, y0, y1, bevel=0.02):
    """Seitenprofil pts (x, z) quer ausgezogen, mit gebrochenen Kanten."""
    bm, n = part.bm, len(pts)
    cx, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    rows = []
    for y, k in ((y0, bevel), (y0 + bevel, 0), (y1 - bevel, 0), (y1, bevel)):
        row = []
        for x, z in pts:
            d = math.hypot(x - cx, z - cz)
            f = 1 - k / d
            row.append(bm.verts.new(M @ V((cx + (x - cx) * f, y, cz + (z - cz) * f))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    return part


def helmet(hu, key="team"):
    """Flache Schuessel mit breitem Rand, Kinnriemen und Sonnenzeichen."""
    k, KR = hu.k, hu.KR
    h = Part("Stahlhelm", key, 0.022, shadow=False)
    prof = ((0.395, 0.03), (0.385, 0.10), (0.350, 0.170), (0.290, 0.222), (0.215, 0.250), (0.150, 0.262), (0.125, 0.300), (0.100, 0.335), (0.088, 0.330))
    h.tube([k(-0.03, 0, z) for z, _ in prof], [r for _, r in prof], 1.04, KR @ V((1, 0, 0)), 32)
    hu.done(h)
    b = Part("Helmband", "leather", 0.010)
    b.tube([k(-0.03, 0, z) for z in (0.150, 0.160, 0.195, 0.205)], [0.262, 0.270, 0.262, 0.250], 1.04, KR @ V((1, 0, 0)), 32)
    for s in (-1, 1):
        b.tube(*resample([k(0.02, s * 0.215, 0.09), k(0.07, s * 0.190, -0.08), k(0.12, s * 0.09, -0.205)], [0.016] * 3, 5), 0.5, KR @ V((0, 1, 0)), 8)
    hu.done(b)
    n = KR @ V((0.10, -1, 0.42)).normalized()
    sun_sign(hu.done, facing(n, k(0.0, -0.262, 0.262)), 0.075)


def backpack(hu, roll=True):
    c, C = hu.c, hu.C
    at = lambda *q: C @ Matrix.Translation(V(q))
    b = Part("Rucksack", "canvas", 0.020, remesh=0.018, smooth=5)
    crate(b, at(-0.35, 0, -0.04), (0.24, 0.42, 0.44))
    crate(b, at(-0.33, -0.24, -0.12), (0.16, 0.12, 0.22))
    crate(b, at(-0.33, 0.24, -0.12), (0.16, 0.12, 0.22))
    hu.done(b)
    fl = Part("Rucksackriemen", "leather", 0.010)
    for y in (-0.11, 0.11):
        fl.tube(*resample([c(-0.26, y, 0.19), c(-0.42, y, 0.18), c(-0.475, y, 0.02), c(-0.47, y, -0.16)], [0.020] * 4, 5), 0.6, None, 8)
    for s in (-1, 1):
        fl.tube(*resample([c(-0.22, s * 0.17, 0.24), c(0.02, s * 0.20, 0.285), c(0.20, s * 0.17, 0.12), c(0.215, s * 0.20, -0.10), c(0.04, s * 0.30, -0.22)], [0.028] * 5, 7), 0.45, hu.CR @ V((1, 0, 0)), 10)
    hu.done(fl)
    if roll:
        r = Part("Schlafrolle", "team", 0.017)
        r.tube([c(-0.32, y, 0.27) for y in (-0.31, -0.30, 0.30, 0.31)], [0.075, 0.092, 0.092, 0.075], 1, None, 18)
        hu.done(r)
        s = Part("Rollenriemen", "leather", 0.009)
        for y in (-0.18, 0.18):
            s.tube([c(-0.32, y - 0.02, 0.27), c(-0.32, y, 0.27), c(-0.32, y + 0.02, 0.27)], [0.093, 0.099, 0.093], 1, None, 18)
        hu.done(s)


def pouches(hu, key="leather", r=(0.255, 0.300), z=0.10, angles=(-2.0, -1.25, -0.62, 0.0, 0.62)):
    part, cap = Part("Patronentaschen", key, 0.013), Part("Taschenknoepfe", "gold", 0.007)
    for a in angles:
        o = hu.h(math.cos(a) * r[0], math.sin(a) * r[1], z - 0.035)
        rot = hu.HR @ Matrix.Rotation(a, 3, "Z")
        part.box(o, (0.085, 0.115, 0.135), rot)
        part.box(o + rot @ V((0.012, 0, 0.040)), (0.085, 0.125, 0.055), rot)
        cap.ell(o + rot @ V((0.058, 0, 0.020)), 0.014)
    hu.done(part)
    hu.done(cap)


def rifle(hu, origin, axis, long=False):
    """Gewehr mit Holzschaft; origin am Abzug, axis zur Muendung. long: Zielfernrohr und umwickelter Lauf."""
    axis = V(axis).normalized()
    up = V((-axis.z, 0, axis.x)).normalized()
    side = axis.cross(up)
    rot = Matrix((axis, -side, up)).transposed()
    q = lambda t, z=0.0, y=0.0: origin + axis * t + up * z + V((0, y, 0))
    L = 1.12 if long else 0.80
    st = Part("Kolben", "wood", 0.016)
    st.tube(*resample([q(-0.43, -0.075), q(-0.40, -0.070), q(-0.20, -0.012), q(-0.03, 0.018)], [0.080, 0.088, 0.055, 0.042], 5), 0.55, side, 14)
    st.tube(*resample([q(0.18, 0.020), q(0.22, 0.020), q(0.46, 0.025), q(0.54, 0.030)], [0.045, 0.054, 0.048, 0.030], 4), 0.75, side, 14)
    st.lock(q(-0.03, 0.02), q(-0.085, -0.13), 0.044, (0, 0, 0), 0.7, side, 0.6)
    hu.done(st)
    g = Part("Verschluss", "gun", 0.015)
    g.box(q(0.07, 0.040), (0.29, 0.070, 0.095), rot)
    g.tube([q(0.18, 0.050), q(L - 0.08, 0.050), q(L - 0.07, 0.050), q(L, 0.050), q(L + 0.01, 0.050)], [0.025, 0.021, 0.036, 0.036, 0.024], 1, up, 12)
    g.box(q(L - 0.13, 0.090), (0.025, 0.018, 0.055), rot)
    if not long:
        g.tube(*resample([q(0.13, 0.0), q(0.145, -0.08), q(0.19, -0.17)], [0.040, 0.040, 0.036], 4), 0.6, side, 12)
        g.box(q(0.05, 0.105), (0.05, 0.03, 0.045), rot)
    g.tube(ring(lambda a: q(-0.005 + math.cos(a) * 0.045, -0.025 + math.sin(a) * 0.035), 14), [0.009] * 15, 1, None, 6)
    hu.done(g)
    if long:
        sc = Part("Zielfernrohr", "gun", 0.013)
        sc.tube([q(t, 0.150) for t in (-0.10, -0.09, -0.02, 0.00, 0.18, 0.20, 0.28, 0.29)], [0.040, 0.048, 0.044, 0.030, 0.030, 0.046, 0.054, 0.046], 1, up, 16)
        for t in (0.03, 0.15):
            sc.box(q(t, 0.105), (0.03, 0.035, 0.06), rot)
        hu.done(sc)
        gl = Part("Linse", "glass", 0, shadow=False)
        gl.tube([q(0.285, 0.150), q(0.297, 0.150)], [0.042, 0.038], 1, up, 14)
        hu.done(gl)
        w = Part("Laufwickel", "leaf", 0.010)
        for t in (0.60, 0.65, 0.70, 0.82, 0.87):
            w.tube([q(t - 0.025, 0.05), q(t, 0.05), q(t + 0.025, 0.05)], [0.030, 0.040, 0.030], 1, up, 10)
        o = q(0.72, 0.04)
        w.lock(o, o + V((-0.05 - 0.08 * hu.p["sway"], 0, -0.17)), 0.032, (0, 0, 0), 0.4, (0, 1, 0), 0.5)
        hu.done(w)
    hu.shell = q(0.06, 0.09)
    return q(L + 0.01, 0.05)


def case(hu, c, d):
    """Ausgeworfene Huelse mit Rauchfahne."""
    e = Part("Huelse", "gold", 0.009, shadow=False)
    c, d = V(c), V(d).normalized()
    e.tube([c, c + d * 0.10], [0.022, 0.020], 1, None, 10)
    hu.done(e)


def grenade(hu, c, up, ink=0.014):
    c, up = V(c), V(up).normalized()
    g = Part("Granate", "leaf", ink)
    a = up.orthogonal().normalized()
    g.ell(c, (0.082, 0.082, 0.102), up.to_track_quat("Z", "Y").to_matrix())
    hu.done(g)
    r = Part("Granatenrillen", "line", 0, shadow=False)
    b = up.cross(a)
    for z, w in ((-0.045, 0.077), (0.0, 0.085), (0.045, 0.077)):
        r.tube(ring(lambda t: c + up * z + (a * math.cos(t) + b * math.sin(t)) * w, 16), [0.006] * 17, 1, None, 6)
    hu.done(r)
    t = Part("Granatenkopf", "gold", 0.009)
    t.tube([c + up * z for z in (0.085, 0.10, 0.135, 0.145)], [0.030, 0.036, 0.030, 0.018], 1, None, 10)
    t.lock(c + up * 0.14, c + a * 0.095 + up * 0.03, 0.018, a * 0.02, 0.5)
    hu.done(t)


# ================================================================ Figuren
def rifleman(kit, root, view, p):
    """Infanterist: kantiges Kinn, Schnurrbart, Stahlhelm mit Sonne, Rucksack mit Schlafrolle."""
    p = dict(p)
    ax = V(p["gun"]).normalized()
    if p.get("support"):
        p["hand_l"] = tuple(V(p["hand_r"]) + ax * p["support"] + V((0, 0.02, 0.0)))
    hu = Human(kit, root, view, p,
               dict(chest=(0.205, 0.275, 0.235), belly=(0.185, 0.225, 0.22), pelvis=(0.185, 0.235, 0.17), pecs=0, traps=0.8,
                    neck=(0.115, 0.105), shoulder=0.325, delt=0.128, upper=(0.098, 0.102, 0.078), fore=(0.082, 0.096, 0.062),
                    arm=(0.35, 0.34), leg=(0.395, 0.375), thigh=(0.142, 0.122, 0.088), calf=(0.084, 0.092, 0.064), foot=0.98, hip=0.125, hand=0.95, boots=True),
               dict(size=0.97, jaw=1.10, nose=0.95, brow=1.0, eye=1.08, chin=1.25, ear=0.9))
    c, k, h, KR, back = hu.c, hu.k, hu.h, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.7, dead)
    if rage > 0.85:
        hu.mouth(-0.135, 0.6, 0.215, 4)
    hu.trousers("khaki", 0.026)
    hu.boots("leather", 0.42, "lace")
    hu.sleeves("team", 0.028, 0.45)
    fold = Part("Aermelaufschlag", "team", 0.014)
    for n in "rl":
        _, el, ha = hu.arms[n]
        d = (ha - el).normalized()
        o = el.lerp(ha, 0.42)
        fold.tube([o - d * 0.04, o - d * 0.03, o + d * 0.03, o + d * 0.045], [0.115, 0.128, 0.124, 0.100], 1, d.orthogonal())
    hu.done(fold)
    hu.tunic("team", 0.032, 0.17, 1.22)
    backpack(hu)
    pouches(hu, "leather", (0.240, 0.285), 0.10)
    hu.belt(0.238, 0.284, 0.125, 0.036)
    flask = Part("Feldflasche", "khaki", 0.015)
    flask.ell(h(-0.16, -0.27, -0.02), (0.095, 0.055, 0.110), hu.HR)
    hu.done(flask)
    fc = Part("Flaschenverschluss", "gun", 0.010)
    fc.tube([h(-0.16, -0.27, 0.075), h(-0.16, -0.27, 0.125)], [0.030, 0.030], 1, None, 10)
    hu.done(fc)
    scarf = Part("Halstuch", "lace", 0.014)
    scarf.tube(ring(lambda a: c(math.cos(a) * 0.165 + 0.02, math.sin(a) * 0.185, 0.262 - 0.025 * math.cos(a))), [0.055] * 29, 0.8, (0, 0, 1), 12)
    o = c(0.17, -0.05, 0.235)
    scarf.lock(o, o + hu.CR @ V((0.055, -0.03, -0.17)) + V((-0.05 * sway, 0, 0.04 * bob)), 0.060, (0, 0, 0), 0.45, None, 0.55)
    hu.done(scarf)
    tache = Part("Schnurrbart", "hair", 0.010)
    for s in (-1, 1):
        tache.lock(k(0.262, s * 0.004, -0.068), k(0.200, s * 0.135, -0.098), 0.036, KR @ V((0.02, 0, 0.012)), 0.7)
    hu.done(tache)
    burr = Part("Haaransatz", "hair", 0.008)
    burr.ell(k(-0.055, 0, 0.045), (0.180, 0.194, 0.165), KR)
    hu.done(burr)
    helmet(hu)

    hr = hu.arms["r"][2]
    tip = rifle(hu, hr + V((0, 0, 0.02)), ax)
    hu.grip("r", V((-ax.z, 0, ax.x)) + ax * 0.35, 0.030)
    if p.get("support"):
        hu.grip("l", ax, 0.040)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("blast"):
        blast(hu.done, tip, ax, 0.62, p["blast"] == "late")
        case(hu, hu.shell + V((-0.10, -0.12, 0.16 if p["blast"] == "now" else 0.05)), (0.6, 0, 0.8 if p["blast"] == "now" else -0.5))
    return tip


def grenadier(kit, root, view, p):
    """Grenadier: Baer von einem Mann, roter Backenbart, Schiffchen, Granatengurt, Umhaengetasche."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.260, 0.345, 0.265), belly=(0.300, 0.330, 0.26), pelvis=(0.230, 0.275, 0.18), pecs=0, traps=1.0,
                    neck=(0.16, 0.14), shoulder=0.395, delt=0.162, upper=(0.128, 0.136, 0.098), fore=(0.106, 0.126, 0.080),
                    arm=(0.36, 0.35), leg=(0.365, 0.345), thigh=(0.170, 0.150, 0.105), calf=(0.106, 0.116, 0.080), foot=1.08, hip=0.155, hand=1.12, boots=True),
               dict(size=1.02, jaw=1.15, nose=1.35, brow=1.25, ear=1.1, eye=0.95, chin=1.3))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage, dead)
    if rage > 0.55:
        hu.mouth(-0.160, 0.85 * rage, 0.225)
    hu.trousers("khaki", 0.024)
    hu.boots("leather", 0.30, "leather")
    hu.sleeves("team", 0.026, 0.52)
    fold = Part("Aermelaufschlag", "khaki", 0.014)
    for n in "rl":
        _, el, ha = hu.arms[n]
        d = (ha - el).normalized()
        o = el.lerp(ha, 0.48)
        fold.tube([o - d * 0.05, o - d * 0.035, o + d * 0.03, o + d * 0.045], [0.135, 0.150, 0.146, 0.115], 1, d.orthogonal())
    hu.done(fold)
    coat = hu.tunic("team", 0.036, 0.26, 1.22)
    ink = Inker(coat, view, kit, root, "goldflat")
    for z in (0.10, -0.03, -0.16, -0.30):
        ink.stroke([c(0.2, 0.045, z), c(0.2, 0.055, z), c(0.2, 0.065, z)], 0.026)
    ink.done()
    hu.belt(0.338, 0.372, 0.120, 0.046)
    buckle = Part("Schnalle", "gold", 0.012)
    buckle.box(h(0.350, -0.02, 0.120), (0.03, 0.11, 0.090), hu.HR)
    hu.done(buckle)
    # Granatengurt quer ueber der Brust
    strap = Part("Granatengurt", "leather", 0.013)
    path = [c(-0.10, 0.27, 0.27), c(0.18, 0.21, 0.23), c(0.315, 0.05, 0.05), c(0.350, -0.15, -0.16), c(0.200, -0.350, -0.330), c(-0.10, -0.360, -0.38)]
    pts, _ = resample(path, [1] * 6, 6)
    strap.tube(pts, [0.048] * len(pts), 0.40, CR @ V((1, 0, 0)))
    hu.done(strap)
    for j in (9, 14, 19):
        n = (pts[j] - c(-0.02, 0, -0.10)).normalized()
        grenade(hu, pts[j] + n * 0.085, CR @ V((0, 0.35, 1)), 0.012)
    # Umhaengetasche an der Kameraseite
    bag = Part("Tasche", "canvas", 0.018, remesh=0.018, smooth=4)
    M = hu.H @ Matrix.Translation(V((-0.10, -0.405, -0.10))) @ Matrix.Rotation(0.10 * sway, 4, "Y")
    crate(bag, M, (0.30, 0.15, 0.27))
    hu.done(bag)
    flap = Part("Taschenklappe", "leather", 0.013)
    crate(flap, M @ Matrix.Translation(V((0, -0.030, 0.085))), (0.32, 0.15, 0.13))
    hu.done(flap)
    sun_sign(hu.done, M @ Matrix.Translation(V((0, -0.115, 0.075))) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), 0.055)
    # Backenbart, Schnauzer, Schiffchen
    beard, r = Part("Backenbart", "hair", 0.015), rng(5)
    for s in (-1, 1):
        for i in range(6):
            t = i / 5
            o = k(0.00 + 0.16 * t, s * (0.195 - 0.02 * t), 0.05 - 0.17 * t)
            beard.lock(o, k(-0.02 + 0.17 * t, s * (0.285 - 0.06 * t), -0.10 - 0.18 * t - r.uniform(0, 0.03)) + back * 0.05 * sway, 0.062, KR @ V((0, s * 0.02, 0)), 0.65)
        beard.lock(k(0.275, s * 0.004, -0.075), k(0.165, s * 0.225, -0.120), 0.056, KR @ V((0.05, 0, 0.0)), 0.75)
    hu.done(beard)
    nape = Part("Nackenhaar", "hair", 0.010)
    nape.ell(k(-0.055, 0, 0.055), (0.180, 0.192, 0.170), KR)
    hu.done(nape)
    H = hu.K @ Matrix.Translation(V((-0.02, 0, 0.20))) @ Matrix.Rotation(math.radians(-8), 4, "Y") @ Matrix.Rotation(math.radians(12), 4, "X")
    cap = Part("Schiffchen", "team", 0.020, shadow=False)

    def wedge(u, v):
        a = 2 * math.pi * u
        w = 1 - v
        peak = 0.185 + 0.045 * abs(math.cos(a))
        return H @ V((math.cos(a) * (0.235 + 0.035 * v), math.sin(a) * (0.030 + 0.190 * w ** 0.8), -0.01 + peak * v))
    hu.done(sheet(cap, wedge, 36, 7, 0.024))
    band = Part("Schiffchenrand", "khaki", 0.011)
    band.tube(ring(lambda a: H @ V((math.cos(a) * 0.238, math.sin(a) * 0.224, 0.02)), 36), [0.034] * 37, 0.6, H.to_3x3() @ V((1, 0, 0)), 10)
    hu.done(band)
    n = (H.to_3x3() @ V((0.25, -1, 0.35))).normalized()
    sun_sign(hu.done, facing(n, H @ V((0.08, -0.185, 0.095))), 0.060)

    hr, d = hu.arms["r"][2], None
    _, el, _ = hu.arms["r"]
    d = (hr - el).normalized()
    tip = hr + d * 0.16
    if p.get("held", True):
        up = V(p.get("gup", (0, 0, 1))).normalized()
        grenade(hu, hr + d * 0.05 + up * 0.115, up)
    hu.fist("r", p.get("open", False))
    hu.fist("l", p.get("open_l", False))
    if p.get("pin"):
        pin = Part("Splint", "gold", 0.008, shadow=False)
        o = hu.arms["l"][2] + V((0.10, -0.04, 0.08))
        pin.tube(ring(lambda a: o + V((math.cos(a) * 0.045, 0, math.sin(a) * 0.045)), 16), [0.012] * 17, 1, None, 8)
        hu.done(pin)
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return tip


def sniper(kit, root, view, p):
    """Scharfschuetzin: Kapuzenumhang mit Tarnlaub, Kriegsbemalung, langes Gewehr mit Zielfernrohr."""
    p = dict(p)
    ax = V(p["gun"]).normalized()
    if p.get("support"):
        p["hand_l"] = tuple(V(p["hand_r"]) + ax * p["support"] + V((0, 0.02, 0.0)))
    hu = Human(kit, root, view, p,
               dict(chest=(0.165, 0.215, 0.210), belly=(0.140, 0.170, 0.22), pelvis=(0.165, 0.220, 0.16), pecs=0, traps=0.5,
                    neck=(0.080, 0.074), shoulder=0.250, delt=0.098, upper=(0.076, 0.078, 0.060), fore=(0.062, 0.072, 0.048),
                    arm=(0.35, 0.34), leg=(0.405, 0.390), thigh=(0.128, 0.108, 0.076), calf=(0.074, 0.084, 0.056), foot=0.90, hip=0.108, hand=0.84, boots=True, glove="leather"),
               dict(size=0.94, jaw=0.80, nose=0.58, brow=0.70, ear=0.5, eye=1.20, lash=1.0, chin=0.8))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.8, dead)
    ink = Inker(hu.head_ob, view, kit, root)
    ink.stroke([k(0.20, -0.070, -0.100), k(0.24, -0.02, -0.108), k(0.22, 0.045, -0.100)], 0.012)
    ink.done()
    hu.cheek_paint(2, 0.019)
    hu.trousers("khaki", 0.016)
    hu.boots("leather", 0.12, "canvas")
    hu.sleeves("khaki", 0.022, 0.86)
    hu.tunic("khaki", 0.028, 0.16, 1.25)
    hu.belt(0.222, 0.265, 0.130, 0.036)
    pouches(hu, "leather", (0.215, 0.262), 0.10, (-1.35, -0.70, 0.0))
    pad = Part("Knieschuetzer", "leather", 0.014)
    for n in "rl":
        kn = hu.legs[n][1]
        pad.ell(kn + V((0.035, 0, 0)), (0.090, 0.098, 0.105))
    hu.done(pad)
    # Umhang mit aufgenaehten Laubstreifen
    cape = Part("Tarnumhang", "team", 0.020)

    def cloth(u, v):
        a = 1.95 + 2.75 * u
        rr = 0.170 + 0.10 * min(1, v * 4) + 0.10 * v + 0.026 * v * math.sin(a * 6)
        return c(math.cos(a) * rr * 0.98 - 0.02, math.sin(a) * rr * 1.16, 0.285 - 0.11 * min(1, v * 4) ** 2 - 0.80 * v) \
            + V((-0.26 * sway * v * v, 0, 0.10 * max(0, sway) * v * v + 0.05 * bob * v))
    hu.done(sheet(cape, cloth, 34, 12, 0.020))
    lf, r = Part("Laubstreifen", "leaf", 0.013), rng(19)
    for row, v in enumerate((0.16, 0.34, 0.52, 0.70, 0.88)):
        n = 9
        for i in range(n):
            u = (i + 0.5 * (row % 2) + 0.25) / n
            if u > 1:
                continue
            o = cloth(u, v)
            out = (o - c(-0.02, 0, o.z - c(0, 0, 0).z)).normalized()
            dn = (cloth(u, min(1, v + 0.12)) - o).normalized()
            lf.lock(o + out * 0.01, o + dn * r.uniform(0.17, 0.23) + out * 0.055, 0.046, out * 0.03, 0.35, out, 0.5)
    hu.done(lf)
    # Kapuze
    hood = Part("Kapuze", "team", 0.020, remesh=0.015, smooth=5, shadow=False)
    hood.ell(k(-0.080, 0, 0.085), (0.235, 0.240, 0.240), KR)
    hood.limb([k(-0.09, 0, -0.03), c(-0.03, 0, 0.27)], [0.205, 0.180])
    hood.ell(k(0.00, 0, 0.23), (0.215, 0.205, 0.110), KR)
    hu.done(hood)
    hl = Part("Kapuzenlaub", "leaf", 0.012)
    for row, (el_, n) in enumerate(((0.15, 9), (0.55, 8), (0.95, 6))):
        for i in range(n):
            w = -2.75 + 5.5 * (i + 0.5 * (row % 2) + 0.25) / n
            d = V((-math.cos(w) * math.cos(el_), math.sin(w) * math.cos(el_), math.sin(el_)))
            o = k(-0.050 + d.x * 0.250, d.y * 0.240, 0.110 + d.z * 0.232)
            dn = V((-0.55, d.y * 0.25, -0.45 + 0.3 * el_)).normalized()
            hl.lock(o, o + KR @ (dn * r.uniform(0.13, 0.17) + d * 0.045) + V((-0.03 * sway, 0, 0.02 * bob)), 0.044, KR @ (d * 0.035), 0.35, KR @ d, 0.5)
    hu.done(hl)
    fr = Part("Pony", "hair", 0.013)
    for y, tz in ((-0.135, -0.05), (-0.095, 0.06), (-0.04, 0.095), (0.02, 0.10), (0.08, 0.07)):
        fr.lock(k(0.12, y * 0.8, 0.235), k(0.215 - abs(y) * 0.4, y * 1.35, tz), 0.046, KR @ V((0.05, 0, 0.02)), 0.6, KR @ V((1, 0, 0.3)))
    hu.done(fr)
    # Schulterkragen
    cowl = Part("Schulterkragen", "team", 0.018)

    def mantle(u, v):
        a = 2 * math.pi * u
        q = math.sin(v * math.pi / 2)
        side = abs(math.sin(a))
        return c(math.cos(a) * (0.120 + 0.115 * q) - 0.01, math.sin(a) * (0.125 + 0.245 * q),
                 0.300 - 0.17 * v ** 1.6 - 0.05 * side * v + 0.018 * v * math.cos(a * 9)) + V((-0.03 * sway * v, 0, 0))
    hu.done(sheet(cowl, mantle, 40, 8, 0.022))
    cl = Part("Kragenlaub", "leaf", 0.012)
    for i in range(15):
        u = (i + 0.5) / 15
        o = mantle(u, 0.80)
        out = (mantle(u, 1.0) - mantle(u, 0.6)).normalized()
        cl.lock(o + V((0, 0, 0.012)), o + out * 0.15 + V((0, 0, -0.03)), 0.044, (0, 0, 0.02), 0.35, V((0, 0, 1)), 0.5)
    hu.done(cl)

    hr = hu.arms["r"][2]
    tip = rifle(hu, hr + V((0, 0, 0.02)), ax, True)
    hu.grip("r", V((-ax.z, 0, ax.x)) + ax * 0.35, 0.028)
    if p.get("support"):
        hu.grip("l", ax, 0.040)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("blast"):
        blast(hu.done, tip, ax, 0.72, p["blast"] == "late")
        if p["blast"] == "late":
            case(hu, hu.shell + V((-0.10, -0.12, 0.14)), (0.5, 0, 0.8))
    return tip


def track_path():
    """Geschlossener Kettenlauf in der xz-Ebene als Punkte mit gleichem Abstand; liefert Funktion s -> (Punkt, Tangente) und Laenge."""
    F, B, r = (0.80, 0.335), (-0.80, 0.335), 0.205
    pts = [(-0.52 + 1.04 * i / 12, 0.052) for i in range(13)]
    pts += [(F[0] + math.cos(a) * r, F[1] + math.sin(a) * r) for a in (math.radians(-58 + 148 * i / 10) for i in range(11))]
    pts += [(0.80 - 1.60 * i / 12, 0.540 - 0.022 * math.sin(math.pi * i / 12)) for i in range(1, 12)]
    pts += [(B[0] + math.cos(a) * r, B[1] + math.sin(a) * r) for a in (math.radians(90 + 148 * i / 10) for i in range(11))]
    pts.append(pts[0])
    P = [V((x, 0, z)) for x, z in pts]
    cum = [0.0]
    for a, b in zip(P, P[1:]):
        cum.append(cum[-1] + (b - a).length)
    T = cum[-1]

    def at(s):
        s %= T
        i = next(j for j in range(1, len(cum)) if s <= cum[j]) - 1
        d = P[i + 1] - P[i]
        return P[i] + d * ((s - cum[i]) / d.length), d.normalized()
    return at, T


def running_gear(done, M, roll, loose=0.0, keys=("track", "gun", "gold")):
    """Kette mit Laufraedern; roll ist der gefahrene Weg."""
    at, T = track_path()
    n = round(T / LINK)
    off = roll * (T / n) / LINK
    m3 = M.to_3x3()
    y = m3 @ V((0, 1, 0))
    belt = Part("Kettenband", "rubber", 0.012)
    sheet(belt, lambda u, v: M @ (at(u * T * 0.9999)[0] + V((0, -0.115 + 0.23 * v, 0))), 60, 2, 0.040)
    done(belt)
    lk = Part("Kettenglieder", keys[0], 0.014)
    for i in range(n):
        q, d = at(i * T / n + off)
        out = V((d.z, 0, -d.x))
        rot = m3 @ Matrix((d, V((0, 1, 0)), -out)).transposed()
        lk.box(M @ (q + out * 0.012), (LINK * 0.78, 0.275, 0.050), rot)
    done(lk)
    tire, hub, bolt = Part("Laufrollen", "rubber", 0.013), Part("Radscheiben", "team", 0.010), Part("Radschrauben", keys[2], 0, shadow=False)
    wheels = [(x, 0.077 + ROAD, ROAD) for x in (-0.51, -0.17, 0.17, 0.51)] + [(0.80, 0.335, 0.155), (-0.80, 0.335, 0.155)]
    for x, z, r in wheels:
        c = V((x, 0, z))
        tire.tube([M @ (c + V((0, s, 0))) for s in (-0.135, -0.125, 0.10, 0.11)], [r * 0.90, r, r, r * 0.9], 1, m3 @ V((1, 0, 0)), 24)
        hub.tube([M @ (c + V((0, s, 0))) for s in (-0.150, -0.145, -0.12)], [r * 0.55, r * 0.68, r * 0.72], 1, m3 @ V((1, 0, 0)), 20)
        a0 = roll / r if r == ROAD else roll / LINK * 2 * math.pi / 5 * (2 / 3)
        for i in range(5):
            a = a0 + 2 * math.pi * i / 5
            bolt.ell(M @ (c + V((math.cos(a) * r * 0.43, -0.152, -math.sin(a) * r * 0.43))), (0.020, 0.010, 0.020))
        bolt.ell(M @ (c + V((0, -0.155, 0))), (0.034, 0.014, 0.034))
    done(tire)
    done(hub)
    done(bolt)


def tank(kit, root, view, p):
    """Knubbeliger Kampfpanzer; der Kommandant schaut aus der Luke, zeigt nach vorn und duckt sich beim Schuss."""
    done = lambda part: part.build(root, kit)
    sway, bob, dead = p["sway"], p["bounce"], p.get("dead", False)
    G = frame((p["roll_x"], 0, 0))
    A = G @ Matrix.Translation(V((0, 0, p.get("sink", 0.0)))) @ frame((0, 0, 0.45), p["tip"], 0, p.get("lean", 0)) @ Matrix.Translation(V((0, 0, -0.45)))
    a, AR = lambda *q: A @ V(q), A.to_3x3()
    running_gear(done, G @ Matrix.Translation(V((0, 0.40, 0))), p["track"])
    hull = Part("Wanne", "team", 0.026)
    slab(hull, A, [(-0.92, 0.36), (-1.00, 0.60), (-0.90, 0.84), (0.34, 0.86), (0.96, 0.60), (0.92, 0.42), (0.74, 0.30), (-0.76, 0.28)], -0.29, 0.29, 0.02)
    slab(hull, A, [(-0.92, 0.60), (-0.86, 0.83), (0.32, 0.85), (0.74, 0.65), (0.74, 0.60)], -0.47, 0.47, 0.03)
    done(hull)
    running_gear(done, G @ Matrix.Translation(V((0, -0.40, 0))), p["track"])
    fend = Part("Kettenbleche", "khaki", 0.018)
    for s in (-1, 1):

        Q = A @ Matrix.Translation(V((0, s * 0.415, 0)))
        fend.tube([Q @ V((x, 0, z)) for x, z in ((-1.07, 0.50), (-0.98, 0.612), (-0.5, 0.612), (0.5, 0.612), (0.92, 0.612), (1.08, 0.47))], [0.150] * 6, 0.17, AR @ V((0, 0, 1)), 14)
    done(fend)
    # Details: Scheinwerfer, Werkzeug, Kanister, Planenrolle, Auspuff
    lamp = Part("Scheinwerfer", "gun", 0.013)
    lens = Part("Scheinwerferglas", "ember" if not dead else "gun", 0, shadow=False)
    for y in (-0.36, 0.30):
        lamp.tube([a(0.72, y, 0.74), a(0.74, y, 0.74), a(0.84, y, 0.74), a(0.85, y, 0.74)], [0.045, 0.070, 0.080, 0.070], 1, AR @ V((0, 0, 1)), 16)
        lens.tube([a(0.845, y, 0.74), a(0.862, y, 0.74)], [0.064, 0.058], 1, AR @ V((0, 0, 1)), 14)
    done(lamp)
    done(lens)
    can = Part("Kanister", "khaki", 0.014)
    crate(can, A @ Matrix.Translation(V((-0.62, -0.43, 0.735))), (0.19, 0.11, 0.20))
    crate(can, A @ Matrix.Translation(V((-0.40, -0.43, 0.735))), (0.19, 0.11, 0.20))
    done(can)
    cr = Part("Kanisterkreuz", "line", 0, shadow=False)
    for x in (-0.62, -0.40):
        for s in (-1, 1):
            cr.tube([a(x - 0.06, -0.488, 0.735 - s * 0.06), a(x + 0.06, -0.488, 0.735 + s * 0.06)], [0.008] * 2, 1, None, 6)
    done(cr)
    roll = Part("Planenrolle", "canvas", 0.016)
    roll.tube([a(-0.98, y, 0.90) for y in (-0.34, -0.33, 0.33, 0.34)], [0.075, 0.095, 0.095, 0.075], 1, None, 18)
    done(roll)
    st = Part("Planenriemen", "leather", 0.010)
    for y in (-0.20, 0.20):
        st.tube([a(-0.98, y - 0.02, 0.90), a(-0.98, y, 0.90), a(-0.98, y + 0.02, 0.90)], [0.096, 0.103, 0.096], 1, None, 18)
    done(st)
    ex = Part("Auspuff", "gun", 0.013)
    ex.tube(*resample([a(-0.88, -0.36, 0.66), a(-1.06, -0.36, 0.68), a(-1.12, -0.36, 0.80)], [0.045, 0.048, 0.042], 5), 1, None, 12)
    done(ex)
    if p.get("fume") is not None:
        t = p["fume"]
        f = Part("Abgas", "smoke", 0.011, remesh=0.016, smooth=2, shadow=False)
        o = a(-1.13, -0.36, 0.84)
        for i in range(2):
            u = (t + i * 0.5) % 1
            f.ell(o + V((-0.13 * u, 0, 0.05 + 0.30 * u)), 0.030 + 0.050 * math.sin(math.pi * min(1, u * 1.1)))
        done(f)

    # ---------------------------------------------------------------- Turm
    T = A @ Matrix.Translation(V((-0.08, 0, 0.84 + p.get("pop", 0.0)))) @ frame((0, 0, 0), p.get("t_tip", 0), p.get("t_twist", 0), p.get("t_roll", 0))
    t, TR = lambda *q: T @ V(q), T.to_3x3()
    neck = Part("Turmkranz", "gun", 0.014)
    neck.tube([t(0, 0, z) for z in (-0.06, 0.0, 0.04, 0.05)], [0.35, 0.37, 0.37, 0.35], 1, TR @ V((1, 0, 0)), 30)
    done(neck)
    tw = Part("Turm", "team", 0.026, remesh=0.020, smooth=5)
    tw.ell(t(0.02, 0, 0.18), (0.45, 0.40, 0.21), TR)
    tw.ell(t(-0.22, 0, 0.20), (0.36, 0.34, 0.17), TR)
    tw.ell(t(0.28, 0, 0.18), (0.24, 0.25, 0.16), TR)
    done(tw)
    rec = p.get("recoil", 0.0)
    el = T @ Matrix.Translation(V((0.40, 0, 0.18))) @ Matrix.Rotation(math.radians(p["aim"]), 4, "Y")
    e, ER = lambda *q: el @ V(q), el.to_3x3()
    z = ER @ V((0, 0, 1))
    man = Part("Blende", "khaki", 0.018)
    man.ell(e(0.03, 0, 0), (0.13, 0.20, 0.15), ER)
    man.tube([e(0.08, 0, 0), e(0.20, 0, 0), e(0.22, 0, 0)], [0.115, 0.095, 0.080], 1, z, 20)
    done(man)
    br = Part("Kanonenrohr", "gun", 0.019)
    x0 = -rec
    br.tube([e(x0 + x, 0, 0) for x in (0.10, 0.62, 0.63, 0.65, 0.78, 0.80)], [0.070, 0.058, 0.088, 0.094, 0.094, 0.080], 1, z, 20)
    done(br)
    rg = Part("Rohrringe", "gold", 0.011)
    for x in (0.32, 0.52):
        rg.tube([e(x0 + x - 0.018, 0, 0), e(x0 + x, 0, 0), e(x0 + x + 0.018, 0, 0)], [0.068, 0.078, 0.068], 1, z, 18)
    done(rg)
    bore = Part("Seele", "line", 0, shadow=False)
    bore.tube([e(x0 + 0.79, 0, 0), e(x0 + 0.806, 0, 0)], [0.056, 0.056], 1, z, 16)
    done(bore)
    tip = e(x0 + 0.81, 0, 0)
    n = (TR @ V((0.10, -1, 0.25))).normalized()
    sun_sign(done, facing(n, t(-0.02, -0.408, 0.19)), 0.135)
    ant = Part("Antenne", "gun", 0.008)
    o = t(-0.44, 0.20, 0.28)
    b = o + TR @ V((0, 0, 0.85)) + V((-0.16 * sway - 0.05, 0, 0))
    pts, _ = resample([o, o.lerp(b, 0.5) + V((0.03, 0, 0)), b], [1] * 3, 5)
    ant.tube(pts, [0.016 - 0.0006 * i for i in range(len(pts))], 1, None, 8)
    done(ant)
    fl = Part("Antennenwimpel", "team", 0.014)
    q = pts[-1]
    fl.lock(q, q + V((-0.36 - 0.05 * sway, 0, -0.08 + 0.07 * bob)), 0.085, (0, 0, 0.03), 0.2, (0, 1, 0), 0.15)
    done(fl)
    hx, hy, hz = -0.16, -0.04, 0.37
    hat = Part("Luke", "gun", 0.014)
    hat.tube([t(hx, hy, hz + d) for d in (-0.04, 0.0, 0.05, 0.06)], [0.215, 0.225, 0.225, 0.21], 1, TR @ V((1, 0, 0)), 26)
    L = T @ Matrix.Translation(V((hx - 0.20, hy + 0.05, hz + 0.05))) @ Matrix.Rotation(math.radians(-68), 4, "Y")
    hat.tube([L @ V((0.20, 0, d)) for d in (-0.02, -0.01, 0.02, 0.03)], [0.19, 0.205, 0.205, 0.19], 1, L.to_3x3() @ V((1, 0, 0)), 24)
    done(hat)

    # --------------------------------------------------------- Kommandant
    sc = 0.64
    O = T @ Matrix.Translation(V((hx, hy, hz - 0.50 - p.get("duck", 0.0)))) @ Matrix.Diagonal((sc, sc, sc, 1))
    seat = bpy.data.objects.new("Kommandant", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    seat.matrix_local = O
    vr = (O.to_3x3().inverted() @ V(view)).normalized()
    cp = {**COMMANDER, **p["crew"]}
    hu = Human({**kit, "ink_scale": 1.35}, seat, vr, cp,
               dict(chest=(0.215, 0.260, 0.225), belly=(0.225, 0.245, 0.22), pelvis=(0.18, 0.20, 0.15), pecs=0, traps=0.7,
                    neck=(0.11, 0.10), shoulder=0.300, delt=0.122, upper=(0.094, 0.098, 0.076), fore=(0.076, 0.090, 0.060),
                    arm=(0.35, 0.34), leg=(0.30, 0.28), thigh=(0.10, 0.09, 0.07), calf=(0.07, 0.07, 0.05), foot=0.8, hip=0.09, hand=1.05, boots=True, glove="leather"),
               dict(size=1.16, jaw=1.0, nose=1.35, brow=1.25, ear=0.8, eye=1.0))
    c, K, KR, back = hu.c, hu.k, hu.KR, hu.back
    hu.body()
    hu.head(cp["rage"] * 0.7, dead)
    if cp["rage"] > 0.6:
        hu.mouth(-0.150, 0.7 * cp["rage"], 0.225, 3)
    hu.sleeves("khaki", 0.028, 0.86)
    hu.tunic("khaki", 0.030, 0.08, 1.05)
    fur = Part("Pelzkragen", "lace", 0.016)
    r = rng(3)
    for i in range(18):
        w = 2 * math.pi * i / 18
        o = c(math.cos(w) * 0.13, math.sin(w) * 0.15, 0.265)
        fur.lock(o, c(math.cos(w) * 0.31, math.sin(w) * 0.34, 0.200 + r.uniform(-0.02, 0.02)), 0.062, hu.CR @ V((0, 0, 0.05)), 0.6, hu.CR @ V((0, 0, 1)), 0.5)
    hu.done(fur)
    tache = Part("Schnurrbart", "hair", 0.013)
    for s in (-1, 1):
        tache.tube(*resample([K(0.275, s * 0.005, -0.070), K(0.235, s * 0.100, -0.105), K(0.165, s * 0.200, -0.075), K(0.150, s * 0.250, 0.0)], [0.036, 0.046, 0.032, 0.005], 6), 0.85, None, 10)
    hu.done(tache)
    cap = Part("Panzerhaube", "leather", 0.018, remesh=0.015, smooth=4)
    cap.ell(K(-0.045, 0, 0.115), (0.232, 0.218, 0.190), KR)
    for s in (-1, 1):
        cap.limb([K(-0.01, s * 0.185, 0.10), K(0.02, s * 0.190, -0.10)], [0.080, 0.045])
    hu.done(cap)
    ph = Part("Kopfhoerer", "gun", 0.012)
    for s in (-1, 1):
        ph.tube([K(-0.01, s * d, 0.03) for d in (0.19, 0.20, 0.255, 0.265)], [0.085, 0.095, 0.095, 0.075], 1, KR @ V((1, 0, 0)), 18)
    ph.tube([K(-0.02, math.cos(w) * 0.235, 0.08 + math.sin(w) * 0.245) for w in (math.pi * i / 14 for i in range(15))], [0.024] * 15, 0.6, None, 8)
    hu.done(ph)
    gg = Part("Schutzbrille", "gold", 0.011)
    for y in (-0.080, 0.080):
        gg.tube(ring(lambda w: K(0.195, y + math.cos(w) * 0.062, 0.215 + math.sin(w) * 0.052), 18), [0.020] * 19, 1, KR @ V((1, 0, 0)), 8)
    hu.done(gg)
    gl = Part("Brillenglas", "glass", 0, shadow=False)
    for y in (-0.080, 0.080):
        gl.ell(K(0.190, y, 0.215), (0.016, 0.056, 0.046), KR)
    hu.done(gl)
    scarf = Part("Schal", "team", 0.014)
    o = c(-0.08, -0.13, 0.25)
    for i in range(2):
        scarf.lock(o, o + back * (0.34 + 0.08 * i) + V((-0.16 * sway, 0, -0.06 - 0.14 * i + 0.08 * bob)), 0.066, (0, 0, 0.04), 0.35, (0, 1, 0), 0.6)
    hu.done(scarf)
    if p.get("point") and not dead:
        hu.fist("r", True)
    else:
        hu.fist("r", dead)
    hu.fist("l", dead)
    if p.get("blast"):
        blast(done, tip, ER @ V((1, 0, 0)), 1.05, p["blast"] == "late")
    if p.get("wreck"):  # Russwolke aus Turmspalt und Heck
        w = p["wreck"]
        m = Part("Russwolke", "soot", 0.017, remesh=0.022, smooth=2, shadow=False)
        o, k_ = t(-0.20, 0.10, 0.02), 0.55 + 0.45 * w
        for x, z_, q in ((-0.16, 0.05, 0.13), (-0.30, 0.22, 0.17), (-0.18, 0.42, 0.18), (-0.36, 0.56, 0.16), (-0.22, 0.74, 0.13), (-0.38, 0.86, 0.09)):
            if z_ < w * 0.95:
                m.ell(o + V((x * 1.3 - 0.16, 0.30, z_)), q * k_ * 1.2)
        done(m)
    return tip


BUILD = {"rifleman": rifleman, "grenadier": grenadier, "sniper": sniper, "tank": tank}

# ================================================================= Posen
STAND = {
    "rifleman": {**BASE, "pelvis": (0, 0, 0.845), "chest": (0.05, 0, 1.31), "chest_pitch": 8, "chest_twist": 10, "head": (0.16, -0.02, 1.73),
                 "hand_r": (0.26, -0.34, 1.10), "elbow_r": (-0.7, -0.7, -0.5), "gun": (0.93, 0.18, -0.20), "support": 0.38, "elbow_l": (-0.1, 0.8, -0.8),
                 "foot_r": (-0.17, -0.14, 0), "foot_l": (0.20, 0.14, 0)},
    "grenadier": {**BASE, "pelvis": (0, 0, 0.785), "chest": (0.04, 0, 1.28), "chest_pitch": 7, "head": (0.17, -0.02, 1.74),
                  "hand_r": (0.34, -0.54, 1.02), "elbow_r": (-0.6, -0.6, -0.5), "hand_l": (0.34, 0.46, 0.98), "elbow_l": (-0.6, 0.7, -0.4), "gup": (0.2, 0, 1),
                  "foot_r": (-0.18, -0.19, 0), "foot_l": (0.22, 0.19, 0)},
    "sniper": {**BASE, "pelvis": (0, 0, 0.875), "chest": (0.04, 0, 1.32), "chest_pitch": 8, "chest_twist": 12, "head": (0.13, -0.01, 1.72), "head_pitch": 0,
               "hand_r": (0.20, -0.30, 1.06), "elbow_r": (-0.7, -0.7, -0.3), "gun": (0.80, 0.20, 0.56), "support": 0.36, "elbow_l": (-0.1, 0.7, -0.9),
               "foot_r": (-0.16, -0.12, 0), "foot_l": (0.18, 0.12, 0)},
}
COMMANDER = {**CREW, "pelvis": (0, 0, 0.72), "chest": (0.02, 0, 1.13), "chest_pitch": 4, "chest_twist": 14, "head": (0.09, -0.02, 1.55), "head_pitch": 0,
             "hand_r": (0.34, -0.40, 1.06), "elbow_r": (-0.4, -1, 0.2), "hand_l": (0.34, 0.36, 1.06), "elbow_l": (-0.4, 1, 0.2), "foot_r": (-0.02, -0.08, 0.05), "foot_l": (0.02, 0.08, 0.05)}
TANK = dict(roll_x=0.0, tip=0, aim=-4, track=0.0, sway=0.1, bounce=0.0, crew={})


def walk(unit, i):
    ph = i / 8
    s, co, L = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph), cycle(unit)
    if unit == "tank":
        return {**TANK, "track": 3 * LINK * ph, "tip": 0.9 * s, "sway": 0.45 + 0.35 * s, "bounce": 0.5 * co, "fume": ph, "aim": -4 - 0.8 * s,
                "crew": dict(chest=(0.03 + 0.02 * s, 0, 1.13 + 0.012 * co), head=(0.11 + 0.03 * s, -0.02, 1.55 + 0.015 * co), sway=0.6 + 0.3 * s, bounce=0.5 * co)}
    down = math.cos(4 * math.pi * (ph - 0.06))
    flow = dict(sway=0.45 + 0.35 * math.sin(4 * math.pi * ph), bounce=0.5 * math.cos(4 * math.pi * (ph - 0.18)))
    rx, rz, rp = step(ph, L)
    lx, lz, lp = step(ph + 0.5, L)
    b = STAND[unit]
    amp, w = {"rifleman": (0.85, 0.08), "grenadier": (1.05, 0.11), "sniper": (0.70, 0.065)}[unit]
    z = -0.032 * down * amp
    p = {**b, **flow, "pelvis": add(b["pelvis"], 0, -0.03 * s * amp, z), "pelvis_twist": -9 * co * amp,
         "chest": add(b["chest"], 0.02, -0.02 * s * amp, z * 1.2), "chest_pitch": b["chest_pitch"] + 3 + 2 * down,
         "chest_twist": b["chest_twist"] + 6 * co * amp, "chest_roll": 3 * s * amp,
         "head": add(b["head"], 0.03, 0, z * 0.9), "head_pitch": b["head_pitch"] + 2 - 3 * down, "head_twist": 8 - 3 * co,
         "foot_r": (rx, -w, rz), "foot_r_pitch": rp, "foot_l": (lx, w, lz), "foot_l_pitch": lp}
    if unit == "grenadier":
        p.update(hand_r=(0.30 - 0.12 * co, -0.54, 1.00 + 0.05 * abs(co) + z), hand_l=(0.30 + 0.14 * co, 0.46, 0.98 + 0.05 * abs(co) + z))
    else:
        p.update(hand_r=add(b["hand_r"], -0.02 * co, 0, z), gun=add(b["gun"], 0, 0, 0.03 * s))
    return p


KNEEL = dict(pelvis=(-0.06, 0, 0.50), pelvis_pitch=4, chest=(0.02, 0, 0.93), chest_pitch=12, chest_twist=26, head=(0.17, -0.07, 1.30), head_pitch=6,
             foot_r=(-0.46, -0.12, 0.12), foot_r_pitch=48, knee_r=(0.5, -0.1, -1), foot_l=(0.32, 0.14, 0), knee_l=(0.8, 0.2, 0.8), hand_r=(0.20, -0.28, 1.02), gun=(0.99, 0.12, 0.05))
SWING = {
    # Anschlagen, zielen, Schuss (12), Rueckstoss, absetzen
    "rifleman": [
        dict(chest=(0.05, 0, 1.30), chest_pitch=9, chest_twist=16, hand_r=(0.24, -0.34, 1.24), gun=(0.97, 0.18, 0.02), rage=0.5),
        dict(pelvis=(-0.01, 0, 0.82), chest=(0.05, 0, 1.28), chest_pitch=11, chest_twist=22, head=(0.20, -0.08, 1.69), head_pitch=6, hand_r=(0.20, -0.32, 1.40), gun=(0.98, 0.15, 0.04), rage=0.7, foot_l=(0.28, 0.14, 0), foot_r=(-0.22, -0.14, 0)),
        dict(pelvis=(-0.01, 0, 0.81), chest=(0.06, 0, 1.27), chest_pitch=12, chest_twist=24, head=(0.21, -0.09, 1.67), head_pitch=7, hand_r=(0.20, -0.32, 1.42), gun=(0.99, 0.14, 0.02), rage=0.8, foot_l=(0.30, 0.14, 0), foot_r=(-0.24, -0.14, 0)),
        dict(pelvis=(0.00, 0, 0.81), chest=(0.07, 0, 1.27), chest_pitch=13, chest_twist=24, head=(0.22, -0.09, 1.67), head_pitch=7, hand_r=(0.21, -0.32, 1.42), gun=(0.99, 0.14, 0.01), rage=0.8, foot_l=(0.30, 0.14, 0), foot_r=(-0.24, -0.14, 0)),
        dict(pelvis=(-0.04, 0, 0.81), chest=(-0.01, 0, 1.27), chest_pitch=4, chest_twist=26, head=(0.13, -0.08, 1.68), head_pitch=2, hand_r=(0.11, -0.33, 1.43), gun=(0.98, 0.14, 0.09), rage=1.0, sway=0.8, bounce=0.5, foot_l=(0.30, 0.14, 0), foot_r=(-0.24, -0.14, 0), blast="now"),
        dict(pelvis=(-0.03, 0, 0.81), chest=(0.01, 0, 1.27), chest_pitch=6, chest_twist=25, head=(0.15, -0.08, 1.68), head_pitch=3, hand_r=(0.14, -0.33, 1.42), gun=(0.98, 0.14, 0.06), rage=0.7, sway=0.3, foot_l=(0.30, 0.14, 0), foot_r=(-0.24, -0.14, 0), blast="late"),
        dict(pelvis=(0, 0, 0.83), chest=(0.05, 0, 1.29), chest_pitch=10, chest_twist=18, head=(0.18, -0.04, 1.71), hand_r=(0.22, -0.33, 1.32), gun=(0.98, 0.17, -0.02), rage=0.5, sway=-0.1, foot_l=(0.25, 0.14, 0)),
        dict(chest=(0.05, 0, 1.31), chest_pitch=9, chest_twist=13, hand_r=(0.25, -0.34, 1.18), gun=(0.95, 0.18, -0.10), rage=0.4, sway=-0.1),
    ],
    # Splint ziehen, weit ausholen, Wurf (12), neue Granate aus der Tasche
    "grenadier": [
        dict(chest=(0.02, 0, 1.28), chest_pitch=4, chest_twist=10, hand_r=(0.42, -0.24, 1.30), hand_l=(0.44, 0.10, 1.34), elbow_l=(-0.4, 0.9, -0.3), pin=True, rage=0.4),
        dict(pelvis=(-0.05, 0, 0.77), chest=(-0.05, 0, 1.27), chest_pitch=-3, chest_twist=30, head=(0.09, -0.02, 1.73), hand_r=(-0.22, -0.68, 1.36), hand_l=(0.62, 0.22, 1.36), open_l=True, sway=-0.2, rage=0.6,
             foot_l=(0.28, 0.19, 0.05), foot_l_pitch=-12, elbow_r=(-0.5, -0.9, -0.2)),
        dict(pelvis=(-0.11, 0, 0.75), chest=(-0.15, 0, 1.25), chest_pitch=-12, chest_twist=44, head=(-0.02, -0.02, 1.70), head_pitch=-8, hand_r=(-0.52, -0.60, 1.46), hand_l=(0.62, 0.20, 1.54), open_l=True, sway=-0.3, bounce=0.4, rage=0.9,
             foot_l=(0.36, 0.19, 0.13), foot_l_pitch=-18, elbow_r=(-0.5, -0.9, 0.2)),
        dict(pelvis=(0.03, 0, 0.77), chest=(0.06, 0, 1.28), chest_pitch=8, chest_twist=16, head=(0.21, -0.02, 1.73), hand_r=(-0.10, -0.50, 1.90), hand_l=(0.40, 0.44, 1.26), open_l=True, sway=0.5, bounce=0.6, rage=1.0,
             foot_l=(0.42, 0.19, 0), foot_r=(-0.24, -0.19, 0.04), foot_r_pitch=14, elbow_r=(-0.5, -0.8, 0.6),
             smear=[(-0.62, -0.40, 1.62), (-0.55, -0.40, 1.90), (-0.36, -0.40, 2.10), (-0.10, -0.40, 2.18)], smear_w=[0.004, 0.05, 0.08, 0.08]),
        dict(pelvis=(0.13, 0, 0.72), chest=(0.27, 0, 1.20), chest_pitch=27, chest_twist=-16, head=(0.42, -0.02, 1.60), head_pitch=6, hand_r=(1.00, -0.40, 1.42), hand_l=(0.02, 0.60, 1.06), held=False, open=True, sway=0.9, bounce=0.2, rage=1.0,
             foot_l=(0.48, 0.19, 0), foot_r=(-0.30, -0.19, 0.09), foot_r_pitch=26, elbow_r=(-0.2, -0.9, 0.2),
             smear=[(0.24, -0.36, 2.16), (0.62, -0.36, 2.10), (0.90, -0.36, 1.90), (1.04, -0.36, 1.62)], smear_w=[0.004, 0.08, 0.10, 0.06]),
        dict(pelvis=(0.13, 0, 0.71), chest=(0.27, 0, 1.18), chest_pitch=31, chest_twist=-22, head=(0.46, -0.02, 1.57), head_pitch=2, hand_r=(0.72, -0.24, 1.00), hand_l=(-0.02, 0.60, 1.04), held=False, open=True, sway=0.3, rage=0.7,
             foot_l=(0.48, 0.19, 0), foot_r=(-0.30, -0.19, 0.07), foot_r_pitch=22),
        dict(pelvis=(0.04, 0, 0.76), chest=(0.10, 0, 1.25), chest_pitch=14, chest_twist=12, head=(0.24, -0.02, 1.70), hand_r=(0.02, -0.52, 0.94), hand_l=(0.30, 0.46, 1.02), held=False, sway=-0.2, rage=0.4, foot_l=(0.32, 0.19, 0), elbow_r=(-0.8, -0.7, 0.0)),
        dict(chest=(0.06, 0, 1.28), chest_pitch=9, chest_twist=6, hand_r=(0.24, -0.56, 1.02), sway=-0.1, rage=0.3),
    ],
    # Hinknien, Luft anhalten, Schuss (12), durchladen, aufstehen
    "sniper": [
        dict(pelvis=(-0.02, 0, 0.76), chest=(0.05, 0, 1.20), chest_pitch=14, chest_twist=18, head=(0.17, -0.03, 1.59), hand_r=(0.20, -0.30, 1.06), gun=(0.94, 0.18, 0.28), rage=0.4, bounce=0.5,
             foot_r=(-0.28, -0.12, 0.05), foot_r_pitch=20, foot_l=(0.26, 0.13, 0)),
        dict(KNEEL, pelvis=(-0.05, 0, 0.58), chest=(0.03, 0, 1.01), head=(0.17, -0.05, 1.39), hand_r=(0.20, -0.29, 1.02), gun=(0.98, 0.14, 0.14), foot_r_pitch=40, rage=0.5, bounce=0.4),
        dict(KNEEL, rage=0.7),
        dict(KNEEL, rage=0.9),
        dict(KNEEL, pelvis=(-0.08, 0, 0.50), chest=(-0.05, 0, 0.94), chest_pitch=3, head=(0.09, -0.06, 1.32), head_pitch=0, hand_r=(0.09, -0.29, 1.05), gun=(0.98, 0.12, 0.14), rage=1.0, sway=0.9, bounce=0.6, blast="now"),
        dict(KNEEL, pelvis=(-0.07, 0, 0.50), chest=(-0.03, 0, 0.94), chest_pitch=6, head=(0.12, -0.06, 1.32), head_pitch=2, hand_r=(0.12, -0.29, 1.04), gun=(0.98, 0.12, 0.10), rage=0.6, sway=0.3, blast="late"),
        dict(KNEEL, pelvis=(-0.04, 0, 0.62), chest=(0.05, 0, 1.06), chest_pitch=13, head=(0.18, -0.04, 1.45), hand_r=(0.20, -0.30, 1.04), gun=(0.95, 0.16, 0.26), foot_r=(-0.38, -0.12, 0.08), foot_r_pitch=34, rage=0.3, sway=-0.1),
        dict(pelvis=(0.0, 0, 0.80), chest=(0.05, 0, 1.25), chest_pitch=11, chest_twist=14, head=(0.16, -0.02, 1.65), gun=(0.86, 0.20, 0.46), sway=-0.1, foot_r=(-0.24, -0.12, 0.01), foot_r_pitch=12, foot_l=(0.22, 0.12, 0)),
    ],
}
# Kommandant zeigt aufs Ziel, duckt sich, Schuss (12) mit Rohrruecklauf, schaut wieder heraus
POINT = dict(hand_r=(0.70, -0.42, 1.16), elbow_r=(-0.2, -1, -0.3), chest_pitch=10, chest=(0.05, 0, 1.13), head=(0.14, -0.02, 1.55), rage=0.9)
DUCK = dict(hand_r=(0.08, -0.30, 1.72), hand_l=(0.08, 0.30, 1.72), elbow_r=(0.3, -1, -0.2), elbow_l=(0.3, 1, -0.2), chest_pitch=12, rage=0.5)
TANK_ATTACK = [
    dict(point=True, crew=dict(POINT, hand_r=(0.54, -0.44, 1.08), rage=0.5)),
    dict(point=True, aim=-6, crew=POINT),
    dict(point=True, aim=-7, crew=POINT),
    dict(aim=-7, duck=0.10, crew=DUCK, sway=-0.1),
    dict(roll_x=-0.07, tip=-4.5, aim=-8, recoil=0.17, duck=0.17, sway=0.9, bounce=0.7, crew=dict(DUCK, sway=0.8), blast="now"),
    dict(roll_x=-0.05, tip=-1.5, aim=-7, recoil=0.09, duck=0.14, sway=0.4, bounce=0.2, crew=DUCK, blast="late"),
    dict(roll_x=-0.02, tip=1.0, aim=-6, recoil=0.03, duck=0.05, sway=-0.3, crew=dict(DUCK, hand_r=(0.30, -0.42, 1.20), hand_l=(0.30, 0.38, 1.20), rage=0.2)),
    dict(aim=-5, sway=-0.1, crew={}),
]


def reaction(unit, i):
    if unit == "tank":
        if i < 20:
            a = (0.65, 1.0, 0.6, 0.25)[i - 16]
            return {**TANK, "roll_x": -0.05 * a, "tip": -3.5 * a, "lean": 3 * a, "t_twist": -8 * a, "sway": 0.8 * a, "bounce": 0.6 * a,
                    "crew": dict(chest=(0.02 - 0.12 * a, 0, 1.13), chest_pitch=4 - 24 * a, head=(0.09 - 0.24 * a, -0.02, 1.55 - 0.03 * a), head_pitch=-12 * a,
                                 hand_r=(0.34, -0.44, 1.06 + 0.35 * a), rage=0.35 + 0.6 * a)}, Matrix()
        j = i - 20
        t = (0.12, 0.32, 0.55, 0.80, 1.0, 0.95, 1.0, 1.0)[j]
        hop = math.sin(math.pi * min(1, t)) * 0.16
        q = max(0, (t - 0.3) / 0.7)
        return {**TANK, "sink": -0.05 * t, "tip": 5 * t, "lean": 5 * t, "pop": hop, "t_tip": 9 * t, "t_twist": -16 * t, "t_roll": 7 * t, "aim": -4 + 13 * t,
                "sway": 0.7 * (1 - t), "bounce": 0.6 * (1 - t), "wreck": min(1, 0.25 + 0.11 * j), "dead": i >= 23,
                "crew": dict(chest=(-0.06 * (1 - q) + 0.20 * q, 0, 1.13 - 0.04 * q), chest_pitch=-14 * (1 - q) + 52 * q, head=(-0.08 + 0.58 * q, -0.03, 1.55 - 0.30 * q), head_pitch=-10 + 62 * q,
                             hand_r=(0.34 + 0.10 * q, -0.42, 1.30 - 0.42 * q), hand_l=(0.34 + 0.12 * q, 0.36, 1.20 - 0.34 * q), rage=0.9 if i < 23 else 0.2)}, Matrix()
    b, zp, zc = STAND[unit], STAND[unit]["pelvis"][2], STAND[unit]["chest"][2]
    if unit != "grenadier":  # freie linke Hand als Ausgangspunkt fuer tumble
        b = {**b, "hand_l": tuple(V(b["hand_r"]) + V(b["gun"]).normalized() * b["support"] + V((0, 0.02, 0))), "support": None}
    p, F, mix = tumble(b, i)
    if i < 20:
        if unit == "grenadier":
            p["open"], p["open_l"] = False, True
        return p, F
    if unit == "grenadier":
        p.update(held=i < 22, open_l=True, hand_l=mix(p["hand_l"], (0.16, 0.50, zc - 0.12)))
    else:
        p.update(gun=mix(b["gun"], (0.55, -0.28, 0.75) if unit == "sniper" else (0.34, -0.28, 0.88)), hand_l=mix(p["hand_l"], (0.16, 0.46, zp + 0.22)))
    if unit != "grenadier":  # Rucksack und Umhang liegen unter dem Koerper, also hoeher
        F = Matrix.Translation(V((0, 0, (0.09 if unit == "rifleman" else 0.06) * min(1, (i - 19) / 6)))) @ F
    return p, F


def pose(unit, i):
    if i < 8:
        return walk(unit, i), Matrix()
    if i < 16:
        if unit == "tank":
            return {**TANK, **TANK_ATTACK[i - 8]}, Matrix()
        return {**STAND[unit], **SWING[unit][i - 8]}, Matrix()
    return reaction(unit, i)


if __name__ == "__main__":
    main(BUILD, palette, pose, {})
