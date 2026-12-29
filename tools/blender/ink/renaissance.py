"""Renaissance im Tusche-Bilderbuch-Look: Duellant, Musketier, Fluegelreiterin, Feldkanone.

blender -b --factory-startup -P tools/blender/ink/renaissance.py -- --out DIR --unit duelist
        [--size 512] [--frames 0-27 | 0,4,12] [--save datei.blend]

Bildfolge, Koordinaten und Ablauf wie in stone.py; Pferd, Speichenrad und Fahrgestellposen kommen aus castle.py.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import castle  # noqa: E402
from castle import CART, CART_ATTACK, CREW, FEET4, HORSE, RIDER, WHEEL, ring, spoke_wheel, steed, sun_sign  # noqa: E402
from human import Human  # noqa: E402
from inkkit import Inker, Part, V, flat, frame, resample, rng, toon  # noqa: E402
from stone import BASE, PXU, add, main, smear, step, tumble  # noqa: E402

UNITS = {
    "duelist": dict(speed=47, ms=720, scale=0.50, kind="biped"),
    "musketeer": dict(speed=40, ms=800, scale=0.50, kind="biped"),
    "cavalry": dict(speed=67, ms=760, scale=0.55, kind="mounted"),
    # 891 ms: genau zwei Speichenabstaende je Zyklus wie bei der Balliste
    "cannon": dict(speed=25, ms=891, scale=0.51, kind="wheel-or-track"),
}


def cycle(unit):
    u = UNITS[unit]
    return u["speed"] * u["ms"] / 1000 / (u["scale"] * PXU)


def palette(faction, unit):
    P = faction == "player"
    kit = castle.palette(faction, "swordsman")
    skin = {"cavalry": ("#a8604a", "#e3a077", "#f9cba0"), "cannon": ("#b0644a", "#e8a578", "#fbcd9f"), "duelist": ("#b0644a", "#e6a274", "#facb9b")}.get(unit, ("#a8573f", "#dd9160", "#f4b884"))
    hair = {"duelist": ("#241318", "#46222a", "#734039"), "musketeer": ("#3a1c17", "#7a4326", "#ad6b3a"),
            "cavalry": ("#9a6a2c", "#e0ad4e", "#fbdc8c"), "cannon": ("#8a531f", "#d39a3e", "#f5cd72")}[unit]
    if not P:
        skin, hair = ("#85504a", "#bb8069", "#d9a78b"), ("#141019", "#2a2029", "#4f3b44")
    cloth = ("#ab8c68", "#ecd9b0", "#fdf4d9") if P else ("#231a24", "#40323d", "#69545f")
    horse = ("#5a2a1e", "#a1562f", "#d38c50") if P else ("#3a3440", "#6f6671", "#a59ba0")
    mane = ("#2a1718", "#4d2b25", "#7b4a35") if P else ("#17121b", "#2f2631", "#584955")
    kit.update({
        "skin": toon("Haut", *skin, 0.05, 5), "hair": toon("Haar", *hair, 0.10, 9), "cloth": toon("Seide", *cloth, 0.08, 6),
        "horse": toon("Pferd", *horse, 0.06, 4), "mane": toon("Maehne", *mane, 0.12, 9),
        "felt": toon("Filz", *(("#2a1a22", "#4b323a", "#745058") if P else ("#17121a", "#2d2430", "#51424f")), 0.10, 8),
        "lace": toon("Spitze", *(("#b5a893", "#f3ead6", "#fffaf0") if P else ("#8d8087", "#cbbfc0", "#ebe2de")), 0.06, 7),
        "bronze": toon("Bronze", *(("#6b3a1c", "#bd7c33", "#f3c66a") if P else ("#26222e", "#565060", "#a09aa6")), 0.10, 5, (0.20, 0.66)),
        "blaze": flat("Blesse", "#fbf2df" if P else "#a59ba0"),
        "soot": flat("Russ", "#5b3b36"), "smoke": toon("Pulverdampf", "#c9b9a2", "#f1e6cf", "#fffaf0", 0.16, 4), "fire": flat("Muendungsfeuer", "#ffb52e"), "ember": flat("Glut", "#fff0a8"),
    })
    return kit


# =============================================================== Bauteile
def facing(n, at):
    """Rahmen an Punkt at mit Vorderseite n."""
    n = V(n).normalized()
    return Matrix.Translation(V(at)) @ n.to_track_quat("X", "Z").to_matrix().to_4x4()


def sheet(part, fn, nu, nv, thick=0.018):
    """Duenner Stoff ueber fn(u, v); zwei Lagen, an den Raendern geschlossen."""
    P = [[V(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    bm, o_, i_ = part.bm, [], []
    for i in range(nu + 1):
        a, b = [], []
        for j in range(nv + 1):
            du = P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]
            dv = P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]
            n = du.cross(dv)
            n = n.normalized() * thick / 2 if n.length > 1e-9 else V((0, 0, 0))
            a.append(bm.verts.new(P[i][j] + n))
            b.append(bm.verts.new(P[i][j] - n))
        o_.append(a)
        i_.append(b)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((o_[i][j], o_[i + 1][j], o_[i + 1][j + 1], o_[i][j + 1]))
            bm.faces.new((i_[i][j], i_[i][j + 1], i_[i + 1][j + 1], i_[i + 1][j]))
        for j in (0, nv):
            bm.faces.new((o_[i][j], i_[i][j], i_[i + 1][j], o_[i + 1][j]))
    for j in range(nv):
        for i in (0, nu):
            bm.faces.new((o_[i][j], o_[i][j + 1], i_[i][j + 1], i_[i][j]))
    return part


def puff(done, a, b, r, key, stripe, n=8, width=0.052):
    """Geschlitzte Pluderform zwischen a und b mit Streifen in zweiter Farbe."""
    a, b = V(a), V(b)
    ax = (b - a).normalized()
    m, half = (a + b) / 2, (b - a).length / 2
    s1 = ax.orthogonal().normalized()
    s2 = ax.cross(s1)
    q = Part("Pluder", key, 0.020)
    q.ell(m, (r, r, half), ax.to_track_quat("Z", "Y").to_matrix())
    done(q)
    st = Part("Schlitze", stripe, 0, shadow=False)
    for i in range(n):
        w = 2 * math.pi * i / n
        o = s1 * math.cos(w) + s2 * math.sin(w)
        pts, rad = [], []
        for j in range(9):
            t = math.radians(18 + 144 * j / 8)
            pts.append(m - ax * math.cos(t) * half * 1.01 + o * math.sin(t) * (r + 0.006))
            rad.append(width * math.sin(t) ** 1.3)
        st.tube(pts, rad, 0.22, o, 8)
    done(st)


def ruff(hu, r=0.27, z=0.265, n=15, r0=0.12):
    """Gefaeltelte Halskrause."""
    k = Part("Halskrause", "lace", 0.012)

    def fn(u, v):
        a = 2 * math.pi * u
        rr = r0 + (r - r0) * v
        return hu.c(math.cos(a) * rr + 0.015, math.sin(a) * rr, z + 0.030 * v + 0.028 * v * math.sin(a * n))
    hu.done(sheet(k, fn, n * 6, 3, 0.030))


def feather(part, o, tip, w, bend, limp=False):
    if limp:  # liegend knickt die Feder ein, statt durch den Boden zu haengen
        tip, bend, w = o + (tip - o) * 0.42, bend * 0.4, w * 0.8
    part.lock(o, tip, w, bend, 0.35, (0, 1, 0), 0.55)


def blast(done, c, d, s=1.0, late=False):
    """Pulverdampf an der Muendung c in Richtung d; late zeigt die abziehende Wolke."""
    c, d = V(c), V(d).normalized()
    up = V((0, 0, 1))
    if not late:
        f = Part("Muendungsfeuer", "fire", 0.014, shadow=False)
        for a, l in ((0.0, 0.34), (0.55, 0.22), (-0.55, 0.22), (1.15, 0.14), (-1.15, 0.14)):
            e = d * math.cos(a) + up * math.sin(a)
            f.lock(c - d * 0.02, c + e * l * s, 0.070 * s, (0, 0, 0), 0.6, (0, 1, 0), 0.35)
        done(f)
        e = Part("Feuerkern", "ember", 0, shadow=False)
        e.lock(c + V((0, -0.08, 0)), c + V((0, -0.08, 0)) + d * 0.22 * s, 0.050 * s, (0, 0, 0), 0.5, (0, 1, 0), 0.35)
        done(e)
    m = Part("Pulverdampf", "smoke", 0.016, remesh=0.020, smooth=2, shadow=False)
    spots = ((0.03, 0.15, 0.105), (0.01, -0.14, 0.095), (0.14, 0.22, 0.090), (0.14, -0.20, 0.075), (-0.10, 0.17, 0.070), (-0.10, -0.15, 0.060), (0.05, 0.27, 0.070)) if not late else \
            ((0.08, 0.08, 0.130), (0.20, 0.20, 0.125), (0.12, 0.34, 0.100), (0.28, 0.06, 0.080), (0.00, 0.24, 0.080), (0.21, 0.42, 0.060))
    for x, z, r in spots:
        m.ell(c + d * x * s + up * z * s + V((0, 0.05, 0)), r * s)
    done(m)


def rapier(hu, ha, axis, length=0.98):
    axis = V(axis).normalized()
    q = lambda t: ha + axis * t
    side = axis.orthogonal().normalized()
    b = Part("Rapierklinge", "steel", 0.014)
    b.tube([q(t) for t in (0.08, 0.10, 0.5, length - 0.1, length + 0.06)], [0.022, 0.025, 0.021, 0.015, 0.002], 0.7, side, 10)
    hu.done(b)
    g = Part("Korb", "gold", 0.013)
    g.tube([q(0.065), q(0.075), q(0.10), q(0.125), q(0.13)], [0.108, 0.120, 0.090, 0.040, 0.020], 1, side, 18)
    up = V((-axis.z, 0, axis.x)).normalized()
    g.tube([q(0.06) - up * 0.155, q(0.075), q(0.06) + up * 0.155], [0.017, 0.020, 0.017], 1, None, 8)
    g.tube(*resample([q(0.07) - up * 0.11, q(-0.02) - up * 0.125, q(-0.12) - up * 0.02], [0.015] * 3, 5), 1, None, 8)
    g.ell(q(-0.135), 0.036)
    hu.done(g)
    return q(length + 0.06)


# ================================================================ Figuren
def duelist(kit, root, view, p):
    """Fechtmeister: lang und schmal, Schlapphut mit Riesenfeder, Zwirbelbart, halber Umhang, Rapier."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.190, 0.245, 0.225), belly=(0.155, 0.185, 0.22), pelvis=(0.170, 0.215, 0.16), pecs=0, traps=0.6,
                    neck=(0.090, 0.082), shoulder=0.285, delt=0.112, upper=(0.084, 0.086, 0.066), fore=(0.066, 0.078, 0.052),
                    arm=(0.36, 0.35), leg=(0.425, 0.410), thigh=(0.128, 0.108, 0.076), calf=(0.076, 0.084, 0.056),
                    foot=0.92, hip=0.112, hand=0.88, boots=True, glove="leather"),
               dict(size=0.94, jaw=0.78, nose=0.86, brow=0.80, ear=0.7, eye=1.02, chin=1.0))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.7, dead)
    # halber Umhang ueber der linken Schulter
    cape = Part("Umhang", "team", 0.021)

    def mantle(u, v):
        a = 1.15 + 3.0 * u
        rr = 0.185 + 0.10 * min(1, v * 4) + 0.12 * v + 0.030 * v * math.sin(a * 7)
        return c(math.cos(a) * rr * 0.92 - 0.02, math.sin(a) * rr * 1.18, 0.275 - 0.12 * min(1, v * 4) ** 2 - 0.72 * v) \
            + V((-0.34 * sway * v * v, 0, 0.12 * max(0, sway) * v * v + 0.05 * bob * v))
    hu.done(sheet(cape, mantle, 36, 12, 0.020))
    hem = Part("Umhangborte", "gold", 0.010)
    hem.tube([mantle(i / 48, 0.965) for i in range(49)], [0.022] * 49, 0.8, (0, 0, 1), 8)
    hu.done(hem)

    hu.trousers("cloth", 0.012)
    hu.boots("leather", 0.18, "leather", 0.03)
    bucket = Part("Stulpen", "leather", 0.017)
    lin = Part("Stulpenfutter", "lace", 0.010)
    for n in "rl":
        _, kn, an, _ = hu.legs[n]
        d = (an - kn).normalized()
        o = kn.lerp(an, 0.18)
        bucket.tube([o + d * 0.10, o + d * 0.06, o - d * 0.02, o - d * 0.05], [0.090, 0.128, 0.150, 0.146], 1, d.orthogonal())
        lin.tube([o - d * 0.03, o - d * 0.055, o - d * 0.075], [0.140, 0.146, 0.120], 1, d.orthogonal())
    hu.done(bucket)
    hu.done(lin)
    for n in "rl":
        hip, kn, _, _ = hu.legs[n]
        puff(hu.done, hip + (hip - kn) * 0.10, hip.lerp(kn, 0.72), 0.178, "team", "gold", 8, 0.034)
    hu.sleeves("cloth", 0.020, 0.86)
    dou = Part("Wams", "cloth", 0.022, remesh=0.017, smooth=6)
    dou.ell(c(-0.02, 0, 0.02), (0.218, 0.272, 0.250), CR)
    dou.ell((c(0, 0, -0.25) + h(0.02, 0, 0.18)) / 2, (0.182, 0.212, 0.24), CR)
    dou.tube([h(0, 0, 0.17), h(0, 0, 0.08), h(0.01, 0, 0.0)], [0.200, 0.235, 0.272], 0.82, hu.HR @ V((1, 0, 0)), 26)
    coat = hu.done(dou)
    ink = Inker(coat, view, kit, root, "goldflat")
    for y in (-0.10, 0.10):
        ink.stroke([c(0.2, y, 0.17), c(0.2, y * 0.92, 0.0), c(0.2, y * 0.62, -0.18), c(0.2, y * 0.5, -0.30)], 0.013)
    for z in (0.12, 0.03, -0.06, -0.15, -0.24):
        ink.stroke([c(0.2, -0.010, z), c(0.2, 0.0, z), c(0.2, 0.010, z)], 0.020)
    ink.done()
    for n in "rl":
        sh, el, _ = hu.arms[n]
        d = (el - sh).normalized()
        puff(hu.done, sh - d * 0.11, sh + d * 0.21, 0.148, "team", "gold", 8, 0.028)
    cuff = Part("Spitzenmanschette", "lace", 0.012)
    for n in "rl":
        _, el, ha = hu.arms[n]
        d = (ha - el).normalized()
        o = el.lerp(ha, 0.80)
        cuff.tube([o - d * 0.075, o - d * 0.06, o + d * 0.01, o + d * 0.03], [0.110, 0.122, 0.078, 0.070], 1, d.orthogonal())
    hu.done(cuff)
    hu.belt(0.226, 0.262, 0.130, 0.036)
    buckle = Part("Schnalle", "gold", 0.011)
    buckle.box(h(0.232, -0.02, 0.130), (0.03, 0.085, 0.075), hu.HR)
    hu.done(buckle)

    # langes Haar, Zwirbelbart, Kinnbart
    hair, r = Part("Locken", "hair", 0.016, shadow=False), rng(14)
    for i in range(15):
        a = 1.25 + (2 * math.pi - 2.5) * i / 14
        o = k(math.cos(a) * 0.175 - 0.03, math.sin(a) * 0.185, 0.10)
        hair.lock(o, k(math.cos(a) * 0.235 - 0.06, math.sin(a) * 0.235, -0.24 - r.uniform(0, 0.07)) + back * 0.16 * sway + V((0, 0, 0.05 * bob)), 0.070,
                  KR @ V((math.cos(a) * 0.05, math.sin(a) * 0.05, 0)), 0.6, KR @ V((math.cos(a), math.sin(a), 0)), 0.55)
    hu.done(hair)
    ruff(hu, 0.265, 0.225, 13)
    tache = Part("Zwirbelbart", "hair", 0.011)
    for s in (-1, 1):
        tache.tube(*resample([k(0.262, s * 0.006, -0.068), k(0.232, s * 0.075, -0.092), k(0.185, s * 0.150, -0.070), k(0.175, s * 0.185, -0.015)], [0.026, 0.030, 0.019, 0.004], 6), 0.9, None, 10)
    hu.done(tache)
    chin = Part("Kinnbart", "hair", 0.011)
    chin.lock(k(0.205, 0, -0.165), k(0.262, 0, -0.300), 0.042, KR @ V((0.02, 0, 0)), 0.75)
    hu.done(chin)

    # Schlapphut: zur Kamera hochgeschlagen
    H = hu.K @ Matrix.Translation(V((-0.025, 0, 0.19))) @ Matrix.Rotation(math.radians(-7), 4, "Y") @ Matrix.Rotation(math.radians(9), 4, "X")
    t = lambda *q: H @ V(q)
    brim = Part("Hutkrempe", "felt", 0.019, shadow=False)

    def edge(u, v):
        a = 2 * math.pi * u
        rr = 0.15 + 0.245 * v
        return t(math.cos(a) * rr * 1.06, math.sin(a) * rr, 0.15 * v * v * max(0, -math.sin(a - 0.35)) ** 1.5 - 0.05 * v * max(0, -math.cos(a)) + 0.012 * v * math.sin(3 * a))
    hu.done(sheet(brim, edge, 48, 5, 0.026))
    piping = Part("Hutborte", "gold", 0.009)
    piping.tube([edge(i / 48, 1.0) for i in range(49)], [0.016] * 49, 1, None, 8)
    hu.done(piping)
    crown = Part("Hutkopf", "felt", 0.019, shadow=False)
    crown.tube([t(0, 0, z) for z in (-0.02, 0.0, 0.10, 0.185, 0.215)], [0.225, 0.222, 0.196, 0.172, 0.115], 1, H.to_3x3() @ V((1, 0, 0)), 26)
    hu.done(crown)
    band = Part("Hutband", "team", 0.011)
    band.tube([t(0, 0, z) for z in (0.012, 0.022, 0.066, 0.076)], [0.222, 0.232, 0.222, 0.206], 1, H.to_3x3() @ V((1, 0, 0)), 26)
    hu.done(band)
    o = t(-0.05, -0.205, 0.07)
    lift = V((-0.18 * sway, 0, 0.06 * bob))
    pl = Part("Hutfeder", "team", 0.015)
    feather(pl, o, o + back * 0.62 + V((0, -0.02, 0.10)) + lift, 0.090, V((0, 0, 0.20)), dead)
    feather(pl, o, o + back * 0.46 + V((0, -0.03, -0.10)) + lift, 0.070, V((0, 0, 0.13)), dead)
    hu.done(pl)
    pl = Part("Hutfeder hell", "lace", 0.015)
    feather(pl, o, o + back * 0.52 + V((0, -0.05, 0.26)) + lift, 0.075, V((0, 0, 0.18)), dead)
    hu.done(pl)
    gem = Part("Agraffe", "gold", 0.010)
    gem.ell(o, 0.042)
    hu.done(gem)

    tip = rapier(hu, hu.arms["r"][2], p["blade"])
    hu.grip("r", p["blade"], 0.026)
    hu.fist("l", p.get("open", True))
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return tip


