"""Baukasten fuer den Tusche-Bilderbuch-Look (Blender 4.5, EEVEE).

Figuren werden je Pose aus Gelenkpunkten neu aufgebaut: organische Teile per
Voxel-Remesh verschmolzen, Haare und Fell als einzelne Straehnen. Die Tusche
entsteht aus einer umgestuelpten Huelle, deren Dicke wie ein Pinselstrich
schwankt.

Lokales System: x = vorne, y = links (von der Kamera weg), z = oben.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

V = Vector
INK = "#1d1216"
RES = 18


# ---------------------------------------------------------------- Farben
def lin(hexcode):
    h = hexcode.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def toon(name, shadow, mid, light, brush=0.10, scale=7.0, cuts=(0.17, 0.62)):
    """Drei flache Farbstufen; Rauschen macht die Schattenkante gemalt."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n, link = nt.nodes.new, nt.links.new
    out, emit = n("ShaderNodeOutputMaterial"), n("ShaderNodeEmission")
    diff, rgb = n("ShaderNodeBsdfDiffuse"), n("ShaderNodeShaderToRGB")
    ramp, coord = n("ShaderNodeValToRGB"), n("ShaderNodeTexCoord")
    noi, mul, add = n("ShaderNodeTexNoise"), n("ShaderNodeMath"), n("ShaderNodeMath")
    bw = n("ShaderNodeRGBToBW")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    noi.inputs["Scale"].default_value = scale
    noi.inputs["Detail"].default_value = 3
    mul.operation, mul.inputs[1].default_value = "MULTIPLY_ADD", brush * 2
    mul.inputs[2].default_value = -brush
    add.operation = "ADD"
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, lin(shadow)
    el[1].position, el[1].color = cuts[0], lin(mid)
    e = el.new(cuts[1])
    e.color = lin(light)
    link(diff.outputs[0], rgb.inputs[0])
    link(rgb.outputs[0], bw.inputs[0])
    link(coord.outputs["Object"], noi.inputs["Vector"])
    link(noi.outputs[0], mul.inputs[0])
    link(bw.outputs[0], add.inputs[0])
    link(mul.outputs[0], add.inputs[1])
    link(add.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], emit.inputs[0])
    link(emit.outputs[0], out.inputs[0])
    return mat


