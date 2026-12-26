"""
Procedural Blender scene: Shaniwar Wada, Delhi Darwaza at sunrise.

  blender -b --python build.py                 build only, saves scene.blend
  blender -b --python build.py -- --test       stage-00 and stage-09 at 540x960 -> renders/test/
  blender -b --python build.py -- --all        all 10 stages at 1080x1920       -> renders/
  blender -b --python build.py -- --stage 5    one stage at 1080x1920           -> renders/
  Add --samples 32 to any of these for a faster, slightly rougher render.

Needs Blender 4.2 or newer. No add-ons, downloads, models or textures.
Units are metres. The gate faces -Y, towards the camera.
"""
import json
import math
import os
import random
import sys
import time
import traceback

import bpy

# ------------------------------------------------------------------ SETTINGS
PLACE = "Shaniwar Wada"
STAGE = 9                    # 0 to 9, set by render_stage()
WATER_MODE = "wet_stone"     # "wet_stone" = rain-wet path, "pool" = reflection pool
SEED = 7

GATE_HEIGHT = 11.0
ARCH_WIDTH, ARCH_SPRING, ARCH_RISE = 4.6, 4.2, 2.9
BASTION_X, BASTION_Y, BASTION_R = 7.4, 0.8, 3.6
WALL_HEIGHT = 7.6
PATH_HALF_WIDTH = 4.5

N_TREES_BACK, N_TREES_FRONT, N_SHRUBS, N_GRASS, N_BIRDS = 28, 14, 40, 620, 72

# Same camera for stage-00 to stage-08, second one for stage-09
CAM_MAIN = dict(loc=(0.0, -54.0, 6.0), aim=(0.0, 0.0), lens=35.0, shift_y=0.0)
CAM_HERO = dict(loc=(-3.0, -46.0, 2.6), aim=(-0.3, 0.0), lens=30.0, shift_y=0.05)

SUN_AZIMUTH = math.radians(-124)   # clockwise from +Y: sun is front-left of the gate
SUN_ELEV_SKY, SUN_ELEV_HERO = math.radians(17), math.radians(13)

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = os.path.join(HERE, "renders")
STAGE_NAMES = ["blockout", "procedural modeling", "PBR materials", "instancing",
               "global illumination", "water shader", "physical sky",
               "volumetric fog", "particle systems", "camera path"]

COL, MAT, LIGHT, VALUES = {}, {}, {}, {}
MESH_MATS = {}     # mesh name -> its real materials (grey clay replaces them in stage 0 and 1)
rng = random.Random(SEED)


def safe_set(obj, attr, *values):
    """Set the first value this Blender version accepts. Returns False if none fits."""
    for v in values:
        try:
            if hasattr(obj, attr):
                setattr(obj, attr, v)
                return True
        except (TypeError, ValueError, AttributeError):
            continue
    return False


# ------------------------------------------------------------------ GEOMETRY
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


class Geo:
    """Collects vertices, faces, UVs (in metres) and material slots for one mesh."""

    def __init__(self):
        self.v, self.f, self.uv, self.m = [], [], [], []

    def face(self, pts, mat=0, out=None, uv=None):
        """Add a polygon. `out` is a rough outward direction used to fix the winding."""
        n = (0.0, 0.0, 0.0)
        for i in range(len(pts)):
            c = cross(pts[i], pts[(i + 1) % len(pts)])
            n = (n[0] + c[0], n[1] + c[1], n[2] + c[2])
        if dot(n, n) < 1e-14:
            return
        if out is not None and dot(n, out) < 0:
            pts = pts[::-1]
            uv = uv[::-1] if uv else None
        if uv is None:
            a = [abs(x) for x in n]
            if a[2] >= a[0] and a[2] >= a[1]:
                uv = [(p[0], p[1]) for p in pts]
            elif a[1] >= a[0]:
                uv = [(p[0], p[2]) for p in pts]
            else:
                uv = [(p[1], p[2]) for p in pts]
        i0 = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i0, i0 + len(pts))))
        self.uv.extend(uv)
        self.m.append(mat)

    def box(self, x0, x1, y0, y1, z0, z1, bevel=0.03, mat=0):
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        h = (abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2)
        b = min(bevel, min(h) * 0.45)

        def p(s, axis):
            return tuple(c[k] + s[k] * (h[k] if k == axis else h[k] - b) for k in range(3))

        for a in range(3):
            i, j = (a + 1) % 3, (a + 2) % 3
            for sa in (-1, 1):
                quad = []
                for si, sj in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    s = [0, 0, 0]
                    s[a], s[i], s[j] = sa, si, sj
                    quad.append(p(s, a))
                out = [0, 0, 0]
                out[a] = sa
                self.face(quad, mat, out)
            for si in (-1, 1):          # chamfer along axis a
                for sj in (-1, 1):
                    lo, hi = [0, 0, 0], [0, 0, 0]
                    lo[a], hi[a] = -1, 1
                    lo[i] = hi[i] = si
                    lo[j] = hi[j] = sj
                    out = [0, 0, 0]
                    out[i], out[j] = si, sj
                    self.face([p(lo, i), p(hi, i), p(hi, j), p(lo, j)], mat, out)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = (sx, sy, sz)
                    self.face([p(s, 0), p(s, 1), p(s, 2)], mat, s)

    def lathe(self, profile, cx=0.0, cy=0.0, segs=48, mat=0):
        """Spin a (radius, z) profile, listed bottom to top, around a vertical axis."""
        length = 0.0
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            step = math.hypot(r1 - r0, z1 - z0)
            dr, dz = r1 - r0, z1 - z0
            for k in range(segs):
                a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
                am = (a0 + a1) / 2

                def q(r, z, a):
                    return (cx + r * math.cos(a), cy + r * math.sin(a), z)

                rm = max(r0, r1)
                pts = [q(r0, z0, a0), q(r0, z0, a1), q(r1, z1, a1), q(r1, z1, a0)]
                uv = [(a0 * rm, length), (a1 * rm, length),
                      (a1 * rm, length + step), (a0 * rm, length + step)]
                if r0 < 1e-6:
                    pts, uv = pts[1:], uv[1:]
                elif r1 < 1e-6:
                    pts, uv = pts[:3], uv[:3]
                self.face(pts, mat, (dz * math.cos(am), dz * math.sin(am), -dr), uv)
            length += step

    def tube(self, p0, p1, r0, r1, segs=8, mat=0):
        d = unit(sub(p1, p0))
        s = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
        t = cross(d, s)
        length = math.sqrt(dot(sub(p1, p0), sub(p1, p0)))
        for k in range(segs):
            a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs

            def q(p, r, a):
                return tuple(p[i] + r * (math.cos(a) * s[i] + math.sin(a) * t[i]) for i in range(3))

            am = (a0 + a1) / 2
            out = tuple(math.cos(am) * s[i] + math.sin(am) * t[i] for i in range(3))
            self.face([q(p0, r0, a0), q(p0, r0, a1), q(p1, r1, a1), q(p1, r1, a0)], mat, out,
                      [(a0 * r0, 0), (a1 * r0, 0), (a1 * r0, length), (a0 * r0, length)])

    def prism(self, outline, y0, y1, mat=0):
        """Extrude a convex (x, z) outline from y0 to y1."""
        cx = sum(p[0] for p in outline) / len(outline)
        cz = sum(p[1] for p in outline) / len(outline)
        self.face([(x, y0, z) for x, z in outline], mat, (0, -1, 0))
        self.face([(x, y1, z) for x, z in outline], mat, (0, 1, 0))
        for i, (x0, z0) in enumerate(outline):
            x1, z1 = outline[(i + 1) % len(outline)]
            self.face([(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], mat,
                      ((x0 + x1) / 2 - cx, 0, (z0 + z1) / 2 - cz))


def arch_curve(width, spring, rise, n=28, cusps=0, cusp_depth=0.0):
    """Pointed arch as (x, z) points, left to right, built from two circle arcs."""
    a = width / 2
    c = max(0.0, (rise * rise - a * a) / (2 * a))
    r = a + c
    pts = []
    for i in range(n + 1):
        x = -a * math.cos(math.pi * i / n)
        z = spring + math.sqrt(max(0.0, r * r - (abs(x) + c) ** 2))
        if cusps:
            z = max(spring, z - cusp_depth * (1 - abs(math.sin(math.pi * cusps * i / n))))
        pts.append((x, z))
    return pts


def arch_wall(g, x0, x1, z0, z1, y0, y1, cx, width, spring, rise, mat=0, cusps=0, cusp_depth=0.0, n=28):
    """Solid wall with an arched opening cut through it."""
    curve = [(cx + x, z0 + z) for x, z in arch_curve(width, spring, rise, n, cusps, cusp_depth)]
    lo, hi = cx - width / 2, cx + width / 2
    for y, ny in ((y0, -1), (y1, 1)):
        for a, b in ((x0, lo), (hi, x1)):
            g.face([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], mat, (0, ny, 0))
        for (xa, za), (xb, zb) in zip(curve, curve[1:]):
            g.face([(xa, y, za), (xb, y, zb), (xb, y, z1), (xa, y, z1)], mat, (0, ny, 0))
    for (xa, za), (xb, zb) in zip(curve, curve[1:]):
        g.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], mat, (0, 0, -1))
    zs = z0 + spring
    g.face([(lo, y0, z0), (lo, y1, z0), (lo, y1, zs), (lo, y0, zs)], mat, (1, 0, 0))
    g.face([(hi, y0, z0), (hi, y1, z0), (hi, y1, zs), (hi, y0, zs)], mat, (-1, 0, 0))
    g.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, (0, 0, 1))
    g.face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], mat, (-1, 0, 0))
    g.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat, (1, 0, 0))


