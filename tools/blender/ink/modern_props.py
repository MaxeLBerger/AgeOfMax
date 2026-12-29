"""Moderne-Kulisse im Tusche-Look: Hauptquartier mit Hangar, drei Geschuetzstellungen, Industriestadt am Fluss.

blender -b --factory-startup -P tools/blender/ink/modern_props.py -- --out DIR --what base|towers|background
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from castle import ring, sun_sign  # noqa: E402
from castle_props import banner, joints, poly, tower_foot, tree  # noqa: E402
from inkkit import Part, V, flat, resample, rng, toon  # noqa: E402
from modern import palette  # noqa: E402
from renaissance import facing, sheet  # noqa: E402
from stone_props import bands, grass, log, main, ridge, rocks, root_at, tufts  # noqa: E402


def props_kit(side):
    P = side == "player"
    kit = palette(side, "rifleman")
    kit["wall"] = toon("Beton", *(("#8d8172", "#cdbfa6", "#efe4ca") if P else ("#443d47", "#786f79", "#aba2a4")), 0.09, 3)
    kit["wall2"] = toon("Betonkante", *(("#a2947f", "#e0d3b8", "#fbf2da") if P else ("#524a54", "#8d848b", "#c2b9b7")), 0.08, 4)
    kit["joint"] = flat("Fugen", "#94836a" if P else "#4a4049")
    kit["sand"] = toon("Sandsack", *(("#8f7348", "#cfb179", "#efdba6") if P else ("#4a3f41", "#7d6e69", "#b0a094")), 0.10, 5)
    kit["grass"] = toon("Gras", "#4a6434", "#7d9845", "#b5bf5e", 0.12, 5)
    kit["rock"] = toon("Fels", "#6f6158", "#a69684", "#d8caae", 0.14, 4)
    kit["dark"], kit["glow"] = flat("Dunkel", "#22171c"), flat("Fensterlicht", "#ffd766")
    kit["pane"] = toon("Kanzelglas", *(("#5c9aa3", "#a5d9d3", "#e8fbf0") if P else ("#8a4a3a", "#dc8f62", "#ffd59a")), 0.06, 2)
    return kit


def bags(part, spots, seed=1, s=1.0):
    """Sandsaecke: spots = (x, y, z, Winkel)."""
    r = rng(seed)
    for x, y, z, a in spots:
        rot = Matrix.Rotation(a + r.uniform(-0.12, 0.12), 3, "Z")
        part.ell((x, y, z), (0.135 * s, 0.085 * s, 0.062 * s), rot)
        part.ell(V((x, y, z)) + rot @ V((0.05 * s, 0, 0)), (0.095 * s, 0.078 * s, 0.056 * s), rot)
        part.ell(V((x, y, z)) - rot @ V((0.05 * s, 0, 0)), (0.095 * s, 0.078 * s, 0.056 * s), rot)
    return part


def bag_arc(kit, root, rx, ry, rows, a0, a1, z0=0.06, seed=1, s=1.0):
    """Sandsackwall auf einem Bogen, Reihen versetzt."""
    step = 0.235 * s / max(rx, ry)
    n = max(2, round((a1 - a0) / step))
    for row in range(rows):
        p = Part("Sandsaecke", "sand", 0.013)
        for i in range(n + (row + 1) % 2):
            a = a0 + (a1 - a0) * (i + 0.5 * (row % 2)) / n
            bags(p, [(math.cos(a) * rx, math.sin(a) * ry, z0 + row * 0.100 * s, math.atan2(math.cos(a) * ry, -math.sin(a) * rx))], seed + i * 7 + row * 31, s)
        p.build(root, kit)


def rivets(part, pts, r=0.014):
    for p in pts:
        part.ell(p, r)


def dish(kit, root, c, n, r):
    """Radarschuessel in Richtung n."""
    M = facing(n, c)
    m3 = M.to_3x3()
    d = Part("Schuessel", "wall2", 0.017)

    def bowl(u, v):
        a = 2 * math.pi * u
        return M @ V((0.32 * r * v * v, math.cos(a) * r * v, math.sin(a) * r * v))
    sheet(d, bowl, 32, 6, 0.022).build(root, kit)
    rim = Part("Schuesselrand", "team", 0.013)
    rim.tube(ring(lambda a: M @ V((0.33 * r, math.cos(a) * r, math.sin(a) * r)), 32), [0.026] * 33, 1, m3 @ V((1, 0, 0)), 10)
    rim.build(root, kit)
    f = Part("Empfaenger", "gun", 0.010)
    for a in (0.5, 2.6, 4.7):
        f.tube([M @ V((0.12 * r, math.cos(a) * r * 0.62, math.sin(a) * r * 0.62)), M @ V((0.95 * r, 0, 0))], [0.013, 0.011], 1, None, 8)
    f.ell(M @ V((0.95 * r, 0, 0)), 0.045)
    f.build(root, kit)


def antenna(kit, root, x, y, z, h):
    m = Part("Funkmast", "gun", 0.010)
    m.tube([(x, y, z), (x, y, z + h * 0.7), (x, y, z + h)], [0.026, 0.018, 0.008], 1, None, 8)
    for t, w in ((0.45, 0.17), (0.62, 0.13), (0.79, 0.09)):
        m.tube([(x - w, y - 0.02, z + h * t), (x + w, y - 0.02, z + h * t)], [0.012] * 2, 1, None, 8)
    m.build(root, kit)
    b = Part("Mastlicht", "glow", 0.010, shadow=False)
    b.ell((x, y, z + h + 0.02), 0.034).build(root, kit)


def base(kit):
    root, view = root_at(0)
    G = Matrix.Rotation(math.radians(-72), 4, "Z")   # Front: x = Normale, y = nach rechts
    g = lambda *a: G @ V(a)
    G3 = G.to_3x3()
    on = lambda x, y, z: Matrix.Translation(g(x, y, z)) @ G
    done = lambda part: part.build(root, kit)
    front = math.atan2(-view.y, -view.x)

    # ---------------------------------------------- Kontrollturm links hinten
    t = g(-0.42, -0.98, 0)
    tx, ty = t.x, t.y
    q = lambda a, r, z: V((tx + math.cos(a) * r, ty + math.sin(a) * r, z))
    sh = Part("Turmschaft", "wall", 0.028)
    sh.tube([(tx, ty, z) for z in (0, 0.02, 0.9, 1.86, 1.94, 2.02)], [0.46, 0.45, 0.39, 0.36, 0.46, 0.50], 1, None, 32)
    ob = done(sh)
    joints(ob, view, kit, root, [q(front - 0.5, 0.38, 1.66), q(front + 0.35, 0.38, 1.30)], 0.14, 0.09)
    pl = Part("Turmplattform", "wall2", 0.020)
    pl.tube([(tx, ty, z) for z in (1.98, 2.0, 2.08, 2.10)], [0.56, 0.60, 0.60, 0.57], 1, None, 32)
    done(pl)
    cab = Part("Kanzel", "pane", 0.020)
    n8 = [front + math.pi / 8 + i * math.pi / 4 for i in range(8)]
    cab.tube([(tx, ty, z) for z in (2.08, 2.10, 2.50, 2.52)], [0.40, 0.42, 0.50, 0.50], 1, V((math.cos(n8[0]), math.sin(n8[0]), 0)), 8)
    done(cab)
    fr = Part("Kanzelrahmen", "team", 0.013)
    for a in n8:
        fr.tube([q(a, 0.425, 2.08), q(a, 0.505, 2.52)], [0.026] * 2, 1, None, 8)
    fr.tube([q(a, 0.435, 2.12) for a in n8 + n8[:1]], [0.034] * 9, 1, (0, 0, 1), 8)
    done(fr)
    rf = Part("Kanzeldach", "team", 0.022)
    rf.tube([(tx, ty, z) for z in (2.50, 2.52, 2.58, 2.72, 2.78)], [0.56, 0.60, 0.60, 0.26, 0.10], 1, None, 32)
    done(rf)
    antenna(kit, root, tx + 0.12, ty, 2.70, 0.68)
    rail = Part("Gelaender", "gun", 0.009)
    rail.tube(ring(lambda a: q(a, 0.585, 2.26), 32), [0.013] * 33, 1, (0, 0, 1), 8)
    for i in range(16):
        a = 2 * math.pi * i / 16
        rail.tube([q(a, 0.585, 2.08), q(a, 0.585, 2.26)], [0.011] * 2, 1, None, 6)
    done(rail)
    M = facing(V((math.cos(front - 0.25), math.sin(front - 0.25), 0.03)), q(front - 0.25, 0.40, 1.76))
    banner(kit, root, M, 0.16, 0.56)

    # ------------------------------------------------------------- Hauptbau
    wall = Part("Hauptbau", "wall", 0.032)
    wall.box(g(-0.05, 0.22, 0.58), (0.86, 2.24, 1.18), G3)
    ob = done(wall)
    joints(ob, view, kit, root, [g(0.38, y, z) for y, z in ((-0.80, 0.98), (-0.74, 0.42), (1.02, 0.98), (1.10, 0.40))], 0.17, 0.10)
    cap = Part("Dachkante", "wall2", 0.022)
    cap.box(g(-0.05, 0.22, 1.21), (1.00, 2.38, 0.15), G3)
    cap.box(g(-0.03, 0.22, 0.07), (0.94, 2.32, 0.14), G3)
    done(cap)
    stripe = Part("Farbband", "team", 0.014)
    stripe.box(g(0.385, -0.67, 0.74), (0.03, 0.50, 0.12), G3)
    stripe.box(g(0.385, 1.08, 0.74), (0.03, 0.54, 0.12), G3)
    done(stripe)
    for y in (-0.68, 1.08):  # Sehschlitze unter Betonlid
        w = Part("Schlitz", "glow", 0.012)
        w.box(g(0.386, y, 0.55), (0.02, 0.28, 0.085), G3)
        done(w)
        l = Part("Schlitzlid", "wall2", 0.013)
        l.box(g(0.42, y, 0.625), (0.14, 0.38, 0.055), G3)
        done(l)

    # ------------------------------------------------ Hangar mit Tonnendach
    HY, HR, HZ = 0.20, 0.66, 0.84
    arc = lambda r, k=20: [(HY + math.cos(a) * r, HZ + math.sin(a) * r) for a in (math.pi * i / k for i in range(k + 1))]
    body = Part("Hangar", "wall", 0.026)
    prof = [(HY + HR, 0.0)] + arc(HR) + [(HY - HR, 0.0)]
    bm = body.bm
    fv = [bm.verts.new(g(0.56, y, z)) for y, z in prof]
    bv = [bm.verts.new(g(-0.52, y, z)) for y, z in prof]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((fv[i], fv[j], bv[j], bv[i]))
    bm.faces.new(fv[::-1])
    bm.faces.new(bv)
    done(body)
    vault = Part("Tonnendach", "team", 0.024)
    sheet(vault, lambda u, v: (lambda a: g(0.66 - 1.24 * v, HY + math.cos(a) * (HR + 0.05), HZ + math.sin(a) * (HR + 0.05)))(math.pi * (-0.03 + 1.06 * u)), 30, 6, 0.075)
    done(vault)
    ribs = Part("Dachrippen", "gold", 0.011)
    for x in (0.665,):
        ribs.tube([g(x, HY + math.cos(a) * (HR + 0.05), HZ + math.sin(a) * (HR + 0.05)) for a in (math.pi * (-0.03 + 1.06 * i / 28) for i in range(29))], [0.030] * 29, 1, G3 @ V((1, 0, 0)), 10)
    done(ribs)
    seams = Part("Dachfalze", "team", 0.012)
    for x in (0.30, 0.0, -0.30):
        seams.tube([g(x, HY + math.cos(a) * (HR + 0.095), HZ + math.sin(a) * (HR + 0.095)) for a in (math.pi * i / 24 for i in range(25))], [0.022] * 25, 1, G3 @ V((1, 0, 0)), 8)
    done(seams)
    # Fensterfaecher im Bogen
    fan = Part("Faecherfenster", "glow", 0.012, shadow=False)
    K = 0.47
    fan.plate(on(0.575, HY, 1.16), [(-K, -0.09), (K, -0.09)] + [(math.cos(a) * K, -0.09 + math.sin(a) * 0.30) for a in (math.pi * i / 14 for i in range(1, 14))], 0.02, 0.004)
    done(fan)
    bar = Part("Fenstersprossen", "gun", 0, shadow=False)
    for a in (0.6, 1.15, math.pi / 2, math.pi - 1.15, math.pi - 0.6):
        bar.tube([g(0.60, HY, 1.07), g(0.60, HY + math.cos(a) * K, 1.07 + math.sin(a) * 0.30)], [0.012] * 2, 1, None, 6)
    done(bar)
    # Schiebetor mit Sonne
    lint = Part("Torsturz", "wall2", 0.016)
    lint.box(g(0.60, HY, 1.03), (0.12, 1.18, 0.10), G3)
    for s in (-1, 1):
        lint.box(g(0.60, HY + s * 0.545, 0.50), (0.12, 0.11, 1.0), G3)
    done(lint)
    gate = Part("Tor", "gun", 0.016)
    for s in (-1, 1):
        gate.box(g(0.585, HY + s * 0.245, 0.50), (0.05, 0.47, 0.98), G3)
    done(gate)
    ribp = Part("Torrippen", "gun", 0.009)
    for s in (-1, 1):
        for y in (0.06, 0.245, 0.43):
            ribp.box(g(0.62, HY + s * y, 0.50), (0.025, 0.030, 0.94), G3)
        for z in (0.10, 0.50, 0.90):
            ribp.box(g(0.62, HY + s * 0.245, z), (0.025, 0.42, 0.030), G3)
    done(ribp)
    disc = Part("Torscheibe", "team", 0.013)
    disc.tube([g(0.62, HY, 0.55), g(0.665, HY, 0.55)], [0.225, 0.215], 1, (0, 0, 1), 28)
    done(disc)
    sun_sign(done, on(0.685, HY, 0.55), 0.175)
    haz = Part("Warnstreifen", "gold", 0.009)
    for i in range(6):
        haz.box(g(0.625, HY - 0.41 + i * 0.165, 0.055), (0.02, 0.085, 0.075), G3)
    done(haz)

    # ------------------------------------------------ Radar rechts, Ausruestung
    o = g(-0.10, 1.12, 1.28)
    ped = Part("Radarsockel", "gun", 0.016)
    ped.tube([o + V((0, 0, z)) for z in (0, 0.02, 0.12, 0.14, 0.36)], [0.19, 0.20, 0.19, 0.09, 0.07], 1, None, 20)
    done(ped)
    dish(kit, root, o + V((0, 0, 0.50)), (0.62, -0.70, 0.55), 0.40)
    lamp = Part("Torlampen", "gun", 0.011)
    lit = Part("Torlicht", "ember", 0.009, shadow=False)
    for y in (HY - 0.80, HY + 0.80):
        lamp.tube(*resample([g(0.40, y, 0.93), g(0.52, y, 0.97), g(0.56, y, 0.91)], [0.018] * 3, 4), 1, None, 8)
        lamp.tube([g(0.56, y, 0.92), g(0.56, y, 0.86)], [0.035, 0.075], 1, None, 14)
        lit.ell(g(0.56, y, 0.845), (0.050, 0.050, 0.038))
    done(lamp)
    done(lit)
    ramp = Part("Rampe", "wall2", 0.018)
    ramp.box(g(0.78, HY, 0.02), (0.44, 1.26, 0.07), G3)
    done(ramp)
    for cy, n in ((-0.78, 3), (1.16, 3)):  # Sandsaecke vor dem Bau
        for row in range(3):
            p = Part("Sandsaecke", "sand", 0.013)
            k = n - (row > 1)
            bags(p, [tuple(g(0.80, cy + (i - (k - 1) / 2) * 0.235 + 0.10 * (row % 2), 0.06 + row * 0.10)) + (math.radians(18),) for i in range(k)], 5 + row + int(cy * 9), 1.0)
            done(p)
    drum = Part("Oelfaesser", "team", 0.015)
    c = g(0.72, 1.62, 0)
    drum.tube([c + V((0, 0, z)) for z in (0.0, 0.02, 0.13, 0.145, 0.16, 0.28, 0.295, 0.31, 0.42, 0.44)], [0.12, 0.13, 0.13, 0.142, 0.13, 0.13, 0.142, 0.13, 0.13, 0.115], 1, None, 22)
    done(drum)
    # Fahne links, weht zur Bildmitte
    pole = Part("Fahnenstange", "gun", 0.015)
    x, y, z = -1.80, -0.05, 2.20
    pole.tube([(x, y, 0), (x, y, z + 0.98)], [0.036, 0.028], 1, None, 12)
    done(pole)
    kn = Part("Fahnenknauf", "gold", 0.013)
    kn.ell((x, y, z + 1.01), 0.058)
    done(kn)
    fl = Part("Banner", "team", 0.024)
    fl.tube(*resample([(x, y - 0.03, z + 0.76), (x + 0.18, y - 0.07, z + 0.73), (x + 0.36, y - 0.02, z + 0.77), (x + 0.54, y - 0.06, z + 0.72)], [0.18, 0.18, 0.165, 0.15], 6), 0.13, (0, 1, 0), 24)
    done(fl)
    sun_sign(done, facing((0, -1, 0), (x + 0.26, y - 0.10, z + 0.75)), 0.110, "eye")
    rk = Part("Findlinge", "rock", 0.022, remesh=0.026, smooth=4)
    rocks(rk, ((-1.82, -0.30, 0.17, 0.75), (1.80, -0.05, 0.17, 0.8)))
    done(rk)
    tufts(root, kit, ((-1.92, -0.42), (-1.36, -0.60), (1.24, -0.62), (1.92, -0.18)))


def barrel(done, M, L, r, brake=True, rings=(0.35, 0.6)):
    """Geschuetzrohr entlang +x von M."""
    m = lambda *a: M @ V(a)
    up = M.to_3x3() @ V((0, 0, 1))
    b = Part("Geschuetzrohr", "gun", 0.018)
    e = L if not brake else L - 0.20
    b.tube([m(x, 0, 0) for x in (-0.06, -0.04, L * 0.30, L * 0.31, e)], [r * 1.25, r * 1.45, r * 1.35, r * 1.05, r * 0.86], 1, up, 20)
    if brake:
        b.tube([m(x, 0, 0) for x in (L - 0.21, L - 0.20, L - 0.12, L - 0.115, L - 0.08, L - 0.075, L)], [r * 1.1, r * 1.4, r * 1.4, r * 1.05, r * 1.05, r * 1.4, r * 1.35], 1, up, 20)
    done(b)
    g = Part("Rohrringe", "gold", 0.010)
    for t in rings:
        g.tube([m(L * t - 0.018, 0, 0), m(L * t, 0, 0), m(L * t + 0.018, 0, 0)], [r * 1.05, r * 1.25, r * 1.05], 1, up, 18)
    done(g)
    h = Part("Seele", "line", 0, shadow=False)
    h.tube([m(L - 0.01, 0, 0), m(L + 0.006, 0, 0)], [r * 0.85] * 2, 1, up, 16)
    done(h)


def shield(done, M, w, h, key="team", slit=True):
    """Schutzschild mit abgeschraegten Ecken, Normale +x."""
    out = [(-w, -h), (w, -h), (w, h * 0.45), (w * 0.62, h), (-w * 0.62, h), (-w, h * 0.45)]
    e = Part("Schildrand", "khaki", 0.017)
    e.plate(M, out, 0.05, 0.01)
    done(e)
    s = Part("Schild", key, 0, shadow=False)
    s.plate(M @ Matrix.Translation(V((0.022, 0, 0))), [(y * 0.88, z * 0.90) for y, z in out], 0.02, 0.012)
    done(s)
    r = Part("Nieten", "gold", 0.006, shadow=False)
    rivets(r, [M @ V((0.034, sy * w * 0.76, z)) for sy in (-1, 1) for z in (-h * 0.72, -h * 0.1, h * 0.38)], 0.017)
    done(r)


def tower(kit, which):
    root, view = root_at(28)
    done = lambda part: part.build(root, kit)
    front = math.atan2(-view.y, -view.x)
    n = V((-view.x, -view.y, 0)).normalized()
    if which == 1:  # MG-Nest: runder Wall, Zwillings-MG hinter Schild, Tarndach
        tower_foot(root, kit, 0.70)
        floor = Part("Nestboden", "sand", 0.016)
        floor.tube([(0, 0, 0.0), (0, 0, 0.34)], [0.60, 0.58], 0.86, (0, 1, 0), 30)
        done(floor)
        posts = Part("Dachpfosten", "wood", 0.015)
        for a in (0.75, 2.4, 3.95):
            log(posts, (math.cos(a) * 0.50, math.sin(a) * 0.45, 0.1), (math.cos(a) * 0.52, math.sin(a) * 0.46, 1.24), 0.036, a)
        done(posts)
        P = Matrix.Translation(V((0.02, 0, 0)))
        tri = Part("Dreibein", "gun", 0.013)
        for a in (0.3, 2.4, 4.5):
            tri.tube([(0.02, 0, 0.66), (0.02 + math.cos(a) * 0.24, math.sin(a) * 0.24, 0.32)], [0.030, 0.026], 1, None, 10)
        tri.tube([(0.02, 0, 0.60), (0.02, 0, 0.78)], [0.055, 0.050], 1, None, 14)
        done(tri)
        for y in (0.10, -0.10):
            M = Matrix.Translation(V((0.0, y, 0.86))) @ Matrix.Rotation(math.radians(-3), 4, "Y")
            bx = Part("MG-Kasten", "gun", 0.014)
            bx.box(M @ V((-0.10, 0, 0)), (0.42, 0.11, 0.15), M.to_3x3())
            bx.tube([M @ V((x, 0, 0)) for x in (-0.32, -0.42)], [0.030, 0.030], 1, None, 10)
            bx.box(M @ V((-0.42, 0, -0.03)), (0.05, 0.09, 0.14), M.to_3x3())
            done(bx)
            ja = Part("Kuehlmantel", "gun", 0.014)
            ja.tube([M @ V((x, 0, 0)) for x in (0.10, 0.12, 0.60, 0.62, 0.63, 0.86)], [0.050, 0.060, 0.060, 0.045, 0.028, 0.028], 1, (0, 0, 1), 16)
            ja.tube([M @ V((x, 0, 0)) for x in (0.80, 0.81, 0.89, 0.90)], [0.030, 0.044, 0.044, 0.036], 1, (0, 0, 1), 14)
            done(ja)
            ho = Part("Mantelringe", "gold", 0.008)
            for x in (0.22, 0.36, 0.50):
                ho.tube([M @ V((x + d, 0, 0)) for d in (-0.014, 0, 0.014)], [0.058, 0.067, 0.058], 1, (0, 0, 1), 14)
            done(ho)
        belt = Part("Patronengurt", "gold", 0.008)
        for i in range(8):
            t = i / 7
            c = V((-0.08 + 0.03 * t, -0.18 - 0.10 * math.sin(t * 2.2), 0.86 - 0.36 * t * t - 0.02 * t))
            belt.tube([c + V((-0.050, 0, 0)), c + V((0.045, 0, 0))], [0.017, 0.012], 1, None, 8)
        done(belt)
        shield(done, Matrix.Translation(V((0.17, 0, 0.86))), 0.30, 0.20)
        bag_arc(kit, root, 0.64, 0.56, 4, 0, 2 * math.pi * 0.985, 0.10, 4)
        roof = Part("Tarndach", "team", 0.020)

        def cloth(u, v):
            a = 2 * math.pi * u
            edge = 1 + 0.05 * math.cos(a * 8)
            return V((math.cos(a) * 0.70 * v * edge, math.sin(a) * 0.62 * v * edge, 1.50 - 0.30 * v ** 1.7 - 0.05 * v * math.cos(a * 4)))
        sheet(roof, cloth, 48, 10, 0.024)
        done(roof)
        lf, r = Part("Dachlaub", "leaf", 0.011), rng(8)
        for row, k in ((0.35, 7), (0.66, 13), (0.94, 20)):
            for i in range(k):
                u = (i + 0.5 * (row > 0.6)) / k
                o = cloth(u, row)
                d = (cloth(u, row + 0.1) - o).normalized()
                lf.lock(o + V((0, 0, 0.012)), o + d * r.uniform(0.15, 0.20) + V((0, 0, 0.02)), 0.046, (0, 0, 0.025), 0.35, V((0, 0, 1)), 0.5)
        done(lf)
        return
    if which == 2:  # Panzerabwehr: Drehkranz auf Betonsockel, langer Lauf, breiter Schild
        tower_foot(root, kit, 0.72)
        pl = Part("Betonsockel", "wall", 0.026)
        pl.tube([(0, 0, z) for z in (0, 0.02, 0.58, 0.60)], [0.70, 0.68, 0.58, 0.56], 0.84, (0, 1, 0), 8)
        ob = done(pl)
        joints(ob, view, kit, root, [V((math.cos(front + e) * 0.62, math.sin(front + e) * 0.52, z)) for e, z in ((-0.6, 0.42), (0.25, 0.26))], 0.15, 0.09)
        rim = Part("Sockelrand", "wall2", 0.018)
        rim.tube([(0, 0, z) for z in (0.56, 0.58, 0.66, 0.68)], [0.62, 0.64, 0.64, 0.61], 0.84, (0, 1, 0), 8)
        done(rim)
        sun_sign(done, facing(n + V((0, 0, 0.12)), n * 0.60 + V((0, 0, 0.32))), 0.13)
        tt = Part("Drehkranz", "gun", 0.016)
        tt.tube([(0, 0, z) for z in (0.66, 0.68, 0.75, 0.77)], [0.38, 0.40, 0.40, 0.36], 1, None, 28)
        done(tt)
        ch = Part("Lafette", "team", 0.018)
        for s in (-1, 1):
            Q = Matrix.Translation(V((-0.05, s * 0.15, 0.93))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
            ch.plate(Q, [(0.24, -0.18), (0.16, 0.14), (0.0, 0.20), (-0.16, 0.12), (-0.30, -0.18)], 0.045, 0.012)
        done(ch)
        B = Matrix.Translation(V((-0.02, 0, 1.06))) @ Matrix.Rotation(math.radians(-7), 4, "Y")
        br = Part("Verschluss", "gun", 0.016)
        br.box(B @ V((-0.20, 0, 0)), (0.30, 0.18, 0.19), B.to_3x3())
        done(br)
        rc = Part("Rohrbremse", "gun", 0.013)
        rc.tube([B @ V((x, 0, 0.125)) for x in (0.0, 0.02, 0.50, 0.52)], [0.042, 0.052, 0.052, 0.038], 1, (0, 0, 1), 16)
        done(rc)
        barrel(done, B, 1.16, 0.062)
        shield(done, B @ Matrix.Translation(V((0.18, 0, 0.0))), 0.42, 0.27)
        seat = Part("Richtsitz", "leather", 0.013)
        seat.ell((-0.42, -0.10, 0.92), (0.11, 0.11, 0.045))
        seat.tube([(-0.42, -0.10, 0.90), (-0.30, -0.06, 0.74)], [0.025] * 2, 1, None, 8)
        done(seat)
        sh = Part("Granaten", "gold", 0.012)
        for x in (-0.60, -0.47, -0.34):
            sh.tube([(x, -0.62, z) for z in (0.0, 0.02, 0.24, 0.29)], [0.045, 0.050, 0.050, 0.036], 1, None, 12)
        done(sh)
        tp = Part("Granatspitzen", "team", 0.011)
        for x in (-0.60, -0.47, -0.34):
            tp.tube([(x, -0.62, z) for z in (0.28, 0.35, 0.41, 0.44)], [0.045, 0.040, 0.020, 0.004], 1, None, 12)
        done(tp)
        return
    # Artillerie: schwere Haubitze steil im Sandsackring, Geschosse daneben
    tower_foot(root, kit, 0.78)
    pl = Part("Geschuetzbett", "wall", 0.026)
    pl.tube([(0, 0, z) for z in (0, 0.02, 0.36, 0.38)], [0.78, 0.76, 0.70, 0.67], 0.84, (0, 1, 0), 34)
    ob = done(pl)
    joints(ob, view, kit, root, [V((math.cos(front + e) * 0.72, math.sin(front + e) * 0.60, z)) for e, z in ((-0.95, 0.24), (0.55, 0.28))], 0.15, 0.09)
    tt = Part("Drehkranz", "gun", 0.016)
    tt.tube([(0, 0, z) for z in (0.36, 0.38, 0.48, 0.50)], [0.50, 0.52, 0.52, 0.48], 1, None, 32)
    done(tt)
    rv = Part("Kranzschrauben", "gold", 0.006, shadow=False)
    rivets(rv, [V((math.cos(a) * 0.525, math.sin(a) * 0.525, 0.43)) for a in (2 * math.pi * i / 16 for i in range(16))], 0.020)
    done(rv)
    B = Matrix.Translation(V((-0.08, 0, 1.02))) @ Matrix.Rotation(math.radians(-38), 4, "Y")
    for s in (1, -1):
        Q = Matrix.Translation(V((-0.10, s * 0.24, 0.78))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        ch = Part("Wiege", "team", 0.020)
        ch.plate(Q @ Matrix.Translation(V((0.03 if s < 0 else -0.03, 0, 0))), [(0.40, -0.30), (0.30, 0.05), (0.12, 0.34), (-0.08, 0.36), (-0.24, 0.12), (-0.46, -0.30)], 0.07, 0.014)
        if s < 0:
            br = Part("Verschluss", "gun", 0.016)
            br.box(B @ V((-0.26, 0, 0)), (0.34, 0.26, 0.27), B.to_3x3())
            done(br)
            for dz in (0.17, -0.16):
                rc = Part("Rohrbremse", "gun", 0.014)
                rc.tube([B @ V((x, 0, dz)) for x in (-0.12, -0.10, 0.52, 0.54)], [0.050, 0.062, 0.062, 0.046], 1, (0, 1, 0), 16)
                done(rc)
            barrel(done, B, 1.20, 0.105, True, (0.42, 0.62))
        done(ch)
    hub = Part("Zapfen", "gold", 0.013)
    hub.tube([(-0.08, y, 1.02) for y in (-0.26, -0.27, -0.33, -0.34)], [0.10, 0.115, 0.115, 0.09], 1, (0, 0, 1), 22)
    done(hub)
    sun_sign(done, facing((0, -1, 0), (-0.13, -0.300, 0.72)), 0.105)
    wh = Part("Kurbel", "gun", 0.011)
    o = V((-0.40, -0.34, 0.80))
    wh.tube(ring(lambda a: o + V((math.cos(a) * 0.11, 0, math.sin(a) * 0.11)), 20), [0.018] * 21, 1, (0, 1, 0), 8)
    for a in (0.3, 0.3 + math.pi / 2):
        d = V((math.cos(a) * 0.11, 0, math.sin(a) * 0.11))
        wh.tube([o - d, o + d], [0.013] * 2, 1, None, 6)
    done(wh)
    bag_arc(kit, root, 0.80, 0.70, 3, math.radians(-28), math.radians(28), 0.08, 12)
    bag_arc(kit, root, 0.80, 0.70, 2, math.radians(-150), math.radians(-105), 0.08, 16)
    sh = Part("Granaten", "gold", 0.013)
    tp = Part("Granatspitzen", "team", 0.012)
    for x, y in ((-0.26, -0.80), (-0.09, -0.82), (0.08, -0.80)):
        sh.tube([(x, y, z) for z in (0.0, 0.02, 0.28, 0.30)], [0.066, 0.072, 0.072, 0.062], 1, None, 14)
        tp.tube([(x, y, z) for z in (0.29, 0.37, 0.46, 0.50)], [0.066, 0.060, 0.028, 0.005], 1, None, 14)
    done(sh)
    done(tp)


# ============================================================ Schlachtfeld
def pine(kit, x, z, y, s, seed, key="pine"):
    r = rng(seed)
    t = Part("Tannenstamm", "trunk", 0.014 * s ** 0.5)
    t.tube([(x, y, z - 0.05), (x, y, z + 0.5 * s)], [0.075 * s, 0.06 * s], 1, (0, 1, 0), 8).build(None, kit)
    for i in range(5):  # von unten nach oben, die oberen Lagen vorn
        w = (0.62 - 0.115 * i) * s
        zz = z + (0.32 + 0.42 * i) * s
        c = Part("Tannenlage", key, 0.018 * s ** 0.5)
        k = 9 - i
        for j in range(k):
            a = -1 + 2 * j / (k - 1)
            top = V((x + a * w * 0.15, y - 0.03 * i, zz + 0.58 * s))
            tip = V((x + a * w * r.uniform(0.93, 1.05), y - 0.03 * i, zz + 0.10 * abs(a) * s - r.uniform(0, 0.05) * s))
            c.lock(top, tip, 0.165 * s, (a * 0.05 * s, 0, 0.03 * s), 0.35, (0, 1, 0), 0.8)
        c.build(None, kit)


def factory(kit, x, z, y, s, k=4):
    """Saegezahnhalle mit Schornsteinen."""
    q = lambda *pts: [(x + a * s, z + b * s) for a, b in pts]
    for cx, h in ((0.18, 1.75), (0.48, 1.50)):
        poly(kit, "brickw", q((cx - 0.065, 0.3), (cx + 0.065, 0.3), (cx + 0.045, h), (cx - 0.045, h)), y + 0.04, "nearline", 0.013)
        poly(kit, "chimtop", q((cx - 0.07, h - 0.14), (cx + 0.07, h - 0.14), (cx + 0.07, h), (cx - 0.07, h)), y + 0.03, "nearline", 0.012)
        sm = Part("Rauch", "smokefar", 0, shadow=False)
        r = rng(int(h * 100))
        for i in range(9):
            t = i / 8
            sm.ell((x + (cx + 0.05 + 0.95 * t ** 1.3) * s, y + 0.1, z + (h + 0.10 + 0.50 * t + r.uniform(-0.03, 0.03)) * s), ((0.06 + 0.13 * t) * s, 0.01, (0.05 + 0.09 * t) * s))
        sm.build(None, kit)
    w = 0.56
    for i in range(k):
        a = i * w
        poly(kit, "brickw", q((a, 0), (a + w, 0), (a + w, 0.56), (a, 0.86)), y, "nearline", 0.014)
        poly(kit, "roofw", q((a - 0.02, 0.90), (a + w, 0.60), (a + w, 0.52), (a - 0.02, 0.80)), y - 0.02, "nearline", 0.012)
        for b in (0.09, 0.32):
            poly(kit, "panew", q((a + b, 0.14), (a + b + 0.15, 0.14), (a + b + 0.15, 0.44), (a + b, 0.44)), y - 0.03, "nearline", 0.009)
            poly(kit, "brickw", q((a + b, 0.28), (a + b + 0.15, 0.28), (a + b + 0.15, 0.30), (a + b, 0.30)), y - 0.04)


def watertower(kit, x, z, y, s):
    q = lambda *pts: [(x + a * s, z + b * s) for a, b in pts]
    p = Part("Wasserturmbeine", "nearline", 0, shadow=False)
    P = lambda a, b: (x + a * s, y + 0.02, z + b * s)
    for a, b in (((-0.34, 0), (-0.24, 1.2)), ((0.34, 0), (0.24, 1.2)), ((0, 0), (0, 1.2)), ((-0.33, 0.1), (0.27, 0.85)), ((0.33, 0.1), (-0.27, 0.85)), ((-0.29, 0.6), (0.29, 0.6))):
        p.tube([P(*a), P(*b)], [0.022 * s] * 2, 1, (0, 1, 0), 6)
    p.build(None, kit)
    poly(kit, "tank_", q((-0.36, 1.16), (0.36, 1.16), (0.38, 1.70), (-0.38, 1.70)), y, "nearline", 0.016)
    poly(kit, "roofw", q((-0.44, 1.68), (0.44, 1.68), (0, 2.0)), y - 0.02, "nearline", 0.016)
    for h in (1.30, 1.54):
        poly(kit, "nearline", q((-0.37, h), (0.37, h), (0.37, h + 0.022), (-0.37, h + 0.022)), y - 0.01)


def background():
    kit = {
        "ink": flat("Tusche fern", "#45404a", ink=True), "line": flat("Linie", "#6f6258"),
        "farline": flat("Linie fern", "#8f9cb0"), "midline": flat("Linie mittel", "#7f8a58"), "nearline": flat("Linie nah", "#5c4a48"),
        "sky": bands("Himmel", ["#fdeac2", "#f8e3c4", "#ecdccb", "#d6d6d3", "#bfd1da", "#a8cadc", "#91bfda", "#7db3d4"], 4.7, 8.6, 0.16, 0.22),
        "cloud": flat("Wolke", "#fffaf0"), "cloud2": flat("Wolkenschatten", "#dcd6d6"),
        "far": bands("Berge", ["#c9d0d2", "#b8c4cd", "#a7b7c6", "#98abbf"], 4.7, 6.4, 0.3, 0.8),
        "city": bands("Skyline", ["#d3cdc4", "#c4c7c9", "#b4bfca", "#a6b6c6"], 4.7, 7.2, 0.15, 1.2), "city2": bands("Skyline nah", ["#dfd0b8", "#d6cbbb", "#c9c4bf", "#bcbec4"], 4.7, 6.8, 0.15, 1.4),
        "cwin": flat("Skylinefenster", "#f4e3b4"), "cwin2": flat("Skylinefenster dunkel", "#93a1b2"), "copper": flat("Kupferhelm", "#8fb8a8"),
        "water": bands("Fluss", ["#6fa3b4", "#86b8c2", "#a6cdcd", "#d2e2d4"], 3.9, 4.75, 0.12, 0.5), "glint": flat("Glitzern", "#fbf6e0"),
        "iron": flat("Brueckeneisen", "#5f7f86"), "stone": bands("Pfeiler", ["#a89a8a", "#c0b19c", "#d5c7ae"], 4.0, 4.9, 0.2, 2),
        "loco": flat("Lok", "#4f5a66"), "wagon": flat("Waggon", "#b0674a"), "wagon2": flat("Waggon gelb", "#d9a552"), "steam": flat("Dampf", "#fffaf0"),
        "ship": flat("Ballonhuelle", "#e7c98c"), "ship2": flat("Ballonschatten", "#cda068"), "shipfin": flat("Ballonflossen", "#b77a52"),
        "mid": bands("Huegel", ["#b3bd72", "#a5b268", "#96a55f", "#889957"], 3.8, 5.4, 0.25, 0.5),
        "near": bands("Wiese", ["#98a852", "#a7b55a", "#b7c268", "#c9cf7a"], 2.9, 4.5, 0.22, 0.5),
        "path": bands("Strasse", ["#a99684", "#bba995", "#ccbba4", "#dccdb4"], 2.25, 3.1, 0.12, 0.6),
        "front": bands("Vordergrund", ["#3f5330", "#4d6338", "#5f7541", "#76894b"], 1.0, 2.5, 0.2, 0.7),
        "trunk": toon("Stamm", "#54403a", "#80614c", "#ab8664", 0.12, 4), "leaf": toon("Laub", "#4b6b3e", "#77964c", "#b0bf68", 0.16, 2.2),
        "pine": toon("Tanne", "#2c4f45", "#47735a", "#7aa06e", 0.14, 3), "pinefar": toon("Tanne fern", "#64867a", "#7c9c88", "#9bb59a", 0.12, 3),
        "brickw": bands("Fabrikziegel", ["#b06a4e", "#c17c5b", "#d08f6b", "#dca17c"], 4.0, 6.4, 0.2, 2), "roofw": flat("Fabrikdach", "#6f8288"),
        "panew": flat("Fabrikfenster", "#fbe3a0"), "chimtop": flat("Schornsteinkranz", "#f0e2c6"), "smokefar": flat("Fabrikrauch", "#ece6de"),
        "tank_": bands("Wassertank", ["#a9774f", "#c08e60", "#d2a474"], 4.6, 6.4, 0.2, 2),
        "rock": toon("Fels", "#79716e", "#a8a097", "#d5cdb9", 0.16, 2), "sand": toon("Sandsaecke", "#8f7550", "#c6aa78", "#ead6a4", 0.12, 4),
        "bush": toon("Busch", "#486338", "#718c47", "#a9b85f", 0.16, 3), "wood": toon("Mastholz", "#5a463c", "#8a6b53", "#b8946e", 0.12, 4),
        "daisy": flat("Margerite", "#fff8ea"), "eyey": flat("Bluetenmitte", "#f0b43c"), "corn": flat("Kornblume", "#5f7fc4"), "tuft": flat("Gras", "#76893f"), "tuft2": flat("Gras vorn", "#334827"),
        "pebble": toon("Kiesel", "#877b72", "#b6a998", "#dfd3bd", 0.1, 4),
    }
    n = lambda x, *w: sum(a * math.sin(x * f + p) for a, f, p in w)
    ridge(kit, "Himmel", lambda x: 9.2, 9, "sky", n=2)
    for x, z, s, seed in ((-6.3, 7.75, 0.95, 1), (-2.2, 7.35, 0.80, 2), (1.3, 7.95, 0.90, 3), (6.7, 7.30, 0.95, 4), (-4.6, 6.60, 0.50, 5)):
        r = rng(seed)
        puffs = [(r.uniform(-1.1, 1.1) * s, r.uniform(0, 0.20) * s, r.uniform(0.18, 0.34) * s) for _ in range(10)]
        for key, y, dz in (("cloud2", 7.8, -0.08), ("cloud", 7.7, 0)):
            c = Part("Wolke", key, 0, shadow=False)
            c.ell((x, y, z + dz * s), (1.55 * s, 0.01, 0.11 * s))
            for dx, dy, q in puffs:
                c.ell((x + dx, y, z + dy + dz * s), (q * 1.4, 0.01, q))
            c.build(None, kit)
    # Luftschiff
    ax, az = 3.95, 7.15
    hull = lambda k, dz=0: [(ax + math.cos(a) * 0.92 * k, az + dz + math.sin(a) * 0.29 * k * (1 - 0.18 * math.cos(a))) for a in (2 * math.pi * i / 36 for i in range(36))]
    for sg in (-1, 1):
        poly(kit, "shipfin", [(ax - 0.62, az + sg * 0.10), (ax - 1.10, az + sg * 0.36), (ax - 1.12, az + sg * 0.05)], 7.5, "nearline", 0.012)
    poly(kit, "ship", hull(1), 7.45, "nearline", 0.016)
    poly(kit, "ship2", [p for p in hull(0.97) if p[1] < az - 0.06], 7.42)
    for k in (-0.5, 0.0, 0.5):
        poly(kit, "nearline", [(ax + k - 0.006, az - 0.27 * math.sqrt(1 - (k / 0.92) ** 2)), (ax + k + 0.006, az - 0.27 * math.sqrt(1 - (k / 0.92) ** 2)), (ax + k + 0.006, az + 0.27 * math.sqrt(1 - (k / 0.92) ** 2)), (ax + k - 0.006, az + 0.27 * math.sqrt(1 - (k / 0.92) ** 2))], 7.40)
    poly(kit, "shipfin", [(ax - 0.22, az - 0.40), (ax + 0.20, az - 0.40), (ax + 0.28, az - 0.27), (ax - 0.28, az - 0.27)], 7.43, "nearline", 0.012)
    peaks = ((-7.2, 1.3, 2.4), (-4.6, 1.0, 2.2), (5.2, 1.1, 2.3), (7.6, 1.5, 2.2))
    ridge(kit, "Berge", lambda x: 4.95 + max(h * math.exp(-((x - c) / w * 1.7) ** 2) for c, h, w in peaks) + 0.05 * math.sin(x * 4.4) + 0.02 * math.sin(x * 13), 7, "far", "farline", 0.022)
    # Skyline: hintere Reihe blass, vordere Reihe waermer, ein Turm mit Kupferhelm
    r = rng(41)

    def block(x, w, h, y, key, wk, steps):
        z = 4.55
        poly(kit, key, [(x - w, z), (x + w, z), (x + w, z + h), (x - w, z + h)], y, "farline", 0.012)
        top, ww = z + h, w
        for _ in range(steps):
            ww *= 0.66
            poly(kit, key, [(x - ww, top - 0.01), (x + ww, top - 0.01), (x + ww, top + 0.20), (x - ww, top + 0.20)], y - 0.004, "farline", 0.011)
            top += 0.20
        k = max(2, int(w / 0.075))
        for i in range(k):
            for j in range(int(h / 0.16) - 1):
                if r.random() < 0.72:
                    a, b = x - w + (i + 0.5) * 2 * w / k, z + h - 0.14 - j * 0.16
                    poly(kit, "cwin" if r.random() < 0.55 else wk, [(a - 0.020, b - 0.03), (a + 0.020, b - 0.03), (a + 0.020, b + 0.03), (a - 0.020, b + 0.03)], y - 0.012)
        return top
    for i, (x, w, h, st) in enumerate(((-2.55, 0.22, 0.95, 0), (-1.75, 0.20, 1.45, 1), (-0.85, 0.26, 1.15, 1), (0.05, 0.22, 1.75, 2), (1.75, 0.24, 1.55, 1), (2.55, 0.22, 1.10, 0), (3.35, 0.20, 1.30, 1))):
        block(x, w, h, 6.6, "city", "cwin2", st)
    top = block(0.92, 0.27, 1.85, 6.4, "city2", "cwin2", 2)
    poly(kit, "copper", [(0.92 - 0.12, top), (0.92 + 0.12, top), (0.92 + 0.03, top + 0.34), (0.92, top + 0.62), (0.92 - 0.03, top + 0.34)], 6.38, "farline", 0.012)
    for x, w, h, st in ((-2.15, 0.24, 0.72, 0), (-1.30, 0.26, 0.86, 1), (-0.40, 0.25, 0.98, 0), (0.42, 0.20, 0.78, 0), (1.42, 0.22, 0.90, 0), (2.12, 0.27, 0.82, 1), (2.95, 0.25, 0.72, 0), (3.70, 0.22, 0.60, 0)):
        block(x, w, h, 6.3, "city2", "cwin2", st)
    # Fluss, Fachwerkbruecke und Zug
    ridge(kit, "Fluss", lambda x: 4.72 + n(x, (0.015, 2.0, 0.3)), 5.5, "water", "farline", 0.014)
    gl, r = Part("Glitzern", "glint", 0, shadow=False), rng(3)
    for _ in range(46):
        x, z, l = r.uniform(-3.4, 5.4), r.uniform(4.12, 4.66), r.uniform(0.12, 0.50)
        gl.tube([(x, 5.45, z), (x + l / 2, 5.45, z), (x + l, 5.45, z)], [0.002, 0.010, 0.002], 1, (0, 1, 0), 6)
    gl.build(None, kit)
    D = 4.80
    for x in (-1.75, 0.55, 2.85):
        poly(kit, "stone", [(x - 0.17, 3.9), (x + 0.17, 3.9), (x + 0.13, D), (x - 0.13, D)], 5.2, "nearline", 0.013)
    # Zug hinter dem Fachwerk
    zz = D + 0.05
    for i, k in enumerate(("wagon", "wagon2", "wagon", "wagon2")):
        x = -2.35 + i * 0.62
        poly(kit, k, [(x, zz + 0.04), (x + 0.54, zz + 0.04), (x + 0.54, zz + 0.29), (x, zz + 0.29)], 5.15, "nearline", 0.011)
    lx = 0.18
    poly(kit, "loco", [(lx, zz + 0.04), (lx + 0.80, zz + 0.04), (lx + 0.80, zz + 0.25), (lx + 0.26, zz + 0.25), (lx + 0.26, zz + 0.40), (lx, zz + 0.40)], 5.14, "nearline", 0.012)
    poly(kit, "loco", [(lx + 0.62, zz + 0.24), (lx + 0.70, zz + 0.24), (lx + 0.73, zz + 0.40), (lx + 0.59, zz + 0.40)], 5.13, "nearline", 0.011)
    st = Part("Dampf", "steam", 0, shadow=False)
    for i in range(10):
        t = i / 9
        st.ell((lx + 0.64 - 1.75 * t, 5.3, zz + 0.50 + 0.36 * t ** 0.7 + 0.03 * math.sin(i * 2.3)), (0.07 + 0.14 * t, 0.01, 0.06 + 0.09 * t))
    st.build(None, kit)
    wh = Part("Zugraeder", "ink", 0, shadow=False)
    for x in [-2.35 + i * 0.62 + d for i in range(4) for d in (0.12, 0.42)] + [lx + d for d in (0.14, 0.36, 0.55, 0.72)]:
        wh.ell((x, 5.12, zz + 0.03), (0.05, 0.01, 0.05))
    wh.build(None, kit)
    br = Part("Fachwerkbruecke", "iron", 0, shadow=False)
    B = lambda x, z: (x, 5.05, z)
    for a, b in ((-3.6, 4.6),):
        br.tube([B(a, D), B(b, D)], [0.045] * 2, 1, (0, 1, 0), 6)
    for x0 in (-1.75, 0.55):
        N = 8
        w = 2.30 / N
        up = lambda i: D + 0.66 * math.sin(math.pi * i / N) ** 0.7 if 0 < i < N else D
        for i in range(N):
            br.tube([B(x0 + i * w, up(i)), B(x0 + (i + 1) * w, up(i + 1))], [0.030] * 2, 1, (0, 1, 0), 6)
            if i:
                br.tube([B(x0 + i * w, D), B(x0 + i * w, up(i))], [0.016] * 2, 1, (0, 1, 0), 6)
            j = i if i < N / 2 else i + 1
            k = i + 1 if i < N / 2 else i
            br.tube([B(x0 + j * w, up(j)), B(x0 + k * w, D)], [0.013] * 2, 1, (0, 1, 0), 6)
    br.build(None, kit)
    hill = lambda x: 4.16 + n(x, (0.10, 0.9, 2.6), (0.05, 1.9, 0.8), (0.010, 9, 0)) + 0.72 * (1 / (1 + math.exp((x + 3.1) * 2.4)) + 1 / (1 + math.exp((4.6 - x) * 2.4)))
    ridge(kit, "Huegel", hill, 5, "mid", "midline", 0.024)
    factory(kit, -5.75, 4.62, 5.02, 0.92, 4)
    watertower(kit, 5.35, hill(5.35) - 0.10, 4.6, 0.82)
    for i, (x, s) in enumerate(((-3.05, 0.36), (-2.72, 0.30), (4.25, 0.34), (4.60, 0.44), (6.15, 0.48), (6.55, 0.38), (7.6, 0.42), (-6.9, 0.44), (-7.6, 0.36))):
        pine(kit, x, hill(x) - 0.12, 4.5, s, i, "pinefar")
    near = lambda x: 3.84 + n(x, (0.12, 0.8, 0.9), (0.05, 2.1, 1.3), (0.012, 11, 0)) + 0.25 * (abs(x) / 8) ** 2
    ridge(kit, "Wiese", near, 4, "near", "midline", 0.026)
    # Telegrafenmasten mit durchhaengenden Draehten
    masts = [(-4.35, 3.70), (-1.45, 3.62), (1.55, 3.60), (4.55, 3.68)]
    wire = Part("Draht", "nearline", 0, shadow=False)
    for (x0, z0), (x1, z1) in zip([(-8.6, 3.75)] + masts, masts + [(8.8, 3.75)]):
        for dz, dx in ((1.50, -0.24), (1.50, 0.24), (1.28, 0.0)):
            wire.tube([(x0 + dx + (x1 - x0) * t, 3.55, z0 + dz + (z1 - z0) * t - 0.17 * math.sin(math.pi * t)) for t in (i / 14 for i in range(15))], [0.0065] * 15, 1, (0, 1, 0), 5)
    wire.build(None, kit)
    for x, z in masts:
        m = Part("Telegrafenmast", "wood", 0.014)
        m.tube([(x, 3.5, z - 0.1), (x, 3.5, z + 1.72)], [0.042, 0.034], 1, (0, 1, 0), 10)
        m.box((x, 3.46, z + 1.46), (0.62, 0.05, 0.055))
        m.box((x, 3.46, z + 1.24), (0.40, 0.05, 0.050))
        m.build(None, kit)
    # Sandsackwaelle
    for x0_, k in ((-2.95, 7), (2.35, 7)):
        for row in range(3):
            w = Part("Wall", "sand", 0.014)
            bags(w, [(x0_ + i * 0.27 + 0.13 * (row % 2), 3.2 - 0.03 * row, 3.44 + row * 0.115, 0) for i in range(k - row)], int(x0_ * 10) + 70 + row, 1.15)
            w.build(None, kit)
    for i, (x, s) in enumerate(((-6.95, 1.02), (-6.15, 0.80), (6.30, 0.84), (7.05, 1.06), (-7.85, 0.80), (7.9, 0.78))):
        pine(kit, x, 3.60, 2.8 - 0.1 * (i % 2), s, i + 20)
    for x, z, s, sd in ((-5.15, 3.66, 0.62, 31), (5.25, 3.68, 0.60, 32)):
        tree(kit, x, z, 3.1, s, sd, ("trunk", "leaf"))
    st = Part("Felsen", "rock", 0.024, remesh=0.032, smooth=4)
    for x, z, w, h in ((-3.75, 3.52, 0.28, 0.19), (0.1, 3.44, 0.20, 0.13), (5.85, 3.52, 0.34, 0.22)):
        st.ell((x, 3.0, z), (w, 0.3, h))
    st.build(None, kit)
    b, r = Part("Buesche", "bush", 0.020, remesh=0.032, smooth=3), rng(31)
    for x in (-6.5, -4.3, 1.2, 4.6, 6.7):
        for _ in range(6):
            q = r.uniform(0.11, 0.18)
            b.ell((x + r.uniform(-0.34, 0.34), 2.4, 3.44 + r.uniform(0, 0.09)), (q * 1.2, q, q))
    b.build(None, kit)
    grass(kit, "tuft", 2.2, lambda x, r: r.uniform(3.10, 3.36), 70, 0.13, 5)
    fl, bl, eye, r = Part("Margeriten", "daisy", 0, shadow=False), Part("Kornblumen", "corn", 0, shadow=False), Part("Bluetenmitte", "eyey", 0, shadow=False), rng(3)
    for i in range(54):
        x, z = r.uniform(-8, 8), r.choice((r.uniform(3.16, 3.42), r.uniform(3.16, 3.42), r.uniform(2.12, 2.34)))
        y, p = 2.1 if z > 3 else 0.5, fl if i % 3 else bl
        for k in range(5):
            a = k * 1.257 + 0.3
            p.ell((x + math.cos(a) * 0.030, y, z + math.sin(a) * 0.026), (0.021, 0.01, 0.019))
        eye.ell((x, y - 0.03, z), (0.015, 0.01, 0.014))
    for p in (fl, bl, eye):
        p.build(None, kit)
    ridge(kit, "Strasse", lambda x: 3.06 + n(x, (0.035, 1.7, 0.5), (0.020, 4.3, 1.0)), 2, "path", "midline", 0.022)
    p, r = Part("Kiesel", "pebble", 0.012), rng(8)
    for _ in range(26):
        q = r.uniform(0.03, 0.075)
        p.ell((r.uniform(-8, 8), 1.6, r.choice((r.uniform(2.92, 3.02), r.uniform(2.34, 2.46)))), (q * 1.4, q, q * 0.75))
    p.build(None, kit)
    mark = Part("Reifenspuren", "nearline", 0, shadow=False)
    for z0 in (2.60, 2.84):  # Kettenabdruck: kurze Querrippen in lockeren Gruppen
        x = -8.0
        while x < 8:
            for _ in range(r.randint(4, 9)):
                mark.tube([(x, 1.7, z0 - 0.022), (x + 0.022, 1.7, z0 + 0.022)], [0.007, 0.005], 1, (0, 1, 0), 6)
                x += 0.085
            x += r.uniform(0.5, 1.4)
    mark.build(None, kit)
    ridge(kit, "Vordergrund", lambda x: 2.38 + n(x, (0.035, 1.3, 0.0), (0.02, 3.7, 2.0)), 1, "front", "nearline", 0.026)
    grass(kit, "tuft2", 0.6, lambda x, r: r.uniform(2.05, 2.36), 95, 0.20, 9)


if __name__ == "__main__":
    main(base, tower, background, props_kit)
