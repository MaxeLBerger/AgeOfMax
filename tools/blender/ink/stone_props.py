"""Steinzeit-Kulisse im Tusche-Look: Mammuthaus, drei Verteidigungen, Schlachtfeld.

blender -b --factory-startup -P tools/blender/ink/stone_props.py -- --out DIR --what base|towers|background
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inkkit import Inker, Part, V, clear_figure, flat, lin, resample, reset, rng, stage, toon  # noqa: E402
from stone import palette  # noqa: E402


def root_at(yaw):
    root = bpy.data.objects.new("Kulisse", None)
    bpy.context.collection.objects.link(root)
    root.rotation_euler[2] = -math.radians(yaw)
    bpy.context.view_layer.update()
    return root, Matrix.Rotation(math.radians(yaw), 3, "Z") @ V((0, 1, 0))


def props_kit(side):
    kit = palette(side, "clubman")
    kit["grass"] = toon("Gras", "#4c5a2c", "#7f8f3e", "#b4b856", 0.12, 5)
    kit["rock"] = toon("Fels", "#6a5a55", "#a08d7c", "#d2bf9f", 0.14, 4)
    kit["dark"] = flat("Dunkel", "#2a1518")
    kit["flame"], kit["ember"] = flat("Flamme", "#ffb52e"), flat("Glut", "#fff0a8")
    kit["patch"] = toon("Flicken", "#7a4f30", "#b07f4c", "#d3a56b", 0.12, 7)
    return kit


def rocks(part, spots):
    for x, y, r, sq in spots:
        part.ell((x, y, r * sq * 0.45), (r, r * 0.8, r * sq))
    return part


def tufts(root, kit, spots, h=0.22):
    g, r = Part("Grasbueschel", "grass", 0.014), rng(17)
    for x, y in spots:
        for i in range(6):
            a = (i - 2.5) * 0.30
            g.lock((x + a * 0.10, y, -0.01), (x + a * 0.34, y - 0.02, h * r.uniform(0.7, 1.15) * math.cos(a * 0.7)), 0.030, (0, 0, 0.02), 0.5, (0, 1, 0), 0.25)
    g.build(root, kit)


def torch(root, kit, x, y, h):
    p = Part("Fackel", "wood", 0.016)
    p.tube([(x, y, 0), (x + 0.01, y, h * 0.5), (x, y, h)], [0.050, 0.044, 0.052], 1, None, 12).build(root, kit)
    b = Part("Fackelbindung", "leather", 0.013)
    b.tube([(x, y, h - 0.05), (x, y, h + 0.02), (x, y, h + 0.09)], [0.066, 0.092, 0.082], 1, None, 14).build(root, kit)
    f = Part("Flamme", "flame", 0.018, shadow=False)
    for dx, t, w in ((-0.05, 0.24, 0.062), (0.05, 0.28, 0.062), (0.0, 0.42, 0.085)):
        f.lock((x + dx, y, h + 0.04), (x + dx * 0.4 + 0.02, y, h + 0.04 + t), w, (dx * 0.5, 0, 0), 0.8, (0, 1, 0), 0.3)
    f.build(root, kit)
    e = Part("Flammenkern", "ember", 0, shadow=False)
    e.lock((x, y - 0.09, h + 0.05), (x + 0.01, y - 0.09, h + 0.27), 0.045, (0, 0, 0), 0.5, (0, 1, 0), 0.3)
    e.build(root, kit)


def log(part, a, b, r, seed=0):
    a, b = V(a), V(b)
    n = 6
    part.tube([a.lerp(b, i / n) + V((0.012 * math.sin(i * 2.1 + seed), 0.0, 0.010 * math.cos(i * 1.7 + seed))) for i in range(n + 1)],
              [r * (1 + 0.07 * math.sin(i * 2.4 + seed)) for i in range(n + 1)], 1, None, 14)


def stake(part, a, b, r):
    a, b = V(a), V(b)
    part.tube([a, a.lerp(b, 0.45), a.lerp(b, 0.78), b], [r * 1.05, r, r * 0.95, 0.004], 1, None, 14)


def binding(part, c, axis, r, n=3, gap=0.045):
    c, axis = V(c), V(axis).normalized()
    for i in range(n):
        q = c + axis * (i - (n - 1) / 2) * gap
        part.tube([q - axis * gap * 0.5, q, q + axis * gap * 0.5], [r * 0.94, r * 1.05, r * 0.94], 1, axis.orthogonal(), 16)


def skull(root, kit, c, s=1.0):
    """Mammutschaedel, blickt nach vorn (+x): hohe Stirn, schraege Augenhoehlen, lange Stosszaehne."""
    c = V(c)
    q = lambda x, y, z: c + V((x, y, z)) * s
    b = Part("Schaedel", "bone", 0.026, remesh=0.020 * s, smooth=4)
    for g in (-1, 1):
        b.ell(q(-0.04, g * 0.13, 0.20), (0.24 * s, 0.22 * s, 0.24 * s))
        b.limb([q(0.13, g * 0.30, 0.10), q(0.21, g * 0.13, 0.03)], [0.075 * s, 0.070 * s])
        b.ell(q(0.05, g * 0.30, -0.12), (0.12 * s, 0.09 * s, 0.13 * s))
        b.limb([q(0.12, g * 0.13, -0.12), q(0.20, g * 0.17, -0.44)], [0.13 * s, 0.105 * s])
    b.ell(q(0.05, 0, -0.10), (0.18 * s, 0.17 * s, 0.24 * s))
    b.build(root, kit)
    h = Part("Schaedelhoehlen", "dark", 0, shadow=False)
    for g in (-1, 1):
        h.ell(q(0.165, g * 0.205, -0.035), (0.075 * s, 0.085 * s, 0.075 * s), Matrix.Rotation(g * 0.5, 3, "X"))
        h.ell(q(0.225, g * 0.035, -0.20), (0.030 * s, 0.022 * s, 0.060 * s), Matrix.Rotation(g * 0.35, 3, "X"))
    h.build(root, kit)
    t = Part("Stosszaehne", "bone", 0.024)
    for g in (-1, 1):
        t.tube(*resample([q(0.20, g * 0.17, -0.40), q(0.30, g * 0.40, -0.66), q(0.46, g * 0.66, -0.62), q(0.56, g * 0.74, -0.28)],
                         [0.092 * s, 0.086 * s, 0.064 * s, 0.008], 7))
    t.build(root, kit)


def base(kit):
    root, view = root_at(30)
    back = Part("Palisade", "wood", 0.022)
    r = rng(5)
    for i in range(7):
        x = -1.75 + i * 0.27
        stake(back, (x, 0.95 - 0.10 * i, 0), (x - 0.10, 0.95 - 0.10 * i, 1.35 + r.uniform(-0.15, 0.2)), 0.115)
    for i in range(3):
        stake(back, (1.15 + i * 0.24, 0.85 - i * 0.28, 0), (1.20 + i * 0.26, 0.85 - i * 0.28, 1.15 - i * 0.12), 0.105)
    back.build(root, kit)
    poles = Part("Zeltstangen", "wood", 0.021)
    for i, (x, y) in enumerate(((-0.95, -0.55), (-0.9, 0.6), (0.75, 0.75), (0.95, -0.35), (0.1, -0.95))):
        top = V((0.0, 0.05, 2.55))
        d = (top - V((x, y, 0))).normalized()
        log(poles, top - d * 0.35, top + d * (0.42 + 0.06 * (i % 3)), 0.055, i)
    poles.build(root, kit)
    tent = Part("Zelthaut", "hide", 0.036, remesh=0.034, smooth=7)
    tent.tube(*resample([(0, 0, -0.05), (0, 0, 0.45), (0, 0.02, 1.15), (0, 0.04, 1.85), (0, 0.05, 2.42)], [1.36, 1.26, 0.98, 0.56, 0.17], 5), 1, None, 40)
    for i in range(9):  # Falten ueber den Stangen
        a = 2 * math.pi * i / 9 + 0.2
        tent.limb([(math.cos(a) * 1.30, math.sin(a) * 1.30, 0.02), (math.cos(a) * 0.95, math.sin(a) * 0.95, 1.10), (math.cos(a) * 0.16, math.sin(a) * 0.16, 2.38)], [0.12, 0.09, 0.05])
    tent_ob = tent.build(root, kit)
    hem, r = Part("Fellsaum", "fur", 0.022), rng(12)
    for i in range(30):
        a = 2 * math.pi * i / 30
        o = V((math.cos(a), math.sin(a), 0))
        hem.lock(o * 1.30 + V((0, 0, 0.36)), o * (1.50 + r.uniform(0, 0.05)) + V((0, 0, 0.0)), 0.155, o * 0.04, 0.45, o)
    hem.build(root, kit)
    collar = Part("Rauchkragen", "fur", 0.019)
    for i in range(14):
        a = 2 * math.pi * i / 14
        o = V((math.cos(a), math.sin(a), 0))
        collar.lock(o * 0.19 + V((0, 0.05, 2.42)), o * 0.46 + V((0, 0.05, 2.02)), 0.095, o * 0.05, 0.45, o)
    collar.build(root, kit)
    ink = Inker(tent_ob, view, kit, root)
    ang = math.radians(-60)
    side = lambda a, z, k=1.0: V((math.cos(a), math.sin(a), 0)) * (1.36 - 0.42 * z) * k + V((0, 0, z))
    for a in (-2.35, -0.95):  # Naehte mit Stichen
        pts = [side(a, z) for z in (0.45, 0.8, 1.2, 1.6, 1.95)]
        ink.stroke(pts, 0.013)
        for i in range(9):
            z = 0.52 + i * 0.16
            ink.stroke([side(a - 0.06, z + 0.02), side(a, z), side(a + 0.06, z - 0.02)], 0.011)
    ink.done()
    paint = Inker(tent_ob, view, kit, root, "paint")
    c0 = side(-1.72, 1.02)  # grosses Sippenzeichen
    spiral = []
    for i in range(44):
        w, rr = i * 0.33, 0.03 + i * 0.0068
        spiral.append(c0 + V((math.cos(w) * rr * math.cos(ang + 1.4), math.cos(w) * rr * 0.1, math.sin(w) * rr)))
    for i in range(0, 40, 4):
        paint.stroke(spiral[i:i + 5], 0.040, 0.004)
    paint.done()
    # Eingang zeigt zur Kamera: Pfosten aus Stosszaehnen, darueber der Schaedel
    gate = bpy.data.objects.new("Eingang", None)
    bpy.context.collection.objects.link(gate)
    gate.parent = root
    gate.rotation_euler[2] = math.radians(-32)
    door = Part("Oeffnung", "dark", 0.0, shadow=False)
    door.ell((0.98, 0, 0.60), (0.34, 0.34, 0.60))
    door.build(gate, kit)
    flap = Part("Tuerfell", "pelt", 0.019)
    for i in range(3):
        flap.lock((1.22, 0.02 + i * 0.13, 1.18), (1.44, 0.16 + i * 0.13, 0.10 + 0.04 * i), 0.125, (0.05, 0.03, 0), 0.4, (1, 0, 0))
    flap.build(gate, kit)
    arch = Part("Zahnbogen", "bone", 0.028)
    for g in (-1, 1):
        arch.tube(*resample([(1.34, g * 0.44, -0.02), (1.42, g * 0.52, 0.45), (1.34, g * 0.40, 0.95), (1.16, g * 0.10, 1.34)], [0.125, 0.115, 0.092, 0.040], 7))
    arch.build(gate, kit)
    b = Part("Bogenbindung", "leather", 0.014)
    for g in (-1, 1):
        binding(b, (1.42, g * 0.52, 0.45), (0, 0, 1), 0.118, 3)
    b.build(gate, kit)
    skull(gate, kit, (1.02, 0, 1.62), 0.92)
    flag = Part("Fahnenstange", "wood", 0.017)
    log(flag, (-0.95, -0.78, 0.2), (-1.02, -0.80, 2.98), 0.050, 3)
    flag.build(root, kit)
    cloth = Part("Banner", "team", 0.024)
    cloth.tube(*resample([(-1.02, -0.83, 2.78), (-0.80, -0.86, 2.75), (-0.56, -0.80, 2.71), (-0.34, -0.84, 2.73)], [0.27, 0.25, 0.22, 0.14], 6), 0.13, (0, 1, 0), 28)
    cloth_ob = cloth.build(root, kit)
    sign = Inker(cloth_ob, view, kit, root, "eye")
    pts = []
    for i in range(22):
        w, rr = i * 0.42, 0.015 + i * 0.0058
        pts.append(V((-0.76 + math.cos(w) * rr, -0.86, 2.745 + math.sin(w) * rr)))
    for i in range(0, 20, 3):
        sign.stroke(pts[i:i + 5], 0.021, 0.005)
    sign.done()
    st = Part("Findlinge", "rock", 0.024, remesh=0.028, smooth=4)
    rocks(st, ((-1.45, -0.75, 0.27, 0.8), (-1.12, -1.08, 0.19, 0.75), (0.55, -1.42, 0.20, 0.7), (0.86, -1.36, 0.13, 0.7), (1.72, 0.45, 0.26, 0.85)))
    st.build(root, kit)
    torch(root, kit, 1.62, -0.30, 0.78)
    tufts(root, kit, ((-1.72, -0.86), (-0.75, -1.42), (0.22, -1.58), (1.18, -1.42), (1.92, 0.05)))


def tower_ground(root, kit, w=0.62):
    st = Part("Sockel", "rock", 0.024, remesh=0.022, smooth=4)
    r = rng(int(w * 100))
    for i in range(9):
        a = 2 * math.pi * i / 9
        q = r.uniform(0.13, 0.20)
        st.ell((math.cos(a) * w, math.sin(a) * w * 0.55, 0.05), (q, q * 0.9, q * 0.72))
    st.ell((0, 0, 0.03), (w * 1.02, w * 0.6, 0.13))
    st.build(root, kit)
    tufts(root, kit, ((-w * 0.95, -0.30), (w * 0.85, -0.34)), 0.17)


def tower(kit, which):
    root, view = root_at(28)
    if which == 1:  # Steinwerfer
        tower_ground(root, kit, 0.66)
        w = Part("Gestell", "wood", 0.024)
        for y in (-0.30, 0.30):
            log(w, (-0.50, y, 0.10), (0.05, y, 1.00), 0.070, y)
            log(w, (0.55, y, 0.10), (-0.05, y, 1.00), 0.070, y + 2)
            log(w, (-0.62, y, 0.16), (0.66, y, 0.16), 0.066, y + 4)
        log(w, (0, -0.42, 0.90), (0, 0.42, 0.90), 0.070, 1)
        w.build(root, kit)
        arm = Part("Wurfarm", "bone", 0.024, remesh=0.018, smooth=4)
        a, b = V((0.52, 0, 0.42)), V((-0.72, 0, 1.52))
        arm.limb([a, a.lerp(b, 0.5), b], [0.085, 0.062, 0.070])
        for y in (-0.07, 0.07):
            arm.ell(a + V((0.03, y, -0.03)), 0.090)
        arm.build(root, kit)
        cup = Part("Schale", "leather", 0.022, remesh=0.018, smooth=4)
        cup.ell(b + V((-0.05, 0, 0.03)), (0.23, 0.22, 0.12))
        cup.build(root, kit)
        st = Part("Wurfstein", "stone", 0.024, remesh=0.02, smooth=3)
        st.ell(b + V((-0.05, 0, 0.17)), (0.185, 0.175, 0.165)).ell(b + V((0.03, -0.05, 0.21)), 0.12)
        st.build(root, kit)
        bd = Part("Seile", "leather", 0.014)
        binding(bd, (0, -0.30, 0.90), (0, 1, 0), 0.105, 3)
        binding(bd, (0, 0.30, 0.90), (0, 1, 0), 0.105, 3)
        binding(bd, (0.02, 0, 0.88), b - a, 0.10, 3)
        for z in (0, 1):
            log(bd, (0.52, 0.03 - z * 0.06, 0.42), (0.60, 0.05 - z * 0.1, 0.18), 0.020, z)
        bd.build(root, kit)
        pile = Part("Steinhaufen", "stone", 0.020)
        for x, y, z in ((0.62, -0.42, 0.20), (0.80, -0.34, 0.18), (0.71, -0.40, 0.33)):
            pile.ell((x, y, z), (0.115, 0.105, 0.098))
        pile.build(root, kit)
        flagpos = (-0.05, -0.36, 0.96)
    elif which == 2:  # Palisade
        tower_ground(root, kit, 0.62)
        w = Part("Pfaehle", "wood", 0.026)
        r = rng(8)
        for i in range(6):
            y = -0.44 + i * 0.17
            stake(w, (-0.30, y, 0.05), (0.52 + r.uniform(-0.08, 0.10), y * 1.15, 1.20 + r.uniform(-0.20, 0.18)), 0.105)
        for i in range(4):
            stake(w, (0.05, -0.36 + i * 0.22, 0.05), (0.86, -0.40 + i * 0.25, 0.66 + r.uniform(-0.05, 0.08)), 0.080)
        w.build(root, kit)
        beam = Part("Querholz", "wood", 0.022)
        log(beam, (0.03, -0.62, 0.50), (0.03, 0.58, 0.50), 0.074, 2)
        beam.build(root, kit)
        bd = Part("Bindung", "leather", 0.014)
        for y in (-0.42, -0.08, 0.26):
            binding(bd, (0.04, y, 0.51), (0.55, 0, 0.85), 0.118, 2)
        bd.build(root, kit)
        flagpos = (-0.16, -0.50, 0.32)
    else:  # Wachturm
        tower_ground(root, kit, 0.60)
        w = Part("Stelzen", "wood", 0.024)
        for x in (-1, 1):
            for y in (-1, 1):
                log(w, (x * 0.52, y * 0.38, 0.05), (x * 0.36, y * 0.28, 1.95), 0.066, x + y * 2)
        for y in (-0.33, 0.33):
            log(w, (-0.48, y, 0.35), (0.42, y, 0.95), 0.044, 1)
            log(w, (0.48, y, 0.35), (-0.42, y, 0.95), 0.044, 2)
        w.build(root, kit)
        p = Part("Plattform", "wood", 0.022)
        for i in range(6):
            y = -0.42 + i * 0.168
            log(p, (-0.58, y, 1.08), (0.58, y, 1.08), 0.070, i)
        p.build(root, kit)
        rail = Part("Bruestung", "hide", 0.022, remesh=0.018, smooth=4)
        for a, b in (((0.50, -0.42), (0.50, 0.40)), ((-0.48, -0.42), (0.48, -0.42))):
            rail.limb([(a[0], a[1], 1.30), (b[0], b[1], 1.30)], [0.055, 0.055])
            rail.limb([(a[0], a[1], 1.42), (b[0], b[1], 1.40)], [0.052, 0.052])
        rail_ob = rail.build(root, kit)
        paint = Inker(rail_ob, view, kit, root, "paint")
        for x in (-0.3, -0.05, 0.2):
            paint.stroke([V((x, -0.5, 1.45)), V((x + 0.09, -0.5, 1.35)), V((x + 0.18, -0.5, 1.45))], 0.028)
        paint.done()
        roof = Part("Dach", "pelt", 0.026)
        r = rng(3)
        for rad, z, ln, n in ((0.40, 1.98, 0.52, 13), (0.24, 2.16, 0.46, 10), (0.06, 2.34, 0.42, 7)):
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * (n % 2)) / n
                o = V((math.cos(a), math.sin(a) * 0.8, 0))
                roof.lock(o * rad + V((0, 0, z)), o * (rad + ln * 0.82) + V((0, 0, z - ln * 0.62 * r.uniform(0.9, 1.1))), 0.165, o * 0.05 + V((0, 0, 0.04)), 0.35, V((o.x, o.y, 1)))
        roof.build(root, kit)
        lad = Part("Leiter", "wood", 0.015)
        for x in (0.10, 0.36):
            log(lad, (x, -0.80, 0.08), (x, -0.50, 1.18), 0.032, x * 9)
        for i in range(6):
            t = 0.12 + i * 0.15
            log(lad, (0.07, -0.80 + 0.30 * t - 0.02, 0.08 + 1.1 * t), (0.39, -0.80 + 0.30 * t - 0.02, 0.08 + 1.1 * t), 0.026, i)
        lad.build(root, kit)
        flagpos = (-0.42, -0.36, 1.86)
    x, y, z = flagpos
    fp = Part("Wimpelstock", "wood", 0.014)
    log(fp, (x, y, z - 0.3), (x - 0.02, y, z + 0.52), 0.026, 1)
    fp.build(root, kit)
    f = Part("Wimpel", "team", 0.018)
    f.lock((x, y, z + 0.40), (x - 0.42, y - 0.02, z + 0.33), 0.125, (0, 0, 0.03), 0.18, (0, 1, 0), 0.12)
    f.build(root, kit)


# ============================================================ Schlachtfeld
def bands(name, colors, z0, z1, wobble=0.25, scale=0.5):
    """Gemalte Farbbaender von unten (z0) nach oben (z1)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n, link = nt.nodes.new, nt.links.new
    geo, sep = n("ShaderNodeNewGeometry"), n("ShaderNodeSeparateXYZ")
    mp, noi, sc = n("ShaderNodeMapping"), n("ShaderNodeTexNoise"), n("ShaderNodeMath")
    add, rng_, ramp = n("ShaderNodeMath"), n("ShaderNodeMapRange"), n("ShaderNodeValToRGB")
    emit, out = n("ShaderNodeEmission"), n("ShaderNodeOutputMaterial")
    mp.inputs["Scale"].default_value = (scale, 1, scale * 4)
    noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value = 1.0, 4
    sc.operation, sc.inputs[1].default_value, sc.inputs[2].default_value = "MULTIPLY_ADD", wobble * 2, -wobble
    add.operation = "ADD"
    rng_.inputs["From Min"].default_value, rng_.inputs["From Max"].default_value = z0, z1
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].color, el[1].position, el[1].color = lin(colors[0]), 1 / len(colors), lin(colors[1])
    for i, c in enumerate(colors[2:], 2):
        el.new(i / len(colors)).color = lin(c)
    link(geo.outputs["Position"], sep.inputs[0])
    link(geo.outputs["Position"], mp.inputs["Vector"])
    link(mp.outputs[0], noi.inputs["Vector"])
    link(noi.outputs[0], sc.inputs[0])
    link(sep.outputs[2], add.inputs[0])
    link(sc.outputs[0], add.inputs[1])
    link(add.outputs[0], rng_.inputs[0])
    link(rng_.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], emit.inputs[0])
    link(emit.outputs[0], out.inputs[0])
    return mat


