"""Mittelalter im Tusche-Bilderbuch-Look: Schwertkaempfer, Bogenschuetzin, Ritter, Balliste.

blender -b --factory-startup -P tools/blender/ink/castle.py -- --out DIR --unit swordsman
        [--size 512] [--frames 0-27 | 0,4,12] [--save datei.blend]

Bildfolge, Koordinaten und Ablauf wie in stone.py.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from human import Human  # noqa: E402
from inkkit import Inker, Part, V, flat, frame, ik, resample, rng, toon  # noqa: E402
from stone import BASE, PXU, YAW, add, main, smear, step, tumble  # noqa: E402

UNITS = {
    "swordsman": dict(speed=43, ms=800, scale=0.50, kind="biped"),
    "archer": dict(speed=39, ms=760, scale=0.50, kind="biped"),
    "knight": dict(speed=55, ms=840, scale=0.55, kind="mounted"),
    # 825 ms: genau zwei Speichenabstaende je Zyklus, siehe WHEEL
    "ballista": dict(speed=27, ms=825, scale=0.51, kind="wheel-or-track"),
}
WHEEL = 0.38


def cycle(unit):
    u = UNITS[unit]
    return u["speed"] * u["ms"] / 1000 / (u["scale"] * PXU)


def palette(faction, unit):
    P = faction == "player"
    team = ("#14585c", "#22958f", "#4fc7b4") if P else ("#7a1524", "#c92f35", "#f0664f")
    skin = {"archer": ("#b8674f", "#eba67c", "#fcd0a4")}.get(unit, ("#a8573f", "#dd9160", "#f4b884"))
    hair = {"swordsman": ("#8a4a1c", "#d1862f", "#f2b95a"), "archer": ("#6e2415", "#b8431f", "#e8773a"),
            "ballista": ("#8f8a92", "#d8d3cc", "#fbf7ea")}.get(unit, ("#43161a", "#7c2c1e", "#b04a26"))
    if not P:
        skin = ("#85504a", "#bb8069", "#d9a78b")
        hair = ("#54505a", "#8f8b90", "#c4bfba") if unit == "ballista" else ("#141019", "#2a2029", "#4f3b44")
    steel = ("#3d4763", "#8593ab", "#dde6ec") if P else ("#23222f", "#565361", "#a39fa8")
    mail = ("#333a50", "#69758c", "#a9b6c4") if P else ("#1e1c27", "#45414e", "#7d7883")
    cloth = ("#a5845f", "#e6d1a4", "#fbf0d0") if P else ("#2b2029", "#4d3b44", "#77606a")
    jerkin = ("#33401f", "#64763a", "#99a657") if P else ("#2a1b21", "#523038", "#81505a")
    horse = ("#9c7f6a", "#e2cfb2", "#fbf2df") if P else ("#17131c", "#352c38", "#63535f")
    mane = ("#7a4a2a", "#bd8248", "#e6b777") if P else ("#4c0f1c", "#8c2329", "#c24a3c")
    return {
        "skin": toon("Haut", *skin, 0.05, 5), "hair": toon("Haar", *hair, 0.10, 9),
        "team": toon("Teamfarbe", *team, 0.08, 6), "steel": toon("Stahl", *steel, 0.10, 6, (0.20, 0.66)),
        "mail": toon("Kettenhemd", *mail, 0.42, 34, (0.24, 0.72)), "cloth": toon("Leinen", *cloth, 0.08, 6),
        "jerkin": toon("Wams", *jerkin, 0.12, 9), "gold": toon("Gold", "#8a5220", "#d99a35", "#fbdc7c", 0.10, 8),
        "leather": toon("Leder", "#371c17", "#6b3a24", "#985c36", 0.10, 9),
        "fur": toon("Fell", "#54331f", "#8f5f36", "#c0915a", 0.16, 11),
        "wood": toon("Holz", "#4c2a20", "#8c5732", "#bd8449", 0.14, 10),
        "darkwood": toon("Dunkles Holz", "#33191a", "#643526", "#935a38", 0.14, 10),
        "horse": toon("Pferd", *horse, 0.06, 4), "mane": toon("Maehne", *mane, 0.12, 9),
        "hoof": toon("Huf", "#241619", "#4a3230", "#775650", 0.08, 8),
        "rope": toon("Seil", "#8f6b43", "#d8b880", "#f6e3b4", 0.14, 16),
        "eye": flat("Auge", "#fff8e6"), "paint": flat("Bemalung", team[1]), "line": flat("Linie", "#2a1518"),
        "ink": flat("Tusche", "#1d1216", ink=True), "mouth": flat("Mund", "#3d0f16"),
        "smear": flat("Wischspur", "#fff0c4"), "goldflat": flat("Goldzeichen", "#ffd766"),
    }


# =============================================================== Bauteile
def ring(fn, n=28):
    return [fn(2 * math.pi * i / n) for i in range(n + 1)]


def sun_sign(done, M, r, key="goldflat"):
    """Wappen: Sonne in der yz-Ebene von M."""
    m3 = M.to_3x3()
    part = Part("Wappensonne", key, 0, shadow=False)
    part.ell(M.translation, (0.012, r * 0.48, r * 0.48), m3)
    for i in range(8):
        a = math.pi / 4 * i
        d = V((0, math.cos(a), math.sin(a)))
        part.lock(M @ (d * r * 0.56), M @ (d * r * (1.05 if i % 2 == 0 else 0.86)), r * 0.17, (0, 0, 0), 0.25, m3 @ V((1, 0, 0)), 0.2)
    done(part)


def heater(w, h, n=9):
    """Umriss eines Dreieckschilds."""
    side = [(w * (1 - t ** 2.6) ** 0.8, h * (0.42 - 0.98 * t)) for t in (i / n for i in range(n))]
    top = [(-w * 0.5, h * 0.46), (0, h * 0.50), (w * 0.5, h * 0.46)]
    return top + side + [(0, -h * 0.58)] + [(-y, z) for y, z in side[::-1]]


def blade(hu, ha, axis, length=0.92):
    axis = V(axis).normalized()
    q = lambda t: ha + axis * t
    flat_ = axis.cross(V((0, 1, 0)))
    side = flat_.cross(axis).normalized() if flat_.length > 0.1 else V((1, 0, 0))
    side = (side + V((0, -0.0, 0))).normalized()
    sw = Part("Klinge", "steel", 0.019)
    ts = (0.08, 0.10, 0.45, 0.78, 0.92, 1.0)
    sw.tube([q(0.08 + (length) * (t - 0.08) / 0.92) for t in ts], [0.050, 0.060, 0.058, 0.050, 0.036, 0.003], 0.30, side, 12)
    hu.done(sw)
    hilt = Part("Parierstange", "gold", 0.015)
    across = axis.cross(side).normalized()
    hilt.limb([q(0.085) - across * 0.145 - axis * 0.012, q(0.085), q(0.085) + across * 0.145 - axis * 0.012], [0.027, 0.032, 0.027])
    hilt.ell(q(-0.135), 0.046)
    hu.done(hilt)
    g = Part("Griff", "leather", 0.012)
    g.tube([q(-0.12), q(0.08)], [0.030, 0.030], 1, side, 12)
    hu.done(g)
    return q(length + 0.08)


# ================================================================ Figuren
def swordsman(kit, root, view, p):
    """Waffenknecht: breit, Schnauzbart, Nasalhelm, Kettenhemd, Waffenrock mit Sonne."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.235, 0.315, 0.25), belly=(0.245, 0.285, 0.24), pelvis=(0.205, 0.255, 0.18), pecs=0, traps=0.85,
                    neck=(0.15, 0.13), shoulder=0.365, delt=0.150, upper=(0.112, 0.118, 0.088), fore=(0.088, 0.104, 0.072),
                    arm=(0.35, 0.33), leg=(0.375, 0.355), thigh=(0.150, 0.135, 0.095), calf=(0.092, 0.100, 0.070),
                    foot=0.95, hip=0.14, hand=0.98, boots=True, glove="leather"),
               dict(size=0.98, jaw=1.0, nose=1.12, brow=1.05, eye=1.02))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage, dead)
    if rage > 0.5:
        hu.mouth(-0.155, 0.9 * rage, 0.225)
    hu.trousers("mail")
    hu.boots("leather", 0.30, "leather")
    hu.sleeves("mail", 0.030, 0.80)
    # Kettenhaube
    coif = Part("Kettenhaube", "mail", 0.020, remesh=0.015, smooth=5)
    coif.ell(k(-0.075, 0, 0.05), (0.205, 0.215, 0.225), KR)
    coif.limb([k(-0.06, 0, -0.06), c(-0.01, 0, 0.27)], [0.205, 0.225])
    coif.ell(c(0.0, 0, 0.245), (0.215, 0.29, 0.095), CR)
    hu.done(coif)
    tache = Part("Schnurrbart", "hair", 0.015)
    for s in (-1, 1):
        for q, (yy, zz, ww) in enumerate(((0.235, -0.145, 0.058), (0.19, -0.215, 0.046))):
            tache.lock(k(0.270, s * 0.004, -0.070 - q * 0.014), k(0.10, s * yy, zz + 0.03 * bob) + back * 0.03 * sway, ww, KR @ V((0.075, 0, 0.0)), 0.75)
    hu.done(tache)
    chin = Part("Kinnbart", "hair", 0.014)
    for y in (-0.07, -0.025, 0.025, 0.07):
        chin.lock(k(0.165, y, -0.165), k(0.215, y * 0.7, -0.31 + abs(y)) + back * 0.05 * sway, 0.046, KR @ V((0.02, 0, 0)), 0.65)
    hu.done(chin)
    # Nasalhelm mit Goldreif
    helm = Part("Helm", "steel", 0.023, remesh=0.015, smooth=4)
    helm.ell(k(-0.035, 0, 0.165), (0.245, 0.235, 0.175), KR)
    helm.limb([k(-0.04, 0, 0.20), k(-0.055, 0, 0.375)], [0.175, 0.028])
    hu.done(helm)
    rim = Part("Helmreif", "gold", 0.014)
    rim.tube(ring(lambda a: k(math.cos(a) * 0.250 - 0.035, math.sin(a) * 0.240, 0.150 + 0.012 * math.cos(a))), [0.032] * 29, 0.6, KR @ V((1, 0, 0)))
    rim.tube([k(0.222, 0, 0.17), k(0.262, 0, 0.09), k(0.292, 0, 0.005)], [0.036, 0.030, 0.034], 0.5, KR @ V((1, 0, 0)))
    hu.done(rim)
    plume = Part("Helmbusch", "team", 0.016)
    for i in range(5):
        o = k(-0.055, 0, 0.36)
        plume.lock(o, o + back * (0.20 + 0.055 * i) + V((0, (i - 2) * 0.03, 0.17 - 0.085 * i)) + V((-0.12 * sway, 0, 0.05 * bob)), 0.058,
                   (0, 0, 0.05), 0.5, (0, 1, 0), 0.5)
    hu.done(plume)
    # Waffenrock
    coat = hu.tunic("team", 0.040, 0.34, 1.32)
    hem = Part("Saum", "gold", 0.012)
    s_ = hu.s["pelvis"]
    sw = V((-0.10 * sway, 0, 0))
    hem.tube(ring(lambda a: h(math.cos(a) * (s_[1] + 0.04) * 0.95 * 1.32 + 0.02, math.sin(a) * (s_[1] + 0.04) * 1.32, -0.325) + sw), [0.022] * 29, 0.8, V((1, 0, 0)))
    hu.done(hem)
    hu.belt(0.292, 0.336, 0.135, 0.046)
    buckle = Part("Schnalle", "gold", 0.012)
    buckle.box(h(0.300, -0.02, 0.135), (0.03, 0.10, 0.085), hu.HR)
    hu.done(buckle)
    M = hu.C @ Matrix.Translation(V((0.232, -0.055, 0.035))) @ Matrix.Rotation(-0.18, 4, "Z")
    ink = Inker(coat, view, kit, root, "goldflat")
    for i in range(8):
        a = math.pi / 4 * i
        d = V((0, math.cos(a), math.sin(a)))
        ink.stroke([M @ (d * 0.050), M @ (d * 0.085), M @ (d * 0.120)], 0.018, 0.003)
    for w in (0.014, 0.034):
        ink.stroke([M @ V((0, math.cos(a) * w, math.sin(a) * w)) for a in (0, 1.3, 2.6, 3.9, 5.2, 6.3)], 0.020, 0.004)
    ink.done()
    # Schulterplatten
    pad = Part("Schulterplatten", "steel", 0.019)
    for s, n in ((-1, "r"), (1, "l")):
        sh, el, _ = hu.arms[n]
        d = (el - sh).normalized()
        for j, (t, r) in enumerate(((-0.02, 0.185), (0.075, 0.165), (0.15, 0.145))):
            o = sh + d * t + V((0, s * 0.012, 0.025))
            pad.tube([o - d * 0.035, o, o + d * 0.045, o + d * 0.06], [r * 0.55 if j == 0 else r * 0.94, r, r * 1.04, r * 0.93], 1, d.orthogonal())
    hu.done(pad)
    knee = Part("Kniebuckel", "steel", 0.015)
    for n in "rl":
        _, kn, an, _ = hu.legs[n]
        knee.ell(kn + V((0.045, 0, 0)), (0.098, 0.105, 0.105))
    hu.done(knee)

    tip = blade(hu, hu.arms["r"][2], p["sword"])
    hu.grip("r", p["sword"], 0.030)
    ha = hu.arms["l"][2]
    n = V(p["shield"]).normalized()
    S = Matrix.Translation(ha + n * 0.12) @ n.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(p.get("tilt", 0.0), 4, "X")
    if not dead:
        hu.fist("l")
    out = heater(0.29, 0.80)
    rimp = Part("Schildrand", "gold", 0.022)
    rimp.plate(S, out, 0.045, 0.03)
    hu.done(rimp)
    face = Part("Schildflaeche", "team", 0.0, shadow=False)
    face.plate(S @ Matrix.Translation(V((0.022, 0, 0.012))), [(y * 0.86, z * 0.86) for y, z in out], 0.02, 0.045)
    hu.done(face)
    half = Part("Schildfeld", "cloth", 0.0, shadow=False)
    half.plate(S @ Matrix.Translation(V((0.030, 0, 0.012))), [(max(0.0, y) * 0.86, z * 0.86) for y, z in out], 0.015, 0.045)
    hu.done(half)
    sun_sign(hu.done, S @ Matrix.Translation(V((0.092, 0, 0.05))), 0.165)
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return tip


