"""Inside Blender: shapes and materials for toy characters and simple sets. Everything is made in code, nothing is downloaded."""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

rad = math.radians
DETAIL = 1                     # 0 = light mesh (wireframe picture, very fast tests)


def linear(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.,)


def material(name, color, rough=.35, coat=.5, skin=0., glow=0., metal=0.):
    """toy vinyl by default. skin > 0 lets light through (ears, cheeks). glow = it gives light"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
    for k, v in (("Base Color", linear(color)), ("Roughness", rough), ("Coat Weight", coat), ("Coat Roughness", .12), ("Metallic", metal)):
        p[k].default_value = v
    if skin:
        p["Subsurface Weight"].default_value = skin
        p["Subsurface Radius"].default_value = (1, .35, .25)
        p["Subsurface Scale"].default_value = .03
    if glow:
        p["Emission Color"].default_value = linear(color)
        p["Emission Strength"].default_value = glow
    m.diffuse_color = linear(color)
    return m


def two_tone(m, color2, axis=2, step=None, limit=None):
    """stripes (step) or a second colour above a height (limit), in object space"""
    nt = m.node_tree
    if any(n.type == "MIX" for n in nt.nodes):
        return m
    N, L = nt.nodes, nt.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc, sp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sp.inputs[0])
    v = sp.outputs[axis]
    if step:
        a = N.new("ShaderNodeMath")
        a.operation = "PINGPONG"
        a.inputs[1].default_value = step
        L.new(v, a.inputs[0])
        v = a.outputs[0]
    g = N.new("ShaderNodeMath")
    g.operation = "GREATER_THAN"
    g.inputs[1].default_value = step / 2 if step else limit
    L.new(v, g.inputs[0])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
    mx.inputs[7].default_value = linear(color2)
    L.new(g.outputs[0], mx.inputs[0])
    L.new(mx.outputs[2], bsdf.inputs["Base Color"])
    return m


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def mesh(name, V, F, mats, parent=None, smooth=True, index=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.update()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if index is not None:
        me.polygons.foreach_set("material_index", index)
    return link(bpy.data.objects.new(name, me), parent)


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location = loc
    o.empty_display_size = .1
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Euler([rad(a) for a in rot]).to_quaternion()
    return o


def grid(nu, nv, closed=False):
    """faces of a grid of nv rows with nu points each"""
    return [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu if closed else nu - 1)]


def ball(name, c, r, mat, parent=None, rot=(0, 0, 0), nu=64, nv=40, square=1.0):
    """ellipsoid; square < 1 makes it boxier"""
    r = r if isinstance(r, (tuple, list)) else (r,) * 3
    if not DETAIL:
        nu, nv = (24, 16) if max(r) > .6 else (14, 9)
    R = Euler([rad(a) for a in rot]).to_matrix()
    e = square

    def sg(v):
        return math.copysign(abs(v) ** e, v)
    P = []
    for j in range(nv):
        t = 1e-3 + (math.pi - 2e-3) * j / (nv - 1)
        for i in range(nu):
            f = 2 * math.pi * i / nu
            P.append(R @ Vector((r[0] * math.sin(t) ** e * sg(math.cos(f)), r[1] * math.sin(t) ** e * sg(math.sin(f)), -r[2] * sg(math.cos(t)))) + Vector(c))
    return mesh(name, P, grid(nu, nv, True) + [tuple(range(nu))[::-1], tuple(range(nu * (nv - 1), nu * nv))], mat, parent)


def profile(points, n=60):
    """smooth profile (Catmull-Rom) through a few (radius, z) points"""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    o = []
    for t in np.linspace(0, len(p) - 3 - 1e-6, n):
        i = int(t)
        u = t - i
        a, b, c, d = p[i:i + 4]
        o.append(.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
    return [(max(.002, r), z) for r, z in o]


def lathe(name, prof, mat, parent=None, nu=128, flat=1.):
    """turned shape from a (radius, z) profile"""
    if not DETAIL:
        nu, k = 28, max(1, len(prof) // 9)
        prof = list(prof[::k]) + ([] if (len(prof) - 1) % k == 0 else [prof[-1]])
    P = [(r * math.cos(2 * math.pi * i / nu), r * math.sin(2 * math.pi * i / nu) * flat, z) for r, z in prof for i in range(nu)]
    F = grid(nu, len(prof), True)
    if prof[0][0] < .05:                         # close the tip, or a small hole shows
        F.append(tuple(range(nu))[::-1])
    if prof[-1][0] < .05:
        F.append(tuple(range(nu * (len(prof) - 1), nu * len(prof))))
    return mesh(name, P, F, mat, parent)


def donut(r, z, a, b, n=28):
    """profile of a ring for lathe()"""
    return [(r + a * math.cos(t), z + b * math.sin(t)) for t in np.linspace(-math.pi, math.pi, n)]


def tube(name, pts, r, mat, parent=None, seg=16, ref=(0, 1, 0)):
    """mesh tube through points; r = number or function of 0..1"""
    if not DETAIL:
        seg = 8
    pts = [Vector(p) for p in pts]
    N, P = len(pts), []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]).normalized()
        u = t.cross(Vector(ref)).normalized()
        v = t.cross(u)
        q = r(i / (N - 1)) if callable(r) else r
        P += [p + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * q for k in range(seg)]
    return mesh(name, P, grid(seg, N, True) + [tuple(range(seg)), tuple(range(seg * (N - 1), seg * N))[::-1]], mat, parent)


def fuse(objs, name, mat, parent, voxel=.016, soften=6):
    """melts overlapping pieces into one surface (hands, shoes)"""
    if not DETAIL:
        for o in objs:
            o.parent = parent
        return objs
    import bmesh
    bm = bmesh.new()
    for o in objs:
        o.data.transform(o.matrix_basis)
        bm.from_mesh(o.data)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for o in objs:
        bpy.data.objects.remove(o)
    o = link(bpy.data.objects.new(name, me))
    a = o.modifiers.new("remesh", "REMESH")
    a.mode, a.voxel_size, a.use_smooth_shade = "VOXEL", voxel, True
    a = o.modifiers.new("soft", "SMOOTH")
    a.iterations, a.factor = soften, .5
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = m2
    m2.materials.clear()
    m2.materials.append(mat)
    m2.polygons.foreach_set("use_smooth", [True] * len(m2.polygons))
    o.parent = parent
    return [o]


def area(name, loc, target, energy, size, color=(1, 1, 1), parent=None, mirror=True):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.size, l.color = energy, size, color
    o = link(bpy.data.objects.new(name, l), parent)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = mirror          # False: the light draws the edge without a white reflection
    return o


def sun(name, direction, energy, color=(1, 1, 1), soft=.12, shadow=True):
    l = bpy.data.lights.new(name, "SUN")
    l.energy, l.color, l.angle, l.use_shadow = energy, color, soft, shadow
    o = link(bpy.data.objects.new(name, l))
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return o


def wireframe(thickness=.012):
    """turns everything visible into a blue wire mesh: 'this is what it is made of'. Use with detail 0"""
    bpy.context.view_layer.update()
    mb, mw = material("wire_body", "#0d2a78", .55, .1), material("wire_line", "#6fe0ff", .5, 0, 0, 1.)
    dg = bpy.context.evaluated_depsgraph_get()
    L = [o for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE") and not o.hide_render and not o.name.startswith("backdrop")]
    new = [(o.name, bpy.data.meshes.new_from_object(o.evaluated_get(dg)), o.matrix_world.copy()) for o in L]
    for o in L:
        o.hide_render = True
    for n, me, W in new:
        me.transform(W)
        o = link(bpy.data.objects.new("wire_" + n, me))
        me.materials.clear()
        me.materials.append(mb)
        me.materials.append(mw)
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        m = o.modifiers.new("w", "WIREFRAME")
        m.thickness, m.use_replace, m.use_even_offset, m.material_offset, m.offset = thickness, False, False, 1, 0
