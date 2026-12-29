"""Menschlicher Koerper mit frei waehlbaren Proportionen, Kopf, Kleidung und Haenden."""
import math

from mathutils import Matrix

from inkkit import V, Inker, Part, frame, ik, resample, rng

BODY = dict(
    chest=(0.27, 0.37, 0.27), belly=(0.27, 0.31, 0.25), pelvis=(0.23, 0.28, 0.20), pecs=1.0, traps=1.0,
    neck=(0.17, 0.14), shoulder=0.41, delt=0.175, upper=(0.135, 0.148, 0.098), fore=(0.10, 0.132, 0.080),
    arm=(0.36, 0.34), leg=(0.34, 0.32), thigh=(0.185, 0.175, 0.115), calf=(0.112, 0.125, 0.085),
    foot=1.0, hip=0.155, hand=1.0,
)
HEAD = dict(size=1.0, jaw=1.0, nose=1.0, brow=1.0, ear=1.0, eye=1.0, hair="hair", lash=0.0, chin=0.0)


class Human:
    def __init__(self, kit, root, view, pose, body=None, head=None):
        self.kit, self.root, self.view, self.p = kit, root, view, pose
        self.s, self.hd = {**BODY, **(body or {})}, {**HEAD, **(head or {})}
        p, s = pose, self.s
        self.H = frame(p["pelvis"], p["pelvis_pitch"], p["pelvis_twist"])
        self.C = frame(p["chest"], p["chest_pitch"], p["chest_twist"], p["chest_roll"])
        self.K = frame(p["head"], p["head_pitch"], p["head_twist"], p["head_roll"])
        self.HR, self.CR, self.KR = self.H.to_3x3(), self.C.to_3x3(), self.K.to_3x3()
        self.back = self.KR @ V((-1, 0, 0))
        self.arms, self.legs = {}, {}
        for sg, n in ((-1, "r"), (1, "l")):
            sh = self.c(-0.03, sg * s["shoulder"], 0.17)
            el, ha = ik(sh, p["hand_" + n], *s["arm"], p["elbow_" + n])
            self.arms[n] = (sh, el, ha)
            FR = Matrix.Rotation(math.radians(p[f"foot_{n}_pitch"]), 3, "Y")
            hip = self.h(0, sg * s["hip"], -0.04)
            kn, an = ik(hip, V(p["foot_" + n]) + FR @ V((0, 0, 0.12)), *s["leg"], p.get("knee_" + n, (1, sg * 0.18, 0)))
            self.legs[n] = (hip, kn, an, FR)

    def h(self, *a): return self.H @ V(a)
    def c(self, *a): return self.C @ V(a)
    def k(self, *a): return self.K @ (V(a) * self.hd["size"])
    def done(self, part): return part.build(self.root, self.kit)

    # ---------------------------------------------------------- Koerper
    def body(self):
        s, c, h, CR = self.s, self.c, self.h, self.CR
        skin = Part("Haut", "skin", 0.030, remesh=0.018, smooth=7)
        skin.ell(c(-0.03, 0, 0.02), s["chest"], CR)
        skin.ell((c(0, 0, -0.25) + h(0.02, 0, 0.18)) / 2, s["belly"], CR)
        skin.ell(h(0, 0, 0.02), s["pelvis"], self.HR)
        w = s["chest"][1] / 0.37
        for g in (-1, 1):
            if s["pecs"]:
                skin.ell(c(0.155 * s["chest"][0] / 0.27, g * 0.155 * w, 0.045),
                         V((0.145, 0.175 * w, 0.125)) * s["pecs"], CR)
            skin.ell(c(-0.05, g * 0.17 * w, 0.24), V((0.14, 0.18 * w, 0.11)) * s["traps"], CR)
        skin.limb([c(-0.02, 0, 0.2), self.k(-0.06, 0, -0.08)], s["neck"])
        for sh, el, ha in self.arms.values():
            skin.ell(sh, s["delt"], CR)
            skin.limb([sh, sh.lerp(el, 0.5), el], s["upper"])
            skin.limb([el, el.lerp(ha, 0.35), ha], s["fore"])
        q = s["foot"]
        for g, n in ((-1, "r"), (1, "l")):
            hip, kn, an, FR = self.legs[n]
            skin.limb([hip, hip.lerp(kn, 0.45), kn], s["thigh"])
            skin.limb([kn, kn.lerp(an, 0.4), an], s["calf"])
            if s.get("boots"):
                continue
            f = lambda x, y, z: an + FR @ V((x * q, y * q, z * q - 0.12))
            skin.ell(f(0.08, 0, 0.055), V((0.145, 0.10, 0.075)) * q, FR)
            skin.ell(f(-0.06, 0, 0.05), V((0.09, 0.08, 0.06)) * q, FR)
            for tx, ty, tr in ((0.262, -g * 0.068, 0.056), (0.262, g * 0.006, 0.041),
                               (0.235, g * 0.066, 0.037), (0.195, g * 0.112, 0.033)):
                skin.ell(f(tx, ty, tr * 0.95), V((tr * 1.15, tr, tr * 0.95)) * q, FR)
        self.skin = self.done(skin)
        return self.skin

    def boots(self, key="leather", top=0.35, cuff=None, toe=0.0):
        """Stiefel statt nackter Fuesse; toe zieht die Spitze lang."""
        q, r = self.s["foot"], self.s["calf"]
        part = Part("Stiefel", key, 0.026, remesh=0.017, smooth=5)
        rim = Part("Stulpe", cuff or key, 0.017)
        for n in ("r", "l"):
            _, kn, an, FR = self.legs[n]
            f = lambda x, y, z: an + FR @ V((x * q, y * q, z * q - 0.12))
            a = kn.lerp(an, top)
            part.limb([a, kn.lerp(an, 0.7), an], [r[1] + 0.018, r[2] + 0.024, r[2] + 0.018])
            part.ell(f(0.06, 0, 0.06), V((0.17, 0.10, 0.080)) * q, FR)
            part.ell(f(0.20, 0, 0.055), V((0.105, 0.098, 0.070)) * q, FR)
            if toe:
                part.limb([f(0.24, 0, 0.055), f(0.32 + toe, 0, 0.075)], [0.055 * q, 0.022 * q])
            d = (an - kn).normalized()
            rim.tube([a - d * 0.03, a, a + d * 0.05, a + d * 0.07], [r[1] + 0.034, r[1] + 0.052, r[1] + 0.046, r[1] + 0.02], 1, d.orthogonal())
        self.done(part)
        self.done(rim)

    def sleeves(self, key, extra=0.022, upto=0.72, names="rl"):
        u, w, s = self.s["upper"], self.s["fore"], self.s
        part = Part("Aermel", key, 0.021, remesh=0.017, smooth=5)
        for n in names:
            sh, el, ha = self.arms[n]
            part.ell(sh, s["delt"] + extra, self.CR)
            part.limb([sh, sh.lerp(el, 0.5), el], [x + extra for x in u])
            part.limb([el, el.lerp(ha, 0.35), el.lerp(ha, upto)], [w[0] + extra, w[1] + extra, w[2] + extra * 1.3])
        return self.done(part)

    def trousers(self, key, extra=0.018, upto=0.85):
        t, c = self.s["thigh"], self.s["calf"]
        part = Part("Hose", key, 0.024, remesh=0.018, smooth=5)
        part.ell(self.h(0, 0, 0.02), V(self.s["pelvis"]) * 1.08, self.HR)
        for hip, kn, an, _ in self.legs.values():
            part.limb([hip, hip.lerp(kn, 0.45), kn], [x + extra for x in t])
            part.limb([kn, kn.lerp(an, 0.4), kn.lerp(an, upto)], [x + extra for x in c])
        return self.done(part)

    def tunic(self, key, extra=0.03, drop=0.30, flare=1.35):
        """Wams mit kurzem, ausgestelltem Rock."""
        s, g = self.s, extra
        grow = lambda r: tuple(x + g for x in r)
        part = Part("Wams", key, 0.024, remesh=0.018, smooth=6)
        part.ell(self.c(-0.02, 0, 0.02), grow(s["chest"]), self.CR)
        part.ell((self.c(0, 0, -0.25) + self.h(0.02, 0, 0.18)) / 2, grow(s["belly"]), self.CR)
        rx, ry = s["pelvis"][0] + g, s["pelvis"][1] + g
        sway = V((-0.10 * self.p["sway"], 0, 0))
        part.tube([self.h(0, 0, 0.16), self.h(0, 0, 0.02), self.h(0.01, 0, -drop * 0.5) + sway * 0.5, self.h(0.02, 0, -drop) + sway],
                  [ry, ry * 1.08, ry * (1 + flare) / 2, ry * flare], max(0.95, rx / ry), self.HR @ V((1, 0, 0)), 28)
        return self.done(part)

    # ------------------------------------------------------------- Kopf
    def head(self, rage=0.0, dead=False):
        d, k, KR = self.hd, self.k, self.KR
        z = d["size"]
        R = lambda *r: tuple(x * z for x in r)
        hd = Part("Kopf", "skin", 0.020, remesh=0.013, smooth=5)
        hd.ell(k(-0.01, 0, 0.06), R(0.205, 0.185, 0.20), KR)
        j = d["jaw"]
        hd.ell(k(0.07, 0, -0.06), R(0.16 * (0.5 + j / 2), 0.155 * j, 0.14), KR)
        if d["chin"]:
            hd.ell(k(0.165, 0, -0.165), R(0.055 * d["chin"], 0.062 * d["chin"], 0.050 * d["chin"]), KR)
        hd.ell(k(0.155, 0, 0.085), R(0.07, 0.155, 0.045 * d["brow"]), KR)
        n = d["nose"]
        hd.limb([k(0.19, 0, 0.06), k(0.19 + 0.06 * n, 0, -0.005)], [0.036 * z * n, 0.050 * z * n])
        hd.ell(k(0.20 + 0.062 * n, 0, -0.018), R(0.068 * n, 0.066 * n, 0.058 * n), KR)
        for g in (-1, 1):
            hd.ell(k(0.19 + 0.035 * n, g * 0.055 * n, -0.03), R(0.042 * n, 0.036 * n, 0.034 * n), KR)
            hd.ell(k(0.125, g * 0.115 * (0.5 + j / 2), -0.025), R(0.07, 0.062, 0.055), KR)
            hd.ell(k(-0.03, g * (0.185 + 0.012 * d["ear"]), 0.015), R(0.045 * d["ear"], 0.034 * d["ear"], 0.068 * d["ear"]), KR)
        self.head_ob = self.done(hd)
        e = d["eye"]
        if dead:
            ink = Inker(self.head_ob, self.view, self.kit, self.root)
            for g in (-1, 1):
                a, y = 0.034, g * 0.085
                ink.stroke([k(0.2, y - a, 0.065), k(0.2, y, 0.032), k(0.2, y + a, 0.005)], 0.014)
                ink.stroke([k(0.2, y - a, 0.005), k(0.2, y, 0.032), k(0.2, y + a, 0.065)], 0.014)
            ink.done()
        else:
            eyes, lids = Part("Augen", "eye", 0, shadow=False), Part("Lidstrich", "line", 0, shadow=False)
            pup = Part("Pupillen", "line", 0, shadow=False)
            for g in (-1, 1):
                eyes.ell(k(0.168, g * 0.075, 0.035), R(0.036, 0.047 * e, 0.043 * e), KR)
                lids.ell(k(0.158, g * 0.076, 0.040 + 0.008 * d["lash"]), R(0.038, 0.057 * e, 0.051 * e), KR)
                pup.ell(k(0.197, g * 0.066, 0.032), R(0.016, 0.019 * e, 0.024 * e), KR)
            for part in (eyes, lids, pup):
                self.done(part)
        brows = Part("Brauen", d["hair"], 0.012)
        for g in (-1, 1):
            brows.lock(k(0.225, g * 0.018, 0.075 * e - 0.02 * rage), k(0.12, g * 0.185, 0.15 * e + 0.03 * rage),
                       0.040 * d["brow"] * z, KR @ V((0.03, 0, 0.012)), 0.8)
        self.done(brows)

    def mouth(self, z=-0.150, size=1.0, x=0.235, teeth=4):
        k, KR, q = self.k, self.KR, self.hd["size"]
        m = Part("Mund", "mouth", 0.008, shadow=False)
        m.ell(k(x, 0, z), (0.055 * q, 0.092 * size ** 0.5 * q, 0.085 * size * q), KR)
        self.done(m)
        t = Part("Zaehne", "eye", 0.004, shadow=False)
        for i in range(teeth):
            y = (i - (teeth - 1) / 2) * 0.037
            t.ell(k(x + 0.049 - abs(y) * 0.35, y, z + 0.055 * size - 0.017), (0.012 * q, 0.019 * q, 0.022 * q), KR)
        self.done(t)

    def locks(self, count, seed, length, width, flow, skip=None, key=None, cap=True, sway=0.10):
        """Haarschopf; flow(d) liefert die Richtung einer Straehne am Kopfpunkt d."""
        k, KR, r, z = self.k, self.KR, rng(seed), self.hd["size"]
        hair = Part("Haar", key or self.hd["hair"], 0.020)
        if cap:
            hair.ell(k(-0.045, 0, 0.115), (0.205 * z, 0.200 * z, 0.175 * z), KR)
        for _ in range(count):
            a, up = r.uniform(-math.pi, math.pi), r.uniform(-0.25, 1.0)
            q = math.sqrt(1 - up * up)
            d = V((math.cos(a) * q, math.sin(a) * q, up))
            l, w = r.uniform(*length), r.uniform(*width)
            if skip and skip(d):
                continue
            o = V((-0.045 + d.x * 0.17, d.y * 0.17, 0.115 + d.z * 0.145))
            tip = k(*(o + flow(d).normalized() * l * (0.62 if d.x > 0.2 else 1)))
            hair.lock(k(*o), tip + self.back * sway * self.p["sway"] - V((0, 0, 0.10 * self.p["bounce"])),
                      w * z, KR @ (d * 0.05), 0.6, KR @ d)
        self.done(hair)

    # --------------------------------------------------------- Kleidung
    def skirt(self, rows, key="pelt", seed=8, rx=0.0, width=(0.072, 0.092)):
        """rows: (Radius, Hoehe, Laenge, Anzahl)."""
        r, sway = rng(seed), self.p["sway"]
        part = Part("Schurz", key, 0.019)
        for row, (rad, z, ln, n) in enumerate(rows):
            for i in range(n):
                a = -math.pi + 2 * math.pi * (i + 0.5 * row) / n
                x, y = math.cos(a), math.sin(a)
                l = ln * r.uniform(0.85, 1.2)
                part.lock(self.h(x * rad * 0.88 + rx, y * rad, z),
                          self.h(x * rad * 1.22 + rx, y * rad * 1.2, z - l)
                          + V((-0.16 * sway * (0.7 + 0.3 * x), 0, 0.05 * self.p["bounce"])),
                          r.uniform(*width), self.HR @ V((x * 0.04, y * 0.04, 0)), 0.42, self.HR @ V((x, y, 0)))
        self.done(part)

    def belt(self, rx=0.285, ry=0.318, z=0.125, w=0.050, key="leather"):
        part = Part("Guertel", key, 0.016)
        pts = [self.h(math.cos(a) * rx, math.sin(a) * ry, z) for a in (2 * math.pi * i / 32 for i in range(33))]
        self.done(part.tube(pts, [w] * 33, 0.55, V((1, 0, 0))))

    def wraps(self, names="rl", ts=(0.60, 0.70, 0.80), r=0.105, key="leather"):
        part = Part("Wickel", key, 0.014)
        for n in names:
            _, el, ha = self.arms[n]
            d = (ha - el).normalized()
            for t in ts:
                q = el.lerp(ha, t)
                part.tube([q - d * 0.026, q, q + d * 0.026], [r * 0.95, r * 1.04, r * 0.94], 1, d.orthogonal())
        self.done(part)

    def cuffs(self, key="fur", r0=0.105, rows=((0.42, 11, 0.21), (0.28, 11, 0.17)), width=0.058):
        part, r = Part("Stulpen", key, 0.017), rng(21)
        for n in ("r", "l"):
            _, kn, an, _ = self.legs[n]
            d = (an - kn).normalized()
            s1 = d.cross(V((0, 1, 0))).normalized()
            s2 = d.cross(s1)
            for row, (t, cnt, l) in enumerate(rows):
                for i in range(cnt):
                    a = 2 * math.pi * (i + row * 0.5) / cnt
                    o = s1 * math.cos(a) + s2 * math.sin(a)
                    q = kn.lerp(an, t) + o * r0
                    part.lock(q, q + d * l * r.uniform(0.85, 1.2) + o * 0.065, width, o * 0.025, 0.55, o)
        self.done(part)

    # ----------------------------------------------------------- Haende
    def grip(self, n, axis, r=0.050):
        """Faust, die einen Stiel mit Radius r umschliesst."""
        q = self.s["hand"]
        part = Part("Hand " + n, self.s.get("glove", "skin"), 0.020, remesh=0.0125, smooth=4)
        _, el, ha = self.arms[n]
        axis = V(axis).normalized()
        g = (ha - el).normalized()
        out = g - axis * g.dot(axis)
        out = out.normalized() if out.length > 0.05 else axis.orthogonal().normalized()
        lat = axis.cross(out).normalized()
        part.ell(ha - out * 0.045 * q, 0.088 * q)
        for j in range(4):
            o = ha + axis * (0.075 - j * 0.050) * q
            arc = [o + (out * math.sin(w) + lat * math.cos(w)) * (r + 0.026) * q for w in (-0.6, 0.2, 1.0, 1.8, 2.6, 3.3)]
            part.tube(*resample(arc, [0.031 * q] * 6, 3), 1, axis)
            part.ell(arc[0], 0.031 * q)
            part.ell(arc[-1], 0.031 * q)
        self.done(part)

    def fist(self, n, open_=False):
        q = self.s["hand"]
        part = Part("Hand " + n, self.s.get("glove", "skin"), 0.020, remesh=0.0125, smooth=4)
        _, el, ha = self.arms[n]
        d = (ha - el).normalized()
        part.ell(ha + d * 0.05 * q, 0.098 * q)
        fwd = V((1, 0, 0)) - d * d.x
        fwd = fwd.normalized() if fwd.length > 0.05 else d.orthogonal().normalized()
        lat = d.cross(fwd)
        for j in range(4):
            o = ha + (d * 0.10 + lat * (-0.084 + j * 0.056)) * q
            if open_:
                part.limb([o, o + (d * 0.09 + lat * (j - 1.5) * 0.018) * q, o + (d * 0.16 + fwd * 0.02 + lat * (j - 1.5) * 0.03) * q],
                          [0.033 * q, 0.031 * q, 0.026 * q])
            else:
                part.limb([o, o + (d * 0.045 + fwd * 0.05) * q, o + fwd * 0.10 * q], [0.033 * q, 0.033 * q, 0.029 * q])
        part.limb([ha + (fwd * 0.05 - lat * 0.02) * q, ha + (d * 0.05 + fwd * 0.12 - lat * 0.07) * q], [0.036 * q, 0.030 * q])
        self.done(part)

    def muscles(self, belly=True):
        c = self.c
        w = self.s["chest"][1] / 0.37
        ink = Inker(self.skin, self.view, self.kit, self.root)
        ink.stroke([c(0.26, -0.01, 0.13), c(0.27, 0, 0.0), c(0.26, 0.0, -0.09)], 0.010)
        ink.stroke([c(0.27, -0.02, -0.075), c(0.25, -0.15 * w, -0.095), c(0.17, -0.29 * w, -0.03)], 0.014)
        ink.stroke([c(0.27, 0.02, -0.075), c(0.25, 0.15 * w, -0.095), c(0.17, 0.28 * w, -0.03)], 0.012)
        if belly:
            ink.stroke([c(0.27, 0, -0.16), c(0.27, 0, -0.26), c(0.27, 0.0, -0.36)], 0.009)
            for z in (-0.19, -0.285):
                ink.stroke([c(0.27, -0.13 * w, z + 0.01), c(0.28, -0.07 * w, z - 0.008), c(0.28, -0.02, z)], 0.008)
        sh, el, _ = self.arms["r"]
        m = sh.lerp(el, 0.62)
        ink.stroke([m + V((0.02, -0.1, 0.09)), m + V((0.045, -0.1, 0.0)), m + V((0.02, -0.1, -0.07))], 0.010)
        ink.done()

    def cheek_paint(self, lines=2, width=0.017):
        k = self.k
        ink = Inker(self.head_ob, self.view, self.kit, self.root, "paint")
        for j in range(lines):
            z = -0.012 - j * 0.044
            ink.stroke([k(0.20, -0.10, z), k(0.13, -0.15, z - 0.012), k(0.03, -0.18, z - 0.004)], width, 0.001)
        ink.done()