def archer(kit, root, view, p):
    """Bogenschuetzin: schmal, Sommersprossen, Gugel mit langem Zipfel, kupferner Zopf, Langbogen."""
    hu = Human(kit, root, view, p,
               dict(chest=(0.170, 0.220, 0.215), belly=(0.145, 0.175, 0.22), pelvis=(0.170, 0.225, 0.16), pecs=0, traps=0.55,
                    neck=(0.080, 0.074), shoulder=0.255, delt=0.098, upper=(0.076, 0.078, 0.060), fore=(0.060, 0.070, 0.046),
                    arm=(0.35, 0.34), leg=(0.415, 0.400), thigh=(0.132, 0.112, 0.076), calf=(0.074, 0.084, 0.054),
                    foot=0.84, hip=0.110, hand=0.80, boots=True),
               dict(size=0.92, jaw=0.80, nose=0.55, brow=0.60, ear=0.6, eye=1.26, lash=1.0, chin=0.8))
    c, k, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    sway, bob, rage, dead = p["sway"], p["bounce"], p["rage"], p.get("dead", False)
    hu.body()
    hu.head(rage * 0.8, dead)
    ink = Inker(hu.head_ob, view, kit, root)
    if dead or rage > 0.85:
        hu.mouth(-0.108, 0.5, 0.20, 2)
    else:
        ink.stroke([k(0.20, -0.075, -0.098), k(0.24, -0.02, -0.112), k(0.22, 0.045, -0.100)], 0.012)
    for y, zz in ((-0.105, -0.022), (-0.128, -0.042), (-0.146, -0.016)):
        ink.stroke([k(0.15, y - 0.008, zz), k(0.15, y, zz + 0.004), k(0.15, y + 0.008, zz)], 0.0080)
    ink.done()
    hu.trousers("leather", 0.012)
    hu.boots("fur", 0.16, "cloth", 0.03)
    hu.sleeves("cloth", 0.024, 0.86)
    hu.tunic("jerkin", 0.026, 0.27, 1.42)
    lace = Part("Schnuerung", "rope", 0.006, shadow=False)
    for z in (0.02, -0.05, -0.12):
        lace.tube([c(0.205, -0.055, z), c(0.215, 0.0, z - 0.03), c(0.200, 0.05, z)], [0.011] * 3, 1, None, 8)
    hu.done(lace)
    hu.belt(0.226, 0.268, 0.135, 0.036)
    hu.wraps("l", (0.50, 0.60, 0.70, 0.80), 0.076)
    # Gugel
    hood = Part("Kapuze", "team", 0.021, remesh=0.015, smooth=5)
    hood.ell(k(-0.075, 0, 0.085), (0.235, 0.240, 0.235), KR)
    hood.limb([k(-0.09, 0, -0.03), c(-0.02, 0, 0.27)], [0.205, 0.165])
    tail = [k(-0.20, 0, 0.21), k(-0.36, -0.01, 0.20) + V((-0.04 * sway, 0, 0.03 * bob)),
            k(-0.47, -0.03, 0.02) + V((-0.12 * sway, 0, 0.06 * bob)), k(-0.49, -0.04, -0.20) + V((-0.24 * sway, 0, 0.10 * bob))]
    hood.tube(*resample(tail, [0.155, 0.090, 0.055, 0.022], 7))
    hu.done(hood)
    mantle = Part("Kragen", "team", 0.020, remesh=0.015, smooth=4)
    mantle.tube([c(-0.01, 0, 0.31), c(-0.01, 0, 0.25), c(-0.01, 0, 0.14), c(-0.02, 0, 0.055)], [0.15, 0.225, 0.315, 0.345], 0.74, CR @ V((1, 0, 0)), 28)
    hu.done(mantle)
    rim = Part("Kapuzensaum", "gold", 0.012)
    rim.tube(ring(lambda a: k(0.115 + 0.035 * math.cos(a), math.sin(a) * 0.205, 0.065 + math.cos(a) * 0.215)), [0.024] * 29, 1, KR @ V((1, 0, 0)))
    rim.tube(ring(lambda a: c(math.cos(a) * 0.258 - 0.02, math.sin(a) * 0.348, 0.060)), [0.020] * 29, 0.9, CR @ V((1, 0, 0)))
    hu.done(rim)
    hair = Part("Pony", "hair", 0.014)
    for y, tz in ((-0.13, -0.01), (-0.085, 0.08), (-0.03, 0.105), (0.03, 0.10), (0.09, 0.07)):
        hair.lock(k(0.12, y * 0.7, 0.255), k(0.215 - abs(y) * 0.4, y * 1.35, tz), 0.048, KR @ V((0.055, 0, 0.02)), 0.6, KR @ V((1, 0, 0.3)))
    hu.done(hair)
    braid = Part("Zopf", "hair", 0.015)
    o = k(0.09, -0.185, -0.06)
    sw = V((-0.16 * sway, 0, 0.07 * bob))
    pts, _ = resample([o, c(0.18, -0.20, 0.17), c(0.225, -0.215, -0.04) + sw * 0.5, c(0.21, -0.225, -0.24) + sw], [1] * 4, 3)
    for i, q in enumerate(pts):
        braid.ell(q + V((0.0, 0.016 * (-1) ** i, 0)), (0.050 - i * 0.0012, 0.046, 0.048))
    hu.done(braid)
    band = Part("Zopfband", "gold", 0.010)
    band.ell(pts[-1] - V((0, 0, 0.03)), (0.040, 0.040, 0.026))
    hu.done(band)
    tuft = Part("Zopfende", "hair", 0.012)
    tuft.lock(pts[-1] - V((0, 0, 0.03)), pts[-1] + V((-0.03, 0, -0.15)) + sw * 0.4, 0.040, (0, 0, 0), 0.7)
    hu.done(tuft)
    # Koecher
    a, b = c(-0.20, 0.10, -0.30), c(-0.25, -0.20, 0.24)
    quiv = Part("Koecher", "leather", 0.018)
    quiv.tube([a, a.lerp(b, 0.05), a.lerp(b, 0.9), b], [0.055, 0.075, 0.098, 0.092], 1, None, 18)
    hu.done(quiv)
    ax = (b - a).normalized()
    fl, sh = Part("Pfeilfedern", "cloth" if p.get("light", True) else "team", 0.010), Part("Pfeile", "wood", 0.008)
    for i, (dx, dy) in enumerate(((-0.04, -0.03), (0.035, -0.045), (0.0, 0.04), (0.045, 0.02))):
        q = b + V((dx, dy, 0.0))
        e = q + ax * (0.16 + 0.03 * (i % 2)) + V((dx * 0.5, dy * 0.5, 0))
        sh.tube([q - ax * 0.05, e], [0.012, 0.012], 1, None, 8)
        for s in (-1, 1):
            fl.lock(e - ax * 0.10, e + ax * 0.045 + V((s * 0.034, s * 0.015, 0)), 0.030, V((s * 0.02, 0, 0)), 0.35, (0, 1, 0), 0.5)
    hu.done(sh)
    hu.done(fl)
    strap = Part("Koecherriemen", "leather", 0.010)
    strap.tube(*resample([c(-0.10, -0.20, 0.27), c(0.15, -0.11, 0.17), c(0.215, 0.05, -0.02), c(0.12, 0.19, -0.20)], [0.024] * 4, 8), 0.5, CR @ V((1, 0, 0)))
    hu.done(strap)

    # Langbogen: gespannt laeuft der Pfeil von der Zug- zur Bogenhand
    hr, hl = hu.arms["r"][2], hu.arms["l"][2]
    draw = p.get("draw", 0.0)
    nock_hand = hr + V((0.045, 0, 0.0))
    d = (hl - nock_hand).normalized() if draw else V(p["aim"]).normalized()
    up = V((0.0, -0.16, 1.0))
    up = (up - d * up.dot(d)).normalized()
    g = hl + d * 0.02
    bend = 0.14 + 0.24 * draw
    L = 0.66 - 0.05 * draw
    tips = [g + up * (s * L) - d * bend for s in (1, -1)]
    bow = Part("Bogen", "wood", 0.017)
    bow.tube(*resample([tips[0] + d * 0.05 + up * 0.04, tips[0], g + up * 0.40 - d * bend * 0.32, g + up * 0.13 + d * 0.035, g - up * 0.13 + d * 0.035,
                        g - up * 0.40 - d * bend * 0.32, tips[1], tips[1] + d * 0.05 - up * 0.04],
                       [0.010, 0.018, 0.033, 0.036, 0.036, 0.033, 0.018, 0.010], 6), 0.8)
    hu.done(bow)
    wrap = Part("Bogengriff", "team", 0.012)
    wrap.tube([g + up * 0.11 + d * 0.035, g - up * 0.11 + d * 0.035], [0.043, 0.043], 1, None, 12)
    hu.done(wrap)
    rest = (tips[0] + tips[1]) / 2
    nock = nock_hand if draw else rest
    st = Part("Sehne", "eye", 0.006, shadow=False)
    st.tube([tips[0], nock], [0.0075] * 2, 1, None, 8)
    st.tube([nock, tips[1]], [0.0075] * 2, 1, None, 8)
    hu.done(st)
    tip = g + d * 0.24
    if p.get("loaded", True):
        base = nock if draw else tip - d * 0.80
        arrow = Part("Pfeil", "wood", 0.009)
        arrow.tube([base, tip], [0.0135] * 2, 1, None, 8)
        hu.done(arrow)
        hd = Part("Pfeilspitze", "steel", 0.013)
        hd.lock(tip - d * 0.03, tip + d * 0.13, 0.042, (0, 0, 0), 0.5, (0, 1, 0), 0.3)
        hu.done(hd)
        f = Part("Pfeilfahne", "team", 0.009)
        for s in (-1, 1):
            f.lock(base + d * 0.17, base + d * 0.015 + up * s * 0.050, 0.030, up * s * 0.02, 0.35, (0, 1, 0), 0.5)
        hu.done(f)
    hu.grip("l", up, 0.034)
    hu.fist("r", p.get("open", False))
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return tip


