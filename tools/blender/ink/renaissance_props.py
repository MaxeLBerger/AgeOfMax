"""Renaissance-Kulisse im Tusche-Look: Palazzo mit Kuppel, drei Verteidigungen, toskanisches Huegelland.

blender -b --factory-startup -P tools/blender/ink/renaissance_props.py -- --out DIR --what base|towers|background
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from castle import WHEEL, ring, spoke_wheel, sun_sign  # noqa: E402
from castle_props import banner, joints, poly, tower_foot, tree  # noqa: E402
from inkkit import Inker, Part, V, flat, resample, rng, toon  # noqa: E402
from renaissance import facing, gun, musket, palette  # noqa: E402
from stone_props import bands, grass, log, main, ridge, rocks, root_at, tufts  # noqa: E402


def props_kit(side):
    P = side == "player"
    kit = palette(side, "duelist")
    kit["wall"] = toon("Putzmauer", *(("#a98466", "#e6cba0", "#fbedcb") if P else ("#4b434c", "#857a82", "#bcb0ac")), 0.08, 3)
    kit["wall2"] = toon("Werkstein", *(("#8f7d70", "#cdbda5", "#f1e6cd") if P else ("#3b333b", "#665b64", "#998d90")), 0.08, 4)
    kit["brick"] = toon("Backstein", *(("#7d4032", "#bb6c4b", "#dd9468") if P else ("#33262d", "#59454d", "#856e72")), 0.12, 4)
    kit["joint"] = flat("Fugen", "#a88664" if P else "#4a4049")
    kit["brickjoint"] = flat("Ziegelfugen", "#8a4a38" if P else "#33262d")
    kit["rib"] = flat("Kuppelfugen", "#14585c" if P else "#7a1524")
    kit["grass"] = toon("Gras", "#4a6434", "#7d9845", "#b5bf5e", 0.12, 5)
    kit["rock"] = toon("Fels", "#6f6158", "#a69684", "#d8caae", 0.14, 4)
    kit["dark"], kit["glow"] = flat("Dunkel", "#2a1518"), flat("Fensterlicht", "#ffd766")
    kit["flame"] = flat("Flamme", "#ffb52e")
    return kit


def dome(kit, root, view, x, y, z, r, h, ribs=8, lantern=1.0):
    """Rippenkuppel mit Tambour, goldenen Graten und Laterne."""
    q = lambda a, rr, zz: V((x + math.cos(a) * rr, y + math.sin(a) * rr, zz))
    front = math.atan2(-view.y, -view.x)
    d = Part("Kuppel", "team", 0.028)
    prof = [(math.cos(t) ** 0.92, math.sin(t)) for t in (math.pi / 2 * i / 12 for i in range(13))]
    prof = [(max(0.13, a), b) for a, b in prof]
    d.tube([(x, y, z + h * b) for _, b in prof], [r * a for a, _ in prof], 1, None, 40)
    ob = d.build(root, kit)
    rb = Part("Kuppelrippen", "gold", 0.011)
    for i in range(ribs):
        w = front + 2 * math.pi * (i + 0.5) / ribs
        rb.tube([q(w, r * a * 1.012, z + h * b) for a, b in prof], [0.030 * r ** 0.5] * len(prof), 1, None, 8)
    rb.tube(ring(lambda a: q(a, r * 1.03, z), 36), [0.045 * r ** 0.5] * 37, 1, (0, 0, 1), 10)
    rb.build(root, kit)
    ink = Inker(ob, view, kit, root, "rib")
    for lvl in (0.22, 0.42, 0.62):
        a_ = next(a for a, b in prof if b >= lvl)
        for i in range(ribs):
            w = front + 2 * math.pi * i / ribs
            if math.cos(w - front) < 0.25:
                continue
            ink.stroke([q(w + e, r * a_, z + h * lvl) for e in (-0.18, 0, 0.18)], 0.011)
    ink.done()
    s = r * lantern
    top = z + h * 0.985
    lt = Part("Laterne", "wall2", 0.014)
    lt.tube([(x, y, top + s * k_) for k_ in (0, 0.03, 0.06, 0.30, 0.33, 0.37)], [s * k_ for k_ in (0.20, 0.21, 0.14, 0.14, 0.20, 0.19)], 1, None, 20)
    lt.build(root, kit)
    g = Part("Laternenlicht", "glow", 0, shadow=False)
    for e in (-0.45, 0.45):
        g.ell(q(front + e, s * 0.135, top + s * 0.18), (s * 0.035, s * 0.035, s * 0.085))
    g.build(root, kit)
    tp = Part("Laternenhaube", "gold", 0.013)
    tp.tube([(x, y, top + s * k_) for k_ in (0.36, 0.40, 0.50, 0.60)], [s * 0.20, s * 0.17, s * 0.07, s * 0.02], 1, None, 18)
    tp.ell((x, y, top + s * 0.65), s * 0.070).lock((x, y, top + s * 0.68), (x, y, top + s * 0.68 + min(0.20, 0.36 * s)), 0.024)
    tp.build(root, kit)


def arch_window(kit, root, M, w, h, key="glow", frame_key="wall2", cross=True):
    """Rundbogenfenster in der yz-Ebene von M, Mitte unten im Ursprung."""
    out = [(-w, 0), (w, 0)] + [(math.cos(a) * w, h + math.sin(a) * w) for a in (math.pi * i / 10 for i in range(11))]
    c = h * 0.5
    S = M @ Matrix.Translation(V((0, 0, c)))
    f = Part("Fensterrahmen", frame_key, 0.013)
    f.plate(S, [(y * 1.32, (z - c) * 1.16) for y, z in out], 0.03, 0.02).build(root, kit)
    g = Part("Fenster", key, 0, shadow=False)
    g.plate(S @ Matrix.Translation(V((0.022, 0, 0))), [(y, z - c) for y, z in out], 0.01, 0.008).build(root, kit)
    if cross:
        b = Part("Sprossen", "line", 0, shadow=False)
        b.tube([M @ V((0.038, 0, 0.0)), M @ V((0.038, 0, h + w * 0.98))], [w * 0.09] * 2, 1, None, 6)
        b.tube([M @ V((0.038, -w, h * 0.62)), M @ V((0.038, w, h * 0.62))], [w * 0.09] * 2, 1, None, 6)
        b.build(root, kit)


def column(part, base, h, r):
    x, y, z = base
    part.tube([(x, y, z + h * t) for t in (0, 0.03, 0.05, 0.08, 0.5, 0.90, 0.92, 0.96, 1.0)],
              [r * k for k in (1.45, 1.45, 1.15, 1.0, 1.03, 0.86, 1.15, 1.40, 1.45)], 1, None, 18)


def pavilion(kit, root, view, x, y, r, h, seed):
    """Runder Eckturm mit kleiner Kuppel."""
    q = lambda a, rr, z: V((x + math.cos(a) * rr, y + math.sin(a) * rr, z))
    front = math.atan2(-view.y, -view.x)
    t = Part("Eckturm", "wall", 0.028)
    t.tube([(x, y, h * k) for k in (-0.02, 0.0, 0.12, 0.14, 0.96, 1.0)], [r * k for k in (1.14, 1.14, 1.10, 1.0, 1.0, 1.0)], 1, None, 32)
    ob = t.build(root, kit)
    rr = rng(seed)
    joints(ob, view, kit, root, [q(front + rr.uniform(-0.8, 0.5), r, h * k) for k in (0.24, 0.38, 0.62, 0.84)], r * 0.36, r * 0.20)
    c = Part("Gesimsringe", "wall2", 0.018)
    for k, w in ((0.13, 0.045), (0.56, 0.040), (0.985, 0.065)):
        c.tube(ring(lambda a: q(a, r * 1.05, h * k), 32), [w] * 33, 1, (0, 0, 1), 10)
    c.build(root, kit)
    M = facing((-view.x, -view.y, 0), q(front, r * 1.0, h * 0.63))
    arch_window(kit, root, M, r * 0.19, r * 0.42)
    dome(kit, root, view, x, y, h + 0.04, r * 1.02, r * 1.05, 8, 0.85)


def base(kit):
    root, view = root_at(0)
    G = Matrix.Rotation(math.radians(-72), 4, "Z")   # Front: x = Normale, y = nach rechts
    g = lambda *a: G @ V(a)
    G3 = G.to_3x3()
    on = lambda x, y, z: Matrix.Translation(g(x, y, z)) @ G
    # grosse Kuppel hinten
    back = g(-0.55, 0.0, 0)
    drum = Part("Tambour", "wall", 0.028)
    drum.tube([(back.x, back.y, z) for z in (1.0, 2.02, 2.04)], [0.80, 0.80, 0.78], 1, None, 36)
    drum.build(root, kit)
    cor = Part("Tambourgesims", "wall2", 0.020)
    for z, w in ((2.02, 0.075), (1.66, 0.045)):
        cor.tube(ring(lambda a: V((back.x + math.cos(a) * 0.84, back.y + math.sin(a) * 0.84, z)), 36), [w] * 37, 1, (0, 0, 1), 10)
    cor.build(root, kit)
    front = math.atan2(-view.y, -view.x)
    eye = Part("Rundfenster", "wall2", 0.013)
    glass = Part("Rundfensterlicht", "glow", 0, shadow=False)
    for e in (-0.95, -0.32, 0.32, 0.95):
        n = V((math.cos(front + e), math.sin(front + e), 0))
        c = V((back.x, back.y, 1.84)) + n * 0.80
        M = facing(n, c)
        eye.tube(ring(lambda a: M @ V((0.02, math.cos(a) * 0.095, math.sin(a) * 0.095)), 20), [0.026] * 21, 1, n, 8)
        glass.ell(c, (0.03, 0.088, 0.088), M.to_3x3())
    eye.build(root, kit)
    glass.build(root, kit)
    dome(kit, root, view, back.x, back.y, 2.06, 0.80, 0.92, 8, 0.72)
    # Hauptbau
    wall = Part("Palazzo", "wall", 0.032)
    wall.box(g(0, 0, 0.78), (0.80, 1.95, 1.58), G3)
    wall_ob = wall.build(root, kit)
    joints(wall_ob, view, kit, root, [g(0.40, y, z) for y, z in ((-0.86, 0.62), (-0.66, 0.36), (0.62, 0.40), (0.80, 0.70), (-0.90, 1.16), (0.52, 0.94))], 0.17, 0.10)
    trim = Part("Gesims", "wall2", 0.020)
    trim.box(g(0.03, 0, 0.10), (0.92, 2.04, 0.20), G3)
    trim.box(g(0.03, 0, 1.52), (0.96, 2.06, 0.13), G3)
    trim.box(g(0.02, 0, 1.03), (0.86, 1.98, 0.055), G3)
    trim.build(root, kit)
    # Balustrade
    bal = Part("Balustrade", "wall2", 0.014)
    for i in range(13):
        y = -0.90 + i * 0.15
        if abs(y) < 0.52:
            continue
        o = g(0.40, y, 1.58)
        bal.tube([o + V((0, 0, z)) for z in (0, 0.05, 0.10, 0.17, 0.20)], [0.030, 0.048, 0.044, 0.024, 0.034], 1, None, 12)
    for s in (-1, 1):
        bal.box(g(0.40, s * 0.74, 1.81), (0.13, 0.50, 0.055), G3)
        bal.box(g(0.40, s * 0.97, 1.72), (0.16, 0.13, 0.28), G3)
        bal.ell(g(0.40, s * 0.97, 1.92), 0.085)
    bal.build(root, kit)
    # Giebel mit Sonnenuhr
    ped = Part("Giebel", "wall", 0.022)
    ped.plate(on(0.52, 0, 1.76), [(0.62, -0.16), (0.0, 0.36), (-0.62, -0.16)], 0.20, 0.012)
    ped.build(root, kit)
    pr = Part("Giebelgesims", "wall2", 0.017)
    pr.tube([g(0.50, -0.68, 1.60), g(0.50, 0.68, 1.60)], [0.052] * 2, 1, None, 8)
    for s in (-1, 1):
        pr.tube([g(0.50, s * 0.68, 1.61), g(0.50, 0, 2.17)], [0.050] * 2, 1, None, 8)
    pr.build(root, kit)
    face = Part("Sonnenuhr", "team", 0.014)
    face.tube([g(0.52, 0, 1.79), g(0.555, 0, 1.79)], [0.155, 0.150], 1, (0, 0, 1), 28)
    face.build(root, kit)
    sun_sign(lambda part: part.build(root, kit), on(0.575, 0, 1.79), 0.125)
    # Saeulenportal
    cols = Part("Saeulen", "wall2", 0.017)
    for y in (-0.56, -0.40, 0.40, 0.56):
        o = g(0.52, y, 0.10)
        column(cols, o, 1.36, 0.058)
    cols.build(root, kit)
    arch = Part("Portalbogen", "wall2", 0.018)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        arch.box(g(0.41, math.cos(a) * 0.315, 0.88 + math.sin(a) * 0.315), (0.10, 0.11, 0.125), G3 @ Matrix.Rotation(a, 3, "X"))
    for y in (-0.315, 0.315):
        arch.box(g(0.41, y, 0.52), (0.10, 0.10, 0.74), G3)
    arch.build(root, kit)
    door = Part("Portal", "wood", 0.014)
    out = [(-0.26, 0), (0.26, 0)] + [(math.cos(a) * 0.26, 0.78 + math.sin(a) * 0.26) for a in (math.pi * i / 10 for i in range(11))]
    door.plate(on(0.415, 0, 0.60), [(y, z - 0.50) for y, z in out], 0.04, 0.006).build(root, kit)
    dl = Part("Portalfugen", "line", 0, shadow=False)
    dl.tube([g(0.432, 0, 0.12), g(0.432, 0, 1.12)], [0.009] * 2, 1, None, 6)
    dl.build(root, kit)
    st = Part("Portalbeschlag", "gold", 0.009)
    for y in (-0.17, -0.08, 0.08, 0.17):
        for z in (0.28, 0.48, 0.68, 0.88):
            st.ell(g(0.432, y, z), 0.021)
    for y in (-0.045, 0.045):
        st.tube(ring(lambda a: g(0.45, y * 1.0 + math.cos(a) * 0.026, 0.58 + math.sin(a) * 0.034), 16), [0.009] * 17, 1, None, 6)
    st.build(root, kit)
    for y in (-0.80, 0.80):
        arch_window(kit, root, on(0.405, y, 1.12), 0.075, 0.17)
    # Seitenfluegel mit kleinen Kuppeln
    a, b = g(0.04, -1.24, 0), g(0.04, 1.24, 0)
    pavilion(kit, root, view, a.x, a.y, 0.43, 1.74, 2)
    pavilion(kit, root, view, b.x, b.y, 0.40, 1.52, 3)
    for y, z in ((-1.20, 0.94), (1.24, 0.82)):
        banner(kit, root, on(0.53, y, z), 0.15, 0.52)
    # Freitreppe und Kanonen am Tor
    sr = Part("Freitreppe", "wall2", 0.018)
    sr.box(g(0.62, 0, 0.075), (0.36, 1.18, 0.075), G3)
    sr.box(g(0.70, 0, 0.025), (0.52, 1.34, 0.065), G3)
    sr.build(root, kit)
    for y in (-0.98, 0.98):  # Zypressen im Kuebel
        o = g(0.92, y, 0)
        pot = Part("Kuebel", "brick", 0.015)
        pot.tube([o + V((0, 0, z)) for z in (0, 0.02, 0.15, 0.17, 0.20)], [0.09, 0.10, 0.13, 0.15, 0.145], 1, None, 18).build(root, kit)
        cy = Part("Zypresse", "grass", 0.018, remesh=0.018, smooth=2)
        for t, w in ((0.30, 0.115), (0.44, 0.130), (0.60, 0.115), (0.76, 0.085), (0.90, 0.05)):
            cy.ell(o + V((0, 0, t)), (w, w, 0.11))
            for i in range(5):
                w_ = i * 1.257 + t * 9
                cy.ell(o + V((math.cos(w_) * w * 0.8, math.sin(w_) * w * 0.8, t + 0.03)), w * 0.38)
        cy.build(root, kit)
    # Fahne auf dem linken Turm, weht zur Bildmitte
    pole = Part("Fahnenstange", "wood", 0.016)
    x, y, z = -1.78, -0.05, 2.38
    log(pole, (x, y, 0.0), (x, y, z + 0.98), 0.036, 3)
    pole.build(root, kit)
    fl = Part("Banner", "team", 0.024)
    fl.tube(*resample([(x, y - 0.03, z + 0.76), (x + 0.22, y - 0.07, z + 0.73), (x + 0.44, y - 0.02, z + 0.77), (x + 0.66, y - 0.06, z + 0.72)], [0.19, 0.19, 0.175, 0.16], 6), 0.13, (0, 1, 0), 24)
    fl.build(root, kit)
    sun_sign(lambda part: part.build(root, kit), facing((0, -1, 0), (x + 0.31, y - 0.10, z + 0.75)), 0.115, "eye")
    rk = Part("Findlinge", "rock", 0.022, remesh=0.026, smooth=4)
    rocks(rk, ((-1.82, -0.30, 0.17, 0.75), (1.76, -0.10, 0.18, 0.8), (1.60, -0.42, 0.11, 0.7)))
    rk.build(root, kit)
    tufts(root, kit, ((-1.92, -0.42), (-1.30, -0.72), (-0.98, -0.95), (1.28, -0.70), (1.86, -0.20)))


def bricks(ob, view, kit, root, spots, w=0.10, h=0.05):
    """Angedeutete Ziegelgruppen."""
    ink = Inker(ob, view, kit, root, "brickjoint")
    right = V((view.y, -view.x, 0)).normalized()
    for c in spots:
        c = V(c)
        for j in range(3):
            o = c - V((0, 0, h * j)) + right * w * 0.5 * (j % 2)
            ink.stroke([o, o + right * w * 0.9, o + right * w * 1.8], 0.008)
            ink.stroke([o + right * w * 0.9, o + right * w * 0.9 - V((0, 0, h * 0.5)), o + right * w * 0.9 - V((0, 0, h))], 0.007)
    ink.done()


def tower(kit, which):
    root, view = root_at(28)
    done = lambda part: part.build(root, kit)
    front = math.atan2(-view.y, -view.x)
    n = V((-view.x, -view.y, 0)).normalized()
    if which == 1:  # Belagerungskanone auf der Schanze, zwischen Schanzkoerben
        tower_foot(root, kit, 0.70)
        bast = Part("Schanze", "brick", 0.026)
        bast.tube([(0, 0, z) for z in (0.0, 0.02, 0.40, 0.42)], [0.80, 0.78, 0.68, 0.64], 0.80, (0, 1, 0), 36)
        ob = done(bast)
        q = lambda a, z, r=0.70: V((math.cos(a) * r, math.sin(a) * r * 0.8, z))
        bricks(ob, view, kit, root, [q(front - 0.75, 0.32), q(front - 0.1, 0.22), q(front + 0.45, 0.34)])
        cop = Part("Schanzenkranz", "wall2", 0.018)
        cop.tube(ring(lambda a: q(a, 0.42), 36), [0.055] * 37, 1, (0, 0, 1), 10)
        done(cop)
        T = Matrix.Translation(V((0.02, 0, 0.0))) @ Matrix.Diagonal((1.18, 1.18, 1.18, 1))
        ax = 0.44 / 1.18 + WHEEL * 0.74
        R = 0.74
        W = lambda y: T @ Matrix.Translation(V((0.05, y, ax))) @ Matrix.Diagonal((R, R, R, 1))
        spoke_wheel(done, W(0.25), 0.2)
        fr = Part("Lafette", "team", 0.021)
        for s in (-1, 1):
            Q = T @ Matrix.Translation(V((0.02, s * 0.13, ax))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
            out = [(0.30, 0.06), (0.32, 0.22), (0.20, 0.30), (-0.04, 0.27), (-0.26, 0.16), (-0.52, -0.08), (-0.56, -0.20), (-0.40, -0.22), (0.0, -0.05)]
            fr.plate(Q @ Matrix.Translation(V((0, -0.05, 0.06))), [(x + 0.05, z - 0.06) for x, z in out], 0.05, 0.012)
        done(fr)
        gun(done, T @ Matrix.Translation(V((0.08, 0, ax + 0.33))) @ Matrix.Rotation(math.radians(-13), 4, "Y") @ Matrix.Diagonal((0.95, 1.05, 1.05, 1)))
        spoke_wheel(done, W(-0.25), 0.2)
        balls = Part("Kugeln", "steel", 0.014)
        for x, z in ((-0.50, 0.50), (-0.36, 0.50), (-0.43, 0.61)):
            balls.ell((x, -0.40, z), 0.078)
        done(balls)
    elif which == 2:  # Musketenturm: Ziegelschaft, Loggia mit Laeufen, Kuppel
        tower_foot(root, kit, 0.52)
        q = lambda a, r, z: V((math.cos(a) * r, math.sin(a) * r, z))
        sh = Part("Turmschaft", "brick", 0.026)
        sh.tube([(0, 0, z) for z in (0, 0.02, 0.16, 0.18, 1.10, 1.12)], [0.47, 0.46, 0.42, 0.385, 0.36, 0.36], 1, None, 32)
        ob = done(sh)
        bricks(ob, view, kit, root, [q(front - 0.75, 0.37, 0.95), q(front - 0.55, 0.37, 0.42), q(front + 0.45, 0.37, 0.90), q(front + 0.30, 0.37, 0.34)], 0.085, 0.05)
        qn = Part("Eckquader", "wall2", 0.013)
        for i, z in enumerate((0.26, 0.40, 0.54, 0.68, 0.82, 0.96)):
            for e in (-1.10, 1.10):
                qn.box(q(front + e, 0.375, z), (0.05, 0.15 if i % 2 else 0.10, 0.105), Matrix.Rotation(front + e, 3, "Z"))
        done(qn)
        arch_window(kit, root, facing(n, n * 0.365 + V((0, 0, 0.50))), 0.070, 0.20)
        cor = Part("Auskragung", "wall2", 0.017)
        cor.tube([(0, 0, z) for z in (1.08, 1.14, 1.20, 1.25, 1.27)], [0.37, 0.41, 0.50, 0.53, 0.50], 1, None, 32)
        cor.tube(ring(lambda a: q(a, 0.52, 1.44), 32), [0.036] * 33, 1, (0, 0, 1), 10)
        cor.tube(ring(lambda a: q(a, 0.50, 1.80), 32), [0.050] * 33, 1, (0, 0, 1), 10)
        for i in range(8):
            a = front + math.pi / 4 * (i + 0.5)
            column(cor, q(a, 0.47, 1.26), 0.54, 0.036)
        done(cor)
        par = Part("Bruestung", "team", 0.014)
        par.tube([(0, 0, 1.27), (0, 0, 1.43)], [0.495, 0.495], 1, None, 32)
        done(par)
        core = Part("Loggiadunkel", "dark", 0, shadow=False)
        core.tube([(0, 0, 1.40), (0, 0, 1.80)], [0.38, 0.38], 1, None, 24)
        done(core)

        class Holder:  # musket() erwartet nur ein done()
            pass
        hu = Holder()
        hu.done = done
        for y, z in ((-0.30, 1.53), (0.0, 1.57), (0.27, 1.53)):
            musket(hu, V((0.06, y, z)), (1, 0, 0.03))
        dome(kit, root, view, 0, 0, 1.83, 0.51, 0.36, 8, 0.50)
    else:  # Sternschanze mit geboeschter Spitze, zwei Rohren und Wachtuermchen
        tower_foot(root, kit, 0.78)
        plan = lambda k: [V((-0.62 * k, -0.52 * k, 0)), V((0.30 * k, -0.62 * k, 0)), V((0.98 * k, 0.0, 0)), V((0.30 * k, 0.62 * k, 0)), V((-0.62 * k, 0.52 * k, 0))]

        def prism(part, k0, k1, z0, z1):
            bm = part.bm
            lo = [bm.verts.new(p + V((0, 0, z0))) for p in plan(k0)]
            hi = [bm.verts.new(p + V((0, 0, z1))) for p in plan(k1)]
            for i in range(5):
                j = (i + 1) % 5
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            bm.faces.new(lo[::-1])
            bm.faces.new(hi)
            return part
        w = prism(Part("Bastion", "brick", 0.030), 1.0, 0.84, 0.0, 1.00)
        ob = done(w)
        P0, P1 = plan(0.92), plan(0.92)
        at = lambda i, j, t, z: P0[i].lerp(P1[j], t) * (1 + 0.087 * (0.5 - z)) + V((0, 0, z))
        bricks(ob, view, kit, root, [at(0, 1, 0.12, 0.80), at(0, 1, 0.55, 0.36), at(1, 2, 0.12, 0.84), at(1, 2, 0.45, 0.34)], 0.095, 0.055)
        ed = Part("Kordon", "wall2", 0.017)
        prism(ed, 0.90, 0.90, 0.96, 1.05)
        for i in (0, 1, 2):
            a, b = plan(1.0)[i], plan(0.84)[i] + V((0, 0, 1.0))
            for j in range(5):
                c = a.lerp(b, (j + 0.5) / 5)
                ed.box(c, (0.13 if j % 2 else 0.19, 0.13 if j % 2 else 0.19, 0.17))
        done(ed)
        bw = Part("Brustwehr", "brick", 0.020)
        K = plan(0.84)
        for i, j in ((0, 1), (1, 2), (2, 3)):
            d = (K[j] - K[i])
            rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
            for t in (0.17, 0.83):
                bw.box(K[i].lerp(K[j], t) + V((0, 0, 1.17)), (d.length * 0.30, 0.16, 0.25), rot)
        done(bw)
        cp = Part("Brustwehrdecke", "wall2", 0.013)
        for i, j in ((0, 1), (1, 2), (2, 3)):
            d = (K[j] - K[i])
            rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
            for t in (0.17, 0.83):
                cp.box(K[i].lerp(K[j], t) + V((0, 0, 1.315)), (d.length * 0.33, 0.20, 0.050), rot)
        done(cp)
        for (i, j), yaw in (((1, 2), -14), ((0, 1), -52)):
            c = K[i].lerp(K[j], 0.5)
            R = Matrix.Rotation(math.radians(yaw), 4, "Z")
            gun(done, Matrix.Translation(c + V((0, 0, 1.17)) - R @ V((0.14, 0, 0))) @ R @ Matrix.Diagonal((0.72, 0.72, 0.72, 1)))
        d = (P0[1] - P0[0]).normalized()
        nn = V((d.y, -d.x, 0.10))
        banner(kit, root, facing(nn, at(0, 1, 0.62, 0.86) + V((d.y, -d.x, 0)) * 0.045), 0.15, 0.46)
        # Wachtuermchen hinten
        x, y = -0.36, 0.22
        tt = Part("Wachturm", "wall", 0.022)
        tt.tube([(x, y, z) for z in (0.95, 1.62, 1.64)], [0.215, 0.215, 0.20], 1, None, 24)
        done(tt)
        cr = Part("Wachturmgesims", "wall2", 0.014)
        cr.tube(ring(lambda a: V((x + math.cos(a) * 0.23, y + math.sin(a) * 0.23, 1.63)), 24), [0.036] * 25, 1, (0, 0, 1), 10)
        done(cr)
        arch_window(kit, root, facing(n, V((x, y, 1.36)) + n * 0.212), 0.048, 0.10)
        dome(kit, root, view, x, y, 1.65, 0.235, 0.24, 6, 0.9)
        fp = Part("Fahnenstock", "wood", 0.012)
        log(fp, (0.10, 0.28, 1.0), (0.10, 0.28, 2.02), 0.024, 1)
        done(fp)
        f = Part("Wimpel", "team", 0.018)
        f.lock((0.11, 0.27, 1.92), (0.58, 0.25, 1.85), 0.115, (0, 0, 0.03), 0.18, (0, 1, 0), 0.12)
        done(f)


# ============================================================ Schlachtfeld
def cypress(kit, x, z, y, s, seed, key="cypress"):
    r = rng(seed)
    t = Part("Zypressenstamm", "trunk", 0.014 * s ** 0.5)
    t.tube([(x, y, z - 0.05), (x, y, z + 0.4 * s)], [0.06 * s, 0.05 * s], 1, (0, 1, 0), 8).build(None, kit)
    c = Part("Zypresse", key, 0.020 * s ** 0.5, remesh=0.034 * s, smooth=2)
    n = 9
    for i in range(n):
        t_ = i / (n - 1)
        w = 0.26 * s * (math.sin(math.pi * (0.16 + 0.80 * t_)) ** 0.8)
        zz = z + (0.38 + 2.0 * t_) * s
        c.ell((x + 0.02 * s * math.sin(i * 2.2 + seed), y, zz), (w, 0.16 * s, 0.22 * s))
        for g_ in (-1, 1):
            c.ell((x + g_ * w * 0.85, y - 0.05 * s, zz + r.uniform(-0.02, 0.10) * s), (0.075 * s, 0.07 * s, 0.11 * s))
    c.build(None, kit)


def villa(kit, x, z, y, s):
    q = lambda *pts: [(x + a * s, z + b * s) for a, b in pts]
    poly(kit, "plaster", q((0.30, 0), (0.66, 0), (0.66, 1.18), (0.30, 1.18)), y + 0.02, "nearline", 0.014 * s ** 0.5)
    poly(kit, "tile", q((0.22, 1.16), (0.74, 1.16), (0.48, 1.42)), y, "nearline", 0.015 * s ** 0.5)
    poly(kit, "shutter", q((0.42, 0.86), (0.54, 0.86), (0.54, 1.04), (0.42, 1.04)), y - 0.01, "nearline", 0.009)
    poly(kit, "plaster2", q((-0.72, 0), (0.42, 0), (0.42, 0.62), (-0.72, 0.62)), y - 0.02, "nearline", 0.016 * s ** 0.5)
    poly(kit, "tile", q((-0.82, 0.58), (0.52, 0.58), (0.38, 0.84), (-0.68, 0.84)), y - 0.04, "nearline", 0.018 * s ** 0.5)
    for a in (-0.56, -0.28, 0.0, 0.24):
        poly(kit, "shutter", q((a, 0.34), (a + 0.10, 0.34), (a + 0.10, 0.50), (a, 0.50)), y - 0.05, "nearline", 0.009)
    for a in (-0.58, -0.30, -0.02):
        arc = [(a + 0.09 + math.cos(w) * 0.09, 0.14 + math.sin(w) * 0.09) for w in (math.pi * i / 6 for i in range(7))]
        poly(kit, "archdark", q((a, 0.0), (a + 0.18, 0.0), *arc), y - 0.05)


def background():
    kit = {
        "ink": flat("Tusche fern", "#4f3f38", ink=True), "line": flat("Linie", "#7a6248"),
        "farline": flat("Linie fern", "#a48f9a"), "midline": flat("Linie mittel", "#8f8250"), "nearline": flat("Linie nah", "#6b4a38"),
        "sky": bands("Himmel", ["#fde2b0", "#fcd9a6", "#f9d3a8", "#f1d2b6", "#dfd3c6", "#c6d0d2", "#aecbd8", "#9ac3d8"], 4.7, 8.6, 0.16, 0.22),
        "sunny": flat("Sonne", "#fff3cc"), "halo": flat("Sonnenhof", "#fdeabc"),
        "cloud": flat("Wolke", "#fff4e0"), "cloud2": flat("Wolkenschatten", "#f0cfb4"),
        "far": bands("Gebirge", ["#dcc3bb", "#cdb5b9", "#bcaab8", "#ab9fb5"], 4.7, 6.6, 0.3, 0.8),
        "far2": bands("Vorberge", ["#dccb9c", "#cfc095", "#bfb592", "#b0ab92"], 4.5, 5.9, 0.25, 0.7),
        "city": bands("Stadt", ["#e3c49c", "#efd5ab", "#f7e4c0"], 4.7, 6.2, 0.2, 1.4), "citydark": flat("Stadtfenster", "#a98a72"),
        "cityroof": bands("Stadtdaecher", ["#cf8a68", "#d99a75", "#e3ab86"], 4.8, 6.2, 0.2, 2), "citydome": bands("Stadtkuppel", ["#c9714f", "#d98660", "#e69d75"], 5.6, 6.7, 0.2, 1.5),
        "water": bands("Fluss", ["#86b6bd", "#9cc6c6", "#b9d8cf", "#dfe6cf"], 3.9, 4.75, 0.12, 0.5), "glint": flat("Glitzern", "#fdf3d2"),
        "stone": bands("Bruecke", ["#c9a884", "#dcbf98", "#ebd4ac"], 4.1, 4.9, 0.2, 2),
        "mid": bands("Huegel", ["#c9c274", "#bdb96a", "#b0b063", "#a3a65e"], 3.8, 5.4, 0.25, 0.5),
        "vine": flat("Rebzeilen", "#7f9148"), "wheat": bands("Weizen", ["#e2bd62", "#eccb74", "#d9b058"], 3.9, 5.2, 0.3, 1.5),
        "near": bands("Wiese", ["#b0b256", "#bebd60", "#ccc96d", "#dad47e"], 2.9, 4.5, 0.22, 0.5),
        "path": bands("Pfad", ["#cda173", "#dcb585", "#e9c897", "#f2d6a8"], 2.25, 3.1, 0.12, 0.6),
        "front": bands("Vordergrund", ["#4d5a2c", "#5b6934", "#6b793c", "#7f8b47"], 1.0, 2.5, 0.2, 0.7),
        "trunk": toon("Stamm", "#5f4232", "#8c6446", "#b68b60", 0.12, 4), "leaf": toon("Laub", "#5a7040", "#8a9c4e", "#c3c26c", 0.16, 2.2),
        "olive": toon("Olivenlaub", "#647053", "#96a077", "#ccd0a2", 0.16, 2.4), "cypress": toon("Zypresse", "#2f4f3c", "#4d7148", "#7f9a56", 0.14, 3),
        "cypressfar": toon("Zypresse fern", "#6d8264", "#839470", "#a3ad80", 0.12, 3),
        "plaster": bands("Putz", ["#ecca98", "#f5dcae", "#fcebc8"], 4.0, 5.4, 0.2, 2), "plaster2": bands("Putz warm", ["#e6b582", "#f0c795", "#f8daae"], 4.0, 5.2, 0.2, 2),
        "tile": bands("Ziegel", ["#b55f3f", "#c87148", "#da885a"], 4.2, 5.8, 0.2, 2.4), "shutter": flat("Laden", "#6d8b7c"), "archdark": flat("Arkade", "#8a5d45"),
        "rock": toon("Fels", "#857260", "#b59f82", "#e0cda6", 0.16, 2), "wall": toon("Feldmauer", "#927a63", "#c6aa84", "#ecd6aa", 0.14, 3),
        "pot": toon("Terrakotta", "#8f4a32", "#c97249", "#eb9d6c", 0.12, 4), "bush": toon("Busch", "#55683a", "#84934a", "#bdbb64", 0.16, 3),
        "poppy": flat("Mohn", "#e0503a"), "lav": flat("Lavendel", "#8f7bb0"), "tuft": flat("Gras", "#8e9546"), "tuft2": flat("Gras vorn", "#3d4a24"),
        "pebble": toon("Kiesel", "#957a60", "#c9ab86", "#eddab2", 0.1, 4),
    }
    n = lambda x, *w: sum(a * math.sin(x * f + p) for a, f, p in w)
    ridge(kit, "Himmel", lambda x: 9.2, 9, "sky", n=2)
    for key, y, r_ in (("halo", 8.6, 0.80), ("sunny", 8.5, 0.52)):
        Part("Sonne", key, 0, shadow=False).ell((-3.55, y, 6.95), (r_, 0.01, r_)).build(None, kit)
    for x, z, s, seed in ((-6.6, 7.65, 0.9, 1), (-1.1, 7.85, 0.85, 2), (2.6, 7.25, 0.95, 3), (6.4, 7.75, 0.95, 4), (-5.2, 6.55, 0.55, 5)):
        r = rng(seed)
        puffs = [(r.uniform(-1.1, 1.1) * s, r.uniform(0, 0.20) * s, r.uniform(0.18, 0.34) * s) for _ in range(10)]
        for key, y, dz in (("cloud2", 7.8, -0.08), ("cloud", 7.7, 0)):
            c = Part("Wolke", key, 0, shadow=False)
            c.ell((x, y, z + dz * s), (1.55 * s, 0.01, 0.11 * s))
            for dx, dy, q in puffs:
                c.ell((x + dx, y, z + dy + dz * s), (q * 1.4, 0.01, q))
            c.build(None, kit)
    peaks = ((-6.8, 1.1, 2.4), (-3.4, 0.8, 2.2), (1.2, 0.9, 2.4), (4.4, 1.4, 2.3), (7.6, 1.1, 2.0))
    ridge(kit, "Gebirge", lambda x: 4.95 + max(h * math.exp(-((x - c) / w * 1.7) ** 2) for c, h, w in peaks) + 0.05 * math.sin(x * 4.4) + 0.02 * math.sin(x * 13), 7, "far", "farline", 0.022)
    ridge(kit, "Vorberge", lambda x: 4.95 + n(x, (0.24, 0.7, 2.2), (0.10, 1.8, 0.4), (0.015, 8, 0)), 6, "far2", "farline", 0.020)
    # Stadt mit grosser Kuppel am Fluss
    cx, cz = 0.9, 4.70
    r = rng(23)
    for row, (y, k, z0) in enumerate(((5.9, 11, 0.24), (5.7, 12, 0.06))):
        for i in range(k):
            x = cx - 2.35 + 4.7 * (i + 0.5 * row) / k
            w, h = r.uniform(0.17, 0.26), r.uniform(0.30, 0.58) * (1.1 - 0.12 * abs(x - cx))
            z = cz + z0
            poly(kit, "city", [(x - w, z - 0.4), (x + w, z - 0.4), (x + w, z + h), (x - w, z + h)], y, "farline", 0.012)
            poly(kit, "cityroof", [(x - w * 1.15, z + h - 0.01), (x + w * 1.15, z + h - 0.01), (x + w * 0.7, z + h + 0.12), (x - w * 0.7, z + h + 0.12)], y - 0.02, "farline", 0.012)
            for a in (-0.5, 0.35):
                poly(kit, "citydark", [(x + w * a - 0.02, z + h * 0.5), (x + w * a + 0.03, z + h * 0.5), (x + w * a + 0.03, z + h * 0.5 + 0.09), (x + w * a - 0.02, z + h * 0.5 + 0.09)], y - 0.03)
        if row == 0:
            # Dom: Langhaus, Tambour, Kuppel, Glockenturm
            poly(kit, "city", [(cx - 0.62, cz), (cx + 0.95, cz), (cx + 0.95, cz + 0.88), (cx - 0.62, cz + 0.88)], 5.85, "farline", 0.013)
            poly(kit, "cityroof", [(cx - 0.68, cz + 0.86), (cx + 1.02, cz + 0.86), (cx + 0.90, cz + 1.04), (cx - 0.56, cz + 1.04)], 5.84, "farline", 0.012)
            poly(kit, "city", [(cx - 0.44, cz + 0.8), (cx + 0.44, cz + 0.8), (cx + 0.44, cz + 1.22), (cx - 0.44, cz + 1.22)], 5.82, "farline", 0.013)
            arc = [(cx + math.cos(w) * 0.48, cz + 1.20 + math.sin(w) ** 0.9 * 0.60) for w in (math.pi * i / 18 for i in range(1, 18))]
            poly(kit, "citydome", [(cx + 0.48, cz + 1.20), *arc, (cx - 0.48, cz + 1.20)], 5.80, "farline", 0.015)
            rib = Part("Kuppelrippen fern", "city", 0, shadow=False)
            for k_ in (-0.62, -0.22, 0.22, 0.62):
                rib.tube([(cx + 0.48 * k_ * math.cos(w), 5.78, cz + 1.20 + math.sin(w) * 0.59) for w in (math.pi / 2 * i / 8 for i in range(9))], [0.016] * 9, 1, (0, 1, 0), 6)
            rib.build(None, kit)
            poly(kit, "city", [(cx - 0.08, cz + 1.78), (cx + 0.08, cz + 1.78), (cx + 0.08, cz + 1.96), (cx - 0.08, cz + 1.96)], 5.78, "farline", 0.011)
            poly(kit, "citydome", [(cx - 0.10, cz + 1.95), (cx + 0.10, cz + 1.95), (cx, cz + 2.16)], 5.77, "farline", 0.010)
            for x, w, h in ((cx + 1.30, 0.13, 1.62), (cx - 1.30, 0.11, 1.28)):
                poly(kit, "city", [(x - w, cz), (x + w, cz), (x + w, cz + h), (x - w, cz + h)], 5.83, "farline", 0.013)
                poly(kit, "cityroof", [(x - w * 1.3, cz + h), (x + w * 1.3, cz + h), (x, cz + h + 0.26)], 5.82, "farline", 0.012)
                for zz in (0.55, 0.78):
                    poly(kit, "citydark", [(x - 0.035, cz + h * zz), (x + 0.035, cz + h * zz), (x + 0.035, cz + h * zz + 0.13), (x - 0.035, cz + h * zz + 0.13)], 5.81)
    # Fluss mit Bogenbruecke
    ridge(kit, "Fluss", lambda x: 4.72 + n(x, (0.015, 2.0, 0.3)), 5.5, "water", "farline", 0.014)
    gl, r = Part("Glitzern", "glint", 0, shadow=False), rng(3)
    for _ in range(46):
        x, z, l = r.uniform(-3.4, 5.4), r.uniform(4.12, 4.66), r.uniform(0.12, 0.50)
        gl.tube([(x, 5.45, z), (x + l / 2, 5.45, z), (x + l, 5.45, z)], [0.002, 0.010, 0.002], 1, (0, 1, 0), 6)
    gl.build(None, kit)
    top = lambda x: 4.66 + 0.24 * math.cos((x - 0.6) / 2.1 * math.pi / 2)
    x0, x1 = -1.45, 2.65
    pts = [(x0 + (x1 - x0) * i / 30, top(x0 + (x1 - x0) * i / 30)) for i in range(31)]
    poly(kit, "stone", [(x0, 4.05), (x1, 4.05)] + pts[::-1], 5.2, "nearline", 0.014)
    for c, w in ((-0.62, 0.36), (0.60, 0.46), (1.82, 0.36)):
        arc = [(c + math.cos(a) * w, 4.20 + math.sin(a) * w * 0.86) for a in (math.pi * i / 12 for i in range(13))]
        poly(kit, "water", [(c - w, 4.0), (c + w, 4.0), *arc], 5.15, "nearline", 0.012)
    hill = lambda x: 4.16 + n(x, (0.10, 0.9, 2.6), (0.05, 1.9, 0.8), (0.010, 9, 0)) + 0.72 * (1 / (1 + math.exp((x + 3.1) * 2.4)) + 1 / (1 + math.exp((4.6 - x) * 2.4)))
    ridge(kit, "Huegel", hill, 5, "mid", "midline", 0.024)
    # Weizenfeld und Rebhang
    poly(kit, "wheat", [(-7.9, hill(-7.9) - 0.62), (-6.2, hill(-6.2) - 0.60), (-5.9, hill(-5.9) - 0.12), (-7.6, hill(-7.6) - 0.12)], 4.95, "midline", 0.014)
    vines = Part("Rebzeilen", "vine", 0, shadow=False)
    for i in range(7):
        a, b = 5.55 + i * 0.36, 5.35 + i * 0.36
        for j in range(9):
            t = j / 8
            x = a + (b - a) * t
            vines.ell((x, 4.9, hill(x) - 0.12 - 0.62 * t), (0.075 + 0.03 * t, 0.02, 0.045 + 0.015 * t))
    vines.build(None, kit)
    villa(kit, -3.85, hill(-3.85) - 0.10, 4.6, 0.86)
    for i, (x, s) in enumerate(((-5.62, 0.50), (-2.78, 0.46), (-2.44, 0.38), (-6.9, 0.34), (4.12, 0.40), (4.42, 0.48), (5.86, 0.44), (7.5, 0.36))):
        cypress(kit, x, hill(x) - 0.12, 4.5, s, i, "cypressfar" if s < 0.42 else "cypress")
    near = lambda x: 3.84 + n(x, (0.12, 0.8, 0.9), (0.05, 2.1, 1.3), (0.012, 11, 0)) + 0.25 * (abs(x) / 8) ** 2
    ridge(kit, "Wiese", near, 4, "near", "midline", 0.026)
    # Feldmauer mit Terrakotta-Toepfen
    for x0_, k in ((-2.9, 9), (2.3, 8)):
        w, r = Part("Feldmauer", "wall", 0.018, remesh=0.024, smooth=3), rng(int(x0_ * 10) + 60)
        for i in range(k):
            for row in range(2):
                w.ell((x0_ + i * 0.25 + 0.12 * row, 3.2, 3.46 + row * 0.15 + r.uniform(-0.01, 0.01)), (0.145, 0.12, 0.095))
        w.build(None, kit)
        for x in (x0_ + 0.30, x0_ + (k - 1) * 0.25 - 0.15):
            p = Part("Topf", "pot", 0.014)
            p.tube([(x, 3.1, 3.66 + z) for z in (0, 0.02, 0.15, 0.17, 0.21)], [0.075, 0.085, 0.115, 0.135, 0.130], 1, (0, 1, 0), 16).build(None, kit)
            b, r2 = Part("Topfbusch", "bush", 0.015, remesh=0.022, smooth=2), rng(int(x * 100) + 900)
            for _ in range(7):
                b.ell((x + r2.uniform(-0.10, 0.10), 3.1, 3.96 + r2.uniform(-0.05, 0.10)), 0.095)
            b.build(None, kit)
    for i, (x, s) in enumerate(((-6.95, 1.28), (-6.25, 1.02), (6.35, 1.08), (7.05, 1.32), (-7.75, 0.92), (7.85, 0.9))):
        cypress(kit, x, 3.62, 2.8 - 0.1 * (i % 2), s, i + 20)
    for x, z, s, sd in ((-5.1, 3.68, 0.70, 31), (4.95, 3.70, 0.66, 32)):
        tree(kit, x, z, 3.1, s, sd, ("trunk", "olive"))
    st = Part("Felsen", "rock", 0.024, remesh=0.032, smooth=4)
    for x, z, w, h in ((-3.75, 3.52, 0.28, 0.19), (0.1, 3.44, 0.20, 0.13), (5.75, 3.52, 0.34, 0.22)):
        st.ell((x, 3.0, z), (w, 0.3, h))
    st.build(None, kit)
    b, r = Part("Buesche", "bush", 0.020, remesh=0.032, smooth=3), rng(31)
    for x in (-6.5, -4.3, 1.2, 4.3, 6.7):
        for _ in range(6):
            q = r.uniform(0.11, 0.18)
            b.ell((x + r.uniform(-0.34, 0.34), 2.4, 3.44 + r.uniform(0, 0.09)), (q * 1.2, q, q))
    b.build(None, kit)
    grass(kit, "tuft", 2.2, lambda x, r: r.uniform(3.10, 3.36), 70, 0.13, 5)
    fl, r = Part("Mohn", "poppy", 0, shadow=False), rng(3)
    eye = Part("Mohnmitte", "archdark", 0, shadow=False)
    for _ in range(46):
        x, z = r.uniform(-8, 8), r.choice((r.uniform(3.16, 3.42), r.uniform(3.16, 3.42), r.uniform(2.12, 2.34)))
        y = 2.1 if z > 3 else 0.5
        for i in range(4):
            a = i * 1.571 + 0.4
            fl.ell((x + math.cos(a) * 0.028, y, z + math.sin(a) * 0.024), (0.032, 0.01, 0.028))
        eye.ell((x, y - 0.03, z), (0.013, 0.01, 0.013))
    fl.build(None, kit)
    eye.build(None, kit)
    lv, r = Part("Lavendel", "lav", 0, shadow=False), rng(12)
    for c in (-5.6, -1.6, 3.0, 5.9):
        for _ in range(16):
            x, z = c + r.uniform(-0.45, 0.45), 3.30 + r.uniform(-0.05, 0.05)
            lv.lock((x, 2.15, z), (x + r.uniform(-0.05, 0.05), 2.15, z + r.uniform(0.18, 0.28)), 0.022, (0, 0, 0), 0.6, (0, 1, 0), 0.6)
    lv.build(None, kit)
    ridge(kit, "Pfad", lambda x: 3.06 + n(x, (0.035, 1.7, 0.5), (0.020, 4.3, 1.0)), 2, "path", "midline", 0.022)
    p, r = Part("Kiesel", "pebble", 0.012), rng(8)
    for _ in range(26):
        q = r.uniform(0.03, 0.075)
        p.ell((r.uniform(-8, 8), 1.6, r.choice((r.uniform(2.92, 3.02), r.uniform(2.34, 2.46)))), (q * 1.4, q, q * 0.75))
    p.build(None, kit)
    mark = Part("Wagenspuren", "nearline", 0, shadow=False)
    for _ in range(38):
        x, z, l = r.uniform(-8, 8), r.choice((2.58, 2.82)) + r.uniform(-0.04, 0.04), r.uniform(0.2, 0.7)
        mark.tube([(x, 1.7, z), (x + l * 0.5, 1.7, z + 0.008), (x + l, 1.7, z)], [0.002, 0.007, 0.002], 1, (0, 1, 0), 6)
    mark.build(None, kit)
    ridge(kit, "Vordergrund", lambda x: 2.38 + n(x, (0.035, 1.3, 0.0), (0.02, 3.7, 2.0)), 1, "front", "nearline", 0.026)
    grass(kit, "tuft2", 0.6, lambda x, r: r.uniform(2.05, 2.36), 95, 0.20, 9)


if __name__ == "__main__":
    main(base, tower, background, props_kit)