def ridge(kit, name, fn, y, key, line=None, w=0.018, x0=-8.4, x1=8.4, bottom=0, n=260):
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    zs = [fn(x) for x in xs]
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x, z in zip(xs, zs)] + [(x, y, bottom) for x in xs], [],
                   [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
    me.materials.append(kit[key])
    ob = bpy.data.objects.new(name, me)
    ob.visible_shadow = False
    bpy.context.collection.objects.link(ob)
    if line:
        p = Part(name + " Linie", line, 0, shadow=False)
        p.tube([(x, y - 0.02, z) for x, z in zip(xs, zs)],
               [w * (0.55 + 0.45 * math.sin(x * 2.3 + y) * math.sin(x * 0.9 + 1)) + w * 0.2 for x in xs], 1, (0, 1, 0), 8)
        p.build(None, kit)


def sm(x, a, b):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def acacia(kit, x, z, y, s, lean=0.2, seed=1, keys=("trunk", "leaf")):
    r = rng(seed)
    t = Part("Stamm", keys[0], 0.020 * s ** 0.5, remesh=0.028 * s, smooth=4)
    top = V((x + lean * s, y, z + 1.55 * s))
    t.limb([(x, y, z - 0.1), (x + lean * 0.3 * s, y, z + 0.7 * s), top], [0.17 * s, 0.115 * s, 0.085 * s])
    crowns = [(-1.0, 1.95, 0.72), (0.95, 2.05, 0.78), (0.0, 2.35, 1.05), (-0.45, 2.10, 0.70), (0.55, 2.55, 0.62)]
    for dx, dz, _ in crowns[:3]:
        t.limb([V((x + lean * 0.7 * s, y, z + 1.15 * s)), (x + (lean + dx * 0.55) * s, y, z + (dz - 0.18) * s)], [0.085 * s, 0.045 * s])
    t.build(None, kit)
    c = Part("Krone", keys[1], 0.024 * s ** 0.5, remesh=0.040 * s, smooth=3)
    for dx, dz, w in crowns:
        for _ in range(6):
            a, q = r.uniform(-1, 1), r.uniform(0.24, 0.36)
            c.ell((x + (lean + dx + a * w * 0.8) * s, y + r.uniform(-0.2, 0.2), z + (dz + r.uniform(-0.02, 0.14) - 0.10 * abs(a)) * s),
                  (q * 1.35 * s, q * s, q * 0.72 * s))
    c.build(None, kit)


def grass(kit, key, y, zf, count, h, seed):
    g, r = Part("Halme", key, 0, shadow=False), rng(seed)
    for _ in range(count):
        x = r.uniform(-8.2, 8.2)
        z = zf(x, r)
        for i in range(5):
            a = (i - 2) * 0.32 + r.uniform(-0.08, 0.08)
            l = h * r.uniform(0.6, 1.1)
            g.tube([(x + a * 0.05, y, z), (x + a * 0.13, y, z + l * 0.6), (x + a * 0.34, y, z + l)], [0.016, 0.012, 0.001], 1, (0, 1, 0), 6)
    g.build(None, kit)


def background():
    kit = {
        "ink": flat("Tusche fern", "#6b4334", ink=True), "line": flat("Linie", "#8a5a42"),
        "farline": flat("Linie fern", "#c98a6c"), "midline": flat("Linie mittel", "#a86f48"), "nearline": flat("Linie nah", "#5e4a2a"),
        "sky": bands("Himmel", ["#ffe3ac", "#ffdca0", "#fbd49b", "#f1cfa0", "#dccba8", "#c2c7ae", "#a9c3b4", "#93bdb8"], 4.6, 8.2, 0.16, 0.22),
        "sun": flat("Sonne", "#fff6d8"), "halo": flat("Sonnenhof", "#ffebbd"), "halo2": flat("Sonnenhof aussen", "#ffe4ae"),
        "cloud": flat("Wolke", "#fff1cf"), "cloud2": flat("Wolkenschatten", "#f6cfa0"),
        "far": bands("Tafelberge", ["#f0bd8f", "#eab286", "#e2a57e", "#dc9b78"], 4.4, 6.6, 0.25, 0.8),
        "far2": bands("Vulkan", ["#edb78e", "#dfa282", "#d0917a", "#c4857a"], 4.6, 7.0, 0.25, 0.9),
        "mid": bands("Huegel", ["#dcae62", "#d8a75c", "#d3a058", "#cf9a56"], 3.6, 5.4, 0.25, 0.5),
        "near": bands("Wiese", ["#a9a24c", "#b2a751", "#bdad57", "#cab662"], 2.9, 4.6, 0.22, 0.5),
        "path": bands("Pfad", ["#cf9d5e", "#ddae6d", "#e7bd7d", "#edc88b"], 2.25, 3.1, 0.12, 0.6),
        "front": bands("Vordergrund", ["#5d6a30", "#6b7836", "#7a863c", "#8b9445"], 1.0, 2.5, 0.2, 0.7),
        "trunk": toon("Stamm", "#7a4c34", "#a56f48", "#c99a66", 0.12, 4), "leaf": toon("Laub", "#6d7a3a", "#94a04a", "#bfc06a", 0.16, 2.2),
        "trunkfar": toon("Stamm fern", "#a9744f", "#c08a5e", "#d6a878", 0.12, 4), "leaffar": toon("Laub fern", "#a8984e", "#c0ad5c", "#d8c67a", 0.16, 2.4),
        "rock": toon("Fels", "#94745f", "#bf9d7f", "#e3c7a0", 0.16, 2.0), "bone": toon("Knochen", "#c09c72", "#e6cf9f", "#fbeecb", 0.10, 4),
        "bush": toon("Busch", "#66732f", "#8b9641", "#b3b65a", 0.16, 3), "tuft": flat("Gras", "#7c8a3a"), "tuft2": flat("Gras vorn", "#475424"),
        "pebble": toon("Kiesel", "#9a7657", "#cda77b", "#f0d3a2", 0.1, 4), "smoke": flat("Rauch", "#efc9a6"),
    }
    n = lambda x, *w: sum(a * math.sin(x * f + p) for a, f, p in w)
    ridge(kit, "Himmel", lambda x: 9.2, 9, "sky", n=2)
    sun = Part("Sonne", "sun", 0, shadow=False).ell((3.0, 8.0, 6.75), (0.62, 0.02, 0.62))
    for key, rr, y in (("halo", 0.92, 8.2), ("halo2", 1.35, 8.4)):
        Part("Hof", key, 0, shadow=False).ell((3.0, y, 6.75), (rr, 0.02, rr)).build(None, kit)
    sun.build(None, kit)
    for x, z, s, seed in ((-5.6, 7.15, 1.0, 1), (-2.4, 6.75, 0.75, 2), (0.6, 7.45, 0.9, 3), (5.9, 7.25, 0.85, 4), (4.6, 6.15, 0.55, 5)):
        r = rng(seed)
        puffs = [(r.uniform(-1.1, 1.1) * s, r.uniform(0, 0.16) * s, r.uniform(0.18, 0.30) * s) for _ in range(9)]
        for key, y, dz in (("cloud2", 7.8, -0.07), ("cloud", 7.7, 0)):
            c = Part("Wolke", key, 0, shadow=False)
            c.ell((x, y, z + dz * s), (1.55 * s, 0.01, 0.11 * s))
            for dx, dy, q in puffs:
                c.ell((x + dx, y, z + dy + dz * s), (q * 1.5, 0.01, q))
            c.build(None, kit)
    # Vulkan mit Rauch, Tafelberge
    vol = lambda x: 4.7 + 2.0 * max(0, 1 - abs(x + 2.6) / 2.3) ** 1.35 - 0.16 * max(0, 1 - abs(x + 2.6) / 0.26) + 0.03 * math.sin(x * 9)
    for i in range(8):
        q = 0.16 + 0.055 * i
        Part("Rauch", "smoke", 0, shadow=False).ell((-2.58 - 0.10 * i - 0.012 * i * i, 7.4, 6.62 + 0.125 * i), (q * 1.25, 0.01, q * 0.72)).build(None, kit)
    ridge(kit, "Vulkan", vol, 7, "far2", "farline", 0.026)

    def mesa(x):
        z = 4.75 + 0.10 * math.sin(x * 1.1)
        for a, b, h in ((-7.6, -5.0, 1.35), (0.7, 1.9, 0.80), (4.9, 7.3, 1.55), (6.0, 6.9, 0.35)):
            z += h * min(sm(x, a - 0.28, a + 0.10), 1 - sm(x, b - 0.10, b + 0.32))
        return z + 0.028 * math.sin(x * 13) * math.sin(x * 3.1)
    ridge(kit, "Tafelberge", mesa, 6, "far", "farline", 0.026)
    cr = Part("Felsrisse", "farline", 0, shadow=False)
    for x, z, l in ((-7.0, 5.9, 0.5), (-6.3, 6.0, 0.7), (-5.6, 5.85, 0.45), (1.2, 5.4, 0.35), (5.4, 6.1, 0.6), (6.4, 6.4, 0.7), (6.9, 6.0, 0.5)):
        cr.tube([(x, 5.9, z), (x + 0.05, 5.9, z - l * 0.5), (x + 0.01, 5.9, z - l)], [0.004, 0.020, 0.004], 1, (0, 1, 0), 8)
    cr.build(None, kit)
    ridge(kit, "Huegel", lambda x: 4.55 + n(x, (0.24, 0.62, 0.6), (0.10, 1.5, 2.0), (0.015, 9, 0)), 5, "mid", "midline", 0.026)
    for x, z, s, sd in ((-4.4, 4.62, 0.42, 3), (-0.6, 4.62, 0.36, 4), (2.3, 4.60, 0.46, 5), (3.6, 4.30, 0.34, 6)):
        acacia(kit, x, z, 4.6, s, 0.15 * (-1) ** sd, sd, ("trunkfar", "leaffar"))
    ridge(kit, "Wiese", lambda x: 3.86 + n(x, (0.16, 0.8, 2.2), (0.06, 2.1, 0.3), (0.012, 11, 0)) + 0.25 * (abs(x) / 8) ** 2, 4, "near", "midline", 0.026)
    # Dolmen
    d = Part("Dolmen", "rock", 0.030, remesh=0.034, smooth=5)
    for x, h, w in ((-2.75, 1.05, 0.27), (-1.55, 1.0, 0.25)):
        d.ell((x, 3.2, 3.62 + h * 0.45), (w, 0.3, h * 0.72))
    d.build(None, kit)
    cap = Part("Deckstein", "rock", 0.030, remesh=0.034, smooth=5)
    cap.ell((-2.15, 3.1, 4.72), (1.05, 0.4, 0.23)).ell((-2.5, 3.1, 4.78), (0.55, 0.4, 0.22))
    cap.build(None, kit)
    # Mammutrippen
    rib = Part("Rippen", "bone", 0.022)
    for i in range(5):
        x, h = 0.95 + i * 0.36, 0.95 - 0.10 * abs(i - 1.6)
        rib.tube(*resample([(x, 3.1, 3.62), (x - 0.20, 3.1, 3.62 + h * 0.6), (x + 0.06, 3.1, 3.62 + h), (x + 0.26, 3.1, 3.62 + h * 0.86)], [0.070, 0.060, 0.042, 0.008], 6), 1, None, 12)
    rib.build(None, kit)
    st = Part("Felsen", "rock", 0.026, remesh=0.034, smooth=4)
    for x, z, w, h in ((-5.0, 3.62, 0.42, 0.34), (-4.45, 3.58, 0.26, 0.22), (3.75, 3.64, 0.50, 0.38), (4.35, 3.58, 0.30, 0.22), (-0.35, 3.60, 0.26, 0.17)):
        st.ell((x, 3.0, z), (w, 0.3, h))
    st.build(None, kit)
    for x, z, s, l, sd in ((-6.35, 3.66, 1.12, 0.25, 11), (6.15, 3.68, 1.18, -0.25, 12), (-7.7, 3.7, 0.80, -0.1, 13), (7.75, 3.7, 0.85, 0.1, 14)):
        acacia(kit, x, z, 2.6, s, l, sd)
    b = Part("Buesche", "bush", 0.022, remesh=0.034, smooth=3)
    r = rng(31)
    for x in (-5.6, -3.7, 0.25, 2.95, 5.1, 7.0):
        for _ in range(6):
            q = r.uniform(0.13, 0.22)
            b.ell((x + r.uniform(-0.36, 0.36), 2.4, 3.50 + r.uniform(0, 0.12)), (q * 1.2, q, q))
    b.build(None, kit)

    grass(kit, "tuft", 2.2, lambda x, r: r.uniform(3.10, 3.36), 70, 0.13, 5)
    edge = lambda x: 3.06 + n(x, (0.035, 1.7, 0.5), (0.020, 4.3, 1.0))
    ridge(kit, "Pfad", edge, 2, "path", "midline", 0.022)
    p = Part("Kiesel", "pebble", 0.012)
    r = rng(8)
    for _ in range(26):
        q = r.uniform(0.03, 0.075)
        p.ell((r.uniform(-8, 8), 1.6, r.choice((r.uniform(2.92, 3.02), r.uniform(2.34, 2.46)))), (q * 1.4, q, q * 0.75))
    p.build(None, kit)
    mark = Part("Spuren", "midline", 0, shadow=False)
    for _ in range(34):
        x, z, l = r.uniform(-8, 8), r.uniform(2.45, 2.95), r.uniform(0.12, 0.40)
        mark.tube([(x, 1.7, z), (x + l * 0.5, 1.7, z + 0.008), (x + l, 1.7, z)], [0.002, 0.009, 0.002], 1, (0, 1, 0), 6)
    mark.build(None, kit)
    ridge(kit, "Vordergrund", lambda x: 2.38 + n(x, (0.035, 1.3, 0.0), (0.02, 3.7, 2.0)), 1, "front", "nearline", 0.026)
    grass(kit, "tuft2", 0.6, lambda x, r: r.uniform(2.05, 2.36), 95, 0.20, 9)


def main(base, tower, background, props_kit):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--what", required=True, choices=["base", "towers", "background"])
    ap.add_argument("--save")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    reset()
    sc = bpy.context.scene

    def shot(name):
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
    if a.what == "background":
        stage(1600, 16)
        sc.render.resolution_x, sc.render.resolution_y = 1600, 900
        sc.camera.location = (0, -10, 4.5)
        background()
        shot("background")
    elif a.what == "base":
        stage(1024, 4.6)
        kits = {s: props_kit(s) for s in ("player", "enemy")}
        base(kits["player"])
        for s, kit in kits.items():
            for ob in bpy.data.objects:
                if ob.type == "MESH":
                    ob.data.materials[0] = kit[ob["farbe"]]
            shot("base-" + s)
    else:
        stage(512, 2.85)
        kits = {s: props_kit(s) for s in ("player", "enemy")}
        for i in (1, 2, 3):
            clear_figure()
            tower(kits["player"], i)
            for s, kit in kits.items():
                for ob in bpy.data.objects:
                    if ob.type == "MESH":
                        ob.data.materials[0] = kit[ob["farbe"]]
                shot(f"tower-{i}-{s}")
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)


if __name__ == "__main__":
    main(base, tower, background, props_kit)