def lance(hu, ha, axis, front, rear):
    axis = V(axis).normalized()
    q = lambda t: ha + axis * t
    side = axis.orthogonal().normalized()
    wood = Part("Lanze", "cloth", 0.020)
    wood.tube([q(-rear), q(-rear + 0.03), q(-0.10), q(0.12), q(0.20), q(front)], [0.055, 0.075, 0.045, 0.048, 0.085, 0.034], 1, side, 16)
    hu.done(wood)
    band = Part("Lanzenstreifen", "team", 0, shadow=False)
    n = 9
    for i in range(n):
        t = 0.30 + (front - 0.38) * i / (n - 1)
        r = 0.085 + (0.034 - 0.085) * (t - 0.20) / (front - 0.20)
        band.tube([q(t), q(t + 0.05)], [r + 0.004, r + 0.002], 1, side, 16)
    hu.done(band)
    cup = Part("Handschutz", "steel", 0.018)
    cup.tube([q(0.10), q(0.12), q(0.22), q(0.235)], [0.165, 0.175, 0.090, 0.07], 1, side, 20)
    hu.done(cup)
    tip = Part("Lanzenspitze", "steel", 0.017)
    tip.lock(q(front - 0.06), q(front + 0.24), 0.066, (0, 0, 0), 0.6, (0, 1, 0), 0.3)
    hu.done(tip)
    pen = Part("Wimpel", "team", 0.014)
    o, w = q(front - 0.10), V((-0.30, 0, -0.06)) + V((-0.16 * hu.p["sway"], 0, 0.10 * hu.p["bounce"]))
    for dz in (0.0, -0.10):
        s = o - axis * abs(dz) * 1.2
        pen.lock(s, s + w + V((0, 0, dz * 0.6)), 0.078, (0, 0, 0.03), 0.22, (0, 1, 0), 0.25)
    hu.done(pen)
    return q(front + 0.24)


def steed(kit, root, view, p, slim=1.0, draft=True):
    """Pferd ohne Reiter; slim macht es schlanker, draft gibt ihm Fesselbehang. Liefert Rumpf- und Kopfrahmen."""
    done, w = lambda part: part.build(root, kit), slim
    b, pitch = V(p["d_body"]), p["d_pitch"]
    B = frame(b, pitch, p.get("d_twist", 0), p.get("d_roll", 0))
    f, BR = lambda *a: B @ V(a), B.to_3x3()
    sway, bob, dead = p["sway"], p["bounce"], p.get("dead", False)
    hx, hz, hp = p["d_head"]
    head = V((b.x + hx, 0, hz))
    N = frame(head, hp, p.get("d_look", 8))
    k, NR = lambda *a: N @ V(a), N.to_3x3()

    body = Part("Pferd", "horse", 0.032, remesh=0.021, smooth=6)
    body.ell(f(-0.02, 0, 0), (0.50, 0.28 * w, 0.30 * w), BR)
    body.ell(f(-0.44, 0, 0.03), (0.30, 0.28 * w, 0.30 * w), BR)
    body.ell(f(0.36, 0, 0.02), (0.27, 0.26 * w, 0.31 * w), BR)
    body.tube(*resample([f(0.26, 0, 0.0), f(0.46, 0, 0.18), head + NR @ V((-0.12, 0, -0.13)), k(-0.02, 0, 0.0)], [0.27 * w, 0.225 * w, 0.150 * w, 0.125 * w], 8), 0.74)
    hoof = Part("Hufe", "hoof", 0.020)
    feather = Part("Behang", "mane", 0.015)
    r = rng(31)
    for i, (n, hipx, s, bend, l1, l2) in enumerate((("fr", 0.36, -1, 1, 0.42, 0.40), ("fl", 0.36, 1, 1, 0.42, 0.40),
                                                   ("hr", -0.46, -1, -1, 0.44, 0.42), ("hl", -0.46, 1, -1, 0.44, 0.42))):
        x, y, z, fp = p["legs"][n]
        ft, q = V((x, y, z)), Matrix.Rotation(math.radians(fp), 3, "Y")
        hip = f(hipx, s * 0.155, -0.08)
        kn, an = ik(hip, ft + q @ V((-0.045, 0, 0.20)), l1, l2, (bend, s * 0.05, 0))
        body.limb([hip, hip.lerp(kn, 0.5), kn], [0.165 * w, 0.135 * w, 0.082 * w])
        body.limb([kn, kn.lerp(an, 0.4), an], [0.082 * w, 0.062 * w, 0.066 * w])
        body.limb([an, ft + q @ V((0.0, 0, 0.10))], [0.066 * w, 0.070 * w])
        hoof.tube([ft + q @ V((0.02, 0, 0.0)), ft + q @ V((0.02, 0, 0.012)), ft + q @ V((0.005, 0, 0.105)), ft + q @ V((0.0, 0, 0.12))],
                  [0.100 * w, 0.108 * w, 0.082 * w, 0.05 * w], 1, q @ V((1, 0, 0)), 18)
        for j in range(9 if draft else 0):
            a = 2 * math.pi * j / 9
            o = q @ V((math.cos(a) * 0.055, math.sin(a) * 0.055, 0))
            feather.lock(an + o * 0.9 + V((0, 0, 0.05)), an + q @ V((0, 0, -0.13 - r.uniform(0, 0.03))) + o * 2.0, 0.040, o * 0.5, 0.55, o)
    done(body)
    done(hoof)
    if draft:
        done(feather)

    skull = Part("Pferdekopf", "horse", 0.026, remesh=0.017, smooth=5)
    skull.ell(k(0.0, 0, 0.0), (0.185, 0.130, 0.165), NR)
    skull.limb([k(0.06, 0, -0.01), k(0.27, 0, -0.045), k(0.40, 0, -0.06)], [0.135, 0.092, 0.100])
    skull.ell(k(0.42, 0, -0.10), (0.080, 0.080, 0.062), NR)
    skull_ob = done(skull)
    ears = Part("Ohren", "horse", 0.017)
    for s in (-1, 1):
        ears.lock(k(-0.05, s * 0.075, 0.12), k(-0.05 - 0.06 * (1 - bob), s * 0.105, 0.33), 0.058, NR @ V((0.02, s * 0.01, 0)), 0.55, NR @ V((1, 0, 0)), 0.4)
    done(ears)
    ink = Inker(skull_ob, view, kit, root)
    if dead:
        ink.stroke([k(0.07, -0.2, 0.075), k(0.105, -0.2, 0.045), k(0.14, -0.2, 0.015)], 0.017)
        ink.stroke([k(0.07, -0.2, 0.015), k(0.105, -0.2, 0.045), k(0.14, -0.2, 0.075)], 0.017)
    else:
        lid, eye, pup = Part("Pferdelid", "line", 0, shadow=False), Part("Pferdeauge", "eye", 0, shadow=False), Part("Pferdepupille", "line", 0, shadow=False)
        for s in (-1, 1):
            lid.ell(k(0.095, s * 0.098, 0.050), (0.056, 0.030, 0.052), NR)
            eye.ell(k(0.099, s * 0.108, 0.045), (0.044, 0.028, 0.040), NR)
            pup.ell(k(0.112, s * 0.126, 0.044), (0.024, 0.014, 0.030), NR)
        for part in (lid, eye, pup):
            done(part)
    ink.stroke([k(0.445, -0.2, -0.025), k(0.465, -0.2, -0.040), k(0.455, -0.2, -0.062)], 0.016)
    ink.stroke([k(0.33, -0.2, -0.125), k(0.40, -0.2, -0.118), k(0.49, -0.2, -0.105)], 0.012)
    ink.done()
    mane, r = Part("Maehne", "mane", 0.017), rng(12)
    crest_ = [k(0.06, 0, 0.13), k(-0.10, 0, 0.12), head + NR @ V((-0.24, 0, -0.04)), f(0.38, 0, 0.36), f(0.24, 0, 0.32)]
    pts, _ = resample(crest_, [1] * 5, 4)
    for i, q in enumerate(pts):
        for s in (-1, 1):
            l = r.uniform(0.22, 0.30) * (0.65 if i < 3 else 1)
            mane.lock(q + V((0, s * 0.012, -0.01)), q + V((-0.13 - 0.16 * sway, s * 0.13, -l + 0.07 * bob)), 0.056, V((-0.03, s * 0.07, 0.05)), 0.5, (0, 1, 0.2))
    done(mane)
    tail = Part("Schweif", "mane", 0.018)
    o = f(-0.70, 0, 0.14)
    t1, t2 = p["tail"]
    for i in range(9):
        a = (i - 4) / 4
        tail.lock(o, o + V((-0.34 - 0.18 * sway + 0.05 * abs(a), a * 0.10 + 0.12 * t1, -0.56 + 0.10 * abs(a) + 0.5 * t2 + 0.10 * bob)), 0.066, V((-0.17, 0, 0.12)), 0.6)
    done(tail)
    return B, N


