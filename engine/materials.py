"""Stylized materials for Cycles: painted colour with brush-like tone variation, dark seams, light worn edges,
small dents, wood grain, snow, ink, glass, vertex colour and image materials. Plus the node helpers used everywhere.

All colours are sRGB hex strings ("#d3222e"); hexc() converts them to linear for Blender."""
import os
import bpy

from . import paths

_M = {}


# ------------------------------------------------------------------ colour and node helpers
def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h, a=1.0):
    """'#rrggbb' (sRGB) -> linear RGBA tuple"""
    h = h.lstrip("#")
    return (_lin(int(h[0:2], 16) / 255), _lin(int(h[2:4], 16) / 255), _lin(int(h[4:6], 16) / 255), a)


def nodes_of(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt, nt.nodes, nt.links


def new(name):
    m = bpy.data.materials.new(name)
    nt, N, L = nodes_of(m)
    return m, N, L


def math_node(N, op, a=None, b=None, L=None, clamp=False):
    m = N.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            L.new(v, m.inputs[i])
    return m.outputs[0]


def mix_col(N, L, fac, a, b, blend='MIX'):
    m = N.new("ShaderNodeMix")
    m.data_type = 'RGBA'
    m.blend_type = blend
    for sock, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float, tuple)):
            m.inputs[sock].default_value = v
        else:
            L.new(v, m.inputs[sock])
    return m.outputs[2]


def ramp(N, L, src, stops):
    r = N.new("ShaderNodeValToRGB")
    L.new(src, r.inputs[0])
    el = r.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (p, c) in zip(el, stops):
        e.position = p
        e.color = c if len(c) == 4 else (*c, 1)
    return r.outputs[0]


def map_range(N, L, src, a, b, c=0.0, d=1.0):
    m = N.new("ShaderNodeMapRange")
    m.interpolation_type = 'SMOOTHSTEP'
    L.new(src, m.inputs[0])
    m.inputs[1].default_value, m.inputs[2].default_value = a, b
    m.inputs[3].default_value, m.inputs[4].default_value = c, d
    return m.outputs[0]


def principled(N):
    return N.new("ShaderNodeBsdfPrincipled")


def out(N, L, shader):
    o = N.new("ShaderNodeOutputMaterial")
    L.new(shader, o.inputs["Surface"])
    return o


def image(path, data=False):
    im = bpy.data.images.load(path, check_existing=True)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    return im


def tex_node(N, path, data=False, ext='REPEAT'):
    t = N.new("ShaderNodeTexImage")
    t.image = image(path, data)
    t.extension = ext
    return t


def noise(N, L, vec, scale, detail=4.0, dist=0.0):
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Distortion"].default_value = dist
    if vec is not None:
        L.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def attr(N, name, kind='GEOMETRY'):
    a = N.new("ShaderNodeAttribute")
    a.attribute_type = kind
    a.attribute_name = name
    return a


def bump(N, L, p, height, strength=0.3, dist=0.01):
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    L.new(height, b.inputs["Height"])
    L.new(b.outputs[0], p.inputs["Normal"])
    return b


def _edges(N, L):
    """0..1 mask of convex edges (Cycles 'Pointiness'), used for light worn edges"""
    g = N.new("ShaderNodeNewGeometry")
    return map_range(N, L, g.outputs["Pointiness"], .52, .60), g


def _cavity(N, L):
    """0..1 mask of creases and contacts (Ambient Occlusion node), used for dark seams"""
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = .06
    return map_range(N, L, ao.outputs["AO"], .35, .95, 1.0, 0.0)


# ------------------------------------------------------------------ materials
def painted(name, color, rough=.5, metal=0.0, coat=0.0, emit=0.0, spec=.5, dents=.15, tone=.18, seams=.55, edges=.35):
    """painted surface: tone varies like brush strokes, dark seams in creases, lighter worn edges, small dents"""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    tc = N.new("ShaderNodeTexCoord")
    big = noise(N, L, tc.outputs["Object"], 1.6, 3, .4)
    stroke = N.new("ShaderNodeTexWave")
    stroke.wave_type = 'BANDS'
    stroke.inputs["Scale"].default_value = 7
    stroke.inputs["Distortion"].default_value = 6
    stroke.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], stroke.inputs["Vector"])
    t = math_node(N, 'ADD', math_node(N, 'MULTIPLY', big, .65, L), math_node(N, 'MULTIPLY', stroke.outputs["Fac"], .35, L), L)
    c0 = hexc(color)
    dark = tuple(max(0.0, x * (1 - tone)) for x in c0[:3]) + (1,)
    light = tuple(min(1.0, x * (1 + tone)) for x in c0[:3]) + (1,)
    col = ramp(N, L, t, [(.3, dark), (.7, light)])
    em, g = _edges(N, L)
    col = mix_col(N, L, math_node(N, 'MULTIPLY', em, edges, L), col, tuple(min(1.0, x * 1.35 + .04) for x in c0[:3]) + (1,))
    col = mix_col(N, L, math_node(N, 'MULTIPLY', _cavity(N, L), seams, L), col, hexc("#17121a"))
    p = principled(N)
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Specular IOR Level"].default_value = spec
    if emit:
        p.inputs["Emission Color"].default_value = c0
        p.inputs["Emission Strength"].default_value = emit
    if dents:
        v = N.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = 18
        L.new(tc.outputs["Object"], v.inputs["Vector"])
        bump(N, L, p, map_range(N, L, v.outputs["Distance"], 0, .25), dents, .004)
    out(N, L, p.outputs[0])
    _M[name] = m
    return m


