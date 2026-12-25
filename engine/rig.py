"""3D stick limbs, mitten hands, re-parenting without a jump, seated characters that pivot at the hip,
and skis that follow the boots."""
import math
import bpy
from mathutils import Vector, Matrix

from . import scene as S
from . import materials as MAT


def world_matrix(o):
    """matrix_basis chain (valid while baking, before the depsgraph updates)"""
    m = o.matrix_basis.copy()
    while o.parent:
        o = o.parent
        m = o.matrix_basis @ m
    return m


def reparent(o, new):
    """change parent and keep the object exactly where it is on screen"""
    bpy.context.view_layer.update()
    m = world_matrix(new).inverted() @ world_matrix(o) if new else world_matrix(o)
    o.parent = new
    o.location = m.translation
    o.rotation_euler = m.to_euler()
    return o


def limb(name, A, B, r=.028, elbow=(0, 0, 0), mat=None):
    """elastic stick between two empties A and B. The elbow is the midpoint + 'elbow' (world offset).
    Animate A and B; the limb follows by itself (hook modifiers)."""
    K = S.empty(name + "_mid")
    for i, t in enumerate((A, B)):
        c = K.constraints.new('COPY_LOCATION')
        c.target = t
        c.influence = 1.0 if i == 0 else .5
    K2 = S.empty(name + "_elbow", elbow)
    c = K2.constraints.new('COPY_LOCATION')
    c.target = K
    c.use_offset = True
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.resolution_u = 12
    sp = cu.splines.new('NURBS')
    sp.points.add(2)
    sp.order_u = 3
    sp.use_endpoint_u = True
    for k, p in enumerate(sp.points):
        p.co = (k * 1e-4, 0, 0, 1)
    cu.materials.append(mat or MAT.ink())
    o = bpy.data.objects.new(name, cu)
    S.link(o)
    for k, t in enumerate((A, K2, B)):
        h = o.modifiers.new(f"hook{k}", 'HOOK')
        h.object = t
        h.vertex_indices_set([k])
        h.matrix_inverse = Matrix.Identity(4)
        h.strength = 1.0
    return o, K2


def _outline_mat():
    """inverted hull: only the back faces show, in ink"""
    name = "AE_Outline"
    if name in MAT._M:
        return MAT._M[name]
    m, N, L = MAT.new(name)
    g = N.new("ShaderNodeNewGeometry")
    tr = N.new("ShaderNodeBsdfTransparent")
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = MAT.hexc("#17121a")
    mx = N.new("ShaderNodeMixShader")
    L.new(g.outputs["Backfacing"], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(e.outputs[0], mx.inputs[2])
    MAT.out(N, L, mx.outputs[0])
    MAT._M[name] = m
    return m


def mitt(name, parent, loc=(0, 0, 0), r=.062, finger=None, color="#fbf9f4"):
    """white mitten hand with an ink outline; finger = direction of a pointing index finger (optional)"""
    e = S.empty(name, loc, parent)
    white = MAT.emission("AE_MittWhite", color, 1.0)
    k = _outline_mat()
    g = .016
    for mat, dr in ((white, 0), (k, g)):
        a = S.sphere(name + ("_o" if dr else "_w"), (0, 0, 0), r + dr, mat, e)
        a.visible_shadow = not dr
        if finger is not None:
            d = Vector(finger).normalized()
            s = S.cyl(name + "_f", d * r * .5, d * r * 2.3, r * .36 + dr, mat, e, seg=14)
            t = S.sphere(name + "_t", d * r * 2.3, r * .36 + dr, mat, e, 2)
            s.visible_shadow = t.visible_shadow = not dr
    return e


def skis(p, heading, sep=.13, color="#e8c02c", spread=0.0, parent=None, length=1.5):
    """two skis under a pair of boots. Returns [left, right]"""
    mat = MAT.lacquer("AE_Ski_" + color.lstrip("#"), color)
    out = []
    for g in (-1, 1):
        o = S.box("ski", -.045, .045, -length / 2, length / 2, -.012, .012, mat, None, .008)
        o.location = Vector(p) + Matrix.Rotation(heading, 3, 'Z') @ Vector((g * sep, 0, -.052))
        o.rotation_euler = (0, 0, heading + g * spread)
        if parent:
            o.parent = parent
        out.append(o)
    return out
