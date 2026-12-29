"""Zukunft-Kulisse im Tusche-Look: Sonnenzitadelle, drei Energiegeschuetze, Gartenstadt unter dem Ringplaneten.

blender -b --factory-startup -P tools/blender/ink/future_props.py -- --out DIR --what base|towers|background
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from castle import ring, sun_sign  # noqa: E402
from castle_props import banner, poly, tower_foot, tree  # noqa: E402
from future import palette  # noqa: E402
from inkkit import Part, V, flat, resample, rng, toon  # noqa: E402
from modern_props import pine  # noqa: E402
from renaissance import facing, sheet  # noqa: E402
from stone_props import bands, grass, main, ridge, rocks, root_at, tufts  # noqa: E402


def props_kit(side):
    P = side == "player"
    kit = palette(side, "laser-soldier")
    kit["shell2"] = toon("Keramikkante", *(("#8d87a0", "#c9c5d2", "#eeecee") if P else ("#1f1b24", "#3a343f", "#6e6570")), 0.07, 4)
    kit["pane"] = toon("Kuppelglas", *(("#5aa7b8", "#a6e2dd", "#edfff6") if P else ("#8a3f36", "#e08a58", "#ffd79a")), 0.06, 2)
    kit["grass"] = toon("Gras", "#3f6446", "#6f9a55", "#b0c56a", 0.12, 5)
    kit["rock"] = toon("Fels", "#69627a", "#9d95a8", "#d2c9cf", 0.14, 4)
    kit["ivy"] = toon("Hangegarten", *(("#3f7046", "#6fa558", "#b4d272") if P else ("#4a2738", "#87384a", "#c4605a")), 0.14, 6)
    kit["dark"] = flat("Dunkel", "#1d1a2c" if P else "#1c1418")
    return kit


def lathe(done, name, key, x, y, prof, ink=0.022, n=32):
    """Drehkoerper aus (Radius, Hoehe)."""
    p = Part(name, key, ink)
    p.tube([(x, y, z) for _, z in prof], [r for r, _ in prof], 1, None, n)
    return done(p)


def hoop(done, name, key, c, r, w, axis=(0, 0, 1), ink=0.012, shadow=True, n=36):
    M = facing(axis, c)
    p = Part(name, key, ink, shadow=shadow)
    p.tube(ring(lambda a: M @ V((0, math.cos(a) * r, math.sin(a) * r)), n), [w] * (n + 1), 1, axis, 10)
    return done(p)


def ivy(done, pts, seed, s=1.0):
    """Haengende Ranken von einer Kante."""
    p, r = Part("Ranken", "ivy", 0.012), rng(seed)
    for c in pts:
        c = V(c)
        for i in range(3):
            o = c + V((r.uniform(-0.05, 0.05), r.uniform(-0.03, 0.03), r.uniform(-0.01, 0.03))) * s
            p.lock(o, o + V((r.uniform(-0.05, 0.05), -0.04, -r.uniform(0.13, 0.26))) * s, 0.045 * s, (0, -0.02, 0), 0.6, (0, 1, 0), 0.6)
        p.ell(c + V((0, 0, 0.02)) * s, (0.075 * s, 0.065 * s, 0.050 * s))
    done(p)


def base(kit):
    root, view = root_at(0)
    G = Matrix.Rotation(math.radians(-72), 4, "Z")   # Front: x = Normale, y = nach rechts
    g = lambda *a: G @ V(a)
    G3 = G.to_3x3()
    on = lambda x, y, z: Matrix.Translation(g(x, y, z)) @ G
    done = lambda part: part.build(root, kit)
    front = math.atan2(-view.y, -view.x)

    def spire(x, y, r, h, seed):
        q = lambda a, rr, z: V((x + math.cos(a) * rr, y + math.sin(a) * rr, z))
        lathe(done, "Nadelturm", "shell", x, y, [(r * k, h * z) for k, z in ((1.35, 0), (1.32, 0.01), (1.02, 0.16), (0.82, 0.45), (0.74, 0.70), (0.92, 0.80), (1.28, 0.86))], 0.028)
        lathe(done, "Aussichtsring", "pane", x, y, [(r * k, h * z) for k, z in ((1.22, 0.855), (1.34, 0.865), (1.34, 0.955), (1.22, 0.965))], 0.018)
        fr = Part("Ringstreben", "gold", 0.010)
        for i in range(10):
            a = front + math.pi / 5 * (i + 0.5)
            fr.tube([q(a, r * 1.36, h * 0.86), q(a, r * 1.36, h * 0.96)], [0.020] * 2, 1, None, 8)
        done(fr)
        lathe(done, "Turmhaube", "team", x, y, [(r * k, h * z) for k, z in ((1.48, 0.95), (1.52, 0.96), (1.46, 0.985), (1.05, 1.06), (0.45, 1.15), (0.14, 1.26), (0.05, 1.40))], 0.024)
        kn = Part("Turmspitze", "glowc", 0.012, shadow=False)
        kn.ell((x, y, h * 1.42), 0.060)
        done(kn)
        hoop(done, "Plattform", "shell2", (x, y, h * 0.855), r * 1.36, 0.042)
        st = Part("Lichtstreifen", "glowc", 0.006, shadow=False)
        for e in (-0.45, 0.45):
            st.tube([q(front + e, r * k, h * z) for k, z in ((0.985, 0.22), (0.835, 0.45), (0.765, 0.68))], [0.018] * 3, 1, None, 8)
        done(st)
        ivy(done, [q(front + e, r * 1.40, h * 0.845) for e in (-1.1, -0.7, 0.1, 0.8)], seed, 0.95)

    a, b = g(-0.30, -1.05, 0), g(-0.12, 1.18, 0)
    spire(a.x, a.y, 0.33, 2.02, 3)
    # ---------------------------------------------------------- Kuppelhalle
    o = g(-0.22, 0.12, 0)
    cx, cy = o.x, o.y
    q = lambda e, r, z: V((cx + math.cos(front + e) * r, cy + math.sin(front + e) * r, z))
    lathe(done, "Halle", "shell", cx, cy, [(1.02, 0), (1.01, 0.02), (0.95, 0.30), (0.93, 0.74), (1.00, 0.86), (1.02, 0.94), (0.98, 0.97)], 0.032, 44)
    hoop(done, "Hallenring", "gold", (cx, cy, 0.95), 1.015, 0.040, n=44)
    lathe(done, "Glaskuppel", "pane", cx, cy, [(0.93 * math.cos(w), 0.96 + 0.80 * math.sin(w)) for w in (math.pi / 2 * i / 12 * 0.985 for i in range(13))], 0.026, 44)
    pet = Part("Kuppelblaetter", "team", 0.020)
    for i in range(9):
        m = math.radians(20 + 40 * i)

        def leaf(u, v, m=m):
            w = math.pi / 2 * (0.02 + 0.70 * v)
            half = 0.31 * (1 - v ** 2.2)
            a_ = front + m + (2 * u - 1) * half
            return V((cx + math.cos(a_) * 0.955 * math.cos(w), cy + math.sin(a_) * 0.955 * math.cos(w), 0.965 + 0.83 * math.sin(w)))
        sheet(pet, leaf, 9, 12, 0.030)
    done(pet)
    lathe(done, "Kuppelkranz", "gold", cx, cy, [(0.20, 1.71), (0.24, 1.73), (0.24, 1.79), (0.17, 1.83), (0.10, 1.84)], 0.016)
    c = V((cx, cy, 2.13))
    cr = Part("Sonnenkristall", "glowc", 0.018, shadow=False)
    cr.tube([c + V((0, 0, z)) for z in (-0.25, -0.02, 0.07, 0.30)], [0.005, 0.125, 0.125, 0.005], 1, (1, 0, 0), 6)
    done(cr)
    ck = Part("Kristallkern", "glowl", 0, shadow=False)
    ck.tube([c + V(view) * -0.13 + V((-0.03, 0, z)) for z in (-0.14, 0.02, 0.18)], [0.003, 0.034, 0.003], 1, None, 6)
    done(ck)
    hoop(done, "Umlaufring", "gold", c, 0.34, 0.028, V((0.35, -0.42, 0.84)).normalized(), 0.013)
    hoop(done, "Umlaufring", "team", c, 0.25, 0.022, V((-0.65, -0.35, 0.68)).normalized(), 0.012)
    # ----------------------------------------------------------------- Tor
    P = lambda x, y, z: g(x, 0.12 + y, z)
    gate = Part("Portalhaus", "shell2", 0.022)
    prof = [(0.50, 0.0)] + [(math.cos(w) * 0.50, 0.50 + math.sin(w) * 0.50) for w in (math.pi * i / 16 for i in range(17))] + [(-0.50, 0.0)]
    bm = gate.bm
    fv, bv = [bm.verts.new(P(0.92, y, z)) for y, z in prof], [bm.verts.new(P(0.45, y, z)) for y, z in prof]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((fv[i], fv[j], bv[j], bv[i]))
    bm.faces.new(fv[::-1])
    bm.faces.new(bv)
    done(gate)
    arch = lambda r: [P(0.935, r, 0.02)] + [P(0.935, math.cos(w) * r, 0.50 + math.sin(w) * r) for w in (math.pi * i / 20 for i in range(21))] + [P(0.935, -r, 0.02)]
    gl = Part("Torleuchten", "glowc", 0.010, shadow=False)
    gl.tube(arch(0.385), [0.026] * 23, 1, G3 @ V((1, 0, 0)), 10)
    done(gl)
    ga = Part("Torbogen", "gold", 0.014)
    ga.tube(arch(0.485), [0.036] * 23, 1, G3 @ V((1, 0, 0)), 10)
    done(ga)
    door = Part("Irisblende", "suit", 0.012)
    door.plate(Matrix.Translation(P(0.925, 0, 0.50)) @ G, [(math.cos(w) * 0.355, math.sin(w) * 0.355) for w in (math.pi * i / 16 for i in range(17))] + [(-0.355, -0.49), (0.355, -0.49)], 0.02, 0.004)
    done(door)
    ir = Part("Irisfugen", "line", 0, shadow=False)
    for i in range(6):
        w = math.pi / 3 * i + 0.3
        ir.tube([P(0.945, math.cos(w) * 0.13, 0.52 + math.sin(w) * 0.13), P(0.945, math.cos(w + 0.6) * 0.345, 0.52 + math.sin(w + 0.6) * 0.335)], [0.010] * 2, 1, None, 6)
    done(ir)
    ds = Part("Torscheibe", "team", 0.013)
    ds.tube([P(0.935, 0, 0.52), P(0.985, 0, 0.52)], [0.175, 0.165], 1, (0, 0, 1), 26)
    done(ds)
    sun_sign(done, Matrix.Translation(P(1.0, 0, 0.52)) @ G, 0.135)
    ramp = Part("Rampe", "shell2", 0.018)
    ramp.box(P(1.02, 0, 0.02), (0.36, 1.06, 0.07), G3)
    done(ramp)
    rl = Part("Rampenlicht", "glowc", 0.006, shadow=False)
    for y in (-0.40, 0.40):
        rl.box(P(1.04, y, 0.062), (0.26, 0.05, 0.015), G3)
    done(rl)
    # Fenster und Gaerten am Hallenring
    wi = Part("Hallenfenster", "glowl", 0.013, shadow=False)
    for e in (-1.05, -0.80, 0.98, 1.22):
        n = V((math.cos(front + e), math.sin(front + e), 0))
        wi.plate(facing(n, q(e, 0.945, 0.56)), [(math.cos(w) * 0.060, 0.09 + math.sin(w) * 0.060) for w in (math.pi * i / 8 for i in range(9))] + [(-0.060, -0.11), (0.060, -0.11)], 0.02, 0.004)
    done(wi)
    ivy(done, [q(e, 1.03, 0.92) for e in (-1.35, -1.15, -0.92, -0.70, 0.85, 1.08, 1.30)], 8, 1.0)
    spire(b.x, b.y, 0.25, 1.46, 5)
    M = facing(V((math.cos(front - 0.2), math.sin(front - 0.2), 0.02)), V((a.x, a.y, 1.34)) + V((math.cos(front - 0.2), math.sin(front - 0.2), 0)) * 0.30)
    banner(kit, root, M, 0.14, 0.52)
    # Blumenkuebel vor dem Tor
    for y, sd in ((-0.72, 1), (0.98, 2)):
        o = g(0.92, y, 0)
        lathe(done, "Pflanzschale", "shell", o.x, o.y, [(0.10, 0), (0.11, 0.02), (0.19, 0.17), (0.20, 0.21), (0.17, 0.22)], 0.016, 20)
        bu, r = Part("Schalengruen", "ivy", 0.015, remesh=0.020, smooth=2), rng(sd)
        for i in range(11):
            w = i * 0.7
            bu.ell(o + V((math.cos(w) * 0.12, math.sin(w) * 0.09, 0.27 + r.uniform(0, 0.13))), r.uniform(0.07, 0.10))
        done(bu)
    # Fahne links, weht zur Bildmitte
    x, y, z = -1.80, -0.05, 2.12
    pole = Part("Fahnenstange", "shell2", 0.015)
    pole.tube([(x, y, 0), (x, y, z + 0.98)], [0.036, 0.026], 1, None, 12)
    done(pole)
    kn = Part("Fahnenlicht", "glowc", 0.012, shadow=False)
    kn.ell((x, y, z + 1.01), 0.055)
    done(kn)
    fl = Part("Banner", "team", 0.024)
    fl.tube(*resample([(x, y - 0.03, z + 0.76), (x + 0.20, y - 0.07, z + 0.73), (x + 0.40, y - 0.02, z + 0.77), (x + 0.60, y - 0.06, z + 0.72)], [0.18, 0.18, 0.165, 0.15], 6), 0.13, (0, 1, 0), 24)
    done(fl)
    sun_sign(done, facing((0, -1, 0), (x + 0.28, y - 0.10, z + 0.75)), 0.110, "eye")
    rk = Part("Findlinge", "rock", 0.022, remesh=0.026, smooth=4)
    rocks(rk, ((-1.82, -0.30, 0.17, 0.75), (1.82, -0.05, 0.16, 0.8)))
    done(rk)
    tufts(root, kit, ((-1.92, -0.42), (-1.22, -0.66), (1.52, -0.58), (1.92, -0.18)))


def tower(kit, which):
    root, view = root_at(28)
    done = lambda part: part.build(root, kit)
    front = math.atan2(-view.y, -view.x)
    n = V((-view.x, -view.y, 0)).normalized()
    if which == 1:  # Laserturm: Kugelkopf mit Linse auf schlankem Fuss
        tower_foot(root, kit, 0.62)
        lathe(done, "Laserfuss", "shell", 0, 0, [(0.56, 0), (0.55, 0.03), (0.40, 0.16), (0.27, 0.44), (0.25, 0.72), (0.36, 0.88), (0.38, 0.94), (0.34, 0.96)], 0.026)
        hoop(done, "Fussring", "gold", (0, 0, 0.17), 0.41, 0.036)
        hoop(done, "Leuchtring", "glowc", (0, 0, 0.93), 0.385, 0.030, ink=0.010, shadow=False)
        sun_sign(done, facing(n + V((0, 0, 0.12)), n * 0.300 + V((0, 0, 0.50))), 0.115)
        fin = Part("Fussflossen", "team", 0.018)
        for e in (-1.25, 1.25, math.pi):
            d = V((math.cos(front + e), math.sin(front + e), 0))
            fin.lock(d * 0.36 + V((0, 0, 0.66)), d * 0.66 + V((0, 0, 0.04)), 0.105, d * 0.03, 0.3, V((-d.y, d.x, 0)), 0.5)
        done(fin)
        B = Matrix.Translation(V((0, 0, 1.26))) @ Matrix.Rotation(math.radians(-4), 4, "Y")
        m = lambda *a: B @ V(a)
        up = B.to_3x3() @ V((0, 0, 1))
        for y in (0.13, -0.13):
            if y < 0:
                hd = Part("Laserkopf", "shell", 0.026)
                hd.ell(m(0, 0, 0), (0.37, 0.34, 0.33), B.to_3x3())
                done(hd)
                cap = Part("Kopfkappe", "team", 0.020)
                sheet(cap, lambda u, v: m(-0.04 + math.cos(2 * math.pi * u) * math.sin(0.05 + 1.05 * v) * 0.40, math.sin(2 * math.pi * u) * math.sin(0.05 + 1.05 * v) * 0.375, math.cos(0.05 + 1.05 * v) * 0.375), 32, 8, 0.030)
                done(cap)
                rim = Part("Kappenrand", "gold", 0.011)
                rim.tube(ring(lambda a: m(-0.04 + math.cos(a) * math.sin(1.1) * 0.41, math.sin(a) * math.sin(1.1) * 0.385, math.cos(1.1) * 0.375)), [0.020] * 29, 1, up, 8)
                done(rim)
            b = Part("Laserrohr", "gun", 0.016)
            b.tube([m(x, y, -0.05) for x in (0.24, 0.26, 0.40, 0.41, 0.72, 0.73)], [0.070, 0.090, 0.090, 0.058, 0.050, 0.040], 1, up, 18)
            done(b)
            c = Part("Rohrkristall", "glowc", 0.010, shadow=False)
            c.tube([m(x, y, -0.05) for x in (0.70, 0.76, 0.86)], [0.040, 0.052, 0.004], 1, up, 10)
            c.tube([m(x, y, -0.05) for x in (0.52, 0.53, 0.58, 0.59)], [0.054, 0.066, 0.066, 0.054], 1, up, 14)
            done(c)
        N = (B.to_3x3() @ V((0.35, -0.90, 0.05))).normalized()
        e = m(0.105, -0.305, -0.03)
        hoop(done, "Linsenring", "gold", e, 0.105, 0.024, N)
        l = Part("Linse", "glowc", 0, shadow=False)
        l.ell(e, (0.030, 0.094, 0.094), facing(N, e).to_3x3())
        done(l)
        l = Part("Linsenkern", "glowl", 0, shadow=False)
        l.ell(e + N * 0.024 + V((0, 0, 0.014)), (0.016, 0.044, 0.044), facing(N, e).to_3x3())
        done(l)
        at = Part("Kopfantenne", "gun", 0.009)
        at.tube([m(-0.14, 0.10, 0.32), m(-0.20, 0.10, 0.62)], [0.018, 0.010], 1, None, 8)
        done(at)
        d = Part("Antennenlicht", "glowc", 0.009, shadow=False)
        d.ell(m(-0.20, 0.10, 0.64), 0.036)
        done(d)
        return
    if which == 2:  # Railgun: zwei lange Schienen mit leuchtendem Spalt
        tower_foot(root, kit, 0.74)
        lathe(done, "Sockel", "shell", 0, 0, [(0.70, 0), (0.69, 0.03), (0.60, 0.20), (0.50, 0.42), (0.54, 0.54), (0.50, 0.56)], 0.026, 8)
        hoop(done, "Sockelring", "gold", (0, 0, 0.54), 0.53, 0.034)
        sun_sign(done, facing(n + V((0, 0, 0.45)), n * 0.560 + V((0, 0, 0.30))), 0.125)
        lathe(done, "Drehkranz", "gun", 0, 0, [(0.36, 0.55), (0.38, 0.57), (0.38, 0.66), (0.35, 0.68)], 0.016)
        hoop(done, "Kranzlicht", "glowc", (0, 0, 0.62), 0.385, 0.022, ink=0.008, shadow=False)
        B = Matrix.Translation(V((-0.05, 0, 0.98))) @ Matrix.Rotation(math.radians(-9), 4, "Y")
        m = lambda *a: B @ V(a)
        R = B.to_3x3()
        for s in (1, -1):
            Q = Matrix.Translation(V((-0.06, s * 0.19, 0.84))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
            ch = Part("Halter", "team", 0.018)
            ch.plate(Q, [(0.24, -0.18), (0.18, 0.16), (0.02, 0.25), (-0.18, 0.14), (-0.28, -0.18)], 0.05, 0.012)
            if s < 0:
                bl = Part("Speicherblock", "shell", 0.022, remesh=0.018, smooth=4)
                bl.box(m(-0.20, 0, 0.0), (0.44, 0.27, 0.27), R)
                bl.ell(m(-0.44, 0, 0), (0.13, 0.15, 0.14), R)
                done(bl)
                cg = Part("Schienenlicht", "glowc", 0.007, shadow=False)
                cg.box(m(0.55, 0, 0), (1.04, 0.06, 0.060), R)
                done(cg)
                rl = Part("Schienen", "gun", 0.017)
                for z in (0.085, -0.085):
                    rl.box(m(0.52, 0, z), (1.16, 0.12, 0.075), R)
                    rl.lock(m(1.08, 0, z), m(1.26, 0, z * 1.5), 0.050, (0, 0, 0), 0.8)
                done(rl)
                co = Part("Spulen", "gold", 0.013)
                for x in (0.12, 0.36, 0.60, 0.84):
                    for d in (-0.035, 0.035):
                        co.box(m(x, d * 2.4, 0), (0.070, 0.035, 0.30 - 0.05 * x), R)
                    for z in (-1, 1):
                        co.box(m(x, 0, z * (0.15 - 0.025 * x)), (0.070, 0.19, 0.035), R)
                done(co)
                fi = Part("Kuehlfinnen", "team", 0.014)
                for i in range(3):
                    fi.lock(m(-0.10 - 0.13 * i, 0, 0.12), m(-0.24 - 0.13 * i, 0, 0.36 - 0.03 * i), 0.075, (0, 0, 0), 0.3, (0, 1, 0), 0.4)
                done(fi)
                le = Part("Ladeanzeige", "glowc", 0.006, shadow=False)
                for i in range(4):
                    le.box(m(-0.33 + 0.085 * i, -0.142, 0.075), (0.052, 0.012, 0.045), R)
                done(le)
            done(ch)
        hub = Part("Zapfen", "gold", 0.013)
        hub.tube([(-0.05, y, 0.98) for y in (-0.21, -0.22, -0.28, -0.29)], [0.080, 0.095, 0.095, 0.072], 1, (0, 0, 1), 20)
        done(hub)
        return
    # Ionenkanone: steiles Rohr mit Schweberingen und Plasmakugel
    tower_foot(root, kit, 0.78)
    lathe(done, "Ionenbett", "shell", 0, 0, [(0.76, 0), (0.75, 0.03), (0.68, 0.22), (0.62, 0.36), (0.58, 0.38)], 0.026, 36)
    hoop(done, "Bettring", "gold", (0, 0, 0.35), 0.635, 0.036)
    st = Part("Bettlichter", "plas", 0.008, shadow=False)
    for i in range(12):
        a = front + math.pi / 6 * (i + 0.5)
        st.ell((math.cos(a) * 0.705, math.sin(a) * 0.705, 0.17), (0.045, 0.045, 0.045))
    done(st)
    lathe(done, "Drehkranz", "gun", 0, 0, [(0.46, 0.37), (0.48, 0.39), (0.48, 0.47), (0.44, 0.49)], 0.016)
    B = Matrix.Translation(V((-0.14, 0, 0.92))) @ Matrix.Rotation(math.radians(-42), 4, "Y")
    m = lambda *a: B @ V(a)
    ax = B.to_3x3() @ V((1, 0, 0))
    up = B.to_3x3() @ V((0, 0, 1))
    for s in (1, -1):
        if s < 0:
            b = Part("Ionenrohr", "shell", 0.026)
            b.tube([m(x, 0, 0) for x in (-0.36, -0.34, -0.20, 0.10, 0.40, 0.62, 0.64)], [0.14, 0.20, 0.235, 0.215, 0.165, 0.180, 0.150], 1, up, 28)
            done(b)
            ex = Part("Heckkappe", "team", 0.018)
            ex.tube([m(x, 0, 0) for x in (-0.44, -0.42, -0.30, -0.28)], [0.10, 0.150, 0.215, 0.205], 1, up, 24)
            done(ex)
            for x, r in ((0.12, 0.290), (0.32, 0.265), (0.52, 0.245)):
                hoop(done, "Schwebering", "gold", m(x, 0, 0), r, 0.032, ax, 0.013)
            pr = Part("Greifer", "gun", 0.014)
            for a in (0.4, 2.5, 4.6):
                d = up * math.sin(a) + V((0, 1, 0)) * math.cos(a)
                pr.tube(*resample([m(0.60, 0, 0) + d * 0.13, m(0.76, 0, 0) + d * 0.215, m(0.92, 0, 0) + d * 0.195, m(1.03, 0, 0) + d * 0.11], [0.042, 0.040, 0.030, 0.006], 5), 0.8, None, 10)
            done(pr)
            pb = Part("Plasmakugel", "plas", 0.014, shadow=False)
            pb.ell(m(0.82, 0, 0), 0.150)
            done(pb)
            pk = Part("Plasmakern", "plasl", 0, shadow=False)
            pk.ell(m(0.82, 0, 0) - V(view) * 0.14 + V((-0.04, 0, 0.045)), 0.052)
            done(pk)
        Q = Matrix.Translation(V((-0.14, s * 0.27, 0.72))) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        ch = Part("Wiege", "team", 0.020)
        ch.plate(Q @ Matrix.Translation(V((0.03 if s < 0 else -0.03, 0, 0))), [(0.36, -0.28), (0.26, 0.05), (0.12, 0.28), (-0.10, 0.29), (-0.24, 0.08), (-0.38, -0.28)], 0.06, 0.014)
        done(ch)
    hub = Part("Zapfen", "gold", 0.013)
    hub.tube([(-0.14, y, 0.92) for y in (-0.29, -0.30, -0.36, -0.37)], [0.090, 0.105, 0.105, 0.082], 1, (0, 0, 1), 22)
    done(hub)
    sun_sign(done, facing((0, -1, 0), (-0.15, -0.330, 0.66)), 0.100)
    # Plasmaflaschen daneben
    for x, y in ((-0.44, -0.72), (-0.24, -0.78)):
        lathe(done, "Flaschenfuss", "shell2", x, y, [(0.080, 0), (0.092, 0.02), (0.092, 0.08), (0.080, 0.09)], 0.012, 16)
        t = Part("Plasmaflasche", "plas", 0.012, shadow=False)
        t.tube([(x, y, z) for z in (0.08, 0.09, 0.31, 0.32)], [0.066, 0.076, 0.076, 0.066], 1, None, 16)
        done(t)
        h = Part("Flaschenglanz", "plasl", 0, shadow=False)
        o = V((x, y, 0)) - V(view) * 0.078 + V((-0.02, 0, 0))
        h.tube([o + V((0, 0, z)) for z in (0.12, 0.20, 0.28)], [0.004, 0.012, 0.004], 1, None, 6)
        done(h)
        lathe(done, "Flaschenkopf", "shell2", x, y, [(0.080, 0.31), (0.092, 0.32), (0.088, 0.37), (0.040, 0.41), (0.02, 0.42)], 0.012, 16)


# ============================================================ Schlachtfeld
def spire_far(kit, x, z, y, w, h, key, roof):
    """Ferner Nadelturm mit Plattform und Haube."""
    prof = ((1.5, 0), (1.0, 0.14), (0.72, 0.45), (0.62, 0.72), (0.95, 0.80), (1.30, 0.83), (1.30, 0.87), (1.05, 0.88))
    left = [(x - w * a, z + h * b) for a, b in prof]
    poly(kit, key, left + [(x + w * a, z + h * b) for a, b in prof[::-1]], y, "farline", 0.012)
    cap = [(-1.15, 0.875), (-0.95, 0.93), (-0.45, 0.99), (-0.10, 1.06), (0, 1.18), (0.10, 1.06), (0.45, 0.99), (0.95, 0.93), (1.15, 0.875)]
    poly(kit, roof, [(x + w * a, z + h * b) for a, b in cap], y - 0.01, "farline", 0.012)
    poly(kit, "cwin", [(x - w * 0.10, z + h * 0.24), (x + w * 0.10, z + h * 0.24), (x + w * 0.08, z + h * 0.66), (x - w * 0.08, z + h * 0.66)], y - 0.02)


def dome_far(kit, x, z, y, r, key, roof):
    poly(kit, key, [(x - r, z - 0.3), (x + r, z - 0.3), (x + r * 0.95, z + r * 0.45), (x - r * 0.95, z + r * 0.45)], y, "farline", 0.012)
    poly(kit, roof, [(x + math.cos(w) * r, z + r * 0.45 + math.sin(w) * r * 0.80) for w in (math.pi * i / 16 for i in range(17))], y - 0.01, "farline", 0.012)
    for a in (-0.55, 0, 0.55):
        poly(kit, "cwin", [(x + r * (a - 0.10), z + 0.04), (x + r * (a + 0.10), z + 0.04), (x + r * (a + 0.10), z + r * 0.28), (x + r * (a - 0.10), z + r * 0.28)], y - 0.02)


def island(kit, x, z, y, s, seed):
    """Schwebende Garteninsel mit Wasserfall."""
    r = rng(seed)
    bot = [(x - 0.95 * s, z), (x - 0.62 * s, z - 0.26 * s), (x - 0.36 * s, z - 0.34 * s), (x - 0.14 * s, z - 0.70 * s), (x + 0.10 * s, z - 0.46 * s), (x + 0.42 * s, z - 0.36 * s), (x + 0.70 * s, z - 0.20 * s), (x + 0.98 * s, z)]
    poly(kit, "islerock", bot, y, "farline", 0.014)
    top = [(x - 1.0 * s, z - 0.01), (x + 1.03 * s, z - 0.01)] + [(x + math.cos(w) * 1.0 * s, z + math.sin(w) * 0.13 * s) for w in (math.pi * i / 12 for i in range(1, 12))]
    poly(kit, "isletop", top, y - 0.01, "farline", 0.013)
    wf = Part("Wasserfall", "steam", 0, shadow=False)
    wf.tube([(x + 0.60 * s, y - 0.03, z + 0.01), (x + 0.61 * s, y - 0.03, z - 0.35 * s), (x + 0.62 * s, y - 0.03, z - 0.85 * s)], [0.040 * s, 0.034 * s, 0.004], 1, (0, 1, 0), 6)
    wf.build(None, kit)
    for dx, q in ((-0.62, 0.17), (-0.40, 0.23), (0.30, 0.15)):
        t = Part("Inselbaum", "blossomfar", 0.010, remesh=0.030, smooth=2)
        for i in range(6):
            t.ell((x + (dx + r.uniform(-0.6, 0.6) * q) * s, y - 0.05, z + (0.16 + q + r.uniform(-0.4, 0.4) * q) * s), q * 0.62 * s)
        t.build(None, kit)
    dome_far(kit, x + 0.02 * s, z + 0.12 * s, y - 0.02, 0.18 * s, "city2", "roofa")


def background():
    kit = {
        "ink": flat("Tusche fern", "#453c55", ink=True), "line": flat("Linie", "#6a6078"),
        "farline": flat("Linie fern", "#9a8cb4"), "midline": flat("Linie mittel", "#74825f"), "nearline": flat("Linie nah", "#574a66"),
        "sky": bands("Himmel", ["#ffe3c4", "#fdd3c0", "#f4c2c4", "#e2b4cd", "#caa9d5", "#ae9fd8", "#9297d6", "#7c8fd0"], 4.7, 8.6, 0.16, 0.22),
        "planet": bands("Ringplanet", ["#e7a79a", "#f0bca2", "#e9ab9f", "#f6cdaa", "#eebba6", "#fadcb8"], 6.0, 8.1, 0.10, 0.5), "planetshade": flat("Planetschatten", "#cf93a4"),
        "ringa": flat("Planetenring", "#fff0cf"), "ringb": flat("Planetenring innen", "#e8c0c0"), "moon": flat("Mond", "#fbeedd"), "moon2": flat("Mondflecken", "#e3cfd6"),
        "star": flat("Sterne", "#fff8e6"), "cloud": flat("Wolke", "#fff1e6"), "cloud2": flat("Wolkenschatten", "#e2bfd0"),
        "far": bands("Berge", ["#d6b9cf", "#c3acce", "#b0a0cb", "#9d94c5"], 4.7, 6.6, 0.3, 0.8),
        "city": bands("Gartenstadt", ["#e6d2dc", "#dccbe0", "#d0c2e2"], 4.7, 7.0, 0.15, 1.2), "city2": bands("Gartenstadt nah", ["#f7e6d8", "#f3e2e2", "#ebdcea"], 4.7, 6.8, 0.15, 1.4),
        "cwin": flat("Stadtlicht", "#ffe9a8"), "roofa": flat("Kupferdach", "#8fb7bd"), "roofb": flat("Goldhaube", "#eebf7e"), "roofc": flat("Rosenhaube", "#d794a8"),
        "gatec": flat("Weltentor", "#f3e2d2"), "gatel": flat("Weltentorlicht", "#fff6c8"),
        "islerock": bands("Inselfels", ["#8f82ac", "#a392b8", "#b9a6c4"], 5.6, 7.0, 0.2, 1.5), "isletop": flat("Inselwiese", "#a9bf8c"),
        "blossomfar": toon("Bluetenbaum fern", "#c184ac", "#dea5bf", "#f5cbd2", 0.12, 3), "steam": flat("Wasserfall", "#fffaf0"),
        "water": bands("See", ["#8f8fcb", "#a9a2d4", "#cdb4d6", "#f2cdc9"], 3.9, 4.75, 0.12, 0.5), "glint": flat("Glitzern", "#fff3dd"),
        "rail": flat("Schwebebahn", "#8b7ca4"), "pier": bands("Bahnpfeiler", ["#cdbbd0", "#e0cfdb", "#efe0e2"], 4.0, 5.2, 0.2, 2), "capsule": flat("Kapsel", "#fff3e2"), "capwin": flat("Kapselfenster", "#6f86b8"), "capstripe": flat("Kapselband", "#eeb060"),
        "mid": bands("Huegel", ["#a9bd86", "#9aaf80", "#8aa07c", "#7a9079"], 3.8, 5.4, 0.25, 0.5),
        "near": bands("Wiese", ["#87a064", "#96ae69", "#a8bd74", "#bccb84"], 2.9, 4.5, 0.22, 0.5),
        "path": bands("Pfad", ["#b5a4b8", "#c8b7c6", "#d9cad2", "#e9dcdd"], 2.25, 3.1, 0.12, 0.6), "inlay": flat("Wegeinlage", "#fff2c0"), "inlayrim": flat("Wegeinlagenrand", "#a48fae"),
        "front": bands("Vordergrund", ["#344a4a", "#41594f", "#527055", "#6b875c"], 1.0, 2.5, 0.2, 0.7),
        "trunk": toon("Stamm", "#54405a", "#806480", "#ae8fa2", 0.12, 4), "blossom": toon("Bluetenbaum", "#a85a92", "#d486b0", "#f6bccb", 0.16, 2.2), "blossom2": toon("Fliederbaum", "#6c5aa8", "#9682cf", "#c9b6ec", 0.16, 2.2),
        "pinefar": toon("Tanne fern", "#6b8590", "#839c9d", "#a4b8ac", 0.12, 3), "pine": toon("Tanne", "#35565c", "#517a72", "#86a887", 0.14, 3),
        "rock": toon("Fels", "#756b8c", "#a297b2", "#d6cad4", 0.16, 2), "bush": toon("Busch", "#46684f", "#6d9358", "#aac273", 0.16, 3),
        "crystal": toon("Kristall", "#c98a3a", "#ffc764", "#fff2bf", 0.05, 2), "shell": toon("Laterne", "#a99db4", "#e6dce2", "#fffaf2", 0.06, 3),
        "lampl": flat("Laternenlicht", "#fff0a8"), "halo": flat("Laternenhof", "#dfd79a"),
        "daisy": flat("Sternblume", "#fff4ea"), "eyey": flat("Bluetenmitte", "#f0b43c"), "bell": flat("Glockenblume", "#9a7fd8"), "tuft": flat("Gras", "#6c8a55"), "tuft2": flat("Gras vorn", "#2a3f42"),
        "pebble": toon("Kiesel", "#877a96", "#b8aabd", "#e2d6da", 0.1, 4),
    }
    n = lambda x, *w: sum(a * math.sin(x * f + p) for a, f, p in w)
    ridge(kit, "Himmel", lambda x: 9.2, 9, "sky", n=2)
    st, r = Part("Sterne", "star", 0, shadow=False), rng(77)
    for _ in range(46):
        x, z, q = r.uniform(-8, 8), r.uniform(7.3, 8.95), r.uniform(0.012, 0.030)
        st.ell((x, 8.8, z), (q, 0.01, q))
        if q > 0.024:
            for dx, dz in ((3.2, 0.35), (0.35, 3.2)):
                st.ell((x, 8.8, z), (q * dx, 0.01, q * dz))
    st.build(None, kit)
    # Ringplanet: hinterer Ring, Kugel, vorderer Ring
    px, pz, R, tilt = -3.75, 7.15, 0.92, math.radians(-16)

    def halfring(name, key, a0, a1, y, r0, r1):
        P = lambda a, q: (px + math.cos(a) * q * math.cos(tilt) - math.sin(a) * q * 0.26 * math.sin(tilt), pz + math.cos(a) * q * math.sin(tilt) + math.sin(a) * q * 0.26 * math.cos(tilt))
        A = [a0 + (a1 - a0) * i / 40 for i in range(41)]
        poly(kit, key, [P(a, r1) for a in A] + [P(a, r0) for a in A[::-1]], y, "farline" if key == "ringa" else None, 0.010)
    for y, a0, a1 in ((8.6, 0.0, math.pi), (8.3, math.pi, 2 * math.pi)):
        halfring("Ring", "ringa", a0, a1, y, 1.30, 1.72)
        halfring("Ring", "ringb", a0, a1, y - 0.02, 1.42, 1.50)
    circ = lambda cx, cz, q, k=48: [(cx + math.cos(2 * math.pi * i / k) * q, cz + math.sin(2 * math.pi * i / k) * q) for i in range(k)]
    poly(kit, "planet", circ(px, pz, R), 8.45, "farline", 0.014)
    A = [math.radians(-100 + 160 * i / 30) for i in range(31)]
    poly(kit, "planetshade", [(px + math.cos(a) * R * 0.985, pz + math.sin(a) * R * 0.985) for a in A] + [(px + 0.02 + (math.cos(a) * 0.80 - 0.02) * R, pz + (math.sin(a) * 0.88 + 0.055) * R) for a in A[::-1]], 8.42)
    poly(kit, "moon", circ(5.6, 8.05, 0.30, 32), 8.5, "farline", 0.010)
    for dx, dz, q in ((-0.09, 0.07, 0.065), (0.08, -0.06, 0.085), (0.10, 0.12, 0.04)):
        poly(kit, "moon2", circ(5.6 + dx, 8.05 + dz, q, 20), 8.48)
    for x, z, s, seed in ((-7.0, 6.45, 0.75, 1), (-1.6, 7.75, 0.62, 2), (2.1, 8.15, 0.70, 3), (7.0, 6.95, 0.80, 4), (-4.4, 5.95, 0.60, 5)):
        r = rng(seed)
        puffs = [(r.uniform(-1.1, 1.1) * s, r.uniform(0, 0.20) * s, r.uniform(0.18, 0.34) * s) for _ in range(10)]
        for key, y, dz in (("cloud2", 7.8, -0.08), ("cloud", 7.7, 0)):
            c = Part("Wolke", key, 0, shadow=False)
            c.ell((x, y, z + dz * s), (1.55 * s, 0.01, 0.11 * s))
            for dx, dy, q in puffs:
                c.ell((x + dx, y, z + dy + dz * s), (q * 1.4, 0.01, q))
            c.build(None, kit)
    peaks = ((-7.2, 1.2, 2.4), (-4.6, 0.9, 2.2), (5.6, 1.2, 2.2), (7.8, 1.6, 2.2))
    ridge(kit, "Berge", lambda x: 4.95 + max(h * math.exp(-((x - c) / w * 1.7) ** 2) for c, h, w in peaks) + 0.05 * math.sin(x * 4.4) + 0.02 * math.sin(x * 13), 7, "far", "farline", 0.022)
    island(kit, 4.35, 7.20, 6.9, 0.95, 3)
    island(kit, -1.55, 6.85, 6.9, 0.62, 9)
    # Weltentor: grosser Lichtring hinter der Stadt
    gx, gz = 1.15, 5.75
    poly(kit, "gatec", circ(gx, gz, 1.18, 56), 6.72, "farline", 0.016)
    poly(kit, "gatel", circ(gx, gz, 1.02, 56), 6.70, "farline", 0.012)
    poly(kit, "sky", circ(gx, gz, 0.95, 56), 6.68)
    for i in range(12):
        a = math.pi / 6 * i
        d, e = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        o = V((gx, 0, gz))
        poly(kit, "roofb", [((o + d * u + e * v).x, (o + d * u + e * v).z) for u, v in ((1.14, -0.07), (1.26, -0.05), (1.26, 0.05), (1.14, 0.07))], 6.66, "farline", 0.010)
    Z = 4.55
    for x, w, h, roof in ((-2.55, 0.13, 1.30, "roofa"), (-1.75, 0.16, 1.75, "roofc"), (3.05, 0.17, 1.95, "roofa"), (3.85, 0.13, 1.35, "roofb"), (-0.35, 0.15, 1.55, "roofb")):
        spire_far(kit, x, Z, 6.5, w, h, "city", roof)
    for x, w, h, roof in ((-1.15, 0.15, 1.20, "roofa"), (0.55, 0.13, 0.95, "roofc"), (2.25, 0.18, 1.45, "roofc")):
        spire_far(kit, x, Z, 6.35, w, h, "city2", roof)
    for x, q, roof in ((-2.10, 0.34, "roofb"), (-0.62, 0.30, "roofc"), (0.02, 0.24, "roofa"), (1.22, 0.42, "roofa"), (1.78, 0.24, "roofb"), (2.80, 0.33, "roofb"), (3.50, 0.27, "roofa")):
        dome_far(kit, x, 4.78, 6.25, q, "city2", roof)
    gr, r = Part("Stadtgaerten", "blossomfar", 0.010, remesh=0.030, smooth=2), rng(12)
    for x in (-2.75, -1.55, -0.95, 0.38, 0.75, 2.10, 3.15, 4.05):
        for _ in range(5):
            gr.ell((x + r.uniform(-0.15, 0.15), 6.0, 4.84 + r.uniform(0, 0.12)), r.uniform(0.08, 0.12))
    gr.build(None, kit)
    ridge(kit, "See", lambda x: 4.72 + n(x, (0.015, 2.0, 0.3)), 5.5, "water", "farline", 0.014)
    gl, r = Part("Glitzern", "glint", 0, shadow=False), rng(3)
    for _ in range(50):
        x, z, l = r.uniform(-3.4, 5.4), r.uniform(4.12, 4.66), r.uniform(0.12, 0.50)
        gl.tube([(x, 5.45, z), (x + l / 2, 5.45, z), (x + l, 5.45, z)], [0.002, 0.010, 0.002], 1, (0, 1, 0), 6)
    gl.build(None, kit)
    # Schwebebahn auf Pilzpfeilern
    D = lambda x: 5.02 + 0.10 * math.sin(x * 0.55 + 0.4)
    for x in (-2.7, -0.9, 0.9, 2.7, 4.5):
        d = D(x)
        poly(kit, "pier", [(x - 0.09, 3.9), (x + 0.09, 3.9), (x + 0.055, d - 0.22), (x + 0.20, d - 0.05), (x - 0.20, d - 0.05), (x - 0.055, d - 0.22)], 5.2, "nearline", 0.012)
    rl = Part("Schwebebahn", "rail", 0, shadow=False)
    xs = [-4.2 + 9.4 * i / 50 for i in range(51)]
    rl.tube([(x, 5.12, D(x)) for x in xs], [0.040] * 51, 1, (0, 1, 0), 6)
    rl.build(None, kit)
    for x0 in (-1.30, -0.62, 0.06):
        d = lambda t: D(x0 + 0.62 * t) + 0.055
        nose = x0 > 0
        top = [(x0 + 0.62 * t, d(t) + 0.26 * (1 - (max(0, t - 0.55) / 0.45) ** 2 * (0.85 if nose else 0.0))) for t in (1, 0.88, 0.75, 0.6, 0.4, 0.2, 0.02)]
        poly(kit, "capsule", [(x0 + 0.01, d(0)), (x0 + 0.62, d(1))] + top, 5.10, "nearline", 0.012)
        poly(kit, "capstripe", [(x0 + 0.02, d(0) + 0.035), (x0 + 0.60, d(1) + 0.035), (x0 + 0.60, d(1) + 0.07), (x0 + 0.02, d(0) + 0.07)], 5.08)
        for t in (0.12, 0.34, 0.56):
            poly(kit, "capwin", [(x0 + 0.62 * t, d(t) + 0.11), (x0 + 0.62 * t + 0.09, d(t) + 0.11), (x0 + 0.62 * t + 0.09, d(t) + 0.20), (x0 + 0.62 * t, d(t) + 0.20)], 5.07, "nearline", 0.007)
    hill = lambda x: 4.16 + n(x, (0.10, 0.9, 2.6), (0.05, 1.9, 0.8), (0.010, 9, 0)) + 0.72 * (1 / (1 + math.exp((x + 3.1) * 2.4)) + 1 / (1 + math.exp((4.6 - x) * 2.4)))
    ridge(kit, "Huegel", hill, 5, "mid", "midline", 0.024)
    # Kuppelhaeuser am Hang
    for x, q, roof in ((-4.35, 0.42, "roofb"), (-3.65, 0.28, "roofa"), (5.55, 0.36, "roofc"), (6.15, 0.25, "roofb")):
        z = hill(x) - 0.06
        poly(kit, "city2", [(x - q, z), (x + q, z), (x + q * 0.96, z + q * 0.62), (x - q * 0.96, z + q * 0.62)], 4.7, "nearline", 0.014)
        poly(kit, roof, [(x + math.cos(w) * q * 1.10, z + q * 0.60 + math.sin(w) * q * 0.85) for w in (math.pi * i / 18 for i in range(19))], 4.68, "nearline", 0.015)
        poly(kit, "nearline", [(x - q * 0.20, z), (x + q * 0.20, z)] + [(x + math.cos(w) * q * 0.20, z + q * 0.28 + math.sin(w) * q * 0.20) for w in (math.pi * i / 8 for i in range(9))], 4.66)
        for a in (-0.62, 0.62):
            poly(kit, "cwin", circ(x + q * a, z + q * 0.32, q * 0.15, 16), 4.66, "nearline", 0.009)
    for i, (x, s) in enumerate(((-3.05, 0.34), (-5.15, 0.44), (4.35, 0.34), (4.75, 0.42), (6.75, 0.44), (7.6, 0.40), (-6.9, 0.44), (-7.6, 0.36))):
        pine(kit, x, hill(x) - 0.12, 4.5, s, i, "pinefar")
    near = lambda x: 3.84 + n(x, (0.12, 0.8, 0.9), (0.05, 2.1, 1.3), (0.012, 11, 0)) + 0.25 * (abs(x) / 8) ** 2
    ridge(kit, "Wiese", near, 4, "near", "midline", 0.026)
    for x, z, s, sd, key in ((-7.05, 3.60, 1.12, 21, "blossom"), (-5.55, 3.62, 0.74, 22, "blossom2"), (7.10, 3.60, 1.14, 23, "blossom2"), (5.60, 3.64, 0.72, 24, "blossom"), (-8.2, 3.6, 0.85, 25, "blossom2"), (8.25, 3.6, 0.8, 26, "blossom")):
        tree(kit, x, z, 3.1 - 0.1 * (sd % 2), s, sd, ("trunk", key))
    # Lichtlaternen
    for x in (-3.55, -0.95, 1.75, 4.25):
        z = 3.56
        h = Part("Laternenhof", "halo", 0, shadow=False)
        h.ell((x + 0.20, 3.40, z + 0.80), (0.21, 0.01, 0.21))
        h.build(None, kit)
        p = Part("Laterne", "shell", 0.014)
        p.tube(*resample([(x, 3.2, z - 0.1), (x - 0.02, 3.2, z + 0.55), (x + 0.05, 3.2, z + 0.93), (x + 0.20, 3.2, z + 0.93)], [0.050, 0.034, 0.028, 0.024], 7), 1, (0, 1, 0), 10)
        p.build(None, kit)
        l = Part("Laternenlicht", "lampl", 0.013, shadow=False)
        l.ell((x + 0.20, 3.15, z + 0.80), 0.092)
        l.build(None, kit)
    # Kristallgruppen und Felsen
    r = rng(15)
    for x, s in ((-2.35, 0.95), (2.95, 1.05), (0.55, 0.60)):
        st = Part("Kristallfels", "rock", 0.020, remesh=0.030, smooth=4)
        for dx, q in ((-0.26, 0.17), (0.02, 0.21), (0.28, 0.16)):
            st.ell((x + dx * s, 3.05, 3.45), (q * 1.25 * s, 0.2, q * 0.75 * s))
        for a, l, w in ((-0.55, 0.36, 0.070), (-0.18, 0.60, 0.095), (0.22, 0.48, 0.082), (0.62, 0.32, 0.066)):
            d = V((math.sin(a), 0, math.cos(a)))
            o = V((x + a * 0.36 * s, 3.18, 3.46))
            c = Part("Kristall", "crystal", 0.015)
            c.tube([o, o + d * l * 0.72 * s, o + d * l * s], [w * 0.85 * s, w * s, 0.004], 1, (0, 1, 0), 6)
            c.build(None, kit)
        st.build(None, kit)
    b, r = Part("Buesche", "bush", 0.020, remesh=0.032, smooth=3), rng(31)
    for x in (-6.4, -4.4, 1.35, 4.8, 6.5):
        for _ in range(6):
            q = r.uniform(0.11, 0.18)
            b.ell((x + r.uniform(-0.34, 0.34), 2.4, 3.44 + r.uniform(0, 0.09)), (q * 1.2, q, q))
    b.build(None, kit)
    grass(kit, "tuft", 2.2, lambda x, r: r.uniform(3.10, 3.36), 70, 0.13, 5)
    fl, bl, eye, r = Part("Sternblumen", "daisy", 0, shadow=False), Part("Glockenblumen", "bell", 0, shadow=False), Part("Bluetenmitte", "eyey", 0, shadow=False), rng(3)
    for i in range(54):
        x, z = r.uniform(-8, 8), r.choice((r.uniform(3.16, 3.42), r.uniform(3.16, 3.42), r.uniform(2.12, 2.34)))
        y, p = 2.1 if z > 3 else 0.5, fl if i % 3 else bl
        for k in range(5):
            a = k * 1.257 + 0.3
            p.ell((x + math.cos(a) * 0.030, y, z + math.sin(a) * 0.026), (0.021, 0.01, 0.019))
        eye.ell((x, y - 0.03, z), (0.015, 0.01, 0.014))
    for p in (fl, bl, eye):
        p.build(None, kit)
    ridge(kit, "Pfad", lambda x: 3.06 + n(x, (0.035, 1.7, 0.5), (0.020, 4.3, 1.0)), 2, "path", "midline", 0.022)
    p, r = Part("Kiesel", "pebble", 0.012), rng(8)
    for _ in range(22):
        q = r.uniform(0.03, 0.070)
        p.ell((r.uniform(-8, 8), 1.6, r.choice((r.uniform(2.94, 3.02), r.uniform(2.34, 2.44)))), (q * 1.4, q, q * 0.75))
    p.build(None, kit)
    for i in range(12):  # flache Lichtplatten im Weg
        x, z = -7.6 + i * 1.38, 2.72 + 0.04 * math.sin(i * 2.1)
        poly(kit, "inlayrim", [(x - 0.27, z), (x - 0.17, z + 0.050), (x + 0.17, z + 0.050), (x + 0.27, z), (x + 0.17, z - 0.050), (x - 0.17, z - 0.050)], 1.72)
        poly(kit, "inlay", [(x - 0.21, z), (x - 0.14, z + 0.030), (x + 0.14, z + 0.030), (x + 0.21, z), (x + 0.14, z - 0.030), (x - 0.14, z - 0.030)], 1.70)
    ridge(kit, "Vordergrund", lambda x: 2.38 + n(x, (0.035, 1.3, 0.0), (0.02, 3.7, 2.0)), 1, "front", "nearline", 0.026)
    grass(kit, "tuft2", 0.6, lambda x, r: r.uniform(2.05, 2.36), 95, 0.20, 9)


if __name__ == "__main__":
    main(base, tower, background, props_kit)