def flat(name, color, ink=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, emit = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    emit.inputs[0].default_value = lin(color)
    nt.links.new(emit.outputs[0], out.inputs[0])
    if ink:
        mat.use_backface_culling = True
        mat.use_backface_culling_shadow = True
    return mat


# ------------------------------------------------------------- Rohformen
_SPHERE = []


def unit_sphere(seg=28, ring=18):
    """Vorlage statt bmesh.ops.create_uvsphere: der Operator kostet 60 ms je Aufruf."""
    if not _SPHERE:
        verts = [V((0, 0, 1))]
        for j in range(1, ring):
            a = math.pi * j / ring
            verts += [V((math.sin(a) * math.cos(w), math.sin(a) * math.sin(w), math.cos(a)))
                      for w in (2 * math.pi * i / seg for i in range(seg))]
        verts.append(V((0, 0, -1)))
        at = lambda j, i: 1 + (j - 1) * seg + i % seg
        faces = [(0, at(1, i), at(1, i + 1)) for i in range(seg)]
        faces += [(at(j, i), at(j + 1, i), at(j + 1, i + 1), at(j, i + 1)) for j in range(1, ring - 1) for i in range(seg)]
        faces += [(len(verts) - 1, at(ring - 1, i + 1), at(ring - 1, i)) for i in range(seg)]
        _SPHERE.extend((verts, faces))
    return _SPHERE


class Part:
    """Sammelt Rohformen und wird zu genau einem Objekt mit eigener Tusche."""

    def __init__(self, name, mat, ink=0.022, remesh=None, smooth=6, shadow=True):
        self.name, self.mat_key, self.ink = name, mat, ink
        self.remesh, self.smooth, self.shadow = remesh, smooth, shadow
        self.bm = bmesh.new()

    def ell(self, c, r, rot=None):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        m = Matrix.Translation(V(c)) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*r, 1))
        verts, faces = unit_sphere()
        bm = [self.bm.verts.new(m @ v) for v in verts]
        for f in faces:
            self.bm.faces.new([bm[i] for i in f])
        return self

    def tube(self, pts, radii, flat_=1.0, side=None, res=RES):
        """Rohr entlang von Punkten; flat_ staucht es quer zu `side`."""
        pts = [V(p) for p in pts]
        rings, bm = [], self.bm
        up = V(side) if side else V((0, 1, 0))
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = up - t * up.dot(t)
            if a.length < 1e-4:
                a = t.orthogonal()
            a.normalize()
            up = a
            b = t.cross(a)
            r = max(radii[i], 1e-4)
            rings.append([bm.verts.new(p + (a * math.cos(w) * r * flat_ + b * math.sin(w) * r))
                          for w in (2 * math.pi * k / res for k in range(res))])
        for q, s in zip(rings, rings[1:]):
            for k in range(res):
                bm.faces.new((q[k], q[(k + 1) % res], s[(k + 1) % res], s[k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        return self

    def limb(self, pts, radii):
        """Rohr mit runden Enden, fuer Koerperteile vor dem Remesh."""
        self.tube(*resample(pts, radii, 10))
        self.ell(pts[0], radii[0])
        self.ell(pts[-1], radii[-1])
        return self

    def lock(self, root, tip, width, bend=(0, 0, 0), flat_=0.55, side=None, belly=0.35):
        """Spitze Straehne (Haar, Fell, Bart) mit Bauch und Schwung."""
        root, tip, bend = V(root), V(tip), V(bend)
        pts, rad = [], []
        for i in range(9):
            t = i / 8
            pts.append(root.lerp(tip, t) + bend * math.sin(math.pi * t))
            w = (t / belly) if t < belly else (1 - (t - belly) / (1 - belly)) ** 0.8
            rad.append(width * max(0.03, 0.62 + 0.38 * w if t < belly else w))
        return self.tube(pts, rad, flat_, side, 12)

    def plate(self, M, outline, thick=0.04, dome=0.05):
        """Gewoelbte Platte (Schild, Ruestung): Umriss in der yz-Ebene von M, Vorderseite +x."""
        bm, n = self.bm, len(outline)
        ring = lambda x, k: [bm.verts.new(M @ V((x, y * k, z * k))) for y, z in outline]
        rings = [ring(-thick, 1), ring(0, 1), ring(dome * 0.45, 0.80), ring(dome * 0.85, 0.45)]
        for q, s in zip(rings, rings[1:]):
            for i in range(n):
                bm.faces.new((q[i], q[(i + 1) % n], s[(i + 1) % n], s[i]))
        for end, x in ((rings[0], -thick), (rings[-1], dome)):
            c = bm.verts.new(M @ V((x, 0, 0)))
            for i in range(n):
                bm.faces.new((end[i], end[(i + 1) % n], c))
        return self

    def box(self, c, size, rot=None):
        m = Matrix.Translation(V(c)) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*size, 1))
        v = [self.bm.verts.new(m @ V((x, y, z))) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.bm.faces.new([v[i] for i in f])
        return self

    def build(self, root, kit):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        if self.remesh:
            mod = ob.modifiers.new("Verschmelzen", "REMESH")
            mod.mode, mod.voxel_size = "VOXEL", self.remesh
            sm = ob.modifiers.new("Glaetten", "SMOOTH")
            sm.factor, sm.iterations = 0.5, self.smooth
            dep = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dep))
            ob.modifiers.clear()
            ob.data = me2
        me = ob.data
        me.materials.clear()
        me.materials.append(kit[self.mat_key])
        me.materials.append(kit["ink"])
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if self.ink:
            vg = ob.vertex_groups.new(name="Pinsel")
            n = len(me.vertices)
            co, no = np.empty(n * 3), np.empty(n * 3)
            me.vertices.foreach_get("co", co)
            me.vertices.foreach_get("normal", no)
            x, y, z = co.reshape(-1, 3).T
            w = 0.68 + 0.16 * (np.sin(5.3 * x + 3.1 * z + 1.7) + np.sin(4.7 * z - 6.1 * y + 0.4))
            # Unterseiten bekommen mehr Tusche, das gibt der Figur Gewicht.
            w += 0.22 * np.maximum(0, -no.reshape(-1, 3)[:, 2])
            level = np.clip(np.round(w * 12), 3, 12).astype(int)
            for q in np.unique(level):
                vg.add(np.flatnonzero(level == q).tolist(), q / 12, "REPLACE")
            so = ob.modifiers.new("Tusche", "SOLIDIFY")
            so.thickness, so.offset = self.ink * kit.get("ink_scale", 1), 1
            so.use_flip_normals, so.use_rim = True, False
            so.material_offset = 1
            so.vertex_group = "Pinsel"
            so.thickness_vertex_group = 0.2
        ob.visible_shadow = self.shadow
        ob.parent = root
        ob["farbe"] = self.mat_key
        return ob


