"""Mittelalter-Kulisse im Tusche-Look: Burg, drei Verteidigungen, Huegelland.

blender -b --factory-startup -P tools/blender/ink/castle_props.py -- --out DIR --what base|towers|background
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from castle import crossbow, palette, ring, sun_sign  # noqa: E402
from inkkit import Inker, Part, V, flat, resample, rng, toon  # noqa: E402
from stone_props import bands, binding, grass, log, main, ridge, rocks, root_at, sm, torch, tufts  # noqa: E402

WORLD = V((0, 1, 0))


def props_kit(side):
    P = side == "player"
    kit = palette(side, "swordsman")
    wall = ("#8b7566", "#cbb596", "#f0e1bd") if P else ("#4b434c", "#817780", "#b5a9a6")
    kit["wall"] = toon("Mauer", *wall, 0.10, 3)
    kit["wall2"] = toon("Mauerkranz", *((("#7d6a5f", "#b9a288", "#e2cfa9")) if P else ("#40383f", "#6e646c", "#a09494")), 0.10, 3)
    kit["joint"] = flat("Fugen", "#8a7060" if P else "#4a4049")
    kit["roofline"] = flat("Schindelfugen", "#14585c" if P else "#7a1524")
    kit["grass"] = toon("Gras", "#3f5f34", "#6f9345", "#a8bd5c", 0.12, 5)
    kit["rock"] = toon("Fels", "#665b5c", "#9b8f88", "#cfc3ae", 0.14, 4)
    kit["dark"], kit["glow"] = flat("Dunkel", "#2a1518"), flat("Fensterlicht", "#ffd766")
    kit["flame"], kit["ember"] = flat("Flamme", "#ffb52e"), flat("Glut", "#fff0a8")
    return kit


def joints(ob, view, kit, root, spots, w=0.16, h=0.10):
    """Einzelne angedeutete Mauersteine statt eines vollen Rasters."""
    ink = Inker(ob, view, kit, root, "joint")
    right = V((view.y, -view.x, 0)).normalized()
    for c in spots:
        c = V(c)
        ink.stroke([c, c + right * w * 0.5, c + right * w], 0.010)
        ink.stroke([c + right * w, c + right * w - V((0, 0, h * 0.5)), c + right * w - V((0, 0, h))], 0.009)
        ink.stroke([c - V((0, 0, h)) + right * w * 0.25, c - V((0, 0, h)) + right * w * 0.6, c - V((0, 0, h)) + right * w], 0.008)
    ink.done()


def round_tower(kit, root, view, x, y, r, h, seed, roof=1.2, slits=(0.62,), glow=True):
    q = lambda a, rr, z: V((x + math.cos(a) * rr, y + math.sin(a) * rr, z))
    t = Part("Turm", "wall", 0.030)
    t.tube([(x, y, z * h) for z in (-0.02, 0.03, 0.10, 0.5, 0.86, 0.90, 0.94, 1.0)],
           [r * k for k in (1.24, 1.22, 1.08, 1.0, 1.0, 1.10, 1.19, 1.19)], 1, None, 36)
    ob = t.build(root, kit)
    rr = rng(seed)
    front = math.atan2(-view.y, -view.x)
    joints(ob, view, kit, root, [q(front + rr.uniform(-0.9, 0.7), r, h * z) for z in (0.17, 0.27, 0.36, 0.47, 0.55, 0.66, 0.76, 0.83)], r * 0.36, r * 0.20)
    mer = Part("Zinnen", "wall2", 0.020)
    n = 12
    for i in range(n):
        a = 2 * math.pi * i / n
        mer.box(q(a, r * 1.10, h + r * 0.15), (r * 0.20, r * 0.34, r * 0.34), Matrix.Rotation(a, 3, "Z"))
    mer.build(root, kit)
    for z in slits:
        a = front + 0.10
        s = Part("Schartenrahmen", "wall2", 0.012)
        s.ell(q(a, r * 0.96, h * z), (0.10, r * 0.20, r * 0.36), Matrix.Rotation(a, 3, "Z"))
        s.build(root, kit)
        d = Part("Scharte", "glow" if glow else "dark", 0, shadow=False)
        d.ell(q(a, r * 1.06, h * z), (0.10, r * 0.085, r * 0.24), Matrix.Rotation(a, 3, "Z"))
        d.build(root, kit)
    if roof:
        cone(kit, root, view, x, y, r * 1.16, h + r * 0.20, roof)


def cone(kit, root, view, x, y, r, z, h):
    c = Part("Kegeldach", "team", 0.030)
    prof = ((-0.02, 0.55), (0.0, 1.06), (0.05, 1.04), (0.35, 0.60), (0.70, 0.26), (0.95, 0.05), (1.0, 0.02))
    c.tube([(x, y, z + h * t) for t, _ in prof], [r * k for _, k in prof], 1, None, 36)
    ob = c.build(root, kit)
    ink = Inker(ob, view, kit, root, "roofline")
    front = math.atan2(-view.y, -view.x)
    for j, t in enumerate((0.13, 0.27, 0.41, 0.55, 0.69)):
        rad = r * (1.02 - t * 1.08) * 0.99
        n = 7
        for i in range(n):
            a = front + (i - (n - 1) / 2 + 0.5 * (j % 2)) * 0.36
            ps = [V((x + math.cos(b) * rad, y + math.sin(b) * rad, z + h * (t - dz))) for b, dz in ((a - 0.15, 0.0), (a - 0.07, 0.030), (a + 0.07, 0.030), (a + 0.15, 0.0))]
            ink.stroke(ps, 0.012)
    ink.done()
    k = Part("Dachknauf", "gold", 0.014)
    k.ell((x, y, z + h * 1.02), 0.055).lock((x, y, z + h * 1.04), (x, y, z + h * 1.04 + 0.20), 0.026)
    k.build(root, kit)


def banner(kit, root, M, w, h):
    """Haengendes Wappentuch in der yz-Ebene von M (Oberkante im Ursprung)."""
    m3 = M.to_3x3()
    out = [(-w, 0.0), (w, 0.0), (w, -h * 0.5), (w, -h * 0.82), (w * 0.5, -h * 0.90), (0.0, -h), (-w * 0.5, -h * 0.90), (-w, -h * 0.82), (-w, -h * 0.5)]
    C = Matrix.Translation(V((0, 0, -h * 0.45)))
    b = Part("Bannersaum", "gold", 0.018)
    b.plate(M @ C, [(y, z + h * 0.45) for y, z in out], 0.02, 0.01).build(root, kit)
    f = Part("Bannertuch", "team", 0, shadow=False)
    f.plate(M @ C @ Matrix.Translation(V((0.014, 0, 0.0))), [(y * 0.82, (z + h * 0.45) * 0.88) for y, z in out], 0.01, 0.012).build(root, kit)
    rod = Part("Bannerstange", "wood", 0.012)
    rod.tube([M @ V((0.0, -w * 1.18, 0.01)), M @ V((0.0, w * 1.18, 0.01))], [0.026, 0.026], 1, m3 @ V((1, 0, 0)), 10).build(root, kit)
    sun_sign(lambda part: part.build(root, kit), M @ Matrix.Translation(V((0.040, 0, -h * 0.42))), w * 0.66)


def base(kit):
    root, view = root_at(0)
    G = Matrix.Rotation(math.radians(-72), 4, "Z")   # Torfront: x = Normale, y = nach rechts
    g = lambda *a: G @ V(a)
    G3 = G.to_3x3()
    # Bergfried hinten
    round_tower(kit, root, view, -0.42, 0.95, 0.56, 2.45, 4, 1.05, (0.80,))
    hall = Part("Palas", "wall", 0.028)
    hall.box((0.55, 0.85, 1.0), (1.0, 0.7, 2.0)).build(root, kit)
    roof = Part("Palasdach", "team", 0.028)
    bm = roof.bm
    v = [bm.verts.new(c) for c in ((-0.02, 0.45, 2.0), (1.14, 0.45, 2.0), (1.14, 1.28, 2.0), (-0.02, 1.28, 2.0), (0.10, 0.86, 2.62), (1.02, 0.86, 2.62))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)):
        bm.faces.new([v[i] for i in f])
    roof.build(root, kit)
    # Torhaus
    wall = Part("Torhaus", "wall", 0.032)
    wall.box(g(0, 0, 0.92), (0.75, 1.75, 1.88), G3)
    wall_ob = wall.build(root, kit)
    ledge = Part("Gesims", "wall2", 0.022)
    ledge.box(g(0.02, 0, 1.80), (0.92, 1.70, 0.13), G3)
    for i in range(5):
        ledge.box(g(0.40, -0.62 + i * 0.31, 2.00), (0.16, 0.19, 0.30), G3)
        ledge.box(g(0.40, -0.62 + i * 0.31, 1.68), (0.12, 0.10, 0.14), G3)
    ledge.build(root, kit)
    r = rng(9)
    joints(wall_ob, view, kit, root, [g(0.38, y, z) for y, z in ((-0.62, 0.45), (-0.60, 1.30), (0.42, 1.36), (0.50, 0.50), (0.48, 0.92), (-0.66, 0.86))], 0.17, 0.10)
    door = Part("Toroeffnung", "dark", 0, shadow=False)
    door.box(g(0.36, 0, 0.42), (0.06, 0.70, 0.86), G3)
    door.ell(g(0.36, 0, 0.84), (0.03, 0.35, 0.37), G3)
    door.build(root, kit)
    grid = Part("Fallgitter", "steel", 0.013)
    for y in (-0.23, -0.08, 0.08, 0.23):
        top = 0.84 + math.sqrt(max(0, 0.36 ** 2 - y * y))
        grid.lock(g(0.41, y, top), g(0.41, y, 0.30), 0.036, (0, 0, 0), 0.8, G3 @ V((1, 0, 0)), 0.05)
    for z in (0.60, 0.82, 1.02):
        half = 0.33 if z < 0.85 else 0.29
        grid.tube([g(0.415, -half, z), g(0.415, half, z)], [0.026, 0.026], 1, None, 8)
    grid.build(root, kit)
    arch = Part("Torbogen", "wall2", 0.022)
    for y in (-0.42, 0.42):
        for i in range(4):
            arch.box(g(0.41, y, 0.10 + i * 0.205), (0.16, 0.17 + 0.03 * (i % 2), 0.185), G3)
    for i in range(7):
        a = math.pi * (i + 0.5) / 7
        arch.box(g(0.41, math.cos(a) * 0.42, 0.86 + math.sin(a) * 0.43), (0.17, 0.19, 0.175), G3 @ Matrix.Rotation(a, 3, "X"))
    arch.build(root, kit)
    # Flankentuerme
    a, b = g(0.05, -1.02, 0), g(0.05, 1.02, 0)
    round_tower(kit, root, view, a.x, a.y, 0.50, 2.02, 2, 0.98, (0.40,))
    round_tower(kit, root, view, b.x, b.y, 0.46, 1.72, 3, 0.86, (0.38,))
    for y, z in ((-0.98, 1.66), (1.04, 1.40)):
        q = g(0.58, y, z)
        banner(kit, root, Matrix.Translation(q) @ G, 0.19, 0.62)
    # Fahne auf dem Bergfried, weht zur Bildmitte
    pole = Part("Fahnenstange", "wood", 0.016)
    x, y, z = -1.62, -0.10, 2.72
    log(pole, (x, y, 0.4), (x, y, z + 1.05), 0.038, 3)
    pole.build(root, kit)
    fl = Part("Banner", "team", 0.024)
    fl.tube(*resample([(x, y - 0.03, z + 0.82), (x + 0.24, y - 0.07, z + 0.79), (x + 0.48, y - 0.02, z + 0.83), (x + 0.72, y - 0.06, z + 0.78)], [0.20, 0.20, 0.185, 0.17], 6), 0.13, (0, 1, 0), 24)
    fl.build(root, kit)
    M = Matrix.Translation(V((x + 0.34, y - 0.10, z + 0.81))) @ Matrix.Rotation(math.radians(-90), 4, "Z")
    sun_sign(lambda part: part.build(root, kit), M, 0.125, "eye")
    st = Part("Findlinge", "rock", 0.024, remesh=0.028, smooth=4)
    rocks(st, ((-1.72, -0.55, 0.24, 0.8), (-1.45, -0.80, 0.16, 0.75), (-0.30, -0.98, 0.15, 0.7), (1.62, -0.30, 0.22, 0.85), (1.42, -0.62, 0.14, 0.7)))
    st.build(root, kit)
    step = Part("Schwelle", "rock", 0.020)
    step.box(g(0.58, 0, 0.035), (0.42, 0.98, 0.09), G3).build(root, kit)
    t = g(0.78, 0.68, 0)
    torch(root, kit, t.x, t.y, 0.66)
    tufts(root, kit, ((-1.86, -0.62), (-0.98, -0.86), (-0.42, -1.05), (0.98, -0.92), (1.78, -0.35)))


def tower_foot(root, kit, w=0.60):
    st = Part("Sockel", "rock", 0.024, remesh=0.022, smooth=4)
    r = rng(int(w * 100) + 5)
    for i in range(9):
        a = 2 * math.pi * i / 9
        q = r.uniform(0.12, 0.18)
        st.ell((math.cos(a) * w, math.sin(a) * w * 0.55, 0.05), (q, q * 0.9, q * 0.70))
    st.ell((0, 0, 0.03), (w * 1.02, w * 0.6, 0.12))
    st.build(root, kit)
    tufts(root, kit, ((-w * 0.95, -0.30), (w * 0.85, -0.34)), 0.17)


def tower(kit, which):
    root, view = root_at(28)
    done = lambda part: part.build(root, kit)
    if which == 1:  # Pfeilturm mit Holzgalerie
        tower_foot(root, kit, 0.56)
        round_tower(kit, root, view, 0, 0, 0.40, 1.16, 7, 0, (0.46,))
        gal = Part("Galerie", "wood", 0.022)
        n = 14
        for i in range(n):
            a = 2 * math.pi * i / n
            o = V((math.cos(a), math.sin(a), 0))
            gal.box(o * 0.53 + V((0, 0, 1.38)), (0.07, 0.235, 0.50 + 0.03 * (i % 2)), Matrix.Rotation(a, 3, "Z"))
        done(gal)
        rail = Part("Galeriereif", "darkwood", 0.014)
        for z in (1.19, 1.56):
            rail.tube(ring(lambda a: V((math.cos(a) * 0.575, math.sin(a) * 0.575, z)), 32), [0.034] * 33, 1, (0, 0, 1), 10)
        for i in range(6):
            a = 2 * math.pi * i / 6 + 0.3
            rail.tube([(math.cos(a) * 0.48, math.sin(a) * 0.48, 1.56), (math.cos(a) * 0.48, math.sin(a) * 0.48, 1.84)], [0.040, 0.040], 1, None, 10)
        done(rail)
        core = Part("Galeriedunkel", "dark", 0, shadow=False)
        core.tube([(0, 0, 1.46), (0, 0, 1.84)], [0.36, 0.36])
        done(core)
        cone(kit, root, view, 0, 0, 0.62, 1.79, 0.58)
        ar = Part("Pfeile", "wood", 0.010)
        hd = Part("Pfeilspitzen", "steel", 0.013)
        for y, z in ((-0.30, 1.68), (0.0, 1.72), (0.26, 1.66)):
            ar.tube([(0.42, y, z), (0.86, y, z + 0.03)], [0.017, 0.017], 1, None, 8)
            hd.lock((0.83, y, z + 0.028), (1.00, y, z + 0.04), 0.050, (0, 0, 0), 0.5, (0, 1, 0), 0.3)
        done(ar)
        done(hd)
    elif which == 2:  # Turmballiste
        tower_foot(root, kit, 0.64)
        round_tower(kit, root, view, 0, 0, 0.50, 0.72, 8, 0, ())
        n = V((-0.10, -0.99, 0)).normalized()
        n = V((-view.x, -view.y, 0)).normalized()
        banner(kit, root, Matrix.Translation(n * 0.56 + V((0, 0, 0.60))) @ n.to_track_quat("X", "Z").to_matrix().to_4x4(), 0.15, 0.42)
        post = Part("Drehsaeule", "darkwood", 0.020)
        post.tube([(0, 0, 0.70), (0, 0, 1.24)], [0.13, 0.10], 1, None, 16)
        for s in (-1, 1):
            post.tube([(s * 0.30, 0, 0.76), (s * 0.06, 0, 1.10)], [0.05, 0.045], 1, None, 10)
        done(post)
        crossbow(done, Matrix.Translation(V((0.02, 0, 1.32))) @ Matrix.Rotation(math.radians(-9), 4, "Y") @ Matrix.Diagonal((1.0, 1.0, 1.0, 1)))
    else:  # Tribok
        tower_foot(root, kit, 0.70)
        w = Part("Gestell", "wood", 0.024)
        for y in (-0.30, 0.30):
            log(w, (-0.55, y, 0.12), (0.02, y, 1.32), 0.066, y)
            log(w, (0.58, y, 0.12), (-0.02, y, 1.32), 0.066, y + 2)
            log(w, (-0.74, y, 0.15), (0.78, y, 0.15), 0.064, y + 4)
            log(w, (-0.32, y, 0.62), (0.34, y, 0.62), 0.046, y + 5)
        log(w, (0, -0.42, 1.28), (0, 0.42, 1.28), 0.062, 1)
        done(w)
        a, b = V((0.46, 0, 0.98)), V((-1.00, 0, 2.18))
        arm = Part("Wurfbaum", "darkwood", 0.024)
        arm.tube([a, a.lerp(b, 0.35), b], [0.085, 0.072, 0.036], 1, None, 14)
        done(arm)
        bd = Part("Taue", "rope", 0.013)
        for t in (0.12, 0.45, 0.65, 0.85):
            binding(bd, a.lerp(b, t), b - a, 0.092 - 0.035 * t, 3, 0.035)
        s0, s1 = b, V((-0.90, 0, 1.34))
        for dy in (-0.05, 0.05):
            bd.tube([s0, s1 + V((dy * 0.8, dy, 0))], [0.014, 0.014], 1, None, 8)
        done(bd)
        sl = Part("Schleudertasche", "leather", 0.018)
        sl.ell(s1 - V((0, 0, 0.03)), (0.17, 0.14, 0.09))
        done(sl)
        st = Part("Wurfstein", "rock", 0.022, remesh=0.018, smooth=3)
        st.ell(s1 + V((0, -0.02, 0.05)), (0.135, 0.125, 0.12)).ell(s1 + V((0.03, -0.05, 0.08)), 0.09)
        done(st)
        box = Part("Gegengewicht", "darkwood", 0.024)
        box.box(a + V((0.06, 0, -0.30)), (0.42, 0.40, 0.40))
        done(box)
        iron = Part("Beschlag", "steel", 0.014)
        for z in (-0.14, -0.46):
            iron.box(a + V((0.06, 0, z)), (0.45, 0.43, 0.055))
        iron.tube([a + V((0.03, 0, 0)), a + V((0.06, 0, -0.12))], [0.03, 0.03], 1, None, 8)
        done(iron)
        n = V((0, -1, 0))
        sun_sign(done, Matrix.Translation(a + V((0.06, -0.225, -0.30))) @ n.to_track_quat("X", "Z").to_matrix().to_4x4(), 0.13)
        fp = Part("Wimpelstock", "wood", 0.013)
        log(fp, (0.0, -0.34, 1.25), (-0.01, -0.34, 1.90), 0.024, 1)
        done(fp)
        f = Part("Wimpel", "team", 0.018)
        f.lock((0.0, -0.34, 1.82), (0.42, -0.36, 1.75), 0.115, (0, 0, 0.03), 0.18, (0, 1, 0), 0.12)
        done(f)


# ============================================================ Schlachtfeld
def poly(kit, key, pts, y, line=None, w=0.018):
    """Flache, umrandete Flaeche fuer ferne Haeuser und Tuerme."""
    me = bpy.data.meshes.new(key)
    me.from_pydata([(x, y, z) for x, z in pts], [], [tuple(range(len(pts)))])
    me.materials.append(kit[key])
    ob = bpy.data.objects.new(key, me)
    ob.visible_shadow = False
    bpy.context.collection.objects.link(ob)
    if line:
        p = Part("Kontur", line, 0, shadow=False)
        for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
            p.tube([(x0, y - 0.01, z0), ((x0 + x1) / 2, y - 0.01, (z0 + z1) / 2 + 0.004), (x1, y - 0.01, z1)], [w * 0.8, w, w * 0.7], 1, (0, 1, 0), 6)
        p.build(None, kit)


def tree(kit, x, z, y, s, seed, keys=("trunk", "leaf")):
    r = rng(seed)
    t = Part("Stamm", keys[0], 0.020 * s ** 0.5, remesh=0.028 * s, smooth=4)
    t.limb([(x, y, z - 0.1), (x + 0.05 * s, y, z + 0.6 * s), (x + 0.02 * s, y, z + 1.2 * s)], [0.17 * s, 0.12 * s, 0.08 * s])
    for g in (-1, 1):
        t.limb([V((x + 0.04 * s, y, z + 0.7 * s)), (x + g * 0.45 * s, y, z + 1.2 * s)], [0.08 * s, 0.05 * s])
    t.build(None, kit)
    c = Part("Krone", keys[1], 0.024 * s ** 0.5, remesh=0.040 * s, smooth=3)
    for dx, dz, w in ((-0.55, 1.35, 0.42), (0.55, 1.40, 0.42), (0.0, 1.55, 0.52), (-0.32, 1.88, 0.40), (0.34, 1.95, 0.38), (0.02, 2.22, 0.34)):
        c.ell((x + dx * s, y, z + dz * s), (w * s, 0.3 * s, w * 0.80 * s))
        for _ in range(6):
            a = r.uniform(0, 6.28)
            c.ell((x + (dx + math.cos(a) * w * 0.80) * s, y - 0.1 * s, z + (dz + math.sin(a) * w * 0.62) * s), 0.15 * s)
    c.build(None, kit)


def house(kit, x, z, y, s, roof="roofred"):
    q = lambda *pts: [(x + a * s, z + b * s) for a, b in pts]
    poly(kit, "plaster", q((-0.5, 0), (0.5, 0), (0.5, 0.55), (-0.5, 0.55)), y, "nearline", 0.016 * s ** 0.5)
    poly(kit, roof, q((-0.62, 0.50), (0.62, 0.50), (0.42, 1.05), (-0.42, 1.05)), y - 0.02, "nearline", 0.018 * s ** 0.5)
    b = Part("Fachwerk", "beam", 0, shadow=False)
    for (a0, b0), (a1, b1) in (((-0.5, 0.03), (0.5, 0.03)), ((-0.17, 0), (-0.17, 0.5)), ((0.17, 0), (0.17, 0.5)), ((-0.5, 0.28), (-0.17, 0.28)),
                               ((0.17, 0.05), (0.5, 0.5)), ((-0.47, 0), (-0.47, 0.5)), ((0.47, 0), (0.47, 0.5))):
        b.tube([(x + a0 * s, y - 0.03, z + b0 * s), (x + a1 * s, y - 0.03, z + b1 * s)], [0.028 * s] * 2, 1, (0, 1, 0), 6)
    b.build(None, kit)
    poly(kit, "beam", q((-0.10, 0), (0.10, 0), (0.10, 0.32), (0.0, 0.38), (-0.10, 0.32)), y - 0.04)
    poly(kit, "light", q((-0.41, 0.33), (-0.25, 0.33), (-0.25, 0.46), (-0.41, 0.46)), y - 0.04, "nearline", 0.010)
    poly(kit, "chimney", q((0.18, 0.92), (0.32, 0.92), (0.32, 1.22), (0.18, 1.22)), y + 0.01, "nearline", 0.014 * s ** 0.5)


def background():
    kit = {
        "ink": flat("Tusche fern", "#4a4238", ink=True), "line": flat("Linie", "#6f6650"),
        "farline": flat("Linie fern", "#8fa3b4"), "midline": flat("Linie mittel", "#7f8c5e"), "nearline": flat("Linie nah", "#5d4a38"),
        "sky": bands("Himmel", ["#fdeccb", "#fbe8c8", "#eee6cc", "#d8e0d2", "#c1d8d8", "#abcfdb", "#97c4da", "#86b8d4"], 4.8, 8.4, 0.16, 0.22),
        "cloud": flat("Wolke", "#fffaf0"), "cloud2": flat("Wolkenschatten", "#e3dcd6"),
        "snow": bands("Schnee", ["#dfe6ea", "#e8edee", "#f3f4f0", "#fcfaf3"], 5.4, 7.2, 0.3, 1.2),
        "far": bands("Gebirge", ["#c3d0cc", "#b3c5c9", "#a4b9c4", "#97adbd"], 4.6, 7.0, 0.3, 0.9),
        "far2": bands("Vorberge", ["#c4d3b4", "#b7caae", "#abc0aa", "#a0b7a6"], 4.4, 5.9, 0.25, 0.7),
        "castle": bands("Fernburg", ["#b9b8ac", "#c9c5b4", "#d5cfbc"], 5.4, 7.0, 0.2, 1.2), "castleroof": flat("Fernburgdach", "#8d9fae"),
        "mid": bands("Huegel", ["#bccb7c", "#b0c274", "#a5b96d", "#9bb068"], 3.8, 5.5, 0.25, 0.5),
        "field": bands("Feld", ["#e3cc7a", "#dcc06c", "#e8d488"], 3.9, 5.3, 0.3, 1.5), "field2": bands("Acker", ["#c9b06c", "#bfa463", "#d2bb78"], 3.9, 5.3, 0.3, 1.5),
        "near": bands("Wiese", ["#a9bb5c", "#b7c566", "#c5cf72", "#d2d880"], 2.9, 4.6, 0.22, 0.5),
        "path": bands("Pfad", ["#c5a070", "#d5b17f", "#e2c291", "#ebcf9f"], 2.25, 3.1, 0.12, 0.6),
        "front": bands("Vordergrund", ["#3f5a30", "#4c6a37", "#5a7a3e", "#6b8a47"], 1.0, 2.5, 0.2, 0.7),
        "trunk": toon("Stamm", "#5f4232", "#8c6446", "#b68b60", 0.12, 4), "leaf": toon("Laub", "#4c7045", "#7a9d50", "#b2c46a", 0.16, 2.2),
        "leafgold": toon("Laub Herbst", "#b06a2c", "#dc9a3c", "#f3c763", 0.16, 2.2),
        "trunkfar": toon("Stamm fern", "#8f7a5c", "#a48e6b", "#bda781", 0.12, 4), "leaffar": toon("Laub fern", "#7f9a62", "#98af6c", "#b7c680", 0.16, 2.4),
        "rock": toon("Fels", "#7d736b", "#a89c8c", "#d6c9ae", 0.16, 2.0), "wood": toon("Zaunholz", "#6a4632", "#98694a", "#c4946a", 0.14, 5),
        "hay": toon("Heu", "#a87a34", "#d9ab4c", "#f5d580", 0.2, 6), "bush": toon("Busch", "#4a6b3d", "#73934b", "#a5b85f", 0.16, 3),
        "plaster": bands("Putz", ["#ead9b4", "#f4e7c6", "#fbf2d8"], 4.0, 5.4, 0.2, 2.0), "roofred": bands("Ziegel", ["#b8603f", "#c97048", "#d88457"], 4.4, 6.0, 0.2, 2.4),
        "roofstraw": bands("Stroh", ["#b98c46", "#caa056", "#dcb76c"], 4.4, 6.0, 0.2, 2.4), "beam": flat("Balken", "#7a5238"), "light": flat("Fenster", "#ffe08a"),
        "chimney": flat("Kamin", "#b49a86"), "sail": flat("Segel", "#fdf6e2"),
        "tuft": flat("Gras", "#7f9a48"), "tuft2": flat("Gras vorn", "#314a28"), "pebble": toon("Kiesel", "#8d7a66", "#c0aa8c", "#e6d5b4", 0.1, 4),
        "poppy": flat("Mohn", "#e2593f"), "daisy": flat("Margerite", "#fff8e6"), "daisyc": flat("Margeritenmitte", "#f2b53a"),
    }
    n = lambda x, *w: sum(a * math.sin(x * f + p) for a, f, p in w)
    ridge(kit, "Himmel", lambda x: 9.2, 9, "sky", n=2)
    for x, z, s, seed in ((-6.2, 7.75, 0.95, 1), (-3.0, 7.10, 0.70, 2), (0.9, 7.75, 1.0, 3), (5.2, 7.25, 0.9, 4), (7.4, 6.55, 0.6, 5)):
        r = rng(seed)
        puffs = [(r.uniform(-1.1, 1.1) * s, r.uniform(0, 0.20) * s, r.uniform(0.18, 0.34) * s) for _ in range(10)]
        for key, y, dz in (("cloud2", 7.8, -0.08), ("cloud", 7.7, 0)):
            c = Part("Wolke", key, 0, shadow=False)
            c.ell((x, y, z + dz * s), (1.55 * s, 0.01, 0.11 * s))
            for dx, dy, q in puffs:
                c.ell((x + dx, y, z + dy + dz * s), (q * 1.4, 0.01, q))
            c.build(None, kit)
    peaks = ((-6.6, 1.5, 1.7), (-4.5, 2.1, 1.9), (-1.5, 1.5, 1.9), (3.1, 1.2, 1.7), (5.6, 2.2, 2.0), (7.8, 1.6, 1.7))
    alp = lambda x: 4.9 + max(h * max(0, 1 - abs(x - c) / w) for c, h, w in peaks) + 0.06 * math.sin(x * 7) + 0.03 * math.sin(x * 17)
    ridge(kit, "Gebirge", alp, 7, "far", "farline", 0.024)
    for c, h, w in peaks:  # Schneekappen mit gezacktem Rand
        if h < 1.4:
            continue
        xs = [c + w * 0.36 * (i / 12 - 1) for i in range(25)]
        top = [(x, alp(x)) for x in xs]
        low = [(x, min(alp(x), 4.9 + h * 0.70 + (0.13 if i % 4 < 2 else -0.08) * h * 0.5)) for i, x in enumerate(xs)][::-1]
        poly(kit, "snow", top + low[1:-1], 6.9)
    ridge(kit, "Vorberge", lambda x: 5.0 + n(x, (0.26, 0.8, 1.2), (0.10, 1.9, 0.4), (0.02, 8, 0)) + 0.75 * math.exp(-((x - 0.2) / 1.1) ** 2), 6, "far2", "farline", 0.022)
    # Burg auf dem Berg
    cx, cz = 0.2, 5.78
    for x, w, h, roof in ((-0.62, 0.15, 0.62, 0.36), (0.66, 0.14, 0.52, 0.32), (0.18, 0.20, 1.02, 0.46), (-0.22, 0.13, 0.80, 0.36)):
        poly(kit, "castle", [(cx + x - w, cz - 0.2), (cx + x + w, cz - 0.2), (cx + x + w, cz + h), (cx + x - w, cz + h)], 5.9, "farline", 0.014)
        poly(kit, "castleroof", [(cx + x - w * 1.3, cz + h), (cx + x + w * 1.3, cz + h), (cx + x, cz + h + roof)], 5.88, "farline", 0.012)
    wall = [(cx - 0.66, cz - 0.3), (cx + 0.70, cz - 0.3)]
    for i in range(9):
        x = cx + 0.70 - i * 0.17
        wall += [(x, cz + 0.30 + 0.07 * (i % 2 == 0)), (x - 0.17, cz + 0.30 + 0.07 * (i % 2 == 0))]
    poly(kit, "castle", wall, 5.86, "farline", 0.013)
    hill = lambda x: 4.55 + n(x, (0.22, 0.62, 2.6), (0.09, 1.6, 0.8), (0.012, 9, 0))
    ridge(kit, "Huegel", hill, 5, "mid", "midline", 0.026)
    for x0, x1, k, sl in ((-3.9, -2.5, "field", 0.35), (-2.4, -1.3, "field2", 0.30), (1.6, 3.0, "field", -0.3), (3.1, 4.0, "field2", -0.32)):
        poly(kit, k, [(x0, hill(x0) - 0.55), (x1, hill(x1) - 0.62), (x1 + sl, hill(x1 + sl) - 0.10), ((x0 + x1) / 2 + sl, hill((x0 + x1) / 2 + sl) - 0.07), (x0 + sl, hill(x0 + sl) - 0.10)], 4.95, "midline", 0.014)
    for i in range(20):
        x = -8.0 + i * 0.84 + 0.2 * math.sin(i * 5.1)
        if -4.4 < x < -1.0 or 1.4 < x < 4.2:
            continue
        tree(kit, x, hill(x) - 0.10, 4.7, 0.25 + 0.05 * math.sin(i * 3.3), i, ("trunkfar", "leaffar"))
    # Windmuehle
    mx, mz = -4.75, 4.52
    poly(kit, "plaster", [(mx - 0.36, mz - 0.1), (mx + 0.36, mz - 0.1), (mx + 0.23, mz + 1.05), (mx - 0.23, mz + 1.05)], 4.5, "nearline", 0.016)
    poly(kit, "roofred", [(mx - 0.31, mz + 1.02), (mx + 0.31, mz + 1.02), (mx + 0.10, mz + 1.42), (mx - 0.10, mz + 1.42)], 4.48, "nearline", 0.016)
    poly(kit, "beam", [(mx - 0.10, mz - 0.1), (mx + 0.10, mz - 0.1), (mx + 0.10, mz + 0.22), (mx - 0.10, mz + 0.22)], 4.46)
    poly(kit, "light", [(mx - 0.07, mz + 0.50), (mx + 0.07, mz + 0.50), (mx + 0.07, mz + 0.66), (mx - 0.07, mz + 0.66)], 4.46, "nearline", 0.010)
    for i in range(4):
        a = 0.42 + i * math.pi / 2
        d, e = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        c = V((mx, 0, mz + 1.14))
        P = [c + d * 0.20, c + d * 0.95, c + d * 0.95 + e * 0.20, c + d * 0.20 + e * 0.16]
        poly(kit, "sail", [(q.x, q.z) for q in P], 4.42, "nearline", 0.013)
        arm = Part("Fluegel", "beam", 0, shadow=False)
        arm.tube([(c.x, 4.40, c.z), (c.x + d.x, 4.40, c.z + d.z)], [0.024, 0.016], 1, (0, 1, 0), 6).build(None, kit)
    near = lambda x: 3.86 + n(x, (0.15, 0.8, 0.9), (0.06, 2.1, 1.3), (0.012, 11, 0)) + 0.25 * (abs(x) / 8) ** 2
    ridge(kit, "Wiese", near, 4, "near", "midline", 0.026)
    # Dorf
    for x, z, s, roof in ((1.35, 4.12, 0.86, "roofstraw"), (3.45, 3.98, 1.0, "roofstraw"), (2.40, 3.88, 1.16, "roofred")):
        house(kit, x, z, 4.2 - z * 0.12, s, roof)
    # Heuhaufen, Zaun
    hay = Part("Heuhaufen", "hay", 0.024, remesh=0.03, smooth=3)
    for x, s in ((-2.35, 1.0), (-1.45, 0.78)):
        for q, rr in ((0.0, 0.44), (0.18, 0.37), (0.36, 0.28), (0.52, 0.17)):
            hay.ell((x, 3.2, 3.60 + q * s), (rr * s, 0.2, 0.20 * s))
    hay.build(None, kit)
    f = Part("Zaun", "wood", 0.018)
    for x0, k in ((-0.55, 6), (4.15, 4)):
        for i in range(k):
            x = x0 + i * 0.36
            f.tube([(x, 3.0, 3.38), (x + 0.01, 3.0, 3.66), (x + 0.015 * (-1) ** i, 3.0, 3.86)], [0.045, 0.042, 0.034], 1, (0, 1, 0), 10)
        for z in (3.56, 3.73):
            f.tube([(x0 - 0.14, 2.95, z - 0.02), (x0 + (k - 1) * 0.18, 2.95, z + 0.015), (x0 + (k - 1) * 0.36 + 0.14, 2.95, z - 0.01)], [0.030, 0.034, 0.030], 1, (0, 1, 0), 10)
    f.build(None, kit)
    st = Part("Felsen", "rock", 0.026, remesh=0.034, smooth=4)
    for x, z, w, h in ((-5.05, 3.60, 0.34, 0.24), (-3.35, 3.56, 0.26, 0.18), (5.35, 3.60, 0.36, 0.24)):
        st.ell((x, 3.0, z), (w, 0.3, h))
    st.build(None, kit)
    for x, z, s, sd, leaf in ((-6.45, 3.62, 1.42, 11, "leaf"), (6.45, 3.64, 1.46, 12, "leaf"), (-7.85, 3.7, 1.05, 13, "leafgold"), (7.95, 3.7, 1.10, 14, "leafgold"), (-3.75, 3.72, 0.62, 15, "leafgold")):
        tree(kit, x, z, 2.6 if s > 0.8 else 3.3, s, sd, ("trunk", leaf))
    b = Part("Buesche", "bush", 0.022, remesh=0.034, smooth=3)
    r = rng(31)
    for x in (-5.7, -4.2, -0.9, 3.3, 5.8, 7.2):
        for _ in range(6):
            q = r.uniform(0.12, 0.20)
            b.ell((x + r.uniform(-0.34, 0.34), 2.4, 3.46 + r.uniform(0, 0.10)), (q * 1.2, q, q))
    b.build(None, kit)
    grass(kit, "tuft", 2.2, lambda x, r: r.uniform(3.10, 3.36), 70, 0.13, 5)
    for key, seed, k in (("poppy", 3, 26), ("daisy", 4, 24)):
        fl, r = Part("Blumen", key, 0, shadow=False), rng(seed)
        eye = Part("Blumenmitte", "daisyc", 0, shadow=False)
        for _ in range(k):
            x, z = r.uniform(-8, 8), r.choice((r.uniform(3.18, 3.42), r.uniform(2.12, 2.34)))
            y = 2.1 if z > 3 else 0.5
            for i in range(5):
                a = i * 1.257
                fl.ell((x + math.cos(a) * 0.030, y, z + math.sin(a) * 0.030), (0.026, 0.01, 0.026))
            eye.ell((x, y - 0.03, z), (0.016, 0.01, 0.016))
        fl.build(None, kit)
        eye.build(None, kit)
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
