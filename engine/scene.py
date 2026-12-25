"""Scene basics (inside Blender): reset, render settings, GPU, collections and instances, meshes, camera, sky, sun, mist.
Metres, Z up. Vertical 9:16 frames."""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

from . import materials as MAT
from .materials import hexc, nodes_of, math_node, mix_col, ramp

_P = {}
_ctx = [None]


# ------------------------------------------------------------------ scene
def _gpu():
    """use whatever GPU Blender can see (Metal, OptiX, CUDA, HIP, oneAPI); fall back to CPU"""
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        return "CPU"
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
            devs = [d for d in pr.devices if d.type == kind]
            if devs:
                for d in pr.devices:
                    d.use = d.type == kind
                bpy.context.scene.cycles.device = 'GPU'
                return kind
        except TypeError:
            continue
    bpy.context.scene.cycles.device = 'CPU'
    return "CPU"


def reset(res=432, samples=12, fps=30, blur=False):
    """empty scene, Cycles, 9:16 at res x res*16/9, denoised. Returns (scene, device)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _P.clear()
    _ctx[:] = [None]
    MAT.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    dev = _gpu()
    cy = sc.cycles
    cy.samples = samples
    cy.use_denoising = True
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.adaptive_min_samples = min(12, samples)
    for k, v in (("denoiser", 'OPENIMAGEDENOISE'), ("denoising_input_passes", 'RGB_ALBEDO_NORMAL'), ("denoising_prefilter", 'ACCURATE')):
        try:
            setattr(cy, k, v)
        except (AttributeError, TypeError):
            pass
    cy.max_bounces = 5
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 64
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 5.0
    r = sc.render
    r.resolution_x = res
    r.resolution_y = int(round(res * 16 / 9))
    r.resolution_percentage = 100
    r.fps = fps
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.use_persistent_data = True
    r.use_motion_blur = blur
    r.motion_blur_shutter = 0.5
    try:   # keeps flat card colours and reds (AgX dulls them)
        sc.view_settings.view_transform = 'Khronos PBR Neutral'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    print(f"[scene] {r.resolution_x}x{r.resolution_y} samples {samples} device {dev}", flush=True)
    return sc, dev


# ------------------------------------------------------------------ collections and instances
class In:
    """with In(collection): every object created goes into that collection"""
    def __init__(s, c): s.c = c
    def __enter__(s): _ctx.append(s.c); return s.c
    def __exit__(s, *a): _ctx.pop()


def link(o):
    (_ctx[-1] or bpy.context.scene.collection).objects.link(o)
    return o


def proto(name, fn, *a, **k):
    """build once into a hidden collection; place copies with inst()"""
    if name not in _P:
        c = bpy.data.collections.new(name)
        with In(c):
            fn(*a, **k)
        _P[name] = c
    return _P[name]


def inst(c, loc, rz=0.0, s=1.0, parent=None):
    o = bpy.data.objects.new("i_" + c.name, None)
    o.instance_type = 'COLLECTION'
    o.instance_collection = c
    o.empty_display_size = .1
    o.location = loc
    o.rotation_euler = (0, 0, rz)
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s
    link(o)
    if parent:
        o.parent = parent
    return o


def ob(name, me, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, me)
    if mat is not None and len(me.materials) == 0:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale if not isinstance(scale, (int, float)) else (scale,) * 3
    link(o)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    o.rotation_euler = rot
    o.empty_display_size = .1
    link(o)
    if parent:
        o.parent = parent
    return o


# ------------------------------------------------------------------ meshes
def bm_mesh(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return me


def uv_box(bm, s=1.0):
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = (c.y * s, c.z * s) if ax == 0 else (c.x * s, c.z * s) if ax == 1 else (c.x * s, c.y * s)


def smooth(o, bevel=0.0, seg=3, angle=35):
    for f in o.data.polygons:
        f.use_smooth = True
    if bevel:
        b = o.modifiers.new("bevel", 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(angle)
    w = o.modifiers.new("wn", 'WEIGHTED_NORMAL')
    w.keep_sharp = True
    return o


def box(name, x0, x1, y0, y1, z0, z1, mat, parent=None, bevel=0.0, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * (x1 - x0), v.co.y * (y1 - y0), v.co.z * (z1 - z0)))
    uv_box(bm)
    o = ob(name, bm_mesh(name, bm, False), mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), parent=parent)
    if bevel:
        smooth(o, bevel, seg)
    return o


def cyl(name, p, q, r, mat, parent=None, r2=None, seg=20):
    """cylinder (or cone) between two points"""
    p, q = Vector(p), Vector(q)
    d = q - p
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    for v in bm.verts:
        v.co.z += d.length / 2
    o = ob(name, bm_mesh(name, bm, True), mat, p, parent=parent)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    try:
        o.data.set_sharp_from_angle(angle=math.radians(40))
    except (AttributeError, TypeError):
        pass
    return o


def sphere(name, c, r, mat, parent=None, sub=3):
    r = (r, r, r) if isinstance(r, (int, float)) else r
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, calc_uvs=True)
    return ob(name, bm_mesh(name, bm, True), mat, c, parent=parent, scale=r)


def tube(name, pts, r, mat, parent=None, res=3, poly=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    cu.resolution_u = 8
    if poly:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (*q, 1)
    else:
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(pts) - 1)
        for p, q in zip(sp.bezier_points, pts):
            p.co = q
            p.handle_left_type = p.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    link(o)
    if parent:
        o.parent = parent
    return o


def grid(name, x0, x1, y0, y1, nx, ny, height, mat, colour=None):
    """terrain: height(x, y) -> z (numpy arrays). colour(x, y) -> (r, g, b) arrays in 0..1, stored as 'Col'"""
    import numpy as np
    x, y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    z = np.broadcast_to(height(x, y), x.shape)
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    me.update()
    uv = me.uv_layers.new(name="UV")
    loops = np.array([l.vertex_index for l in me.loops])
    uv.data.foreach_set("uv", V[loops, :2].astype(np.float32).ravel())
    if colour is not None:
        c = np.stack([np.broadcast_to(v, x.shape) for v in colour(x, y)], -1).reshape(-1, 3)
        a = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set("color", np.hstack([c, np.ones((len(c), 1))]).astype(np.float32).ravel())
    for p in me.polygons:
        p.use_smooth = True
    return ob(name, me, mat)


def text(name, s, size, mat, loc, rot, parent=None, extrude=0.01, font=None):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = s
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    o.location = loc
    o.rotation_euler = rot
    link(o)
    if parent:
        o.parent = parent
    return o


# ------------------------------------------------------------------ sky, sun, mist
def sky(stops=("#e3f0f5", "#a9d4ee", "#4f9fe0", "#2f7fd0"), clouds=.55, cloud="#ffffff", strength=1.0):
    """gradient sky (horizon -> zenith) with soft painted clouds. clouds: 0 none .. 1 overcast"""
    w = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = w
    nt, N, L = nodes_of(w)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    Z = sep.outputs["Z"]
    zz = math_node(N, 'ADD', math_node(N, 'MAXIMUM', Z, 0.0, L), .18, L)
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(math_node(N, 'DIVIDE', sep.outputs["X"], zz, L), cb.inputs[0])
    L.new(math_node(N, 'DIVIDE', sep.outputs["Y"], zz, L), cb.inputs[1])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Detail"].default_value = 7
    nz.inputs["Roughness"].default_value = .55
    nz.inputs["Scale"].default_value = 1.2
    L.new(cb.outputs[0], nz.inputs["Vector"])
    base = ramp(N, L, Z, [(0.0, hexc(stops[0])), (.1, hexc(stops[1])), (.45, hexc(stops[2])), (1, hexc(stops[3]))])
    lo = .64 - .28 * clouds
    mask = ramp(N, L, nz.outputs["Fac"], [(lo, (0, 0, 0, 1)), (lo + .1, (1, 1, 1, 1))])
    hz = N.new("ShaderNodeMapRange")
    hz.interpolation_type = "SMOOTHSTEP"
    hz.inputs[1].default_value = .015
    hz.inputs[2].default_value = .16
    L.new(Z, hz.inputs[0])
    col = mix_col(N, L, math_node(N, "MULTIPLY", mask, hz.outputs[0], L), base, hexc(cloud))
    bg = N.new("ShaderNodeBackground")
    L.new(col, bg.inputs[0])
    bg.inputs[1].default_value = strength
    o = N.new("ShaderNodeOutputWorld")
    L.new(bg.outputs[0], o.inputs["Surface"])
    return w


def sun(elev, azim, color=(1, 1, 1), energy=4.0, angle=2.0):
    l = bpy.data.lights.new("Sun", 'SUN')
    l.energy = energy
    l.color = color[:3]
    l.angle = math.radians(angle)
    o = bpy.data.objects.new("Sun", l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Euler((math.radians(90 - elev), 0, math.radians(azim)), 'XYZ')
    return o


def area(loc, look, energy, size=2.0, color=(1, 1, 1)):
    l = bpy.data.lights.new("Area", 'AREA')
    l.energy = energy
    l.size = size
    l.color = color[:3]
    o = bpy.data.objects.new("Area", l)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def mist(color="#dfe9ef", start=25.0, depth=260.0, k=.6):
    """aerial perspective with the Mist pass (does not touch the sky)"""
    sc = bpy.context.scene
    ms = sc.world.mist_settings
    ms.start = start
    ms.depth = depth
    ms.falloff = 'LINEAR'
    sc.view_layers[0].use_pass_mist = True
    try:   # Blender 5.x compositor (node group)
        ng = bpy.data.node_groups.new("Mist", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        N, L = ng.nodes, ng.links
        rl = N.new("CompositorNodeRLayers")
        go = N.new("NodeGroupOutput")
        sky_px = math_node(N, 'GREATER_THAN', rl.outputs["Mist"], .999, L)
        f = math_node(N, 'MULTIPLY', math_node(N, 'MULTIPLY', rl.outputs["Mist"], k, L), math_node(N, 'SUBTRACT', 1.0, sky_px, L), L, clamp=True)
        L.new(mix_col(N, L, f, rl.outputs["Image"], hexc(color)), go.inputs[0])
        sc.compositing_node_group = ng
        sc.render.use_compositing = True
    except (AttributeError, TypeError, KeyError) as e:
        print("[mist] compositor not set:", e)


# ------------------------------------------------------------------ camera
def camera(pos, look, lens=30, fstop=0.0, focus=None, roll=0.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 36
    cd.clip_start = .03
    cd.clip_end = 900
    c = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c
    aim(c, pos, look, roll)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(focus if focus is not None else look) - Vector(pos)).length
    return c


def aim(c, pos, look, roll=0.0):
    c.location = pos
    q = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y')
    c.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()


def world_pos(o):
    bpy.context.view_layer.update()
    return o.matrix_world.translation.copy()