def arch_band(g, cx, z0, width, spring, rise, band, y0, y1, mat=0, n=28):
    """Raised moulding that follows an arch and its two side posts."""
    inner = arch_curve(width, spring, rise, n)
    outer = arch_curve(width + 2 * band, spring, rise + band * 1.25, n)
    inner = [(inner[0][0], 0.0)] + inner + [(inner[-1][0], 0.0)]
    outer = [(outer[0][0], 0.0)] + outer + [(outer[-1][0], 0.0)]
    inner = [(cx + x, z0 + z) for x, z in inner]
    outer = [(cx + x, z0 + z) for x, z in outer]
    for i in range(len(inner) - 1):
        a, b, c, d = inner[i], inner[i + 1], outer[i + 1], outer[i]
        g.face([(p[0], y0, p[1]) for p in (a, b, c, d)], mat, (0, -1, 0))
        away = (d[0] - a[0], 0, d[1] - a[1])
        g.face([(d[0], y0, d[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), (d[0], y1, d[1])], mat, away)
        g.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat,
               (-away[0], 0, -away[2]))


# ------------------------------------------------------------------ OBJECTS
def make_mesh(name, g, mats, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(g.v, [], g.f)
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [c for uv in g.uv for c in uv])
    for m in mats:
        me.materials.append(MAT[m])
    me.polygons.foreach_set("material_index", g.m)
    if smooth:
        weld(me)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(35))
    me.update()
    MESH_MATS[me.name] = list(mats)
    return me