def musket(hu, origin, axis, lit=True):
    """Luntenschlossmuskete; origin liegt am Abzug, axis zeigt zur Muendung."""
    axis = V(axis).normalized()
    up = V((-axis.z, 0, axis.x)).normalized()
    q = lambda t, z=0.0, y=0.0: origin + axis * t + up * z + V((0, y, 0))
    side = axis.cross(up)
    st = Part("Schaft", "wood", 0.017)
    st.tube(*resample([q(-0.46, -0.115), q(-0.40, -0.095), q(-0.20, -0.030), q(-0.04, 0.005), q(0.25, 0.010), q(0.74, 0.012)],
                      [0.076, 0.088, 0.058, 0.044, 0.046, 0.034], 5), 0.62, side, 14)
    hu.done(st)
    br = Part("Lauf", "steel", 0.015)
    br.tube([q(t, 0.050) for t in (-0.05, -0.04, 0.10, 0.98, 1.0, 1.05, 1.06)], [0.034, 0.047, 0.042, 0.031, 0.044, 0.046, 0.036], 1, up, 14)
    hu.done(br)
    bd = Part("Laufringe", "gold", 0.010)
    for t in (0.14, 0.42, 0.70):
        bd.tube([q(t - 0.018, 0.026), q(t, 0.026), q(t + 0.018, 0.026)], [0.052, 0.060, 0.052], 1, up, 14)
    bd.box(q(0.0, 0.015, -0.040), (0.15, 0.022, 0.060), Matrix((axis, V((0, 1, 0)), up)).transposed())
    bd.tube([q(-0.46, -0.115), q(-0.475, -0.120), q(-0.485, -0.122)], [0.080, 0.084, 0.070], 0.62, side, 14)
    hu.done(bd)
    lk = Part("Luntenhahn", "steel", 0.009)
    lk.tube(*resample([q(0.02, 0.03, -0.055), q(0.07, 0.11, -0.055), q(0.0, 0.15, -0.05)], [0.012, 0.012, 0.010], 4), 1, None, 8)
    hu.done(lk)
    if lit:
        g = Part("Lunte", "ember", 0.010, shadow=False)
        g.ell(q(-0.01, 0.155, -0.05), 0.022)
        hu.done(g)
    return q(1.06, 0.05)