def knight(kit, root, view, p):
    """Ritter mit Topfhelm und Federbusch auf einem Kaltblut mit Wappendecke."""
    done = lambda part: part.build(root, kit)
    pitch, sway, bob, dead = p["d_pitch"], p["sway"], p["bounce"], p.get("dead", False)
    B, N = steed(kit, root, view, p)
    f, k, BR, NR = lambda *a: B @ V(a), lambda *a: N @ V(a), B.to_3x3(), N.to_3x3()
    plate = Part("Rossstirn", "steel", 0.017, remesh=0.013, smooth=4)
    plate.limb([k(-0.02, 0, 0.135), k(0.14, 0, 0.098), k(0.34, 0, 0.022)], [0.066, 0.064, 0.044])
    done(plate)
    plume = Part("Kopfputz", "team", 0.015)
    for i in range(4):
        o = k(-0.01, 0, 0.18)
        plume.lock(o, o + NR @ V((-0.10 - 0.075 * i, 0, 0.26 - 0.05 * i)) + V((-0.10 * sway, 0, 0.04 * bob)), 0.046, (-0.02, 0, 0.03), 0.4, (0, 1, 0), 0.55)
    done(plume)
    stud = Part("Stirnbuckel", "gold", 0.011)
    stud.ell(k(-0.01, 0, 0.195), 0.036)
    done(stud)

    # Wappendecke: geschlossene, duenne Haut ueber dem Ruecken
    cape = Part("Wappendecke", "team", 0.024)
    trim = Part("Deckensaum", "gold", 0.012)
    nu, nv, x0, x1 = 26, 20, -0.76, 0.50

    def cloth(u, v, off=0.0):
        """u laengs 0..1, v von -1 (Kameraseite) bis 1."""
        x, s, w = x0 + (x1 - x0) * u, (1 if v >= 0 else -1), abs(v)
        swell = 1 - 0.10 * abs(2 * u - 1) ** 3
        ry, rz = 0.352 * swell, 0.345 * swell
        if w < 0.45:
            a = w / 0.45 * math.pi / 2
            y, z, low = ry * math.sin(a), rz * math.cos(a), 0
        else:
            low = (w - 0.45) / 0.55
            y, z = ry + 0.06 * low + 0.028 * low * math.sin(u * 27 + s), -low * (0.50 + 0.035 * math.cos(u * 27 + s))
        q = f(x, s * (y + off), z + off * (1 - low))
        q = q + V((-0.13 * sway * low * (0.6 + 0.4 * math.sin(u * 5)), 0, 0.03 * bob * low))
        under = 0.035 - q.z
        if under > 0:  # am Boden legt sich der Stoff nach aussen
            q = V((q.x, q.y + s * under * 0.6, 0.035 + 0.03 * math.sin(u * 27) ** 2))
        return q

    bm = cape.bm
    o_ = [[bm.verts.new(cloth(i / nu, j / nv * 2 - 1)) for j in range(nv + 1)] for i in range(nu + 1)]
    i_ = [[bm.verts.new(cloth(i / nu, j / nv * 2 - 1, -0.018)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((o_[i][j], o_[i + 1][j], o_[i + 1][j + 1], o_[i][j + 1]))
            bm.faces.new((i_[i][j], i_[i][j + 1], i_[i + 1][j + 1], i_[i + 1][j]))
        for j in (0, nv):
            bm.faces.new((o_[i][j], i_[i][j], i_[i + 1][j], o_[i + 1][j]))
    for j in range(nv):
        for i in (0, nu):
            bm.faces.new((o_[i][j], o_[i][j + 1], i_[i][j + 1], i_[i][j]))
    done(cape)
    for v in (-0.97, 0.97):
        trim.tube([cloth(i / 40, v, 0.008) for i in range(41)], [0.026] * 41, 0.5, (0, 1, 0), 8)
    for u in (0.015, 0.985):
        trim.tube([cloth(u, j / 30 * 1.94 - 0.97, 0.008) for j in range(31)], [0.022] * 31, 0.7, None, 8)
    done(trim)
    X = cloth(0.24, -0.60)
    n = V((0, -1, 0.03)).normalized()
    sun_sign(done, Matrix.Translation(X + n * 0.030) @ (BR @ n).to_track_quat("X", "Z").to_matrix().to_4x4(), 0.165)
    sun_sign(done, Matrix.Translation(cloth(0.80, -0.62) + n * 0.030) @ (BR @ n).to_track_quat("X", "Z").to_matrix().to_4x4(), 0.110)
    saddle = Part("Sattel", "leather", 0.019, remesh=0.015, smooth=4)
    saddle.ell(f(-0.05, 0, 0.36), (0.25, 0.22, 0.075), BR)
    saddle.ell(f(-0.28, 0, 0.44), (0.055, 0.19, 0.12), BR)
    saddle.ell(f(0.17, 0, 0.42), (0.045, 0.13, 0.10), BR)
    done(saddle)

    # ------------------------------------------------------ Reiter (kleiner)
    sc = 0.68
    seat = bpy.data.objects.new("Reiter", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    S = B @ Matrix.Translation(V((-0.05, 0, 0.44))) @ Matrix.Rotation(-math.radians(pitch * 0.7), 4, "Y") @ Matrix.Diagonal((sc, sc, sc, 1)) @ Matrix.Translation(V((0, 0, -0.74)))
    seat.matrix_local = S
    vr = (S.to_3x3().inverted() @ V(view)).normalized()
    rp = {**RIDER, **p["rider"]}
    hu = Human({**kit, "ink_scale": 1.25}, seat, vr, rp,
               dict(chest=(0.225, 0.295, 0.24), belly=(0.20, 0.235, 0.22), pelvis=(0.19, 0.23, 0.16), pecs=0, traps=0.6,
                    neck=(0.12, 0.11), shoulder=0.345, delt=0.135, upper=(0.100, 0.104, 0.080), fore=(0.082, 0.098, 0.066),
                    arm=(0.34, 0.32), leg=(0.36, 0.34), thigh=(0.140, 0.125, 0.090), calf=(0.088, 0.092, 0.064), foot=0.9, hip=0.14, hand=0.95,
                    boots=True, glove="steel"))
    c, K, h, CR, KR, back = hu.c, hu.k, hu.h, hu.CR, hu.KR, hu.back
    hu.trousers("steel", 0.020)
    hu.boots("steel", 0.12, "gold", 0.05)
    hu.sleeves("steel", 0.022, 0.86)
    hu.tunic("cloth", 0.040, 0.20, 1.30)
    tab = Part("Rockstreifen", "team", 0.014)
    tab.tube([c(0.222, -0.02, 0.22), c(0.285, -0.02, 0.02), (c(0.27, -0.02, -0.22) + h(0.27, -0.02, 0.18)) / 2, h(0.27, -0.02, -0.02), h(0.33, -0.02, -0.18)],
             [0.105, 0.11, 0.10, 0.105, 0.13], 0.22, CR @ V((1, 0, 0)))
    hu.done(tab)
    hu.belt(0.262, 0.300, 0.125, 0.040, "gold")
    pad = Part("Schulterplatten", "steel", 0.019)
    edge = Part("Plattenrand", "gold", 0.010)
    for s, n_ in ((-1, "r"), (1, "l")):
        sh, el, _ = hu.arms[n_]
        d = (el - sh).normalized()
        pad.ell(sh + V((0, s * 0.02, 0.045)), (0.185, 0.165, 0.150), CR)
        o = sh + d * 0.11
        pad.tube([o - d * 0.05, o, o + d * 0.05, o + d * 0.065], [0.150, 0.160, 0.165, 0.14], 1, d.orthogonal())
        edge.tube([o + d * 0.04, o + d * 0.055, o + d * 0.07], [0.166, 0.174, 0.166], 1, d.orthogonal())
        pad.ell(el, 0.112)
        kn = hu.legs[n_][1]
        pad.ell(kn + V((0.03, 0, 0)), 0.125)
    hu.done(pad)
    hu.done(edge)
    # Topfhelm mit Sehschlitz, darin die Augen
    helm = Part("Topfhelm", "steel", 0.024)
    kx = KR @ V((1, 0, 0))
    helm.tube([K(-0.015, 0, z) for z in (-0.215, -0.20, -0.04, 0.10, 0.20, 0.285, 0.31)], [0.205, 0.225, 0.235, 0.240, 0.228, 0.165, 0.07], 1, kx, 28)
    helm_ob = hu.done(helm)
    slit = Part("Sehschlitz", "line", 0, shadow=False)
    slit.tube([K(-0.015 + math.cos(a) * 0.236, math.sin(a) * 0.236, 0.062) for a in (-1.15 + 2.3 * i / 16 for i in range(17))], [0.052] * 17, 0.25, kx, 10)
    hu.done(slit)
    if not dead:
        eyes, pup = Part("Augen", "eye", 0, shadow=False), Part("Pupillen", "line", 0, shadow=False)
        for y in (-0.092, 0.060):
            eyes.ell(K(0.222, y, 0.060), (0.022, 0.036, 0.034 * (1 - 0.25 * rp["rage"])), KR)
            pup.ell(K(0.246, y + 0.008, 0.056), (0.010, 0.015, 0.018), KR)
        hu.done(eyes)
        hu.done(pup)
    cross = Part("Helmkreuz", "gold", 0.011)
    cross.tube([K(0.225, 0, 0.23), K(0.238, 0, 0.09), K(0.232, 0, -0.20)], [0.026] * 3, 0.55, kx, 10)
    cross.tube(ring(lambda a: K(-0.015 + math.cos(a) * 0.243, math.sin(a) * 0.243, 0.128)), [0.022] * 29, 0.6, kx, 10)
    hu.done(cross)
    ink = Inker(helm_ob, vr, kit, seat)
    for y in (-0.10, -0.135, -0.165):
        for z in (-0.06, -0.115):
            ink.stroke([K(0.2, y - 0.007, z), K(0.2, y, z), K(0.2, y + 0.007, z)], 0.012)
    ink.done()
    bush = Part("Federbusch", "team", 0.017)
    for i in range(7):
        a = math.radians(74 - i * 24)
        o = K(-0.03 - 0.012 * i, 0, 0.29 - 0.008 * i)
        bush.lock(o, o + KR @ V((-0.24 - 0.10 * math.sin(i * 0.5), 0.02 * (i % 3 - 1), 0.30 * math.sin(a) + 0.02)) + V((-0.14 * sway, 0, 0.06 * bob)), 0.066,
                  KR @ V((-0.02, 0, 0.08)), 0.5, (0, 1, 0), 0.55)
    hu.done(bush)
    tip = lance(hu, hu.arms["r"][2], rp["lance"], 1.50, 0.46)
    hu.grip("r", rp["lance"], 0.040)
    hu.fist("l")
    rein = Part("Zuegel", "leather", 0.010)
    a = S @ hu.arms["l"][2]
    for s in (-1, 1):
        e = k(0.30, s * 0.100, -0.05)
        rein.tube(*resample([a, a.lerp(e, 0.5) + V((0, s * 0.12, -0.10)), e], [0.014] * 3, 8), 1, None, 8)
    rein.tube(ring(lambda w: k(0.30, math.cos(w) * 0.100, -0.05 + math.sin(w) * 0.100)), [0.017] * 29, 1, NR @ V((1, 0, 0)), 8)
    done(rein)
    if p.get("smear"):
        smear(hu, p["smear"], p["smear_w"])
    return S @ tip


def crossbow(done, T, draw=1.0, snap=0.0, loaded=True, crank=0.6):
    """Riesenarmbrust im Rahmen T; liefert Bolzenspitze und Kurbelgriff."""
    t = lambda *q: T @ V(q)
    TR = T.to_3x3()
    stock = Part("Lauf", "wood", 0.022)
    stock.box(t(0.0, 0, 0), (1.16, 0.145, 0.125), TR)
    stock.box(t(0.42, 0, 0.0), (0.20, 0.25, 0.21), TR)
    done(stock)
    iron = Part("Beschlaege", "steel", 0.013)
    for x in (-0.44, -0.10, 0.20):
        iron.box(t(x, 0, 0), (0.055, 0.165, 0.145), TR)
    done(iron)
    groove = Part("Laufrinne", "darkwood", 0.0, shadow=False)
    groove.box(t(-0.02, 0, 0.064), (1.10, 0.05, 0.008), TR)
    done(groove)
    # Bogenarme leicht gekippt, damit man sie auch von der Seite sieht
    R = T @ Matrix.Translation(V((0.44, 0, 0.045))) @ Matrix.Rotation(math.radians(-46), 4, "X")
    rr = lambda *q: R @ V(q)
    arms = Part("Bogenarme", "darkwood", 0.021)
    tips = []
    for s in (-1, 1):
        back_ = 0.13 + 0.26 * draw + (0.30 * snap if s < 0 else 0)
        drop = V((0, 0, -0.30 * snap)) if s < 0 else V((0, 0, 0))
        pts = [rr(0.0, 0, 0), rr(0.035, s * 0.22, 0), rr(-back_ * 0.40, s * 0.46, 0) + drop * 0.5, rr(-back_, s * 0.64, 0) + drop, rr(-back_ + 0.05, s * 0.71, 0) + drop]
        arms.tube(*resample(pts, [0.068, 0.066, 0.052, 0.030, 0.016], 6), 0.85)
        tips.append(pts[3])
    done(arms)
    coil = Part("Seilbuendel", "rope", 0.013)
    for s in (-1, 1):
        for q in (0.10, 0.145, 0.19):
            coil.tube([rr(0.02, s * (q - 0.02), 0), rr(0.02, s * q, 0), rr(0.02, s * (q + 0.02), 0)], [0.080, 0.088, 0.080], 1, None, 14)
    done(coil)
    nx = 0.30 - 0.56 * draw
    nock = t(nx, 0, 0.095)
    st = Part("Sehne", "rope", 0.009, shadow=False)
    for e in tips if not snap else tips[1:]:
        st.tube([e, nock], [0.015, 0.015], 1, None, 8)
    done(st)
    tip = t(0.86, 0, 0.105)
    if loaded:
        bolt = Part("Bolzen", "cloth", 0.012)
        bolt.tube([t(nx + 0.01, 0, 0.105), tip], [0.027, 0.027], 1, None, 10)
        done(bolt)
        hd = Part("Bolzenspitze", "steel", 0.017)
        d = TR @ V((1, 0, 0))
        hd.lock(tip - d * 0.03, tip + d * 0.22, 0.080, (0, 0, 0), 0.5, (0, 1, 0), 0.3)
        done(hd)
        fl = Part("Bolzenfahnen", "team", 0.013)
        for u in ((0, 0.5, 0.9), (0, -0.7, 0.8)):
            o = t(nx + 0.24, 0, 0.11)
            fl.lock(o, o + TR @ V((-0.24, u[1] * 0.10, u[2] * 0.105)), 0.048, TR @ (V(u) * 0.03), 0.3, (0, 1, 0), 0.5)
        done(fl)
    winch = Part("Winde", "steel", 0.014)
    w = crank
    winch.tube([t(-0.46, -0.20, -0.03), t(-0.46, 0.20, -0.03)], [0.040, 0.040], 1, None, 12)
    ce = t(-0.46 + math.cos(w) * 0.16, -0.21, -0.03 + math.sin(w) * 0.16)
    winch.tube([t(-0.46, -0.21, -0.03), ce], [0.022, 0.022], 1, None, 10)
    winch.tube([ce, ce + TR @ V((0, -0.10, 0))], [0.022, 0.022], 1, None, 10)
    done(winch)
    return tip, ce


def spoke_wheel(done, M, angle, r=WHEEL):
    """Speichenrad in der xz-Ebene von M."""
    m3 = M.to_3x3()
    yy = m3 @ V((0, 1, 0))
    at = lambda w, q, y=0.0: M @ V((math.cos(w) * q, y, math.sin(w) * q))
    rimw = Part("Radkranz", "darkwood", 0.021)
    rimw.tube(ring(lambda w: at(w, r - 0.052), 36), [0.052] * 37, 0.75, yy, 10)
    for i in range(8):
        w = angle + i * math.pi / 4
        rimw.tube([at(w, 0.03), at(w, r - 0.05)], [0.031, 0.024], 1, None, 10)
    done(rimw)
    iron = Part("Eisenreif", "steel", 0.012)
    iron.tube(ring(lambda w: at(w, r - 0.010), 36), [0.050] * 37, 0.22, m3 @ V((0, 0, 1)), 8)
    done(iron)
    hub = Part("Nabe", "gold", 0.014)
    hub.tube([M @ V((0, y, 0)) for y in (-0.085, -0.075, 0.075, 0.085)], [0.05, 0.075, 0.075, 0.05], 1, None, 16)
    done(hub)


def ballista(kit, root, view, p):
    """Rollende Riesenarmbrust; ein alter Belagerungsmeister schiebt und kurbelt."""
    done = lambda part: part.build(root, kit)
    sway, bob, dead = p["sway"], p["bounce"], p.get("dead", False)
    A = frame((0.10 + p["roll_x"], 0, WHEEL * p.get("axle", 1.0)), p["tip"], 0, p.get("lean", 0))
    a = lambda *q: A @ V(q)
    AR = A.to_3x3()

    loose = p.get("loose", 0.0)
    spoke_wheel(done, A @ Matrix.Translation(V((0, 0.34, 0))), p["wheel"])
    W = A @ Matrix.Translation(V((0, -0.34, 0)))
    if loose:  # das vordere Rad bricht ab und kippt zur Kamera
        W = Matrix.Translation(V((0.10 + 0.34 * loose, -0.36 - 0.24 * loose, WHEEL * (1 - loose) + 0.07 * loose + 0.12 * math.sin(math.pi * loose)))) @ Matrix.Rotation(-1.32 * loose, 4, "X")
    axle = Part("Achse", "wood", 0.016)
    axle.tube([a(0, -0.33, 0), a(0, 0.33, 0)], [0.045, 0.045], 1, None, 12)
    done(axle)

    fr = Part("Gestell", "wood", 0.021)
    for s in (-1, 1):
        fr.tube([a(0.46, s * 0.17, 0.05), a(0.44, s * 0.17, 0.05), a(-0.60, s * 0.17, 0.02), a(-0.86, s * 0.17, 0.24), a(-0.88, s * 0.17, 0.26)], [0.05, 0.062, 0.062, 0.042, 0.03], 1, (0, 1, 0), 10)
        fr.tube([a(0.20, s * 0.15, 0.06), a(0.02, s * 0.09, 0.50)], [0.052, 0.046], 1, None, 10)
        fr.tube([a(-0.26, s * 0.15, 0.06), a(-0.02, s * 0.09, 0.50)], [0.052, 0.046], 1, None, 10)
    fr.tube([a(-0.87, -0.24, 0.25), a(-0.87, 0.24, 0.25)], [0.034, 0.034], 1, None, 10)
    fr.tube([a(0.40, -0.20, 0.05), a(0.40, 0.20, 0.05)], [0.05, 0.05], 1, None, 10)
    done(fr)
    shield = Part("Schutzbrett", "team", 0.020)
    Q = A @ Matrix.Translation(V((0.54, 0, 0.13))) @ Matrix.Rotation(-0.35, 4, "Y")
    shield.plate(Q, [(0.27, 0.17), (0.0, 0.21), (-0.27, 0.17), (-0.27, -0.12), (0.0, -0.18), (0.27, -0.12)], 0.045, 0.02)
    done(shield)
    sun_sign(done, Q @ Matrix.Translation(V((0.030, 0, 0.01))), 0.125)

    T = A @ Matrix.Translation(V((0.0, 0, 0.56))) @ Matrix.Rotation(math.radians(p["aim"]), 4, "Y")
    TR = T.to_3x3()
    tip, ce = crossbow(done, T, p["draw"], p.get("snap", 0.0), p.get("loaded", True), p["crank"])
    pole = Part("Fahnenstange", "wood", 0.010)
    fo = a(-0.34, 0.17, 0.05)
    ft = fo + AR @ V((-0.05, 0, 1.12))
    pole.tube([fo, ft], [0.020, 0.016], 1, None, 8)
    done(pole)
    flag = Part("Fahne", "team", 0.017)
    for dz in (-0.06, -0.15, -0.24):
        o = ft + V((0, 0, dz))
        flag.lock(o + V((0.03, 0, 0)), o + V((-0.42 - 0.08 * sway + 0.10 * abs(dz + 0.15) * 4, 0.02, 0.05 * math.sin(p["wheel"] * 4 + dz * 9) + 0.04 * bob)), 0.082, (0, 0, 0.03), 0.2, (0, 1, 0), 0.12)
    done(flag)
    spoke_wheel(done, W, p["wheel"])

    # ------------------------------------------------------ Belagerungsmeister
    sc = 0.74
    O = p["crew_F"] if p.get("crew_F") else Matrix()
    O = Matrix.Translation(V((p["crew_x"], p.get("crew_y", -0.05), 0))) @ Matrix.Diagonal((sc, sc, sc, 1)) @ O
    seat = bpy.data.objects.new("Meister", None)
    bpy.context.collection.objects.link(seat)
    seat.parent = root
    seat.matrix_local = O
    inv = O.inverted()
    vr = (O.to_3x3().inverted() @ V(view)).normalized()
    cp = {**CREW, **p["crew"]}
    if p.get("push", True):
        cp["hand_r"], cp["hand_l"] = tuple(inv @ a(-0.89, -0.19, 0.27)), tuple(inv @ a(-0.89, 0.19, 0.27))
    if p.get("cranking"):
        cp["hand_r"] = tuple(inv @ (ce + TR @ V((0, -0.06, 0))))
    hu = Human({**kit, "ink_scale": 1.2}, seat, vr, cp,
               dict(chest=(0.225, 0.275, 0.215), belly=(0.300, 0.310, 0.25), pelvis=(0.23, 0.27, 0.17), pecs=0, traps=0.8,
                    neck=(0.12, 0.11), shoulder=0.315, delt=0.125, upper=(0.095, 0.100, 0.076), fore=(0.076, 0.092, 0.062),
                    arm=(0.35, 0.34), leg=(0.32, 0.30), thigh=(0.145, 0.125, 0.090), calf=(0.086, 0.092, 0.062), foot=1.0, hip=0.135, hand=1.05, boots=True),
               dict(size=1.12, jaw=0.95, nose=1.45, brow=1.25, ear=1.15, eye=1.0))
    c, K, h, KR, back = hu.c, hu.k, hu.h, hu.KR, hu.back
    hu.body()
    hu.head(cp["rage"], dead)
    if cp["rage"] > 0.6:
        hu.mouth(-0.140, 0.7 * cp["rage"], 0.225, 2)
    hu.trousers("jerkin")
    hu.boots("leather", 0.45)
    hu.sleeves("cloth", 0.024, 0.48)
    hu.tunic("team", 0.026, 0.22, 1.22)
    apron = Part("Schuerze", "leather", 0.016)
    apron.tube([c(0.235, 0, 0.12), c(0.262, 0, -0.04), (c(0.30, 0, -0.25) + h(0.31, 0, 0.18)) / 2, h(0.325, 0, 0.0), h(0.33, 0, -0.27) + V((-0.10 * sway, 0, 0))],
               [0.11, 0.17, 0.22, 0.23, 0.24], 0.16, hu.CR @ V((1, 0, 0)))
    hu.done(apron)
    hu.belt(0.315, 0.335, 0.115, 0.036, "gold")
    beard, r = Part("Rauschebart", "hair", 0.017), rng(6)
    for rg, (n, z0, ln, wd) in enumerate(((8, -0.09, 0.26, 0.070), (6, -0.12, 0.36, 0.074))):
        for i in range(n):
            q = i / (n - 1) * 2 - 1
            w_ = q * 1.7
            rad = 0.14 + rg * 0.03
            x, y = math.cos(w_) * rad + 0.045, math.sin(w_) * rad * 1.1
            zz = z0 + 0.13 * abs(q) ** 1.6
            beard.lock(K(x, y, zz), K(x * 1.2 + 0.03, y * 0.75, zz - ln * (1 - 0.4 * abs(q)) * r.uniform(0.92, 1.1)) + back * 0.10 * sway, wd, KR @ V((0.04, 0, 0)), 0.6,
                       KR @ V((math.cos(w_), math.sin(w_), 0)))
    for s in (-1, 1):
        beard.lock(K(0.27, s * 0.006, -0.075), K(0.17, s * 0.20, -0.12), 0.050, KR @ V((0.05, 0, 0.03)), 0.7)
    hu.done(beard)
    cap = Part("Lederkappe", "leather", 0.020, remesh=0.015, smooth=4)
    cap.ell(K(-0.045, 0, 0.115), (0.230, 0.215, 0.185), KR)
    for s in (-1, 1):
        cap.limb([K(-0.01, s * 0.185, 0.10), K(0.0, s * 0.195, -0.07)], [0.075, 0.045])
    hu.done(cap)
    lens = Part("Lupenbrille", "gold", 0.012)
    lens.tube(ring(lambda w_: K(math.cos(w_) * 0.238 - 0.042, math.sin(w_) * 0.222, 0.175)), [0.022] * 29, 0.6, KR @ V((1, 0, 0)))
    for y in (-0.075, 0.075):
        lens.tube(ring(lambda w_: K(0.200, y + math.cos(w_) * 0.055, 0.195 + math.sin(w_) * 0.055), 20), [0.020] * 21, 1, KR @ V((1, 0, 0)), 8)
    hu.done(lens)
    glass = Part("Glas", "eye", 0, shadow=False)
    for y in (-0.075, 0.075):
        glass.ell(K(0.195, y, 0.195), (0.016, 0.050, 0.050), KR)
    hu.done(glass)
    if p.get("cranking"):
        hu.grip("r", inv.to_3x3() @ TR @ V((0, 1, 0)), 0.03)
        hu.fist("l")
    elif p.get("push", True):
        hu.grip("r", (0, 1, 0), 0.04)
        hu.grip("l", (0, 1, 0), 0.04)
    else:
        hu.fist("r", p.get("open", False))
        hu.fist("l", p.get("open", False))
    if p.get("smear"):
        part = Part("Wischspur", "smear", 0, shadow=False)
        part.tube(*resample(p["smear"], p["smear_w"], 8), 0.12, V((0, 1, 0)))
        done(part)
    return tip


BUILD = {"swordsman": swordsman, "archer": archer, "knight": knight, "ballista": ballista}

# ================================================================= Posen
STAND = {
    "swordsman": {**BASE, "pelvis": (0, 0, 0.80), "chest": (0.05, 0, 1.28), "chest_pitch": 9, "head": (0.17, -0.02, 1.72),
                  "hand_r": (0.30, -0.50, 1.02), "sword": (-0.62, -0.20, 0.76), "elbow_r": (-0.7, -0.5, -0.6),
                  "hand_l": (0.42, 0.30, 1.10), "elbow_l": (-0.4, 0.8, -0.5), "shield": (0.86, -0.36, 0.03),
                  "foot_r": (-0.18, -0.18, 0), "foot_l": (0.22, 0.18, 0)},
    "archer": {**BASE, "pelvis": (0, 0, 0.89), "chest": (0.04, 0, 1.33), "chest_pitch": 7, "chest_twist": 12, "head": (0.13, -0.01, 1.73), "head_pitch": 0,
               "hand_r": (0.12, -0.30, 1.05), "elbow_r": (-0.8, -0.5, -0.2), "hand_l": (0.44, 0.06, 0.98), "elbow_l": (-0.3, 0.6, -0.8), "aim": (0.93, 0, -0.36),
               "foot_r": (-0.16, -0.12, 0), "foot_l": (0.18, 0.12, 0)},
}
RIDER = {**BASE, "pelvis": (0, 0, 0.74), "chest": (0.02, 0, 1.17), "chest_pitch": 5, "chest_twist": 14, "head": (0.07, -0.01, 1.60),
         "hand_r": (0.24, -0.48, 1.04), "elbow_r": (-0.8, -0.4, -0.3), "lance": (0.74, -0.02, 0.62), "hand_l": (0.44, 0.10, 1.00),
         "foot_r": (0.22, -0.56, 0.06), "foot_l": (0.22, 0.56, 0.06), "knee_r": (1, -0.6, 0.3), "knee_l": (1, 0.6, 0.3)}
FEET4 = dict(fr=(0.40, -0.15, 0, 0), fl=(0.46, 0.15, 0, 0), hr=(-0.56, -0.15, 0, 0), hl=(-0.46, 0.15, 0, 0))
HORSE = dict(d_body=(0.0, 0, 1.00), d_pitch=0, d_head=(0.78, 1.52, 34), tail=(0.0, 0.0), sway=0.1, bounce=0.0, legs=FEET4, rider={})
CREW = {**BASE, "pelvis": (0, 0, 0.68), "chest": (0.10, 0, 1.08), "chest_pitch": 20, "head": (0.24, -0.02, 1.46),
        "hand_r": (0.40, -0.40, 0.9), "hand_l": (0.40, 0.40, 0.9), "foot_r": (-0.18, -0.16, 0), "foot_l": (0.18, 0.16, 0)}
CART = dict(roll_x=0.0, tip=0, aim=-13, draw=1.0, wheel=0.0, crank=0.6, crew_x=-1.06, sway=0.1, bounce=0.0, crew={})


def walk(unit, i):
    ph, L = i / 8, cycle(unit)
    s, co = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)
    down = math.cos(4 * math.pi * (ph - 0.06))
    flow = dict(sway=0.45 + 0.35 * math.sin(4 * math.pi * ph), bounce=0.5 * math.cos(4 * math.pi * (ph - 0.18)))
    if unit == "knight":  # Trab: diagonale Beinpaare
        legs = {}
        for n, off, x0 in (("fr", 0.0, 0.42), ("fl", 0.5, 0.42), ("hr", 0.5, -0.50), ("hl", 0.0, -0.50)):
            x, z, pt = step(ph + off, L, 0.10, 0.20 if n[0] == "f" else 0.14, 30)
            legs[n] = (x0 + x, -0.15 if n[1] == "r" else 0.15, z, pt)
        z = -0.040 * down
        return {**HORSE, **flow, "d_body": (0, 0, 1.0 + z), "d_pitch": 2.0 * s, "d_twist": 2 * co, "legs": legs,
                "d_head": (0.79 + 0.03 * down, 1.52 + z * 0.4, 34 + 4 * down), "tail": (0.5 * s, 0.06 * down),
                "rider": dict(chest=(0.03 + 0.02 * down, 0, 1.17 - 0.02 * down), chest_pitch=6 + 3 * down, head=(0.09 + 0.03 * down, -0.01, 1.60 - 0.03 * down),
                              hand_r=(0.24, -0.48, 1.04 - 0.03 * down), lance=(0.74 + 0.02 * down, -0.02, 0.62), sway=flow["sway"], bounce=flow["bounce"])}
    rx, rz, rp = step(ph, L)
    lx, lz, lp = step(ph + 0.5, L)
    if unit == "ballista":
        z = -0.022 * down
        sc = 0.74  # Schritte des kleineren Meisters: gleiche Strecke am Boden
        return {**CART, **flow, "wheel": -ph * math.pi / 2, "tip": 0.7 * down,
                "crew": dict(pelvis=(0.02, -0.03 * s, 0.67 + z), chest=(0.18, 0, 1.03 + z), chest_pitch=32 + 2 * down, chest_twist=6 * co,
                             head=(0.38, -0.02, 1.38 + z), head_pitch=2, sway=flow["sway"], bounce=flow["bounce"],
                             foot_r=(rx / sc - 0.06, -0.14, rz), foot_r_pitch=rp, foot_l=(lx / sc - 0.06, 0.14, lz), foot_l_pitch=lp)}
    b = STAND[unit]
    amp, w = {"swordsman": (0.95, 0.10), "archer": (0.80, 0.07)}[unit]
    z = -0.032 * down * amp
    p = {**b, **flow, "pelvis": add(b["pelvis"], 0, -0.03 * s * amp, z), "pelvis_twist": -9 * co * amp,
         "chest": add(b["chest"], 0.02, -0.02 * s * amp, z * 1.2), "chest_pitch": b["chest_pitch"] + 3 + 2 * down,
         "chest_twist": b["chest_twist"] + 8 * co * amp, "chest_roll": 3 * s * amp,
         "head": add(b["head"], 0.03, 0, z * 0.9), "head_pitch": b["head_pitch"] + 2 - 3 * down, "head_twist": 8 - 3 * co,
         "foot_r": (rx, -w, rz), "foot_r_pitch": rp, "foot_l": (lx, w, lz), "foot_l_pitch": lp}
    if unit == "swordsman":
        p.update(hand_r=(0.28 - 0.10 * co, -0.50, 1.02 + 0.03 * abs(co) + z), sword=(-0.62 - 0.04 * co, -0.20, 0.76),
                 hand_l=(0.42 + 0.05 * co, 0.30, 1.10 + z), tilt=0.04 * s)
    else:
        p.update(hand_r=(0.11 - 0.06 * co, -0.30, 1.05 + z), hand_l=(0.43 - 0.05 * co, 0.06, 0.98 + z), aim=(0.93, 0, -0.36 + 0.05 * s))
    return p


SWING = {
    # Ausholen ueber die Schulter, waagerechter Hieb mit Ausfallschritt
    "swordsman": [
        dict(pelvis=(-0.03, 0, 0.77), chest=(-0.02, 0, 1.25), chest_pitch=3, chest_twist=24, head=(0.11, -0.02, 1.70), hand_r=(0.02, -0.60, 1.36),
             sword=(0.10, -0.15, 1.0), hand_l=(0.48, 0.24, 1.16), sway=-0.2, rage=0.5),
        dict(pelvis=(-0.08, 0, 0.75), chest=(-0.10, 0, 1.24), chest_pitch=-4, chest_twist=38, head=(0.03, -0.02, 1.70), head_pitch=-4, hand_r=(-0.24, -0.52, 1.66),
             sword=(-0.55, -0.05, 0.82), hand_l=(0.48, 0.22, 1.18), sway=-0.4, bounce=0.4, rage=0.8, foot_l=(0.26, 0.18, 0.05), foot_l_pitch=-14),
        dict(pelvis=(-0.08, 0, 0.77), chest=(-0.11, 0, 1.27), chest_pitch=-6, chest_twist=42, head=(0.02, -0.02, 1.73), head_pitch=-6, hand_r=(-0.26, -0.46, 1.74),
             sword=(-0.72, 0.0, 0.64), hand_l=(0.46, 0.24, 1.18), sway=-0.4, bounce=0.7, rage=1.0, foot_l=(0.32, 0.18, 0.09), foot_l_pitch=-14),
        dict(pelvis=(0.08, 0, 0.75), chest=(0.16, 0, 1.24), chest_pitch=18, chest_twist=0, head=(0.33, -0.02, 1.66), head_pitch=6, hand_r=(0.46, -0.46, 1.56),
             sword=(0.50, -0.05, 0.80), hand_l=(0.16, 0.46, 1.10), shield=(0.55, 0.5, 0.05), sway=0.8, bounce=0.5, rage=1.0,
             foot_l=(0.44, 0.18, 0.0), foot_r=(-0.24, -0.18, 0.07), foot_r_pitch=20,
             smear=[(-0.62, -0.20, 2.08), (-0.16, -0.20, 2.32), (0.40, -0.20, 2.36), (0.86, -0.20, 2.16)], smear_w=[0.004, 0.05, 0.10, 0.12]),
        dict(pelvis=(0.14, 0, 0.66), chest=(0.30, 0, 1.12), chest_pitch=32, chest_twist=-22, head=(0.50, -0.02, 1.50), head_pitch=10, hand_r=(0.78, -0.28, 1.06),
             sword=(1.0, 0.02, -0.14), hand_l=(-0.04, 0.54, 1.04), shield=(-0.1, 0.95, 0.05), sway=0.8, bounce=-0.5, rage=1.0,
             foot_l=(0.54, 0.18, 0), foot_r=(-0.32, -0.18, 0.12), foot_r_pitch=30,
             smear=[(0.84, -0.14, 2.10), (1.24, -0.14, 1.86), (1.48, -0.14, 1.46), (1.54, -0.14, 1.06)], smear_w=[0.004, 0.07, 0.13, 0.11]),
        dict(pelvis=(0.13, 0, 0.66), chest=(0.29, 0, 1.11), chest_pitch=33, chest_twist=-26, head=(0.49, -0.02, 1.49), head_pitch=8, hand_r=(0.70, -0.20, 0.92),
             sword=(0.86, 0.10, -0.48), hand_l=(-0.02, 0.54, 1.04), shield=(-0.05, 0.95, 0.05), sway=0.2, rage=0.7,
             foot_l=(0.54, 0.18, 0), foot_r=(-0.32, -0.18, 0.10), foot_r_pitch=26),
        dict(pelvis=(0.07, 0, 0.73), chest=(0.17, 0, 1.20), chest_pitch=20, chest_twist=-6, head=(0.32, -0.02, 1.62), hand_r=(0.50, -0.44, 0.94),
             sword=(0.88, -0.10, 0.30), hand_l=(0.22, 0.44, 1.08), shield=(0.55, 0.3, 0.05), sway=-0.3, rage=0.45,
             foot_l=(0.36, 0.18, 0), foot_r=(-0.23, -0.18, 0.03), foot_r_pitch=9),
        dict(pelvis=(0.02, 0, 0.79), chest=(0.08, 0, 1.27), chest_pitch=12, head=(0.20, -0.02, 1.70), hand_r=(0.35, -0.50, 1.00), sword=(0.05, -0.30, 0.95),
             hand_l=(0.36, 0.34, 1.09), shield=(0.78, -0.12, 0.03), sway=-0.1),
    ],
    # Bogen heben, spannen, halten, loslassen (12), senken, neuen Pfeil aufnehmen
    "archer": [
        dict(chest=(0.02, 0, 1.33), chest_twist=20, head=(0.12, -0.01, 1.73), hand_l=(0.52, 0.10, 1.26), hand_r=(0.20, -0.18, 1.24), draw=0.15, rage=0.45),
        dict(pelvis=(-0.02, 0, 0.88), chest=(-0.01, 0, 1.33), chest_pitch=3, chest_twist=32, head=(0.10, -0.01, 1.73), hand_l=(0.62, 0.10, 1.48), hand_r=(0.20, -0.18, 1.45),
             draw=0.40, sway=-0.2, rage=0.6),
        dict(pelvis=(-0.03, 0, 0.87), chest=(-0.03, 0, 1.32), chest_pitch=0, chest_twist=44, head=(0.08, -0.01, 1.72), hand_l=(0.64, 0.08, 1.55), hand_r=(0.10, -0.22, 1.52),
             elbow_r=(-0.8, -0.6, 0.2), draw=0.75, sway=-0.3, bounce=0.3, rage=0.7),
        dict(pelvis=(-0.05, 0, 0.86), chest=(-0.05, 0, 1.31), chest_pitch=-3, chest_twist=50, head=(0.06, -0.01, 1.71), hand_l=(0.64, 0.07, 1.58), hand_r=(0.02, -0.24, 1.55),
             elbow_r=(-0.8, -0.6, 0.3), draw=1.0, sway=-0.3, rage=0.8, foot_l=(0.28, 0.12, 0)),
        dict(pelvis=(0.00, 0, 0.87), chest=(0.02, 0, 1.32), chest_pitch=4, chest_twist=40, head=(0.14, -0.01, 1.71), hand_l=(0.70, 0.06, 1.54), hand_r=(-0.28, -0.34, 1.56),
             elbow_r=(-0.6, -0.6, -0.5), aim=(1, 0, 0.04), loaded=False, open=True, sway=0.9, bounce=0.5, rage=0.9, foot_l=(0.28, 0.12, 0),
             smear=[(0.42, 0.05, 1.56), (0.90, 0.05, 1.58), (1.30, 0.05, 1.59), (1.58, 0.05, 1.60)], smear_w=[0.004, 0.030, 0.034, 0.010]),
        dict(pelvis=(0.00, 0, 0.88), chest=(0.02, 0, 1.33), chest_pitch=5, chest_twist=34, head=(0.14, -0.01, 1.72), hand_l=(0.68, 0.07, 1.48), hand_r=(-0.24, -0.36, 1.48),
             elbow_r=(-0.6, -0.6, -0.5), aim=(1, 0, 0.0), loaded=False, open=True, sway=0.3, rage=0.5, foot_l=(0.26, 0.12, 0)),
        dict(chest=(0.03, 0, 1.33), chest_twist=26, head=(0.13, -0.01, 1.73), hand_l=(0.58, 0.10, 1.24), hand_r=(-0.22, -0.26, 1.66), elbow_r=(-0.4, -0.9, 0.3),
             aim=(0.98, 0, -0.15), loaded=False, sway=-0.2),
        dict(chest=(0.04, 0, 1.33), chest_twist=16, hand_l=(0.48, 0.08, 1.06), hand_r=(0.10, -0.34, 1.20), aim=(0.95, 0, -0.30), loaded=False, sway=-0.1),
    ],
}
ATTACK4 = [
    dict(d_body=(-0.05, 0, 0.98), d_pitch=-3, d_head=(0.72, 1.54, 28), tail=(0.1, 0.05), sway=-0.1,
         rider=dict(hand_r=(0.10, -0.50, 1.10), lance=(0.90, -0.02, 0.40), chest_twist=22)),
    dict(d_body=(-0.12, 0, 1.00), d_pitch=-10, d_head=(0.64, 1.64, 22), tail=(0.2, 0.0), sway=-0.3, bounce=0.4,
         legs={**FEET4, "fr": (0.34, -0.15, 0.16, 40), "fl": (0.42, 0.15, 0.06, 18)},
         rider=dict(hand_r=(-0.10, -0.48, 1.12), lance=(1, 0, 0.24), chest_twist=30, chest_pitch=0, rage=0.8)),
    dict(d_body=(-0.12, 0, 1.05), d_pitch=-16, d_head=(0.60, 1.74, 16), tail=(0.2, -0.05), sway=-0.2, bounce=0.8,
         legs={**FEET4, "fr": (0.44, -0.15, 0.34, 60), "fl": (0.52, 0.15, 0.24, 40)},
         rider=dict(hand_r=(-0.16, -0.46, 1.14), lance=(1, 0, 0.10), chest_twist=34, chest_pitch=4, rage=1.0)),
    dict(d_body=(0.06, 0, 1.01), d_pitch=-4, d_head=(0.80, 1.56, 28), tail=(-0.1, 0.12), sway=0.8, bounce=0.4,
         legs={"fr": (0.62, -0.15, 0.20, 20), "fl": (0.70, 0.15, 0.12, 0), "hr": (-0.58, -0.15, 0.03, 14), "hl": (-0.50, 0.15, 0, 0)},
         rider=dict(hand_r=(0.16, -0.46, 1.12), lance=(1, 0, 0.02), chest_twist=16, chest_pitch=16, chest=(0.08, 0, 1.15), head=(0.17, -0.01, 1.57), rage=1.0)),
    dict(d_body=(0.16, 0, 0.93), d_pitch=5, d_head=(0.80, 1.36, 40), tail=(-0.2, 0.20), sway=0.9, bounce=-0.5,
         legs={"fr": (0.56, -0.15, 0, 0), "fl": (0.68, 0.15, 0, 0), "hr": (-0.52, -0.15, 0.06, 26), "hl": (-0.42, 0.15, 0.03, 16)},
         rider=dict(hand_r=(0.30, -0.44, 1.12), lance=(1, 0, -0.03), chest_twist=0, chest_pitch=26, chest=(0.13, 0, 1.12), head=(0.27, -0.01, 1.52), rage=1.0),
         smear=[(0.10, 0.6, 1.10), (0.70, 0.6, 1.13), (1.20, 0.6, 1.12), (1.62, 0.6, 1.10)], smear_w=[0.004, 0.10, 0.13, 0.03]),
    dict(d_body=(0.14, 0, 0.94), d_pitch=4, d_head=(0.80, 1.38, 40), tail=(-0.2, 0.14), sway=0.3,
         legs={"fr": (0.56, -0.15, 0, 0), "fl": (0.68, 0.15, 0, 0), "hr": (-0.52, -0.15, 0.04, 20), "hl": (-0.42, 0.15, 0.02, 12)},
         rider=dict(hand_r=(0.27, -0.45, 1.11), lance=(1, 0, -0.03), chest_twist=4, chest_pitch=22, chest=(0.11, 0, 1.13), head=(0.23, -0.01, 1.54), rage=0.7)),
    dict(d_body=(0.07, 0, 0.98), d_pitch=1, d_head=(0.79, 1.46, 36), tail=(0.0, 0.05), sway=-0.2,
         rider=dict(hand_r=(0.24, -0.47, 1.02), lance=(0.94, -0.01, 0.20), chest_twist=10, chest_pitch=10)),
    dict(d_body=(0.02, 0, 1.0), d_head=(0.78, 1.50, 35), sway=-0.1, rider=dict(lance=(0.78, -0.02, 0.54))),
]
# Zielen, kurbeln, Schuss mit Rueckstoss (12), neuer Bolzen
CART_ATTACK = [
    dict(crank=1.4, cranking=True, crew=dict(chest=(0.16, 0, 1.06), chest_pitch=28, head=(0.34, -0.02, 1.42))),
    dict(crank=3.4, cranking=True, aim=-14, crew=dict(chest=(0.13, 0, 1.04), chest_pitch=30, head=(0.31, -0.02, 1.40), rage=0.6)),
    dict(crank=5.4, cranking=True, aim=-15, crew=dict(chest=(0.18, 0, 1.04), chest_pitch=33, head=(0.37, -0.02, 1.39), rage=0.7)),
    dict(crank=6.6, aim=-15, push=False, crew=dict(chest=(0.00, 0, 1.10), chest_pitch=4, head=(0.10, -0.02, 1.50), head_pitch=-6, hand_r=(0.42, -0.42, 1.62), hand_l=(0.36, 0.30, 1.0), rage=1.0)),
    dict(crank=6.6, roll_x=-0.10, tip=-6, aim=-12, draw=0.0, loaded=False, push=False, wheel=0.26, sway=0.9, bounce=0.6, crew_x=-1.12,
         crew=dict(chest=(0.04, 0, 1.06), chest_pitch=10, head=(0.14, -0.02, 1.43), hand_r=(0.10, -0.36, 1.50), hand_l=(0.10, 0.36, 1.50), elbow_r=(0.3, -1, 0), elbow_l=(0.3, 1, 0), rage=0.8, sway=0.8),
         smear=[(0.62, 0, 1.13), (0.90, 0, 1.19), (1.18, 0, 1.25), (1.40, 0, 1.30)], smear_w=[0.004, 0.055, 0.06, 0.010]),
    dict(crank=6.6, roll_x=-0.06, tip=-2, aim=-13, draw=0.05, loaded=False, push=False, wheel=0.16, sway=0.3, crew_x=-1.10,
         crew=dict(chest=(0.04, 0, 1.07), chest_pitch=10, head=(0.14, -0.02, 1.45), hand_r=(0.12, -0.36, 1.48), hand_l=(0.12, 0.36, 1.48), elbow_r=(0.3, -1, 0), elbow_l=(0.3, 1, 0), rage=0.5)),
    dict(crank=4.6, roll_x=-0.02, draw=0.45, loaded=False, cranking=True, wheel=0.05, crew=dict(chest=(0.16, 0, 1.05), chest_pitch=30, head=(0.34, -0.02, 1.41))),
    dict(crank=2.6, draw=0.85, cranking=True, crew=dict(chest=(0.14, 0, 1.06), chest_pitch=27, head=(0.32, -0.02, 1.43))),
]


def reaction(unit, i):
    if unit == "knight":
        if i < 20:
            a = (0.65, 1.0, 0.6, 0.25)[i - 16]
            return {**HORSE, "d_body": (-0.10 * a, 0, 1.0 + 0.02 * a), "d_pitch": -8 * a, "d_head": (0.78 - 0.16 * a, 1.52 + 0.12 * a, 34 - 26 * a),
                    "tail": (0.4 * a, 0.10 * a), "sway": 0.8 * a, "bounce": 0.6 * a,
                    "legs": {**FEET4, "fr": (0.42, -0.15, 0.16 * a, 40 * a)},
                    "rider": dict(chest=(0.02 - 0.13 * a, 0, 1.17), chest_pitch=5 - 24 * a, head=(0.07 - 0.22 * a, -0.01, 1.60 - 0.03 * a),
                                  head_pitch=2 - 14 * a, rage=0.35 + 0.6 * a, sway=0.8 * a)}, Matrix()
        t = (0.12, 0.30, 0.52, 0.74, 0.92, 1.0, 0.97, 1.0)[i - 20]
        q = max(0, (t - 0.3) / 0.7)
        fold = lambda x, y, dx, dy: (x + dx * q, y + dy * q, 0.02 * q, 60 * q)
        return {**HORSE, "d_body": (-0.04, 0, 1.0 - 0.66 * t), "d_pitch": -8 * (1 - q) + 4 * q, "d_roll": 20 * q,
                "d_head": (0.70 + 0.16 * q, 1.62 - 1.38 * q ** 1.3, 14 + 6 * q), "tail": (0.3 * q, 0.42 * q), "sway": 0.8 * (1 - t), "bounce": 0.6 * (1 - t),
                "dead": i >= 23, "legs": dict(fr=fold(0.40, -0.15, 0.20, -0.22), fl=fold(0.46, 0.15, 0.24, 0.0), hr=fold(-0.56, -0.15, 0.24, -0.26), hl=fold(-0.46, 0.15, 0.16, 0.0)),
                "rider": dict(chest=(0.02 - 0.10 * (1 - q) + 0.30 * q, -0.02 * q, 1.17 - 0.20 * q), chest_pitch=-12 + 66 * q, chest_roll=8 * q,
                              head=(-0.02 + 0.68 * q, -0.04 * q, 1.60 - 0.52 * q), head_pitch=-10 + 62 * q, hand_l=(0.44, 0.30, 1.05 - 0.45 * q),
                              hand_r=(0.24 + 0.28 * q, -0.52, 1.08 - 0.50 * q), lance=(0.74 + 0.1 * q, -0.4 * q, 0.62 - 0.64 * q), rage=0.9 if i < 23 else 0.2)}, Matrix()
    if unit == "ballista":
        if i < 20:
            a = (0.65, 1.0, 0.6, 0.25)[i - 16]
            return {**CART, "roll_x": -0.07 * a, "tip": -5 * a, "lean": 4 * a, "wheel": 0.18 * a, "sway": 0.8 * a, "bounce": 0.6 * a, "push": False, "crew_x": -1.06 - 0.05 * a,
                    "crew": dict(chest=(0.10 - 0.14 * a, 0, 1.08), chest_pitch=20 - 26 * a, head=(0.24 - 0.26 * a, -0.02, 1.46), head_pitch=2 - 14 * a,
                                 hand_r=(0.34, -0.46, 1.00 + 0.30 * a), hand_l=(0.34, 0.46, 1.00 + 0.30 * a), rage=0.35 + 0.6 * a)}, Matrix()
        j = i - 20
        t = (0.10, 0.28, 0.52, 0.78, 1.0, 0.94, 1.0, 1.0)[j]
        cp, F, _ = tumble(CREW, i)
        for key in ("foot_r", "foot_l"):  # kurze Beine: Knie bleiben im Bild
            cp[key] = add(cp[key], 0.02, 0, 0)
        return {**CART, "roll_x": 0.0, "axle": 1 - 0.42 * t, "tip": 11 * t, "lean": 13 * t, "aim": -13 + 16 * t, "draw": max(0.0, 1 - 2 * t), "snap": max(0.0, (t - 0.25) / 0.75),
                "loaded": j < 2, "loose": t, "sway": 0.7 * (1 - t), "bounce": 0.6 * (1 - t), "push": False, "open": True, "dead": cp.get("dead", False),
                "crew_x": -1.02 - 0.10 * t, "crew_y": -0.12 * t, "crew_F": F, "crew": cp}, Matrix()
    b, zp = STAND[unit], STAND[unit]["pelvis"][2]
    p, F, mix = tumble(b, i)
    if i < 20:
        return p, F
    zc = b["chest"][2]
    if unit == "swordsman":
        p.update(sword=mix(b["sword"], (-0.10, -0.40, 0.75)), hand_l=mix(p["hand_l"], (0.16, 0.40, zp + 0.18)), shield=mix(b["shield"], (0.95, 0.2, 0.1)))
    else:
        p.update(aim=mix(b["aim"], (0.98, -0.1, 0.15)), hand_l=mix(p["hand_l"], (0.16, 0.36, zc - 0.10)), loaded=i < 22)
    return p, F


def pose(unit, i):
    if i < 8:
        return walk(unit, i), Matrix()
    if i < 16:
        if unit == "knight":
            return {**HORSE, **ATTACK4[i - 8]}, Matrix()
        if unit == "ballista":
            return {**CART, **CART_ATTACK[i - 8]}, Matrix()
        return {**STAND[unit], **SWING[unit][i - 8]}, Matrix()
    return reaction(unit, i)


if __name__ == "__main__":
    main(BUILD, palette, pose, {"ballista": 0.12})