def resample(pts, radii, per):
    """Catmull-Rom durch Punkte und Radien."""
    pts = [V(p) for p in pts]
    P = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    R = [radii[0], *radii, radii[-1]]
    op, orad = [], []

    def cr(a, b, c, d, t):
        return 0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                      + (3 * b - a - 3 * c + d) * t ** 3)

    for i in range(len(pts) - 1):
        for k in range(per + (i == len(pts) - 2)):
            t = k / per
            op.append(cr(*P[i:i + 4], t))
            orad.append(max(1e-4, cr(*R[i:i + 4], t)))
    return op, orad


def ik(a, c, l1, l2, bend):
    """Mittelgelenk (Ellbogen/Knie) zwischen a und c, gebeugt Richtung bend."""
    a, c, bend = V(a), V(c), V(bend)
    d = c - a
    dist = min(d.length, (l1 + l2) * 0.999)
    u = d.normalized()
    c = a + u * dist
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    b = (bend - u * bend.dot(u)).normalized()
    return a + u * x + b * h, c


def frame(origin, pitch=0, twist=0, roll=0):
    """Koerperrahmen; pitch > 0 beugt nach vorn, twist > 0 dreht zur Kamera."""
    return (Matrix.Translation(V(origin)) @ Matrix.Rotation(-math.radians(twist), 4, "Z")
            @ Matrix.Rotation(math.radians(pitch), 4, "Y") @ Matrix.Rotation(math.radians(roll), 4, "X"))


class Inker:
    """Zeichnet Innenlinien direkt auf die Oberflaeche (Muskeln, Falten)."""

    def __init__(self, ob, view, kit, root, mat="line"):
        self.tree = BVHTree.FromPolygons([v.co for v in ob.data.vertices],
                                         [p.vertices for p in ob.data.polygons])
        self.view = V(view).normalized()
        self.kit, self.root = kit, root
        self.part = Part("Linien " + mat, mat, ink=0, shadow=False)

    def stroke(self, pts, width=0.011, lift=0.004):
        pts, _ = resample(pts, [1] * len(pts), 8)
        hit = []
        for p in pts:
            loc, nor, _, _ = self.tree.ray_cast(p - self.view * 3, self.view)
            if loc is None:
                continue
            hit.append(loc + nor * lift)
        if len(hit) < 4:
            return
        n = len(hit) - 1
        rad = [width * max(0.06, math.sin(math.pi * (0.06 + 0.9 * i / n)) ** 0.7) for i in range(n + 1)]
        self.part.tube(hit, rad, 1, None, 8)

    def done(self):
        return self.part.build(self.root, self.kit)


# ------------------------------------------------------------------ Buehne
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def stage(size, ortho=2.9, anchor=0.92):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.eevee.taa_render_samples = 32
    sc.eevee.use_shadows = True
    sc.world = bpy.data.worlds.new("Welt")
    sc.world.color = (0, 0, 0)
    cam = bpy.data.cameras.new("Kamera")
    cam.type, cam.ortho_scale = "ORTHO", ortho
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0, -8, (anchor - 0.5) * ortho)
    co.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    sun = bpy.data.lights.new("Licht", "SUN")
    sun.energy, sun.angle = 3.1, 0.0
    so = bpy.data.objects.new("Licht", sun)
    so.rotation_euler = V((0.62, -0.75, 1.0)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(so)
    return sc


def clear_figure():
    for ob in list(bpy.data.objects):
        if ob.type in {"MESH", "EMPTY"}:
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def rng(seed):
    return random.Random(seed)