def musketeer(kit, root, view, p):
    """Landsknecht: staemmig, Morion, geflochtener Rauschebart, Pluderhosen, zwoelf Apostel am Bandelier."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.235, 0.300, 0.245), belly=(0.270, 0.295, 0.24), pelvis=(0.210, 0.255, 0.18), pecs=0, traps=0.8,
                    neck=(0.14, 0.12), shoulder=0.350, delt=0.140, upper=(0.106, 0.112, 0.084), fore=(0.086, 0.102, 0.070),
                    arm=(0.35, 0.34), leg=(0.375, 0.355), thigh=(0.150, 0.135, 0.095), calf=(0.096, 0.108, 0.072),
                    foot=1.0, hip=0.145, hand=1.0, boots=True),
               dict(size=1.0, jaw=1.0, nose=1.30, brow=1.15, eye=1.0, ear=0.9))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.8, dead)
    hu.trousers("cloth", 0.016)
    hu.boots("leather", 0.80, "leather")
    garter = Part("Kniebaender", "gold", 0.012)
    for n in "rl":
        _, kn, an, _ = hu.legs[n]
        d = (an - kn).normalized()
        o = kn.lerp(an, 0.16)
        garter.tube([o - d * 0.035, o - d * 0.02, o + d * 0.02, o + d * 0.035], [0.120, 0.136, 0.136, 0.120], 1, d.orthogonal())
        garter.lock(o + V((0.04, -0.13, 0)), o + V((0.02, -0.17, -0.13)), 0.030, (0, 0, 0), 0.4)
    hu.done(garter)
    for n in "rl":
        hip, kn, _, _ = hu.legs[n]
        puff(hu.done, hip + (hip - kn) * 0.08, hip.lerp(kn, 0.98), 0.222, "team", "cloth", 9, 0.052)
    hu.sleeves("cloth", 0.024, 0.86)
    vest = Part("Wams", "team", 0.024, remesh=0.018, smooth=6)
    vest.ell(c(-0.02, 0, 0.02), (0.272, 0.332, 0.275), CR)
    vest.ell((c(0, 0, -0.25) + h(0.02, 0, 0.18)) / 2, (0.305, 0.330, 0.265), CR)
    vest.tube([h(0, 0, 0.17), h(0, 0, 0.08), h(0.01, 0, -0.03)], [0.300, 0.325, 0.350], 0.90, hu.HR @ V((1, 0, 0)), 26)
    coat = hu.done(vest)
    ink = Inker(coat, view, kit, root, "goldflat")
    for y in (-0.16, 0.02, 0.18):
        for z in (0.02, -0.16):
            ink.stroke([c(0.2, y - 0.02, z + 0.05), c(0.2, y, z), c(0.2, y + 0.02, z - 0.05)], 0.018)
    ink.done()
    for n in "rl":
        sh, el, ha = hu.arms[n]
        d = (el - sh).normalized()
        puff(hu.done, sh - d * 0.13, sh + d * 0.25, 0.200, "team", "cloth", 9, 0.046)
        e = (ha - el).normalized()
        puff(hu.done, el - e * 0.05, el + e * 0.20, 0.128, "team", "cloth", 8, 0.032)
    hu.belt(0.322, 0.350, 0.125, 0.044)
    buckle = Part("Schnalle", "gold", 0.012)
    buckle.box(h(0.330, -0.02, 0.125), (0.03, 0.10, 0.085), hu.HR)
    hu.done(buckle)
    # Bandelier mit Pulverhuelsen
    strap = Part("Bandelier", "leather", 0.013)
    path = [c(-0.08, 0.24, 0.27), c(0.17, 0.17, 0.20), c(0.275, 0.02, 0.03), c(0.290, -0.17, -0.17), c(0.150, -0.330, -0.330), c(-0.12, -0.330, -0.38)]
    pts, _ = resample(path, [1] * 6, 6)
    strap.tube(pts, [0.036] * len(pts), 0.45, CR @ V((1, 0, 0)))
    hu.done(strap)
    flask, cap = Part("Pulverhuelsen", "wood", 0.012), Part("Huelsendeckel", "gold", 0.009)
    for i, j in enumerate((8, 12, 16, 20, 24)):
        o = pts[j] + (pts[j] - c(-0.02, 0, -0.10)).normalized() * 0.055
        dn = V((-0.10 * sway, 0, -1)).normalized()
        flask.tube([o + dn * t_ for t_ in (0.02, 0.03, 0.12, 0.135)], [0.028, 0.036, 0.036, 0.022], 1, None, 12)
        cap.tube([o - dn * 0.02, o - dn * 0.01, o + dn * 0.03], [0.020, 0.034, 0.036], 1, None, 12)
    hu.done(flask)
    hu.done(cap)
    ruff(hu, 0.30, 0.255, 14, 0.15)
    beard, r = Part("Rauschebart", "hair", 0.016), rng(6)
    for rg, (n, z0, ln, wd) in enumerate(((8, -0.085, 0.20, 0.066), (6, -0.12, 0.28, 0.070))):
        for i in range(n):
            q = i / (n - 1) * 2 - 1
            w_ = q * 1.7
            rad = 0.145 + rg * 0.03
            x, y = math.cos(w_) * rad + 0.045, math.sin(w_) * rad * 1.1
            zz = z0 + 0.13 * abs(q) ** 1.6
            beard.lock(k(x, y, zz), k(x * 1.2 + 0.03, y * 0.75, zz - ln * (1 - 0.4 * abs(q)) * r.uniform(0.92, 1.1)) + back * 0.08 * sway, wd, KR @ V((0.04, 0, 0)), 0.6,
                       KR @ V((math.cos(w_), math.sin(w_), 0)))
    for s in (-1, 1):
        beard.lock(k(0.275, s * 0.006, -0.078), k(0.15, s * 0.23, -0.085), 0.052, KR @ V((0.06, 0, -0.01)), 0.7)
    hu.done(beard)
    # Morion: Haube, hoher Kamm, an beiden Enden hochgezogene Krempe
    crown = Part("Morion", "steel", 0.022, remesh=0.015, smooth=4)
    crown.ell(k(-0.035, 0, 0.165), (0.250, 0.232, 0.200), KR)
    hu.done(crown)
    comb = Part("Helmkamm", "steel", 0.017)
    comb.tube([k(-0.035 + math.cos(a) * 0.235, 0, 0.165 + math.sin(a) * 0.245) for a in (math.radians(12 + 156 * i / 16) for i in range(17))],
              [0.03 + 0.060 * math.sin(math.pi * i / 16) for i in range(17)], 0.30, KR @ V((0, 1, 0)), 12)
    hu.done(comb)
    brim = Part("Helmkrempe", "steel", 0.016, shadow=False)

    def edge(u, v):
        a = 2 * math.pi * u
        e = abs(math.cos(a)) ** 4
        return k(-0.035 + math.cos(a) * (0.235 + (0.085 + 0.11 * e) * v), math.sin(a) * (0.220 + 0.080 * v), 0.135 - 0.050 * v * (1 - e) + 0.115 * e * v * v)
    hu.done(sheet(brim, edge, 48, 4, 0.022))
    trim = Part("Helmborte", "gold", 0.010)
    trim.tube([edge(i / 48, 1.0) for i in range(49)], [0.017] * 49, 1, None, 8)
    trim.tube(ring(lambda a: k(-0.035 + math.cos(a) * 0.252, math.sin(a) * 0.236, 0.165)), [0.017] * 29, 1, None, 8)
    hu.done(trim)
    pl = Part("Helmfeder", "team", 0.015)
    o = k(-0.24, -0.05, 0.20)
    for i in range(3):
        feather(pl, o, o + back * (0.24 + 0.10 * i) + V((-0.14 * sway, (i - 1) * 0.03, 0.30 - 0.17 * i + 0.05 * bob)), 0.066, V((-0.02, 0, 0.09)), dead)
    hu.done(pl)

    ax = V(p["gun"]).normalized()
    hr = hu.arms["r"][2]
    tip = musket(hu, hr - ax * p.get("gun_t", 0.0) + V((0, 0, 0.02)), ax)
    hu.grip("r", ax, 0.036)
    # Stuetzgabel in der linken Hand
    if p.get("fork"):
        hl, d = hu.arms["l"][2], V(p["fork"]).normalized()
        foot = hl - d * ((hl.z - p.get("fork_z", 0.0)) / max(0.3, d.z)) if not dead else hl - d * 0.85
        rod = Part("Stuetzgabel", "darkwood", 0.014)
        rod.tube([foot, hl + d * 0.09], [0.022, 0.024], 1, None, 10)
        hu.done(rod)
        fk = Part("Gabel", "steel", 0.011)
        fk.tube(*resample([hl + d * 0.24 + V((0.07, 0, 0)), hl + d * 0.13 + V((0.055, 0, 0)), hl + d * 0.085, hl + d * 0.13 - V((0.055, 0, 0)), hl + d * 0.24 - V((0.07, 0, 0))], [0.011, 0.017, 0.022, 0.017, 0.011], 5), 1, None, 8)
        fk.lock(foot + d * 0.10, foot, 0.028, (0, 0, 0), 0.8, None, 0.2)
        hu.done(fk)
        hu.grip("l", d, 0.026)
    else:
        hu.fist("l", p.get("open", False))
    if p.get("blast"):
        blast(hu.done, tip, ax, 0.90, p["blast"] == "late")
    return tip


def cavalry(kit, root, view, p):
    """Fluegelreiterin: Federschwingen am Rueckenpanzer, Saebel, schlanker Fuchs."""
    done = lambda part: part.build(root, kit)
    pitch, sway, bob, dead = p["d_pitch"], p["sway"], p["bounce"], p.get("dead", False)
    B, N = steed(kit, root, view, p, 0.86, False)
    f, k, BR, NR = lambda *a: B @ V(a), lambda *a: N @ V(a), B.to_3x3(), N.to_3x3()
    bl = Part("Blesse", "blaze", 0, shadow=False)
    bl.tube(*resample([k(0.05, 0, 0.142), k(0.18, 0, 0.078), k(0.36, 0, 0.040)], [0.052, 0.036, 0.050], 5), 0.4, NR @ V((0, 0, 1)), 10)
    done(bl)
    # Schabracke mit spitzem Zipfel
    nx0, nx1 = -0.66, 0.26

    def cloth(u, v):
        s, w = (1 if v >= 0 else -1), abs(v)
        ry, rz = 0.290, 0.302
        if w < 0.5:
            a = w / 0.5 * math.pi / 2
            y, z, low = ry * math.sin(a), rz * math.cos(a), 0
        else:
            low = (w - 0.5) / 0.5
            y, z = ry + 0.05 * low, -low * (0.17 + 0.30 * max(0, 1 - u / 0.55) ** 1.3)
        x = nx0 + (nx1 - nx0) * u - 0.17 * low * max(0, 1 - u / 0.55)
        return f(x, s * y, z + 0.035) + V((-0.10 * sway * low, 0, 0.04 * bob * low))
    done(sheet(Part("Schabracke", "team", 0.021), lambda u, v: cloth(u, v * 2 - 1), 22, 20, 0.022))
    trim = Part("Schabrackenborte", "gold", 0.011)
    for v in (-0.97, 0.97):
        trim.tube([cloth(i / 30, v) for i in range(31)], [0.023] * 31, 0.6, (0, 1, 0), 8)
    for u in (0.02, 0.98):
        trim.tube([cloth(u, j / 24 * 1.94 - 0.97) for j in range(25)], [0.020] * 25, 0.8, None, 8)
    done(trim)
    n = V((0, -1, 0.05)).normalized()
    sun_sign(done, Matrix.Translation(cloth(0.20, -0.72) + n * 0.040) @ (BR @ n).to_track_quat("X", "Z").to_matrix().to_4x4(), 0.120)
    saddle = Part("Sattel", "leather", 0.019, remesh=0.015, smooth=4)
    saddle.ell(f(-0.08, 0, 0.35), (0.22, 0.20, 0.065), BR)
    saddle.ell(f(-0.27, 0, 0.42), (0.05, 0.17, 0.10), BR)
    saddle.ell(f(0.12, 0, 0.40), (0.04, 0.11, 0.10), BR)
    done(saddle)
    st = Part("Brustriemen", "leather", 0.011)
    st.tube(*resample([f(0.20, -0.255, 0.04), f(0.46, -0.215, 0.02), f(0.605, 0, 0.0), f(0.46, 0.215, 0.02), f(0.20, 0.255, 0.04)], [0.024] * 5, 7), 0.6, None, 10)
    done(st)
    md = Part("Brustmedaillon", "gold", 0.011)
    md.ell(f(0.485, -0.205, 0.02), (0.055, 0.030, 0.055))
    done(md)

    sc = 0.68
    seat = bpy.data.objects.new("Reiterin", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    S = B @ Matrix.Translation(V((-0.07, 0, 0.43))) @ Matrix.Rotation(-math.radians(pitch * 0.7), 4, "Y") @ Matrix.Diagonal((sc, sc, sc, 1)) @ Matrix.Translation(V((0, 0, -0.74)))
    seat.matrix_local = S
    vr = (S.to_3x3().inverted() @ V(view)).normalized()
    rp = {**RIDER, "hand_r": (0.42, -0.46, 1.08), "sabre": (0.74, -0.05, 0.67), **p["rider"]}
    hu = Human({**kit, "ink_scale": 1.25}, seat, vr, rp,
               dict(chest=(0.185, 0.235, 0.215), belly=(0.150, 0.180, 0.22), pelvis=(0.175, 0.230, 0.16), pecs=0, traps=0.5,
                    neck=(0.085, 0.080), shoulder=0.285, delt=0.110, upper=(0.086, 0.088, 0.068), fore=(0.068, 0.080, 0.054),
                    arm=(0.35, 0.33), leg=(0.36, 0.34), thigh=(0.140, 0.120, 0.086), calf=(0.082, 0.088, 0.060), foot=0.88, hip=0.13, hand=0.92,
                    boots=True, glove="leather"),
               dict(size=1.02, jaw=0.80, nose=0.58, brow=0.65, ear=0.6, eye=1.24, lash=1.0, chin=0.8))
    c, K, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    rage = rp["rage"]
    hu.body()
    hu.head(rage * 0.8, dead)
    if rage > 0.85:
        hu.mouth(-0.112, 0.6, 0.205, 3)
    else:
        ink = Inker(hu.head_ob, vr, {**kit}, seat)
        ink.stroke([K(0.20, -0.075, -0.098), K(0.24, -0.02, -0.114), K(0.22, 0.045, -0.100)], 0.014)
        ink.done()
    # Schwingen: gebogene Holzleiste mit Federkranz
    for s in (1, -1):
        rib = [c(-0.20, s * 0.13, -0.16), c(-0.40, s * 0.17, 0.12), c(-0.50, s * 0.20, 0.48), c(-0.42, s * 0.21, 0.84), c(-0.16, s * 0.20, 1.06)]
        rib = [q + V((-0.10 * sway * i / 4, 0, 0.02 * bob * i)) for i, q in enumerate(rib)]
        pts, _ = resample(rib, [1] * 5, 5)
        fl, tipf = Part("Schwungfedern", "lace", 0.014), Part("Federspitzen", "team", 0.012)
        for i in range(1, len(pts) - 1):
            t_ = (pts[i + 1] - pts[i - 1]).normalized()
            nr = V((-t_.z, 0, t_.x)).normalized()
            l = 0.20 + 0.15 * math.sin(math.pi * min(1, i / (len(pts) - 1) * 1.15))
            e = pts[i] + nr * l - t_ * 0.13 + V((-0.05 * sway, 0, 0))
            fl.lock(pts[i], e, 0.062, nr.cross(V((0, 1, 0))) * 0.02, 0.35, (0, 1, 0), 0.6)
            m = pts[i].lerp(e, 0.62)
            tipf.lock(m, e + (e - m) * 0.12, 0.050, (0, 0, 0), 0.52, (0, 1, 0), 0.4)
        hu.done(fl)
        hu.done(tipf)
        lat = Part("Fluegelleiste", "gold", 0.013)
        lat.tube(pts, [0.034] * len(pts), 0.8, None, 10)
        hu.done(lat)
    hu.trousers("team", 0.018)
    hu.boots("leather", 0.16, "gold", 0.03)
    hu.sleeves("cloth", 0.030, 0.84)
    hu.tunic("team", 0.028, 0.20, 1.35)
    cu = Part("Kuerass", "steel", 0.022, remesh=0.016, smooth=5)
    cu.ell(c(-0.005, 0, 0.03), (0.232, 0.268, 0.240), CR)
    cu.ell((c(0.0, 0, -0.22) + h(0.02, 0, 0.22)) / 2, (0.196, 0.218, 0.19), CR)
    cu_ob = hu.done(cu)
    ink = Inker(cu_ob, vr, kit, seat, "goldflat")
    ink.stroke([c(0.2, 0, 0.17), c(0.2, 0, 0.0), c(0.2, 0, -0.22)], 0.016)
    for z in (-0.10, -0.17, -0.24):
        ink.stroke([c(0.2, -0.20, z + 0.05), c(0.2, -0.10, z), c(0.2, 0.0, z - 0.02)], 0.010)
    ink.done()
    pad = Part("Schulterstuecke", "steel", 0.017)
    for s, n_ in ((-1, "r"), (1, "l")):
        sh, el, _ = hu.arms[n_]
        d = (el - sh).normalized()
        for j, (t_, r_) in enumerate(((-0.02, 0.150), (0.07, 0.136))):
            o = sh + d * t_ + V((0, s * 0.012, 0.02))
            pad.tube([o - d * 0.035, o, o + d * 0.045, o + d * 0.06], [r_ * 0.55 if j == 0 else r_ * 0.94, r_, r_ * 1.04, r_ * 0.93], 1, d.orthogonal())
    hu.done(pad)
    sash = Part("Schaerpe", "gold", 0.013)
    sash.tube(ring(lambda a: h(math.cos(a) * 0.232, math.sin(a) * 0.264, 0.135 + 0.015 * math.sin(2 * a))), [0.050] * 29, 0.6, (1, 0, 0))
    o = h(-0.02, -0.27, 0.12)
    for i in range(2):
        sash.lock(o, o + V((-0.10 - 0.10 * i - 0.20 * sway, -0.06, -0.30 + 0.06 * i + 0.08 * bob)), 0.052, (0, 0, 0.02), 0.35, (0, 1, 0), 0.6)
    hu.done(sash)
    # Haar offen im Wind
    hair, r = Part("Haar", "hair", 0.016), rng(4)
    for i in range(13):
        a = 1.45 + (2 * math.pi - 2.9) * i / 12
        o = K(math.cos(a) * 0.17 - 0.03, math.sin(a) * 0.18, 0.06)
        hair.lock(o, K(math.cos(a) * 0.23 - 0.10, math.sin(a) * 0.24, -0.34 - r.uniform(0, 0.10)) + back * (0.10 + 0.26 * sway) + V((0, 0, 0.10 * bob)), 0.074,
                  KR @ V((-0.05, math.sin(a) * 0.04, 0)), 0.6, KR @ V((math.cos(a), math.sin(a), 0)), 0.5)
    for y, tz in ((-0.12, 0.02), (-0.06, 0.085), (0.06, 0.085)):
        hair.lock(K(0.12, y * 0.7, 0.215), K(0.215 - abs(y) * 0.4, y * 1.4, tz), 0.046, KR @ V((0.045, 0, 0.01)), 0.6, KR @ V((1, 0, 0.3)))
    hu.done(hair)
    helm = Part("Zischaegge", "steel", 0.020, remesh=0.015, smooth=4)
    helm.ell(K(-0.035, 0, 0.165), (0.240, 0.230, 0.185), KR)
    helm.limb([K(-0.04, 0, 0.27), K(-0.045, 0, 0.375)], [0.080, 0.022])
    hu.done(helm)
    rim = Part("Helmschirm", "gold", 0.012)
    rim.tube(ring(lambda a: K(math.cos(a) * 0.248 - 0.035 + 0.05 * max(0, math.cos(a)) ** 3, math.sin(a) * 0.238, 0.155)), [0.030] * 29, 0.6, KR @ V((1, 0, 0)))
    rim.ell(K(-0.045, 0, 0.385), 0.034)
    for s in (-1, 1):
        rim.lock(K(0.02, s * 0.215, 0.14), K(0.055, s * 0.205, -0.075), 0.050, KR @ V((0, s * 0.02, 0)), 0.4, KR @ V((0, 1, 0)), 0.4)
    hu.done(rim)
    pl = Part("Helmfeder", "team", 0.015)
    o = K(-0.045, 0, 0.39)
    for i in range(3):
        feather(pl, o, o + back * (0.20 + 0.10 * i) + V((-0.12 * sway, (i - 1) * 0.03, 0.20 - 0.13 * i + 0.05 * bob)), 0.054, V((0, 0, 0.08)))
    hu.done(pl)

    # Saebel mit Schwung
    ax, ha = V(rp["sabre"]).normalized(), hu.arms["r"][2]
    fw = V((ax.z, 0, -ax.x))
    fw = fw.normalized() if fw.length > 0.2 else V((1, 0, 0))
    q = lambda t_: ha + ax * t_ - fw * 0.20 * max(0, t_ / 1.0) ** 2 + fw * 0.05 * math.sin(math.pi * min(1, max(0, t_)))
    bl = Part("Saebelklinge", "steel", 0.018)
    ts = [0.07 + 0.99 * i / 12 for i in range(13)]
    bl.tube([q(t_) for t_ in ts], [0.040, 0.044, 0.045, 0.046, 0.047, 0.049, 0.051, 0.053, 0.055, 0.054, 0.046, 0.030, 0.003], 0.35, V((0, 1, 0)), 12)
    hu.done(bl)
    hl = Part("Saebelkorb", "gold", 0.013)
    hl.tube([ha + ax * 0.075 - fw * 0.10, ha + ax * 0.075 + fw * 0.13], [0.026, 0.030], 1, None, 10)
    hl.tube(*resample([ha + ax * 0.07 + fw * 0.12, ha + fw * 0.135, ha - ax * 0.13 + fw * 0.03], [0.022, 0.024, 0.020], 5), 1, None, 10)
    hl.ell(ha - ax * 0.13, 0.040)
    hu.done(hl)
    hu.grip("r", ax, 0.030)
    hu.fist("l")
    rein = Part("Zuegel", "leather", 0.010)
    a = S @ hu.arms["l"][2]
    for s in (-1, 1):
        e = k(0.30, s * 0.100, -0.05)
        rein.tube(*resample([a, a.lerp(e, 0.5) + V((0, s * 0.12, -0.10)), e], [0.014] * 3, 8), 1, None, 8)
    rein.tube(ring(lambda w: k(0.30, math.cos(w) * 0.100, -0.05 + math.sin(w) * 0.100)), [0.017] * 29, 1, NR @ V((1, 0, 0)), 8)
    rein.tube(ring(lambda w: k(-0.02 + 0.03 * math.cos(w), math.cos(w) * 0.135, -0.01 + math.sin(w) * 0.165)), [0.015] * 29, 1, NR @ V((1, 0, 0)), 8)
    done(rein)
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return S @ q(1.06)


def gun(done, T, fuse=False):
    """Bronzerohr im Rahmen T (x zur Muendung); liefert Muendung und Zuendloch."""
    t = lambda *q: T @ V(q)
    TR = T.to_3x3()
    z = TR @ V((0, 0, 1))
    b = Part("Rohr", "bronze", 0.024)
    prof = ((-0.50, 0.06), (-0.485, 0.135), (-0.44, 0.160), (-0.38, 0.150), (-0.05, 0.138), (0.04, 0.128), (0.42, 0.104), (0.54, 0.100), (0.62, 0.122), (0.69, 0.142), (0.72, 0.138), (0.725, 0.105))
    b.tube([t(x, 0, 0) for x, _ in prof], [r for _, r in prof], 1, z, 24)
    b.tube([t(x, 0, 0) for x in (-0.60, -0.555, -0.49)], [0.03, 0.036, 0.05], 1, z, 12)
    b.ell(t(-0.62, 0, 0), 0.062)
    done(b)
    rg = Part("Rohrringe", "gold", 0.013)
    for x, r in ((-0.40, 0.166), (-0.10, 0.154), (0.02, 0.146), (0.44, 0.120)):
        rg.tube([t(x - 0.022, 0, 0), t(x - 0.012, 0, 0), t(x + 0.012, 0, 0), t(x + 0.022, 0, 0)], [r * 0.93, r, r, r * 0.93], 1, z, 24)
    for s in (-1, 1):  # Delphinhenkel
        rg.tube(*resample([t(-0.05, s * 0.06, 0.12), t(-0.01, s * 0.06, 0.20), t(0.07, s * 0.06, 0.20), t(0.11, s * 0.06, 0.105)], [0.018, 0.022, 0.022, 0.016], 4), 1, None, 10)
    done(rg)
    bore = Part("Seele", "line", 0, shadow=False)
    bore.tube([t(0.70, 0, 0), t(0.732, 0, 0)], [0.082, 0.082], 1, z, 20)
    done(bore)
    if fuse:
        e = Part("Zuendfunken", "ember", 0.010, shadow=False)
        for a in (-0.7, 0, 0.7):
            e.lock(t(-0.33, 0, 0.14), t(-0.33 + 0.12 * math.sin(a), 0, 0.14 + 0.17 * math.cos(a)), 0.030, (0, 0, 0), 0.6, (0, 1, 0), 0.3)
        done(e)
    return t(0.73, 0, 0), t(-0.33, 0, 0.16)


def cannon(kit, root, view, p):
    """Bronzene Feldkanone; ein Lehrling mit viel zu grossem Barett schiebt, zuendet und haelt sich die Ohren zu."""
    done = lambda part: part.build(root, kit)
    sway, bob, dead = p["sway"], p["bounce"], p.get("dead", False)
    A = frame((0.10 + p["roll_x"], 0, WHEEL * p.get("axle", 1.0)), p["tip"], 0, p.get("lean", 0))
    a = lambda *q: A @ V(q)
    AR = A.to_3x3()
    loose = p.get("loose", 0.0)
    spoke_wheel(done, A @ Matrix.Translation(V((0, 0.33, 0))), p["wheel"])
    W = A @ Matrix.Translation(V((0, -0.33, 0)))
    if loose:
        W = Matrix.Translation(V((0.10 + 0.34 * loose, -0.36 - 0.24 * loose, WHEEL * (1 - loose) + 0.07 * loose + 0.12 * math.sin(math.pi * loose)))) @ Matrix.Rotation(-1.32 * loose, 4, "X")
    axle = Part("Achse", "steel", 0.016)
    axle.tube([a(0, -0.33, 0), a(0, 0.33, 0)], [0.045, 0.045], 1, None, 12)
    done(axle)
    # Lafette: zwei geschwungene Wangen
    fr = Part("Lafette", "team", 0.021)
    for s in (-1, 1):
        Q = A @ Matrix.Translation(V((0, s * 0.165, 0))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        out = [(0.34, 0.10), (0.36, 0.28), (0.24, 0.38), (-0.02, 0.36), (-0.24, 0.26), (-0.50, 0.16), (-0.86, 0.02), (-0.90, -0.10), (-0.70, -0.13), (-0.36, -0.02), (0.0, -0.02)]
        cx, cz = -0.12, 0.13
        fr.plate(Q @ Matrix.Translation(V((0, cx, cz))), [(x - cx, z - cz) for x, z in out], 0.06, 0.012)
    done(fr)
    iron = Part("Lafettenbeschlag", "steel", 0.013)
    for x, z in ((-0.42, 0.075), (-0.70, -0.045)):
        iron.box(a(x, 0, z), (0.065, 0.42, 0.18), AR)
    iron.tube([a(-0.84, -0.17, -0.03), a(-0.89, -0.17, 0.25)], [0.026, 0.024], 1, None, 10)
    iron.tube([a(-0.84, 0.17, -0.03), a(-0.89, 0.17, 0.25)], [0.026, 0.024], 1, None, 10)
    done(iron)
    bar = Part("Schiebestange", "wood", 0.016)
    bar.tube([a(-0.89, -0.27, 0.26), a(-0.89, 0.27, 0.26)], [0.034, 0.034], 1, None, 10)
    done(bar)
    T = A @ Matrix.Translation(V((0.12, 0, 0.42 - 0.10 * loose))) @ Matrix.Rotation(math.radians(p["aim"] * 0.55 + 14 * loose), 4, "Y")
    muzzle, vent = gun(done, T, p.get("fuse", False))
    tr = Part("Schildzapfen", "steel", 0.013)
    tr.tube([a(0.12, -0.245, 0.39), a(0.12, -0.235, 0.39), a(0.12, 0.24, 0.39)], [0.05, 0.062, 0.055], 1, None, 14)
    done(tr)
    spoke_wheel(done, W, p["wheel"])
    # -------------------------------------------------------------- Lehrling
    sc = 0.74
    O = p["crew_F"] if p.get("crew_F") else Matrix()
    O = Matrix.Translation(V((p["crew_x"], p.get("crew_y", -0.05), 0))) @ Matrix.Diagonal((sc, sc, sc, 1)) @ O
    seat = bpy.data.objects.new("Lehrling", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    seat.matrix_local = O
    inv = O.inverted()
    vr = (O.to_3x3().inverted() @ V(view)).normalized()
    cp = {**CREW, **p["crew"]}
    if p.get("push", True):
        cp["hand_l"] = tuple(inv @ a(-0.89, 0.19, 0.27))
        if not p.get("linstock"):
            cp["hand_r"] = tuple(inv @ a(-0.89, -0.19, 0.27))
    hu = Human({**kit, "ink_scale": 1.2}, seat, vr, cp,
               dict(chest=(0.180, 0.225, 0.205), belly=(0.160, 0.185, 0.22), pelvis=(0.165, 0.205, 0.15), pecs=0, traps=0.5,
                    neck=(0.080, 0.075), shoulder=0.255, delt=0.098, upper=(0.074, 0.076, 0.058), fore=(0.058, 0.068, 0.046),
                    arm=(0.35, 0.34), leg=(0.33, 0.31), thigh=(0.120, 0.102, 0.072), calf=(0.070, 0.076, 0.052), foot=1.0, hip=0.112, hand=1.0, boots=True),
               dict(size=1.14, jaw=0.86, nose=0.85, brow=0.75, ear=1.55, eye=1.25, chin=0.6))
    c, K, h, KR, back = hu.c, hu.k, hu.h, hu.KR, hu.back
    hu.body()
    hu.head(cp["rage"] * 0.5, dead)
    ink = Inker(hu.head_ob, vr, kit, seat)
    if cp["rage"] > 0.6:
        hu.mouth(-0.125, 0.6 * cp["rage"], 0.210, 2)
    else:
        ink.stroke([K(0.20, -0.085, -0.100), K(0.24, -0.02, -0.125), K(0.22, 0.05, -0.105)], 0.014)
    for y, zz in ((-0.105, -0.022), (-0.130, -0.042), (-0.148, -0.016)):
        ink.stroke([K(0.15, y - 0.008, zz), K(0.15, y, zz + 0.004), K(0.15, y + 0.008, zz)], 0.0085)
    ink.done()
    soot = Inker(hu.head_ob, vr, kit, seat, "soot")
    soot.stroke([K(0.2, -0.06, -0.060), K(0.2, -0.10, -0.085), K(0.2, -0.135, -0.075)], 0.026, 0.002)
    soot.stroke([K(0.2, 0.01, 0.125), K(0.2, -0.04, 0.140), K(0.2, -0.09, 0.128)], 0.020, 0.002)
    soot.done()
    hu.trousers("cloth", 0.012)
    hu.boots("leather", 0.60)
    for n_ in "rl":
        hip, kn, _, _ = hu.legs[n_]
        puff(hu.done, hip + (hip - kn) * 0.12, hip.lerp(kn, 0.95), 0.176, "jerkin", "gold", 8, 0.026)
    hu.sleeves("cloth", 0.034, 0.52)
    hu.tunic("leather", 0.024, 0.10, 1.15)
    hu.belt(0.215, 0.248, 0.125, 0.034, "gold")
    scarf = Part("Halstuch", "team", 0.015)
    scarf.tube(ring(lambda w: c(math.cos(w) * 0.135 + 0.02, math.sin(w) * 0.150, 0.255 - 0.02 * math.cos(w))), [0.058] * 29, 0.8, (0, 0, 1), 12)
    o = c(-0.10, -0.10, 0.25)
    for i in range(2):
        scarf.lock(o, o + back * (0.24 + 0.05 * i) + V((-0.10 * sway, 0, -0.12 - 0.10 * i + 0.06 * bob)), 0.050, (0, 0, 0.03), 0.4, (0, 1, 0), 0.6)
    hu.done(scarf)
    horn = Part("Pulverhorn", "lace", 0.014)
    horn.tube(*resample([h(0.10, -0.24, 0.06), h(0.02, -0.28, -0.06), h(-0.10, -0.27, -0.10), h(-0.19, -0.24, -0.04)], [0.054, 0.048, 0.032, 0.012], 5), 1, None, 12)
    hu.done(horn)
    hair, r = Part("Wuschelhaar", "hair", 0.015), rng(9)
    for i in range(17):
        w = 0.35 + (2 * math.pi - 0.7) * i / 16
        o = K(math.cos(w) * 0.165 - 0.03, math.sin(w) * 0.175, 0.13)
        hair.lock(o, K(math.cos(w) * 0.29 - 0.03, math.sin(w) * 0.28, 0.02 - r.uniform(0, 0.10) * (1 if math.cos(w) < 0.3 else 0.2)) + back * 0.08 * sway, 0.060,
                  KR @ V((0, 0, 0.05)), 0.6, KR @ V((math.cos(w), math.sin(w), 0)), 0.45)
    hu.done(hair)
    H = hu.K @ Matrix.Translation(V((-0.03, 0, 0.20))) @ Matrix.Rotation(math.radians(-10), 4, "Y") @ Matrix.Rotation(math.radians(13), 4, "X")
    t = lambda *q: H @ V(q)
    cap = Part("Barett", "team", 0.021, remesh=0.016, smooth=4)
    for i in range(9):
        w = 2 * math.pi * i / 9
        cap.ell(t(math.cos(w) * 0.19 - 0.04, math.sin(w) * 0.19, 0.075), (0.135, 0.135, 0.085))
    cap.ell(t(-0.03, 0, 0.10), (0.24, 0.24, 0.095), H.to_3x3())
    hu.done(cap)
    bd = Part("Barettband", "gold", 0.012)
    bd.tube(ring(lambda w: t(math.cos(w) * 0.232, math.sin(w) * 0.222, 0.0)), [0.030] * 29, 0.7, H.to_3x3() @ V((1, 0, 0)), 10)
    hu.done(bd)
    pl = Part("Barettfeder", "lace", 0.014)
    o = t(-0.02, -0.215, 0.07)
    feather(pl, o, o + back * 0.42 + V((-0.12 * sway, -0.03, 0.22 + 0.05 * bob)), 0.066, V((0, 0, 0.13)), dead)
    hu.done(pl)
    # Luntenstock: in der Hand oder auf dem Ruecken
    if p.get("linstock"):
        e = inv @ V(p["linstock_at"] if p["linstock"] != "vent" else vent)
        ha = hu.arms["r"][2]
        d = (e - ha).normalized()
        s0, s1 = ha - d * 0.30, ha + d * min(1.0, max(0.40, (e - ha).length - 0.02))
        hu.grip("r", d, 0.026)
        hu.fist("l")
    else:
        d = (c(-0.24, 0.16, 0.62) - c(-0.20, -0.20, -0.32)).normalized()
        s0, s1 = c(-0.20, -0.20, -0.32), c(-0.24, 0.16, 0.62)
        if p.get("push", True):
            hu.grip("r", (0, 1, 0), 0.04)
            hu.grip("l", (0, 1, 0), 0.04)
        else:
            hu.fist("r", p.get("open", False))
            hu.fist("l", p.get("open", False))
    rod = Part("Luntenstock", "darkwood", 0.013)
    rod.tube([s0, s1], [0.022, 0.022], 1, None, 10)
    hu.done(rod)
    coil = Part("Lunte", "rope", 0.010)
    for i in range(4):
        q = s1 - d * (0.05 + 0.045 * i)
        coil.tube([q - d * 0.018, q, q + d * 0.018], [0.028, 0.036, 0.028], 1, None, 10)
    hu.done(coil)
    gl = Part("Glut", "ember" if not dead else "rope", 0.012, shadow=False)
    gl.ell(s1 + d * 0.01, 0.034)
    hu.done(gl)
    if p.get("blast"):
        blast(done, muzzle, T.to_3x3() @ V((1, 0, 0)), 1.12, p["blast"] == "late")
    return muzzle


BUILD = {"duelist": duelist, "musketeer": musketeer, "cavalry": cavalry, "cannon": cannon}

# ================================================================= Posen
STAND = {
    "duelist": {**BASE, "pelvis": (0, 0, 0.895), "chest": (0.03, 0, 1.34), "chest_pitch": 5, "chest_twist": 8, "head": (0.11, -0.01, 1.75), "head_pitch": -1,
                "hand_r": (0.40, -0.36, 1.12), "elbow_r": (-0.7, -0.5, -0.6), "blade": (0.84, 0.0, 0.52), "hand_l": (-0.06, 0.42, 1.02), "elbow_l": (-0.4, 1, 0.1),
                "open": False, "foot_r": (-0.16, -0.12, 0), "foot_l": (0.20, 0.12, 0)},
    "musketeer": {**BASE, "pelvis": (0, 0, 0.80), "chest": (0.04, 0, 1.28), "chest_pitch": 7, "head": (0.16, -0.02, 1.72),
                  "hand_r": (0.27, -0.42, 1.00), "elbow_r": (-0.7, -0.6, -0.5), "gun": (-0.58, 0.05, 0.82), "gun_t": -0.34,
                  "hand_l": (0.46, 0.30, 1.12), "elbow_l": (-0.4, 0.8, -0.5), "fork": (0.10, 0, 1.0), "foot_r": (-0.18, -0.18, 0), "foot_l": (0.22, 0.18, 0)},
}


def walk(unit, i):
    ph = i / 8
    if unit == "cannon":  # gleiche Radgroesse und Zyklusstrecke wie die Balliste
        return castle.walk("ballista", i)
    s, co, L = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph), cycle(unit)
    down = math.cos(4 * math.pi * (ph - 0.06))
    flow = dict(sway=0.45 + 0.35 * math.sin(4 * math.pi * ph), bounce=0.5 * math.cos(4 * math.pi * (ph - 0.18)))
    if unit == "cavalry":  # Kanter: Hinterhand und Vorhand wiegen gegeneinander
        legs = {}
        for n, off, x0 in (("hr", 0.0, -0.50), ("hl", 0.20, -0.48), ("fr", 0.45, 0.42), ("fl", 0.65, 0.44)):
            x, z, pt = step(ph + off, L, 0.10, 0.24 if n[0] == "f" else 0.17, 34)
            legs[n] = (x0 + x, -0.13 if n[1] == "r" else 0.13, z, pt)
        z = 0.035 * math.sin(2 * math.pi * (ph + 0.10))
        return {**HORSE, "sway": 0.75 + 0.25 * s, "bounce": 0.6 * co, "d_body": (0, 0, 1.0 + z), "d_pitch": 4.5 * s, "d_twist": 2 * co, "legs": legs,
                "d_head": (0.83 + 0.04 * s, 1.47 + z * 0.5 - 0.03 * s, 32 + 6 * s), "tail": (0.4 * s, 0.22 + 0.08 * co),
                "rider": dict(chest=(0.09 + 0.02 * s, 0, 1.16 - 0.015 * co), chest_pitch=14 + 3 * s, head=(0.19 + 0.02 * s, -0.01, 1.58 - 0.02 * co),
                              hand_r=(0.46, -0.44, 1.10 + 0.03 * co), sabre=(0.80 + 0.04 * s, -0.05, 0.60), sway=0.7 + 0.25 * s, bounce=0.6 * co)}
    rx, rz, rp = step(ph, L)
    lx, lz, lp = step(ph + 0.5, L)
    b = STAND[unit]
    amp, w = {"duelist": (0.75, 0.065), "musketeer": (0.95, 0.10)}[unit]
    z = -0.032 * down * amp
    p = {**b, **flow, "pelvis": add(b["pelvis"], 0, -0.03 * s * amp, z), "pelvis_twist": -9 * co * amp,
         "chest": add(b["chest"], 0.02, -0.02 * s * amp, z * 1.2), "chest_pitch": b["chest_pitch"] + 3 + 2 * down,
         "chest_twist": b["chest_twist"] + 8 * co * amp, "chest_roll": 3 * s * amp,
         "head": add(b["head"], 0.03, 0, z * 0.9), "head_pitch": b["head_pitch"] + 2 - 3 * down, "head_twist": 8 - 3 * co,
         "foot_r": (rx, -w, rz), "foot_r_pitch": rp, "foot_l": (lx, w, lz), "foot_l_pitch": lp}
    if unit == "duelist":
        p.update(hand_r=(0.38 - 0.06 * co, -0.36, 1.12 + 0.02 * abs(co) + z), blade=(0.84, 0.0, 0.52 + 0.06 * s), hand_l=(-0.06, 0.42, 1.02 + z))
    else:
        # Die Stuetzgabel setzt wie ein Wanderstock mit dem rechten Fuss auf
        p.update(hand_r=(0.27, -0.42, 1.00 + z), gun=(-0.58 - 0.02 * down, 0.05, 0.82), hand_l=(0.50 + 0.10 * co, 0.30, 1.14 + z + 0.04 * max(0, s)),
                 fork=(0.12 + 0.16 * co, 0, 1.0), fork_z=0.09 * max(0, s) + 0.01)
    return p


SWING = {
    # Klinge zurueckziehen, tief anspannen, gestreckter Ausfall (12), mit Schwung zurueck
    "duelist": [
        dict(pelvis=(-0.03, 0, 0.87), chest=(-0.02, 0, 1.32), chest_pitch=1, chest_twist=20, head=(0.08, -0.01, 1.74), hand_r=(0.24, -0.48, 1.24), blade=(0.96, 0.05, 0.28),
             hand_l=(-0.30, 0.44, 1.30), elbow_l=(-0.3, 0.9, -0.4), sway=-0.2, rage=0.5),
        dict(pelvis=(-0.12, 0, 0.80), chest=(-0.13, 0, 1.25), chest_pitch=-2, chest_twist=36, head=(0.00, -0.01, 1.67), head_pitch=-2, hand_r=(-0.06, -0.52, 1.36), blade=(0.99, 0.10, 0.12),
             hand_l=(-0.46, 0.40, 1.44), elbow_l=(-0.3, 0.9, -0.4), sway=-0.4, bounce=0.3, rage=0.8, foot_r=(-0.24, -0.12, 0), foot_l=(0.20, 0.12, 0.04), foot_l_pitch=-12),
        dict(pelvis=(-0.14, 0, 0.77), chest=(-0.17, 0, 1.22), chest_pitch=-3, chest_twist=42, head=(-0.03, -0.01, 1.64), head_pitch=-3, hand_r=(-0.12, -0.52, 1.36), blade=(0.99, 0.12, 0.06),
             hand_l=(-0.50, 0.38, 1.46), elbow_l=(-0.3, 0.9, -0.4), sway=-0.3, bounce=0.5, rage=1.0, foot_r=(-0.26, -0.12, 0), foot_l=(0.26, 0.12, 0.09), foot_l_pitch=-16),
        dict(pelvis=(0.02, 0, 0.78), chest=(0.12, 0, 1.22), chest_pitch=16, chest_twist=0, head=(0.27, -0.01, 1.62), head_pitch=2, hand_r=(0.52, -0.30, 1.34), blade=(1, 0.0, 0.02),
             hand_l=(-0.36, 0.46, 1.40), elbow_l=(-0.2, 0.9, -0.4), sway=0.8, bounce=0.6, rage=1.0, foot_r=(-0.34, -0.12, 0.03), foot_r_pitch=14, foot_l=(0.44, 0.12, 0.06), foot_l_pitch=-10,
             smear=[(-0.10, -0.28, 1.38), (0.30, -0.28, 1.38), (0.70, -0.28, 1.36), (1.00, -0.28, 1.35)], smear_w=[0.004, 0.05, 0.06, 0.02]),
        dict(pelvis=(0.04, 0, 0.64), chest=(0.18, 0, 1.06), chest_pitch=24, chest_twist=-20, head=(0.35, -0.01, 1.45), head_pitch=4, hand_r=(0.70, -0.14, 1.20), blade=(1, 0.0, -0.05),
             elbow_r=(-0.2, -0.8, -0.5), hand_l=(-0.34, 0.42, 1.16), elbow_l=(-0.1, 0.9, -0.4), sway=0.9, bounce=-0.3, rage=1.0, foot_r=(-0.56, -0.12, 0.05), foot_r_pitch=22, foot_l=(0.44, 0.12, 0),
             smear=[(0.40, -0.02, 1.27), (0.80, -0.02, 1.27), (1.15, -0.02, 1.24), (1.50, -0.02, 1.20)], smear_w=[0.004, 0.055, 0.075, 0.015]),
        dict(pelvis=(0.03, 0, 0.66), chest=(0.16, 0, 1.08), chest_pitch=22, chest_twist=-14, head=(0.33, -0.01, 1.47), head_pitch=2, hand_r=(0.66, -0.18, 1.18), blade=(1, 0.0, 0.08),
             elbow_r=(-0.2, -0.8, -0.5), hand_l=(-0.34, 0.44, 1.20), elbow_l=(-0.1, 0.9, -0.4), sway=0.3, rage=0.7, foot_r=(-0.54, -0.12, 0.04), foot_r_pitch=18, foot_l=(0.42, 0.12, 0)),
        dict(pelvis=(0.07, 0, 0.80), chest=(0.14, 0, 1.24), chest_pitch=12, chest_twist=4, head=(0.27, -0.01, 1.64), hand_r=(0.52, -0.36, 1.26), blade=(0.55, 0.0, 0.84),
             hand_l=(-0.24, 0.44, 1.18), elbow_l=(-0.3, 0.9, -0.4), sway=-0.2, rage=0.4, foot_r=(-0.24, -0.12, 0), foot_l=(0.36, 0.12, 0.03), foot_l_pitch=-8),
        dict(pelvis=(0.02, 0, 0.88), chest=(0.06, 0, 1.32), chest_pitch=8, head=(0.17, -0.01, 1.73), hand_r=(0.42, -0.38, 1.18), blade=(0.70, 0.0, 0.72), hand_l=(-0.12, 0.43, 1.08), sway=-0.1),
    ],
    # Muskete von der Schulter, auf die Gabel, zielen, Schuss (12), Rueckstoss, abnehmen
    "musketeer": [
        dict(chest=(0.02, 0, 1.28), chest_pitch=4, chest_twist=10, hand_r=(0.32, -0.42, 1.22), gun=(-0.10, 0.03, 1.0), gun_t=-0.22, hand_l=(0.62, 0.24, 1.16), fork=(0.10, 0, 1), rage=0.4),
        dict(chest=(0.02, 0, 1.27), chest_pitch=4, chest_twist=16, hand_r=(0.26, -0.36, 1.36), gun=(0.62, 0.06, 0.78), gun_t=-0.06, hand_l=(0.72, 0.10, 1.24), fork=(0.10, 0, 1), rage=0.6, foot_l=(0.30, 0.18, 0)),
        dict(pelvis=(-0.02, 0, 0.78), chest=(0.02, 0, 1.25), chest_pitch=6, chest_twist=22, head=(0.17, -0.06, 1.68), head_pitch=5, hand_r=(0.20, -0.28, 1.40), gun=(0.99, 0.10, 0.08), hand_l=(0.76, 0.04, 1.27),
             fork=(0.06, 0, 1), rage=0.7, foot_l=(0.32, 0.18, 0), foot_r=(-0.24, -0.18, 0)),
        dict(pelvis=(-0.02, 0, 0.78), chest=(0.03, 0, 1.25), chest_pitch=8, chest_twist=22, head=(0.19, -0.08, 1.67), head_pitch=7, hand_r=(0.20, -0.28, 1.41), gun=(0.99, 0.10, 0.03), hand_l=(0.76, 0.04, 1.26),
             fork=(0.06, 0, 1), rage=0.9, foot_l=(0.32, 0.18, 0), foot_r=(-0.24, -0.18, 0)),
        dict(pelvis=(-0.07, 0, 0.77), chest=(-0.08, 0, 1.25), chest_pitch=-4, chest_twist=26, head=(0.04, -0.07, 1.68), head_pitch=-2, hand_r=(0.08, -0.30, 1.42), gun=(0.99, 0.10, 0.09), hand_l=(0.66, 0.04, 1.27),
             fork=(-0.02, 0, 1), sway=0.9, bounce=0.6, rage=1.0, foot_l=(0.32, 0.18, 0.03), foot_l_pitch=-8, foot_r=(-0.26, -0.18, 0), blast="now"),
        dict(pelvis=(-0.09, 0, 0.77), chest=(-0.11, 0, 1.25), chest_pitch=-7, chest_twist=26, head=(0.00, -0.06, 1.68), head_pitch=-4, hand_r=(0.05, -0.30, 1.44), gun=(0.97, 0.10, 0.20), hand_l=(0.64, 0.06, 1.28),
             fork=(-0.02, 0, 1), sway=0.4, rage=0.7, foot_l=(0.32, 0.18, 0.02), foot_l_pitch=-5, foot_r=(-0.26, -0.18, 0), blast="late"),
        dict(chest=(0.00, 0, 1.27), chest_pitch=3, chest_twist=16, head=(0.13, -0.03, 1.71), hand_r=(0.26, -0.38, 1.32), gun=(0.55, 0.05, 0.83), gun_t=-0.08, hand_l=(0.62, 0.20, 1.20), fork=(0.06, 0, 1), sway=-0.2, rage=0.4, foot_l=(0.27, 0.18, 0)),
        dict(chest=(0.03, 0, 1.28), chest_twist=8, hand_r=(0.31, -0.42, 1.14), gun=(-0.22, 0.03, 0.97), gun_t=-0.26, hand_l=(0.54, 0.27, 1.14), fork=(0.08, 0, 1), sway=-0.1),
    ],
}
# Steigen, Saebel ueber den Kopf, Hieb im Aufsetzen (12)
ATTACK4 = [
    dict(d_body=(-0.05, 0, 0.98), d_pitch=-3, d_head=(0.72, 1.52, 28), tail=(0.1, 0.10), sway=0.1,
         rider=dict(hand_r=(0.14, -0.54, 1.36), sabre=(0.05, -0.05, 1.0), chest_twist=18, rage=0.5)),
    dict(d_body=(-0.12, 0, 1.00), d_pitch=-11, d_head=(0.64, 1.62, 22), tail=(0.2, 0.05), sway=-0.2, bounce=0.4,
         legs={**FEET4, "fr": (0.34, -0.13, 0.18, 40), "fl": (0.42, 0.13, 0.08, 18)},
         rider=dict(hand_r=(-0.06, -0.50, 1.58), sabre=(-0.45, 0.0, 0.89), elbow_r=(-0.3, -1, 0.2), chest_twist=32, chest_pitch=0, rage=0.8)),
    dict(d_body=(-0.13, 0, 1.06), d_pitch=-19, d_head=(0.59, 1.73, 14), tail=(0.2, 0.0), sway=-0.1, bounce=0.8,
         legs={**FEET4, "fr": (0.44, -0.13, 0.38, 62), "fl": (0.52, 0.13, 0.26, 40)},
         rider=dict(hand_r=(-0.12, -0.46, 1.66), sabre=(-0.70, 0.0, 0.70), elbow_r=(-0.3, -1, 0.3), chest_twist=38, chest_pitch=2, rage=1.0)),
    dict(d_body=(0.05, 0, 1.01), d_pitch=-4, d_head=(0.79, 1.54, 28), tail=(-0.1, 0.20), sway=0.8, bounce=0.4,
         legs={"fr": (0.62, -0.13, 0.20, 20), "fl": (0.70, 0.13, 0.12, 0), "hr": (-0.58, -0.13, 0.03, 14), "hl": (-0.50, 0.13, 0, 0)},
         rider=dict(hand_r=(0.46, -0.50, 1.50), sabre=(0.86, -0.05, 0.50), chest_twist=4, chest_pitch=20, chest=(0.12, 0, 1.13), head=(0.25, -0.01, 1.54), rage=1.0),
         smear=[(0.10, -0.35, 2.24), (0.50, -0.35, 2.33), (0.88, -0.35, 2.25), (1.15, -0.35, 2.06)], smear_w=[0.004, 0.06, 0.12, 0.12]),
    dict(d_body=(0.14, 0, 0.94), d_pitch=5, d_head=(0.78, 1.34, 42), tail=(-0.2, 0.26), sway=0.9, bounce=-0.5,
         legs={"fr": (0.54, -0.13, 0, 0), "fl": (0.66, 0.13, 0, 0), "hr": (-0.52, -0.13, 0.06, 26), "hl": (-0.42, 0.13, 0.03, 16)},
         rider=dict(hand_r=(0.74, -0.42, 1.36), sabre=(0.99, 0.0, 0.04), chest_twist=-16, chest_pitch=32, chest=(0.19, 0, 1.09), head=(0.37, -0.01, 1.48), rage=1.0),
         smear=[(1.10, -0.30, 2.44), (1.52, -0.30, 2.16), (1.74, -0.30, 1.74), (1.78, -0.30, 1.30)], smear_w=[0.004, 0.09, 0.15, 0.10]),
    dict(d_body=(0.13, 0, 0.94), d_pitch=4, d_head=(0.78, 1.36, 42), tail=(-0.2, 0.18), sway=0.3,
         legs={"fr": (0.54, -0.13, 0, 0), "fl": (0.66, 0.13, 0, 0), "hr": (-0.52, -0.13, 0.04, 20), "hl": (-0.42, 0.13, 0.02, 12)},
         rider=dict(hand_r=(0.68, -0.44, 1.22), sabre=(0.98, 0.0, -0.10), chest_twist=-18, chest_pitch=30, chest=(0.18, 0, 1.10), head=(0.35, -0.01, 1.49), rage=0.7)),
    dict(d_body=(0.07, 0, 0.98), d_pitch=1, d_head=(0.78, 1.44, 36), tail=(0.0, 0.10), sway=-0.1,
         rider=dict(hand_r=(0.52, -0.48, 1.10), sabre=(0.92, -0.05, 0.30), chest_twist=0, chest_pitch=16)),
    dict(d_body=(0.02, 0, 1.0), d_head=(0.78, 1.48, 34), sway=0.0, rider=dict(hand_r=(0.45, -0.46, 1.08), sabre=(0.80, -0.05, 0.56), chest_twist=8)),
]
# Lunte nehmen, anblasen, ans Zuendloch, Schuss mit Rueckstoss (12); Koerperposen teils aus castle.CART_ATTACK
CANNON_ATTACK = [
    dict(linstock="hold", linstock_at=(-0.75, -0.45, 1.45), crew=dict(chest=(0.06, 0, 1.08), chest_pitch=12, head=(0.18, -0.02, 1.47), hand_r=(0.10, -0.46, 1.10), rage=0.3)),
    dict(linstock="hold", linstock_at=(-0.45, -0.40, 1.35), crew=dict(chest=(0.08, 0, 1.08), chest_pitch=16, head=(0.22, -0.02, 1.46), hand_r=(0.24, -0.46, 1.16), rage=0.4)),
    dict(linstock="vent", crew=dict(chest=(0.12, 0, 1.06), chest_pitch=22, head=(0.28, -0.02, 1.44), hand_r=(0.44, -0.36, 1.12), rage=0.5)),
    dict(linstock="vent", fuse=True, crew=dict(chest=(0.02, 0, 1.08), chest_pitch=8, head=(0.10, -0.02, 1.47), head_pitch=-4, hand_r=(0.46, -0.36, 1.14), rage=0.9)),
    {**{k_: v for k_, v in CART_ATTACK[4].items() if k_ not in ("smear", "smear_w")}, "roll_x": -0.13, "tip": -5, "blast": "now"},
    {**CART_ATTACK[5], "roll_x": -0.09, "blast": "late"},
    dict(roll_x=-0.04, push=False, wheel=0.08, crew=dict(chest=(0.00, 0, 1.10), chest_pitch=2, head=(0.10, -0.02, 1.51), head_pitch=-6, hand_r=(0.24, -0.44, 1.58), hand_l=(0.34, 0.26, 1.10), rage=0.7)),
    dict(crew=dict(chest=(0.10, 0, 1.07), chest_pitch=22, head=(0.27, -0.02, 1.45))),
]


def reaction(unit, i):
    if unit == "cavalry":
        p, F = castle.reaction("knight", i)
        q = 0 if i < 20 else max(0, ((0.12, 0.30, 0.52, 0.74, 0.92, 1.0, 0.97, 1.0)[i - 20] - 0.3) / 0.7)
        p["rider"]["sabre"] = (0.74 + 0.15 * q, -0.05 - 0.45 * q, 0.67 * (1 - q) + 0.02 * q)
        return p, F
    if unit == "cannon":
        p, F = castle.reaction("ballista", i)
        if i >= 20:
            p["crew_x"] += 0.14 * min(1, (i - 19) / 4)
        return p, F
    b, zp, zc = STAND[unit], STAND[unit]["pelvis"][2], STAND[unit]["chest"][2]
    p, F, mix = tumble(b, i)
    if i < 20:
        return p, F
    if unit == "duelist":
        p.update(blade=mix(b["blade"], (0.10, -0.35, 0.90)), hand_l=mix(p["hand_l"], (0.14, 0.50, zp + 0.24)))
    else:
        p.update(gun=mix(b["gun"], (0.02, -0.30, 0.95)), gun_t=-0.34 + 0.30 * min(1, (i - 20) / 4), hand_l=mix(p["hand_l"], (0.16, 0.44, zc - 0.10)), fork=None if i >= 22 else b["fork"], fork_z=0.1 * (i - 19))
    return p, F


def pose(unit, i):
    if i < 8:
        return walk(unit, i), Matrix()
    if i < 16:
        if unit == "cavalry":
            return {**HORSE, **ATTACK4[i - 8]}, Matrix()
        if unit == "cannon":
            return {**CART, **CANNON_ATTACK[i - 8]}, Matrix()
        return {**STAND[unit], **SWING[unit][i - 8]}, Matrix()
    return reaction(unit, i)


if __name__ == "__main__":
    main(BUILD, palette, pose, {"cannon": 0.12})