def ink():
    return painted("AE_Ink", "#17121a", .6, spec=.2, dents=0, tone=0, seams=0, edges=0)


def lacquer(name, color):
    return painted(name, color, .22, coat=1.0, dents=.05)


def metal(name="AE_Metal", color="#8d8fa0", rough=.36):
    return painted(name, color, rough, 0.85, dents=.08, tone=.08, edges=.5)


def rubber():
    return painted("AE_Rubber", "#1c1c20", .7, tone=.05, edges=.1)


def wood(name="AE_Wood", color="#9a6a3c", scale=1.0):
    """planks: grain along X, darker rings, uses the baked grain texture if it exists (engine/bake_textures.py)"""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale * .6, scale * 6, scale * 6)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    baked = os.path.join(paths.TEX, "wood_grain.png")
    if os.path.exists(baked):
        t = tex_node(N, baked, True)
        L.new(mp.outputs[0], t.inputs["Vector"])
        g = t.outputs["Color"]
        g = math_node(N, 'ADD', g, 0.0, L)
    else:
        w = N.new("ShaderNodeTexWave")
        w.wave_type = 'RINGS'
        w.inputs["Scale"].default_value = 1.4
        w.inputs["Distortion"].default_value = 9
        w.inputs["Detail"].default_value = 3
        L.new(mp.outputs[0], w.inputs["Vector"])
        g = w.outputs["Fac"]
    c0 = hexc(color)
    col = ramp(N, L, g, [(.25, tuple(x * .62 for x in c0[:3]) + (1,)), (.75, tuple(min(1, x * 1.18) for x in c0[:3]) + (1,))])
    col = mix_col(N, L, math_node(N, 'MULTIPLY', _cavity(N, L), .6, L), col, hexc("#1f1712"))
    p = principled(N)
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = .62
    bump(N, L, p, g, .15, .003)
    out(N, L, p.outputs[0])
    _M[name] = m
    return m


def snow(name="AE_Snow", k=1.0):
    """snow: lilac-blue in the hollows, cream on top, fine grain and a few sparkles"""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    o = N.new("ShaderNodeNewGeometry").outputs["Position"]
    g, me, fi = noise(N, L, o, .55, 5, .6), noise(N, L, o, 3.4, 8, .3), noise(N, L, o, 30, 5)
    f = math_node(N, 'ADD', math_node(N, 'MULTIPLY', g, .55, L), math_node(N, 'MULTIPLY', me, .45, L), L)
    col = ramp(N, L, f, [(.36, hexc("#a9b2da")), (.52, hexc("#cfd4ec")), (.66, hexc("#eeeaf0")), (.80, hexc("#fbf6ee"))])
    p = principled(N)
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = .62
    p.inputs["Specular IOR Level"].default_value = .32
    v = N.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 95
    L.new(o, v.inputs["Vector"])
    p.inputs["Emission Color"].default_value = (1, .97, .9, 1)
    L.new(math_node(N, 'MULTIPLY', map_range(N, L, v.outputs["Distance"], .10, .16, 1, 0), .5 * k, L), p.inputs["Emission Strength"])
    bump(N, L, p, math_node(N, 'ADD', me, math_node(N, 'MULTIPLY', fi, .3, L), L), .25 * k, .05)
    out(N, L, p.outputs[0])
    _M[name] = m
    return m


def glass(name="AE_Glass", tint="#bfe0ea", a=.28):
    """cheap glass: tinted transparent + Fresnel reflection (you still see who is inside)"""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs[0].default_value = tuple(1 - (1 - x) * a for x in hexc(tint)[:3]) + (1,)
    gl = N.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = .03
    fr = N.new("ShaderNodeFresnel")
    fr.inputs[0].default_value = 1.18
    mx = N.new("ShaderNodeMixShader")
    L.new(fr.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(gl.outputs[0], mx.inputs[2])
    out(N, L, mx.outputs[0])
    _M[name] = m
    return m


def vcol(name="AE_VCol", rough=.75, trans=0.0):
    """vertex colour 'Col' (leaves, needles, grass) + a little random tint per instance"""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    a = attr(N, "Col")
    oi = N.new("ShaderNodeObjectInfo")
    col = mix_col(N, L, .35, a.outputs["Color"], ramp(N, L, oi.outputs["Random"], [(0, (.7, .75, .6, 1)), (1, (1.2, 1.15, 1.05, 1))]), 'MULTIPLY')
    p = principled(N)
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = .25
    sh = p.outputs[0]
    if trans:
        t = N.new("ShaderNodeBsdfTranslucent")
        L.new(col, t.inputs[0])
        mx = N.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = trans
        L.new(sh, mx.inputs[1])
        L.new(t.outputs[0], mx.inputs[2])
        sh = mx.outputs[0]
    out(N, L, sh)
    _M[name] = m
    return m


def from_image(name, path, rough=.6, emit=0.0):
    """image on a surface (signs, posters). Alpha is respected."""
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    t = tex_node(N, path, ext='CLIP')
    p = principled(N)
    L.new(t.outputs[0], p.inputs["Base Color"])
    L.new(t.outputs[1], p.inputs["Alpha"])
    p.inputs["Roughness"].default_value = rough
    if emit:
        L.new(t.outputs[0], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emit
    out(N, L, p.outputs[0])
    _M[name] = m
    return m


def emission(name, color, strength=1.0):
    if name in _M:
        return _M[name]
    m, N, L = new(name)
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = hexc(color)
    e.inputs[1].default_value = strength
    out(N, L, e.outputs[0])
    _M[name] = m
    return m


def clear():
    _M.clear()