def weld(me):
    """Merge doubled vertices so smooth shading flows over neighbouring faces."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)
    bm.to_mesh(me)
    bm.free()


def place(name, data, col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, data)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    COL[col].objects.link(ob)
    return ob


def make_object(name, g, mats, col, smooth=False, **kw):
    return place(name, make_mesh(name, g, mats, smooth), col, **kw)


def make_box(name, x0, x1, y0, y1, z0, z1, mat, col, bevel=0.03):
    g = Geo()
    g.box(x0, x1, y0, y1, z0, z1, bevel)
    return make_object(name, g, [mat], col)


def make_cylinder(name, x, y, z0, z1, r0, r1, mat, col, segs=48):
    g = Geo()
    g.lathe([(r0, z0), (r1, z1), (0.0, z1)], x, y, segs)
    return make_object(name, g, [mat], col, smooth=True)


def make_arch(name, cx, z0, width, spring, rise, band, y0, y1, mat, col):
    g = Geo()
    arch_band(g, cx, z0, width, spring, rise, band, y0, y1)
    return make_object(name, g, [mat], col)


# ------------------------------------------------------------------ SHADER HELPERS
def sock(sockets, *names):
    """Find a socket by identifier or name. Names differ a little between versions."""
    items = list(sockets)
    for n in names:
        for s in items:
            if s.identifier.lower() == n.lower():
                return s
        hits = [s for s in items if s.name.lower() == n.lower()]
        if hits:
            return next((s for s in hits if getattr(s, "enabled", True)), hits[0])
    raise KeyError("Socket %s not found, available: %s" % (names, [s.name for s in items]))


class Nodes:
    """Small wrapper that keeps the shader code short."""

    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def new(self, kind, props=None, **inputs):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            safe_set(n, k, v)
        for k, v in inputs.items():
            self.put(sock(n.inputs, k.replace("_", " ")), v)
        return n

    def put(self, socket, v):
        if hasattr(v, "links"):          # another socket
            self.t.links.new(v, socket)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and socket.type == "RGBA":
            socket.default_value = (*v, 1.0)
        else:
            socket.default_value = v

    def value(self, key, v=0.0):
        """A number that apply_stage() can change later."""
        n = self.t.nodes.new("ShaderNodeValue")
        n.outputs[0].default_value = v
        VALUES.setdefault(key, []).append(n.outputs[0])
        return n.outputs[0]

    def math(self, op, a, b=0.0, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def ramp(self, fac, stops):
        n = self.t.nodes.new("ShaderNodeValToRGB")
        el = n.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (pos, c) in zip(el, stops):
            e.position = pos
            e.color = (*c, 1.0) if isinstance(c, tuple) else (c, c, c, 1.0)
        self.put(n.inputs[0], fac)
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", blend
        self.put(sock(n.inputs, "Factor_Float"), fac)
        self.put(sock(n.inputs, "A_Color"), a)
        self.put(sock(n.inputs, "B_Color"), b)
        return sock(n.outputs, "Result_Color")

    def noise(self, vec, scale, detail=4.0, rough=0.55):
        n = self.new("TexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough)
        return sock(n.outputs, "Fac", "Factor")

    def scaled(self, vec, s):
        n = self.new("VectorMath", {"operation": "MULTIPLY"})
        self.put(n.inputs[0], vec)
        self.put(n.inputs[1], s)
        return n.outputs[0]

    def bump(self, height, strength, distance):
        return self.new("Bump", Height=height, Strength=strength, Distance=distance).outputs[0]

    def coord(self, name):
        return sock(self.new("TexCoord").outputs, name)

    def position(self):
        return sock(self.new("NewGeometry").outputs, "Position")

    def surface(self, shader, socket="Surface"):
        out = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.t.links.new(shader, sock(out.inputs, socket))

    def principled(self, **inputs):
        n = self.t.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in inputs.items():
            self.put(sock(n.inputs, k.replace("_", " ")), v)
        return n.outputs[0]


def make_material(name, builder):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    builder(Nodes(m.node_tree))
    MAT[name] = m
    return m


# ------------------------------------------------------------------ MATERIALS
def m_clay(color):
    return lambda n: n.surface(n.principled(Base_Color=color, Roughness=0.9))


def m_stone(c1, c2, mortar, block_w, block_h, bump=0.55, grime=True):
    def build(n):
        pos = n.position()
        warp = n.noise(pos, 2.2, 3.0)
        brick = n.new("TexBrick", Vector=n.coord("UV"), Color1=c1, Color2=c2, Mortar=mortar,
                      Scale=1.0, Mortar_Size=0.014, Mortar_Smooth=0.35, Bias=0.0,
                      Brick_Width=block_w, Row_Height=block_h)
        color, joint = sock(brick.outputs, "Color"), sock(brick.outputs, "Fac", "Factor")
        color = n.mix(0.75, color, n.ramp(warp, [(0.25, 0.42), (0.55, 1.0), (0.8, 1.35)]), "MULTIPLY")
        streaks = n.noise(n.scaled(pos, (1.6, 1.6, 0.16)), 1.0, 5.0)
        color = n.mix(0.6, color, n.ramp(streaks, [(0.35, 0.45), (0.6, 1.0)]), "MULTIPLY")
        if grime:                       # damp, darker stone near the ground
            z = sock(n.new("SeparateXYZ", Vector=pos).outputs, "Z")
            low = n.math("SUBTRACT", 1.0, n.math("DIVIDE", z, 2.6), clamp=True)
            low = n.math("MULTIPLY", low, n.math("MULTIPLY", warp, 1.5), clamp=True)
            color = n.mix(low, color, (0.055, 0.060, 0.035))
        ao = n.new("AmbientOcclusion", Distance=1.2)
        color = n.mix(n.value("AO"), color, n.ramp(sock(ao.outputs, "AO"), [(0.0, 0.18), (0.85, 1.0)]),
                      "MULTIPLY")
        fine = n.noise(pos, 14.0, 8.0, 0.65)
        height = n.math("ADD", n.math("MULTIPLY", fine, 0.55), n.math("MULTIPLY", warp, 0.8))
        height = n.math("SUBTRACT", height, n.math("MULTIPLY", joint, 0.9))
        n.surface(n.principled(Base_Color=color, Roughness=n.ramp(fine, [(0.2, 0.72), (0.8, 0.95)]),
                               Normal=n.bump(height, bump, 0.06)))
    return build


def m_wood(dark, light):
    def build(n):
        pos = n.position()
        grain = n.noise(n.scaled(pos, (9.0, 9.0, 0.55)), 2.2, 7.0, 0.6)
        fine = n.noise(n.scaled(pos, (60.0, 60.0, 2.5)), 1.0, 3.0)
        color = n.ramp(grain, [(0.28, dark), (0.72, light)])
        color = n.mix(0.5, color, n.ramp(fine, [(0.35, 0.45), (0.6, 1.0)]), "MULTIPLY")
        height = n.math("ADD", grain, n.math("MULTIPLY", fine, 0.5))
        n.surface(n.principled(Base_Color=color, Roughness=n.ramp(grain, [(0.2, 0.45), (0.8, 0.7)]),
                               Normal=n.bump(height, 0.5, 0.02)))
    return build


def m_metal(color, r0, r1):
    def build(n):
        wear = n.noise(n.position(), 9.0, 5.0)
        n.surface(n.principled(Base_Color=n.mix(n.ramp(wear, [(0.4, 0.0), (0.75, 0.7)]), color,
                                                tuple(c * 0.3 for c in color)),
                               Metallic=1.0, Roughness=n.ramp(wear, [(0.3, r0), (0.7, r1)])))
    return build


def m_leaf(greens):
    def build(n):
        rnd = sock(n.new("ObjectInfo").outputs, "Random")
        patch = n.noise(n.position(), 1.3, 3.0)
        fac = n.math("ADD", n.math("MULTIPLY", rnd, 0.35), n.math("MULTIPLY", patch, 0.7))
        color = n.ramp(fac, [(0.2, greens[0]), (0.5, greens[1]), (0.8, greens[2])])
        glow = n.new("BsdfTranslucent", Color=n.mix(0.5, color, (0.30, 0.34, 0.03)))
        mix = n.t.nodes.new("ShaderNodeMixShader")
        n.put(mix.inputs[0], 0.3)
        n.put(mix.inputs[1], n.principled(Base_Color=color, Roughness=0.5))
        n.put(mix.inputs[2], glow.outputs[0])
        n.surface(mix.outputs[0])
    return build


def m_ground(n):
    pos = n.position()
    big, fine = n.noise(pos, 0.35, 4.0), n.noise(pos, 9.0, 8.0, 0.7)
    grass = n.ramp(fine, [(0.3, (0.030, 0.050, 0.012)), (0.7, (0.095, 0.125, 0.032))])
    dirt = n.ramp(fine, [(0.3, (0.095, 0.062, 0.036)), (0.7, (0.200, 0.138, 0.082))])
    n.surface(n.principled(Base_Color=n.mix(n.ramp(big, [(0.45, 0.0), (0.62, 1.0)]), grass, dirt),
                           Roughness=0.95, Normal=n.bump(fine, 0.8, 0.08)))


def m_path(n):
    """Stone paving. WET 0 = dry, WET 1 = morning rain with mirror-like puddles."""
    pos, wet = n.position(), n.value("WET")
    rnd = sock(n.new("ObjectInfo").outputs, "Random")
    fine, big = n.noise(pos, 11.0, 8.0, 0.65), n.noise(pos, 0.42, 2.0, 0.4)
    color = n.ramp(rnd, [(0.0, (0.150, 0.118, 0.088)), (0.5, (0.215, 0.168, 0.122)),
                         (1.0, (0.270, 0.215, 0.158))])
    color = n.mix(0.7, color, n.ramp(fine, [(0.25, 0.55), (0.7, 1.15)]), "MULTIPLY")
    puddle = n.math("MULTIPLY", n.ramp(big, [(0.42, 0.0), (0.54, 1.0)]), wet)
    color = n.mix(n.math("MULTIPLY", wet, 0.45), color, (0.35, 0.33, 0.31), "MULTIPLY")
    color = n.mix(n.math("MULTIPLY", puddle, 0.75), color, (0.022, 0.021, 0.020))
    damp = n.mix(wet, (0.85, 0.85, 0.85), (0.34, 0.34, 0.34))
    ripple = n.noise(n.scaled(pos, (1.0, 0.45, 1.0)), 2.4, 2.0)
    height = n.math("ADD", n.math("MULTIPLY", fine, n.math("SUBTRACT", 1.0, puddle)),
                    n.math("MULTIPLY", ripple, n.math("MULTIPLY", puddle, 0.10)))
    n.surface(n.principled(Base_Color=color, Roughness=n.mix(puddle, damp, (0.035, 0.035, 0.035)),
                           Specular_IOR_Level=n.math("ADD", 0.5, n.math("MULTIPLY", puddle, 0.5)),
                           Normal=n.bump(height, 0.35, 0.03)))


def m_water(n):
    ripple = n.noise(n.scaled(n.position(), (1.0, 0.4, 1.0)), 2.6, 3.0)
    n.surface(n.principled(Base_Color=(0.012, 0.030, 0.030), Roughness=0.03, IOR=1.33,
                           Specular_IOR_Level=1.0, Normal=n.bump(ripple, 0.10, 0.03)))


def m_tiles(n):
    tile = n.new("TexBrick", Vector=n.coord("UV"), Color1=(0.27, 0.105, 0.055), Color2=(0.19, 0.075, 0.042),
                 Mortar=(0.05, 0.022, 0.015), Scale=1.0, Mortar_Size=0.02, Mortar_Smooth=0.6,
                 Brick_Width=0.26, Row_Height=0.34)
    joint, fine = sock(tile.outputs, "Fac", "Factor"), n.noise(n.position(), 7.0, 6.0)
    color = n.mix(0.7, sock(tile.outputs, "Color"), n.ramp(fine, [(0.3, 0.5), (0.7, 1.2)]), "MULTIPLY")
    n.surface(n.principled(Base_Color=color, Roughness=0.85,
                           Normal=n.bump(n.math("SUBTRACT", n.math("MULTIPLY", fine, 0.4), joint), 0.7, 0.05)))


def m_emit(base, color, key):
    def build(n):
        n.surface(n.principled(Base_Color=base, Roughness=0.6, Emission_Color=color,
                               Emission_Strength=n.value(key)))
    return build


def m_flag(n):
    weave = n.noise(n.position(), 3.0, 3.0)
    n.surface(n.principled(Base_Color=n.ramp(weave, [(0.3, (0.62, 0.13, 0.010)), (0.7, (0.86, 0.23, 0.020))]),
                           Roughness=0.8))


def m_fog(n):
    pos = n.coord("Object")
    z = sock(n.new("SeparateXYZ", Vector=pos).outputs, "Z")
    fade = n.math("SUBTRACT", 1.0, n.math("DIVIDE", z, 13.0), clamp=True)
    wisps = n.ramp(n.noise(n.scaled(pos, (1.0, 1.0, 2.5)), 0.09, 3.0), [(0.3, 0.35), (0.7, 1.3)])
    density = n.math("MULTIPLY", n.math("MULTIPLY", fade, wisps), n.value("FOG"))
    vol = n.new("VolumeScatter", Color=(1.0, 0.86, 0.70), Density=density, Anisotropy=0.35)
    n.surface(vol.outputs[0], "Volume")


def make_materials():
    make_material("clay", m_clay((0.46, 0.46, 0.47)))
    make_material("clay_dark", m_clay((0.20, 0.20, 0.21)))
    make_material("clay_floor", m_clay((0.62, 0.62, 0.63)))
    make_material("stone", m_stone((0.300, 0.222, 0.150), (0.205, 0.152, 0.106), (0.070, 0.052, 0.038), 0.95, 0.44))
    make_material("brick", m_stone((0.365, 0.205, 0.122), (0.270, 0.148, 0.088), (0.120, 0.080, 0.055),
                                   0.42, 0.15, 0.45, grime=False))
    make_material("trim", m_stone((0.390, 0.290, 0.190), (0.330, 0.240, 0.155), (0.200, 0.145, 0.095),
                                  1.6, 0.9, 0.35, grime=False))
    make_material("wood", m_wood((0.028, 0.013, 0.007), (0.120, 0.056, 0.025)))
    make_material("wood_light", m_wood((0.065, 0.028, 0.013), (0.210, 0.098, 0.042)))
    make_material("brass", m_metal((0.80, 0.52, 0.18), 0.22, 0.45))
    make_material("iron", m_metal((0.10, 0.09, 0.085), 0.40, 0.65))
    make_material("leaf", m_leaf([(0.022, 0.050, 0.010), (0.055, 0.110, 0.020), (0.130, 0.175, 0.035)]))
    make_material("bark", m_wood((0.045, 0.030, 0.020), (0.150, 0.105, 0.070)))
    make_material("ground", m_ground)
    make_material("path", m_path)
    make_material("water", m_water)
    make_material("tiles", m_tiles)
    make_material("flag", m_flag)
    make_material("dark", m_emit((0.012, 0.009, 0.007), (1.0, 0.45, 0.13), "WINDOW"))
    make_material("lampglass", m_emit((0.80, 0.70, 0.50), (1.0, 0.55, 0.20), "LAMP"))
    make_material("bird", m_clay((0.012, 0.012, 0.015)))
    make_material("fog", m_fog)


# ------------------------------------------------------------------ BUILDING
def build_blockout():
    """stage-00: only grey boxes and two cylinders."""
    c = "Blockout"
    make_box("B_ground", -200, 200, -80, 200, -0.3, 0.0, "clay_floor", c, 0)
    make_box("B_gate", -5, 5, 0, 4, 0, GATE_HEIGHT, "clay", c, 0)
    make_box("B_door", -2.3, 2.3, -0.12, 0.1, 0, 6.4, "clay_dark", c, 0)
    make_box("B_hall", -4.7, 4.7, 0, 4, GATE_HEIGHT, 15.4, "clay", c, 0)
    for s in (-1, 1):
        make_cylinder("B_bastion", s * BASTION_X, BASTION_Y, 0, 12.3, BASTION_R, BASTION_R, "clay", c, 24)
        make_box("B_wall", s * 10, s * 45, 1.2, 3.6, 0, WALL_HEIGHT, "clay", c, 0)


def merlon_mesh():
    g = Geo()
    g.prism([(-0.40, 0), (0.40, 0), (0.42, 0.62), (0.24, 0.95), (0, 1.22), (-0.24, 0.95), (-0.42, 0.62)], -0.2, 0.2)
    return make_mesh("Merlon", g, ["trim"])


def window_mesh():
    g = Geo()
    arch_band(g, 0, 0, 0.55, 0.75, 0.38, 0.14, -0.14, 0.12, 0, 12)
    g.box(-0.50, 0.50, -0.20, 0.10, -0.16, 0.0, 0.02, 0)
    g.prism([(-0.275, 0), (0.275, 0)] + [(x, z) for x, z in reversed(arch_curve(0.55, 0.75, 0.38, 12))],
            -0.03, 0.10, 1)
    return make_mesh("Window", g, ["trim", "dark"])


def build_bastions(merlon, window):
    r, top = BASTION_R, 11.4
    g = Geo()
    g.lathe([(r + 0.30, 0), (r + 0.26, 0.7), (r + 0.06, 0.85), (r - 0.05, 6.2)], 0, 0, 64, 0)
    g.lathe([(r - 0.05, 6.2), (r + 0.14, 6.3), (r + 0.14, 6.55), (r - 0.07, 6.65)], 0, 0, 64, 2)
    g.lathe([(r - 0.07, 6.65), (r - 0.15, 10.5)], 0, 0, 64, 1)
    g.lathe([(r - 0.15, 10.5), (r + 0.10, 10.75), (r + 0.10, 11.0), (r + 0.24, 11.15), (r + 0.24, top),
             (r - 0.3, top), (r - 0.3, top - 0.3), (0, top - 0.3)], 0, 0, 64, 2)
    body = make_mesh("Bastion", g, ["stone", "brick", "trim"], smooth=True)
    for s in (-1, 1):
        cx = s * BASTION_X
        place("Bastion", body, "Building", (cx, BASTION_Y, 0))
        for k in range(22):
            a = 2 * math.pi * k / 22
            place("Merlon", merlon, "Building",
                  (cx + (r + 0.02) * math.cos(a), BASTION_Y + (r + 0.02) * math.sin(a), top), (0, 0, a + math.pi / 2))
        for z, rad, angles in ((8.2, r - 0.10, (-128, -90, -52)), (3.4, r + 0.0, (-112, -68))):
            for deg in angles:
                a = math.radians(deg)
                place("Window", window, "Building",
                      (cx + rad * math.cos(a), BASTION_Y + rad * math.sin(a), z), (0, 0, a + math.pi / 2))


def build_gate(window):
    g = Geo()
    arch_wall(g, -5, 5, 0, GATE_HEIGHT, 0, 4, 0, ARCH_WIDTH, ARCH_SPRING, ARCH_RISE)
    make_object("Gate_block", g, ["stone"], "Building")
    make_arch("Gate_arch_outer", 0, 0, ARCH_WIDTH, ARCH_SPRING, ARCH_RISE, 0.42, -0.22, 0.1, "trim", "Building")
    make_arch("Gate_arch_inner", 0, 0, ARCH_WIDTH - 0.5, ARCH_SPRING, ARCH_RISE - 0.3, 0.27, 0.55, 0.9,
              "trim", "Building")
    g = Geo()
    for s in (-1, 1):                                 # tall frame around the arch
        g.box(s * 3.45, s * 3.75, -0.20, 0.1, 0, 8.35, 0.04)
    g.box(-3.75, 3.75, -0.20, 0.1, 8.05, 8.35, 0.04)
    g.box(-4.6, 4.6, -0.32, 0.1, 8.75, 9.0, 0.05)
    g.box(-4.6, 4.6, -0.42, 0.1, 10.55, 11.0, 0.06)
    for i in range(13):                               # brackets that carry the balcony
        x = -4.2 + i * 0.7
        g.box(x - 0.10, x + 0.10, -0.85, 0.0, 10.15, 10.98, 0.03)
    make_object("Gate_trim", g, ["trim"], "Building")
    g = Geo()
    g.lathe([(0.0, 0.0), (0.46, 0.0), (0.46, 0.10), (0.34, 0.14), (0.30, 0.10), (0.16, 0.12), (0.10, 0.22), (0.0, 0.24)],
            segs=32)
    rosette = make_mesh("Rosette", g, ["trim"], smooth=True)
    for s in (-1, 1):
        place("Rosette", rosette, "Building", (s * 2.55, 0.02, 7.25), (math.pi / 2, 0, 0))
    for x in (-3.0, -1.0, 1.0, 3.0):
        place("Window", window, "Building", (x, 0.0, 9.2), scale=(0.85, 1, 0.75))


def build_doors():
    y, h, half = 1.45, 7.2, ARCH_WIDTH / 2 + 0.1
    g = Geo()                                         # slots: 0 wood, 1 iron
    g.box(-half, half, y + 0.10, y + 0.30, 0, h, 0.0, 0)
    n = 7
    for s in (-1, 1):
        for i in range(n):
            a, b = 0.05 + i * (half - 0.05) / n, 0.05 + (i + 1) * (half - 0.05) / n
            g.box(s * (a + 0.012), s * (b - 0.012), y, y + 0.12, 0.06, h, 0.02, 0)
        for z in (0.55, 1.75, 2.95, 4.15, 5.35):
            g.box(s * 0.07, s * half, y - 0.09, y + 0.02, z - 0.13, z + 0.13, 0.03, 0)
            g.box(s * 1.35, s * half, y - 0.11, y - 0.08, z - 0.05, z + 0.05, 0.01, 1)
    g.box(-0.09, 0.09, y - 0.14, y + 0.05, 0.05, h, 0.03, 0)
    # small wicket door inside the right leaf
    for x0, x1, z0, z1 in ((0.55, 0.66, 0.1, 2.45), (1.62, 1.73, 0.1, 2.45), (0.55, 1.73, 2.40, 2.52)):
        g.box(x0, x1, y - 0.15, y + 0.02, z0, z1, 0.02, 0)
    make_object("Doors", g, ["wood", "iron"], "Building")

    g = Geo()
    g.lathe([(0.095, 0.0), (0.095, 0.02), (0.060, 0.05), (0.038, 0.10), (0.0, 0.26)], segs=14)
    stud = make_mesh("Brass_stud", g, ["brass"], smooth=True)
    curve = arch_curve(ARCH_WIDTH, ARCH_SPRING, ARCH_RISE, 60)
    for z in (0.55, 1.15, 1.75, 2.35, 2.95, 3.55, 4.15, 4.75, 5.35, 5.90, 6.40):
        for s in (-1, 1):
            for i in range(6):
                x = 0.24 + i * 0.36
                roof = min(curve, key=lambda p: abs(p[0] - x))[1]
                if z > roof - 0.30:
                    continue
                on_rail = min(abs(z - r) for r in (0.55, 1.75, 2.95, 4.15, 5.35)) < 0.01
                place("Brass_stud", stud, "Building", (s * x, y - (0.09 if on_rail else 0.0), z), (math.pi / 2, 0, 0))
    g = Geo()                                         # two ring knockers
    for s in (-1, 1):
        for k in range(20):
            a0, a1 = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
            g.tube((s * 0.34 + 0.15 * math.cos(a0), y - 0.16, 2.12 + 0.15 * math.sin(a0)),
                   (s * 0.34 + 0.15 * math.cos(a1), y - 0.16, 2.12 + 0.15 * math.sin(a1)), 0.022, 0.022, 8)
    make_object("Door_rings", g, ["brass"], "Building", smooth=True)


def build_nagarkhana():
    """Wooden music gallery on top of the gate."""
    z, half = GATE_HEIGHT, 4.6
    g = Geo()                                         # 0 light wood, 1 dark wood, 2 brick
    g.box(-5.1, 5.1, -0.95, 4.3, z, z + 0.28, 0.04, 1)
    bays, w = 5, 2 * half / 5
    for i in range(bays):
        cx = -half + (i + 0.5) * w
        arch_wall(g, cx - w / 2, cx + w / 2, z + 0.28, z + 3.55, -0.45, -0.20, cx, w - 0.42, 1.75, 0.78,
                  0, cusps=5, cusp_depth=0.13, n=40)
    for i in range(bays + 1):
        x = -half + i * w
        g.box(x - 0.16, x + 0.16, -0.62, -0.18, z + 0.28, z + 0.62, 0.03, 1)
        g.tube((x, -0.50, z + 0.6), (x, -0.50, z + 2.05), 0.13, 0.095, 12, 1)
        g.box(x - 0.17, x + 0.17, -0.66, -0.18, z + 2.05, z + 2.22, 0.03, 1)
    g.box(-half, half, -0.66, -0.56, z + 1.10, z + 1.20, 0.02, 1)
    for i in range(47):
        x = -half + 0.1 + i * (2 * half - 0.2) / 46
        g.box(x - 0.025, x + 0.025, -0.63, -0.58, z + 0.28, z + 1.10, 0.0, 1)
    g.box(-half, half, 2.6, 2.9, z + 0.28, z + 3.55, 0.0, 2)
    for s in (-1, 1):
        g.box(s * (half - 0.05), s * (half + 0.2), -0.45, 2.9, z + 0.28, z + 3.55, 0.03, 2)
    g.box(-half - 0.25, half + 0.25, -0.7, 3.1, z + 3.50, z + 3.75, 0.04, 1)
    make_object("Nagarkhana", g, ["wood_light", "wood", "brick"], "Building")

    g = Geo()                                         # sloping tiled roof
    e, t = z + 3.55, z + 5.6
    a = [(-5.7, -1.7, e), (5.7, -1.7, e), (5.7, 4.1, e), (-5.7, 4.1, e)]
    b = [(-3.2, 1.05, t), (3.2, 1.05, t), (3.2, 1.35, t), (-3.2, 1.35, t)]
    for i, out in enumerate([(0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1)]):
        j = (i + 1) % 4
        g.face([a[i], a[j], b[j], b[i]], 0, out)
    g.face(b, 0, (0, 0, 1))
    g.face([(x, y, e) for x, y, _ in a], 1, (0, 0, -1))
    g.box(-5.75, 5.75, -1.78, -1.66, e - 0.12, e + 0.10, 0.02, 1)
    for s in (-1, 1):
        g.box(s * 5.66, s * 5.78, -1.78, 4.1, e - 0.12, e + 0.10, 0.02, 1)
    g.box(-3.35, 3.35, 0.95, 1.45, t - 0.04, t + 0.14, 0.05, 1)
    make_object("Nagarkhana_roof", g, ["tiles", "wood"], "Building")

    g = Geo()
    for x in (-3.1, 3.1):
        g.lathe([(0.10, t + 0.1), (0.24, t + 0.32), (0.10, t + 0.55), (0.15, t + 0.70), (0.05, t + 0.85),
                 (0.0, t + 1.25)], x, 1.2, 20)
    make_object("Finials", g, ["brass"], "Building", smooth=True)

    make_cylinder("Flagpole", 0, 1.2, t, t + 6.2, 0.075, 0.045, "iron", "Building", 12)
    g, cols = Geo(), 24                               # swallow-tailed Maratha flag
    top = t + 6.0

    def flag_pt(i, v):
        u = i / cols
        x = 0.05 + u * 3.3
        zc, spread = top - 0.95 - 0.25 * u, 0.95 - 0.10 * u
        return (x, 1.2 + 0.20 * u * math.sin(u * 9.0) + 0.05 * v, zc + v * spread + 0.09 * math.sin(u * 8.0 + 0.6))

    for i in range(cols):
        notch0, notch1 = max(0.0, (i / cols - 0.62) / 0.38), max(0.0, ((i + 1) / cols - 0.62) / 0.38)
        for s in (-1, 1):
            g.face([flag_pt(i, s * notch0), flag_pt(i + 1, s * notch1), flag_pt(i + 1, s), flag_pt(i, s)], 0, (0, -1, 0))
    make_object("Flag", g, ["flag"], "Building", smooth=True)


def build_walls(merlon, window):
    for s in (-1, 1):
        g = Geo()
        g.box(s * 9.8, s * 45, 0.9, 3.9, 0, 0.9, 0.05, 0)
        g.box(s * 9.8, s * 45, 1.2, 3.6, 0.9, WALL_HEIGHT, 0.0, 0)
        g.box(s * 9.8, s * 45, 1.0, 3.8, WALL_HEIGHT - 0.35, WALL_HEIGHT, 0.05, 1)
        make_object("Wall", g, ["stone", "trim"], "Building")
        for i in range(24):
            place("Merlon", merlon, "Building", (s * (11.4 + i * 1.02), 1.35, WALL_HEIGHT))
        for i in range(6):
            place("Window", window, "Building", (s * (12.8 + i * 3.1), 1.2, 4.3))


def build_ground():
    make_box("Ground", -200, 200, -80, 200, -0.3, 0.0, "ground", "Building", 0)
    make_box("Path_base", -PATH_HALF_WIDTH - 0.1, PATH_HALF_WIDTH + 0.1, -60, -0.2, -0.2, 0.03, "path", "Building", 0.02)
    g = Geo()
    for i in range(4):
        w, d = 4.0 - 0.28 * i, 2.9 - 0.62 * i
        g.box(-w, w, -d, 0.3, 0.02 + 0.13 * i, 0.15 + 0.13 * i, 0.025)
    make_object("Steps", g, ["trim"], "Building")


# ------------------------------------------------------------------ NATURE AND PROPS (instanced)
def leaf_cloud(g, blobs, per_blob, size, r, mat):
    for bx, by, bz, br in blobs:
        for _ in range(per_blob):
            d = unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
            rad = br * (0.62 + 0.42 * r.random())
            c = (bx + d[0] * rad, by + d[1] * rad, bz + d[2] * rad * 0.8)
            side = unit(cross(d, (r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))))
            tilt = unit((d[0] + r.gauss(0, .5), d[1] + r.gauss(0, .5), d[2] + r.gauss(0, .5)))
            up = unit(cross(side, tilt))
            s = size * r.uniform(0.7, 1.25)
            g.face([tuple(c[k] - up[k] * s for k in range(3)),
                    tuple(c[k] + side[k] * s * 0.45 for k in range(3)),
                    tuple(c[k] + up[k] * s for k in range(3)),
                    tuple(c[k] - side[k] * s * 0.45 for k in range(3))], mat)


def tree_mesh():
    r, g = random.Random(3), Geo()
    g.tube((0, 0, -0.1), (0.10, 0.05, 1.3), 0.24, 0.17, 10, 0)
    g.tube((0.10, 0.05, 1.3), (0, 0, 2.6), 0.17, 0.12, 10, 0)
    blobs = [(0, 0, 4.7, 1.25), (0, 0, 3.6, 1.35)]
    for k in range(8):
        a, rad = k * 2.4, 1.0 + 0.35 * r.random()
        p = (rad * math.cos(a), rad * math.sin(a), 2.9 + 1.5 * r.random())
        g.tube((0.05, 0.02, 1.9 + 0.08 * k), p, 0.075, 0.03, 6, 0)
        blobs.append((*p, 0.80 + 0.30 * r.random()))
    leaf_cloud(g, blobs, 330, 0.17, r, 1)
    return make_mesh("Tree", g, ["bark", "leaf"])


def shrub_mesh():
    r, g = random.Random(5), Geo()
    leaf_cloud(g, [(0, 0, 0.36, 0.42), (0.33, 0.05, 0.28, 0.32), (-0.32, -0.04, 0.29, 0.33)], 260, 0.085, r, 0)
    return make_mesh("Shrub", g, ["leaf"])


def grass_mesh():
    r, g = random.Random(9), Geo()
    for _ in range(90):
        x, y, a, h = r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, 6.28), r.uniform(.07, .20)
        dx, dy, lean = math.cos(a) * 0.012, math.sin(a) * 0.012, r.uniform(-.06, .06)
        g.face([(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + lean, y + lean, h)])
    return make_mesh("Grass", g, ["leaf"])


def add_tree(mesh, x, y, scale, name="Tree"):
    return place(name, mesh, "Nature", (x, y, 0), (0, 0, rng.uniform(0, 6.28)),
                 (scale * rng.uniform(.92, 1.08), scale * rng.uniform(.92, 1.08), scale))


def lamp_mesh():
    g = Geo()                                         # 0 iron, 1 glass, 2 brass
    g.lathe([(0.24, 0), (0.24, 0.12), (0.15, 0.20), (0.11, 0.42), (0.055, 0.52), (0.045, 2.55), (0.10, 2.62), (0.10, 2.70)],
            segs=16, mat=0)
    g.lathe([(0.12, 2.70), (0.20, 2.78), (0.24, 3.05), (0.18, 3.28)], segs=8, mat=1)
    g.lathe([(0.30, 3.26), (0.30, 3.32), (0.14, 3.50), (0.05, 3.56), (0.07, 3.64), (0.0, 3.78)], segs=16, mat=2)
    return make_mesh("Lamp", g, ["iron", "lampglass", "brass"], smooth=True)


def add_lamp(mesh, light, x, y):
    place("Lamp", mesh, "Props", (x, y, 0))
    place("Lamp_light", light, "Lamp_lights", (x, y, 3.0))


def add_plants_and_props():
    tree, shrub, grass = tree_mesh(), shrub_mesh(), grass_mesh()
    for i in range(N_TREES_BACK):                     # tall row behind the fort wall
        x = -27 + 54 * i / (N_TREES_BACK - 1) + rng.uniform(-.8, .8)
        add_tree(tree, x, rng.uniform(12, 26), rng.uniform(1.75, 2.35))
    for i in range(N_TREES_FRONT):                    # small ones at the frame edges, never before the gate
        s, y = (-1, 1)[i % 2], -5.5 - 4.0 * (i // 2) + rng.uniform(-.6, .6)
        depth, size = y - CAM_MAIN["loc"][1], rng.uniform(.58, .74)
        add_tree(tree, s * (0.245 * depth + 1.9 * size + rng.uniform(0, .8)), y, size)
    for i in range(N_SHRUBS):                         # hedge on both sides of the path
        s, y = (-1, 1)[i % 2], -4.6 - 1.75 * (i // 2)
        add_tree(shrub, s * (PATH_HALF_WIDTH + 1.35 + rng.uniform(-.1, .1)), y, rng.uniform(.85, 1.15), "Shrub")
    for _ in range(N_GRASS):
        y = rng.uniform(-45, 0)
        x = rng.choice((-1, 1)) * rng.uniform(PATH_HALF_WIDTH + 0.7, 0.30 * (y + 56) + 2.5)
        add_tree(grass, x, y, rng.uniform(.8, 1.4), "Grass")

    lamp = lamp_mesh()
    for i in range(12):
        add_lamp(lamp, LIGHT["lamp"], (-1, 1)[i % 2] * (PATH_HALF_WIDTH + 0.45), -5.0 - 6.0 * (i // 2))

    g = Geo()
    g.box(-0.735, 0.735, -0.485, 0.485, -0.05, 0.06, 0.022)
    slab = make_mesh("Path_block", g, ["path"])
    for row in range(48):
        y = -3.4 - row * 1.0
        for k in range(-3, 4):
            x = k * 1.5 + (0.75 if row % 2 else 0.0)
            if abs(x) + 0.7 <= PATH_HALF_WIDTH + 0.35 and not (WATER_MODE == "pool" and abs(x) < 3 and -40 < y < -10):
                place("Path_block", slab, "Path", (x, y, 0.02 + rng.uniform(-.006, .006)),
                      (rng.uniform(-.004, .004), rng.uniform(-.004, .004), rng.uniform(-.006, .006)))
    if WATER_MODE == "pool":
        g = Geo()
        g.face([(-2.6, -40, 0.07), (2.6, -40, 0.07), (2.6, -10, 0.07), (-2.6, -10, 0.07)], 0, (0, 0, 1))
        make_object("Pool", g, ["water"], "Water")


def add_birds():
    """Small dark V shapes, far away. Three wing poses, reused by linked data."""
    meshes = []
    for pose, lift in enumerate((0.34, 0.12, -0.14)):
        g = Geo()
        g.face([(0, -0.30, 0), (0.055, 0, 0.02), (0, 0.32, 0), (-0.055, 0, 0.02)])
        for s in (-1, 1):
            g.face([(0, -0.10, 0.01), (s * 0.36, -0.13, lift), (s * 0.38, 0.05, lift), (0, 0.12, 0.01)])
            g.face([(s * 0.36, -0.13, lift), (s * 0.95, 0.14, lift * 0.55), (s * 0.38, 0.05, lift)])
        meshes.append(make_mesh("Bird_%d" % pose, g, ["bird"]))
    for i in range(N_BIRDS):
        if i < N_BIRDS * 0.65:                        # loose flock, upper right
            t = rng.random()
            x, y, z = 3 + 15 * t + rng.gauss(0, 1.6), rng.uniform(18, 34), 25 + 6.5 * t + rng.gauss(0, 1.5)
        else:
            x, y, z = rng.uniform(-19, 19), rng.uniform(15, 45), rng.uniform(22, 38)
        s = rng.uniform(.55, 1.05)
        place("Bird", meshes[i % 3], "Birds", (x, y, z),
              (rng.uniform(-.25, .25), rng.uniform(-.45, .45), rng.uniform(-1.2, 1.2) + math.pi / 2), (s, s, s))


# ------------------------------------------------------------------ LIGHT, SKY, FOG, CAMERA
def new_light(key, kind, energy, color, **props):
    li = bpy.data.lights.new(key, kind)
    li.energy, li.color = energy, color
    for k, v in props.items():
        safe_set(li, k, v)
    LIGHT[key] = li
    return li


def make_lights():
    place("Sun", new_light("sun", "SUN", 3, (1, 1, 1), angle=math.radians(1.2)), "Lights")
    # soft sky-bounce from the right, so the shaded sides are not black
    place("Fill", new_light("fill", "AREA", 1500, (0.72, 0.82, 1.0), shape="DISK", size=22.0),
          "Lights", (24, -26, 17), (math.radians(62), 0, math.radians(43)))
    place("Arch_glow", new_light("arch", "POINT", 800, (1.0, 0.50, 0.17), shadow_soft_size=0.35), "Lights", (0, 0.35, 5.7))
    hall = new_light("hall", "POINT", 160, (1.0, 0.52, 0.20), shadow_soft_size=0.3)
    for x in (-2.8, 0.0, 2.8):
        place("Hall_glow", hall, "Lights", (x, 1.2, GATE_HEIGHT + 2.6))
    new_light("lamp", "POINT", 45, (1.0, 0.55, 0.22), shadow_soft_size=0.15)


def set_sun(elevation, energy, color, softness):
    li = LIGHT["sun"]
    li.energy, li.color, li.angle = energy, color, softness
    # a sun lamp shines along its local -Z axis
    COL["Lights"].objects["Sun"].rotation_euler = (math.pi / 2 - elevation, 0, math.pi - SUN_AZIMUTH)


def set_sky(physical, elevation=SUN_ELEV_SKY, strength=1.0):
    """Two skies in one world: a plain colour, and Sky Texture with a sunrise gradient."""
    world = bpy.context.scene.world
    if world is None:
        world = bpy.context.scene.world = bpy.data.worlds.new("World")
        world.use_nodes = True
        n = Nodes(world.node_tree)
        ray = n.coord("Generated")
        sky = n.new("TexSky", {"sun_disc": False, "altitude": 560.0, "air_density": 1.2, "ozone_density": 1.0})
        safe_set(sky, "sky_type", "MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE")
        safe_set(sky, "aerosol_density", 2.0) or safe_set(sky, "dust_density", 2.0)
        sky.name = "Sky"
        hue = n.new("VectorMath", {"operation": "NORMALIZE"})   # keep sky hue, set brightness below
        n.put(hue.inputs[0], sky.outputs[0])
        up = sock(n.new("SeparateXYZ", Vector=ray).outputs, "Z")
        ramp = n.ramp(up, [(0.00, (1.00, 0.42, 0.13)), (0.12, (1.00, 0.52, 0.23)), (0.26, (0.90, 0.55, 0.42)),
                           (0.38, (0.46, 0.50, 0.63)), (0.70, (0.17, 0.29, 0.52))])
        color = n.mix(0.15, ramp, hue.outputs[0])
        cloud = n.noise(n.scaled(ray, (1.3, 1.3, 7.0)), 2.1, 7.0, 0.58)
        mask = n.math("MULTIPLY", n.ramp(cloud, [(0.50, 0.0), (0.74, 0.75)]),
                      n.ramp(up, [(0.02, 0.0), (0.14, 1.0), (0.50, 0.7), (0.8, 0.0)]))
        color = n.mix(mask, color, (1.0, 0.66, 0.46))
        plain = n.new("Background", Color=(0.56, 0.66, 0.78), Strength=0.75)
        rich = n.new("Background", Color=color, Strength=n.value("SKY_STRENGTH", 1.0))
        mix = n.t.nodes.new("ShaderNodeMixShader")
        n.put(mix.inputs[0], n.value("SKY"))
        n.put(mix.inputs[1], plain.outputs[0])
        n.put(mix.inputs[2], rich.outputs[0])
        out = n.t.nodes.new("ShaderNodeOutputWorld")
        n.t.links.new(mix.outputs[0], sock(out.inputs, "Surface"))
    sky = world.node_tree.nodes["Sky"]
    safe_set(sky, "sun_elevation", elevation)
    safe_set(sky, "sun_rotation", SUN_AZIMUTH % (2 * math.pi))
    set_value("SKY", 1.0 if physical else 0.0)
    set_value("SKY_STRENGTH", strength)


def set_fog(density):
    """Light mist in a big box. A true world volume in EEVEE also blocks the sun and sky light."""
    if "Fog" not in COL["Fog"].objects:
        g = Geo()
        g.box(-90, 90, -70, 80, 0.0, 13.0, 0)
        make_object("Fog", g, ["fog"], "Fog").visible_shadow = False
    set_value("FOG", density)


def set_value(key, v):
    for s in VALUES.get(key, []):
        s.default_value = v


def make_camera():
    cam = bpy.data.cameras.new("Camera")
    cam.sensor_fit, cam.sensor_width, cam.clip_end = "AUTO", 36.0, 600.0
    ob = place("Camera", cam, "Camera")
    for frame, c in ((1, CAM_MAIN), (120, CAM_HERO)):      # camera path: main view -> hero view
        ob.location = c["loc"]
        ob.rotation_euler = (math.pi / 2, 0, math.atan2(c["loc"][0] - c["aim"][0], c["aim"][1] - c["loc"][1]))
        cam.lens, cam.shift_y = c["lens"], c["shift_y"]
        ob.keyframe_insert("location", frame=frame)
        ob.keyframe_insert("rotation_euler", frame=frame)
        cam.keyframe_insert("lens", frame=frame)
        cam.keyframe_insert("shift_y", frame=frame)
    bpy.context.scene.camera = ob


# ------------------------------------------------------------------ SCENE
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = None
    tree = {"Building": ["Blockout", "Model"], "Nature": [], "Props": ["Path", "Water", "Birds", "Lamp_lights"],
            "Lights": ["Fog"], "Camera": []}
    for name, children in tree.items():
        COL[name] = bpy.data.collections.new(name)
        scene.collection.children.link(COL[name])
        for child in children:
            COL[child] = bpy.data.collections.new(child)
            COL[name].children.link(COL[child])


def setup_render():
    scene = bpy.context.scene
    r = scene.render
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):   # 4.2 to 4.5, then 5.0 and newer
        try:
            r.engine = engine
            break
        except TypeError:
            continue
    else:
        raise RuntimeError("EEVEE was not found in this Blender version")
    r.film_transparent = False
    r.fps, scene.frame_start, scene.frame_end = 30, 1, 120
    safe_set(r.image_settings, "media_type", "IMAGE")
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    if not safe_set(scene.view_settings, "view_transform", "Filmic", "AgX"):
        print("WARNING: Filmic is not available, using", scene.view_settings.view_transform)
    safe_set(scene.view_settings, "look", "High Contrast", "AgX - High Contrast", "None")
    e = scene.eevee
    for attr, values in {"shadow_pool_size": ("1024", "512"), "use_shadows": (True,), "volumetric_tile_size": ("4", "8"),
                         "volumetric_end": (160.0,), "volumetric_samples": (96,), "ray_tracing_method": ("SCREEN",),
                         "use_overscan": (True,), "overscan_size": (5.0,), "fast_gi_distance": (12.0,)}.items():
        safe_set(e, attr, *values)
    o = getattr(e, "ray_tracing_options", None)
    if o:
        safe_set(o, "resolution_scale", "1", "2")
        safe_set(o, "trace_max_roughness", 0.5)
    print("Blender %s, engine %s, view %s" % (bpy.app.version_string, r.engine, scene.view_settings.view_transform))


def build_scene():
    clear_scene()
    setup_render()
    make_materials()
    make_lights()
    build_blockout()
    merlon, window = merlon_mesh(), window_mesh()
    model, COL["Building"] = COL["Building"], COL["Model"]   # detailed parts go in Building/Model
    build_ground()
    build_gate(window)
    build_doors()
    build_bastions(merlon, window)
    build_nagarkhana()
    build_walls(merlon, window)
    COL["Building"] = model
    add_plants_and_props()
    add_birds()
    set_sky(False)
    set_fog(0.0)
    make_camera()


def show(col, on):
    COL[col].hide_render = COL[col].hide_viewport = not on


def apply_stage(stage):
    """Turn features on one by one. Every stage keeps everything from the stages before it."""
    global STAGE
    STAGE = stage
    scene, e = bpy.context.scene, bpy.context.scene.eevee
    show("Blockout", STAGE == 0)
    show("Model", STAGE >= 1)
    for c in ("Nature", "Props", "Path"):
        show(c, STAGE >= 3)
    show("Lamp_lights", STAGE >= 4)
    show("Water", STAGE >= 5)
    show("Fog", STAGE >= 7)
    show("Birds", STAGE >= 8)

    grey = {"ground": "clay_floor", "path": "clay_floor", "wood": "clay_dark", "dark": "clay_dark", "tiles": "clay_dark",
            "iron": "clay_dark"}
    for name, mats in MESH_MATS.items():
        for i, m in enumerate(mats):
            m = m if STAGE >= 2 or m.startswith("clay") else grey.get(m, "clay")
            bpy.data.meshes[name].materials[i] = MAT[m]

    gi = STAGE >= 4
    safe_set(e, "use_raytracing", gi)
    safe_set(e, "use_fast_gi", gi)
    safe_set(e, "fast_gi_method", "GLOBAL_ILLUMINATION")
    set_value("AO", 1.0 if gi else 0.0)
    set_value("LAMP", 2.6 if gi else 0.4)
    set_value("WINDOW", 0.03 if gi else 0.0)
    for name in ("Fill", "Arch_glow", "Hall_glow", "Hall_glow.001", "Hall_glow.002"):
        COL["Lights"].objects[name].hide_render = not gi
    set_value("WET", 1.0 if STAGE >= 5 else 0.0)

    hero = STAGE == 9
    if STAGE >= 6:
        elev = SUN_ELEV_HERO if hero else SUN_ELEV_SKY
        set_sky(True, elev, 0.85 if hero else 1.0)
        set_sun(elev, 9.5 if hero else 6.5, (1.0, 0.60, 0.30) if hero else (1.0, 0.70, 0.43), math.radians(1.0))
        LIGHT["fill"].energy = 1000
    else:
        set_sky(False)
        set_sun(math.radians(38), 2.6, (1.0, 0.97, 0.92), math.radians(6.0))
        LIGHT["fill"].energy = 1500
    set_fog(0.0030 if hero else 0.0038)
    scene.frame_set(120 if hero else 1)


# ------------------------------------------------------------------ RENDER
def brightness_check(samples=8):
    """Small probe render. Moves the exposure only if the building is too dark or too bright."""
    scene = bpy.context.scene
    r, path = scene.render, os.path.join(RENDER_DIR, "_probe.png")
    keep = (r.resolution_x, r.resolution_y, scene.eevee.taa_render_samples)
    r.resolution_x, r.resolution_y, scene.eevee.taa_render_samples = 180, 320, samples
    r.filepath = path
    scene.view_settings.exposure = 0.0
    low, high, mean = 0.30, 0.46, 0.0
    try:
        for _ in range(4):
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(path, check_existing=False)
            w, h = img.size
            px = list(img.pixels)
            bpy.data.images.remove(img)
            total = count = 0
            for y in range(int(h * 0.38), int(h * 0.74)):        # rows count from the bottom
                for x in range(int(w * 0.16), int(w * 0.84)):
                    i = (y * w + x) * 4
                    total += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]
                    count += 1
            mean = total / max(count, 1)
            if low <= mean <= high:
                break
            goal = (low + 0.03) if mean < low else (high - 0.03)
            step = 1.5 * math.log2(goal / max(mean, 0.01))
            scene.view_settings.exposure += max(-2.0, min(2.0, step))
    finally:
        r.resolution_x, r.resolution_y, scene.eevee.taa_render_samples = keep
        if os.path.exists(path):
            os.remove(path)
    return round(scene.view_settings.exposure, 2), round(mean, 3)


def render_stage(stage, width, height, folder, samples):
    scene = bpy.context.scene
    apply_stage(stage)
    os.makedirs(folder, exist_ok=True)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = samples
    exposure, mean = brightness_check()
    path = os.path.join(folder, "stage-%02d.png" % stage)
    scene.render.filepath = path
    start = time.time()
    bpy.ops.render.render(write_still=True)
    seconds = round(time.time() - start, 2)
    if not os.path.exists(path):
        raise RuntimeError("Blender did not write " + path)
    print("RENDERED stage-%02d  %-20s %7.2f s  exposure %+.2f  brightness %.2f  %s"
          % (stage, STAGE_NAMES[stage], seconds, exposure, mean, path), flush=True)
    return dict(stage=stage, name=STAGE_NAMES[stage], seconds=seconds, exposure=exposure, brightness=mean, file=path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    start = time.time()
    build_scene()
    build_seconds = round(time.time() - start, 2)
    print("BUILT %s in %.2f s, %d objects" % (PLACE, build_seconds, len(bpy.data.objects)), flush=True)

    if "--test" in args:
        jobs, size, folder, samples = [0, 9], (540, 960), os.path.join(RENDER_DIR, "test"), 64
    elif "--all" in args:
        jobs, size, folder, samples = list(range(10)), (1080, 1920), RENDER_DIR, 128
    elif "--stage" in args:
        jobs, size, folder, samples = [int(args[args.index("--stage") + 1])], (1080, 1920), RENDER_DIR, 128
    else:
        jobs, size, folder, samples = [], (1080, 1920), RENDER_DIR, 128

    if "--samples" in args:
        samples = int(args[args.index("--samples") + 1])
    results = [render_stage(s, *size, folder, samples) for s in jobs]

    scene = bpy.context.scene
    apply_stage(9)
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.filepath = "//renders/stage-09.png"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scene.blend"))
    print("SAVED", os.path.join(HERE, "scene.blend"))
    if results:
        report = dict(place=PLACE, blender=bpy.app.version_string, engine=scene.render.engine, resolution=list(size),
                      build_seconds=build_seconds, render_seconds=round(sum(r["seconds"] for r in results), 2),
                      stages=results)
        with open(os.path.join(folder, "report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        print("TOTAL render time %.2f s for %d stage(s)" % (report["render_seconds"], len(results)))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("BUILD FAILED: please share the error text above.")
        sys.exit(1)
