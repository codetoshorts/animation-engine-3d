"""Inside Blender: default light and picture finish. To use your own, copy this file into the shot folder and set
"finish": {"module": "my_finish.py"} in shot.json. All four functions are optional; a missing one uses the default here.

    dress(w)        extra detail on the set (textures, props, fog)      once, after world.build
    lights(w)       the lights                                          once
    live(w, f)      anything of the finish that moves (key it on f)     every frame
    look(w, prof)   engine, colour, glow                                once, at the end
"""
import bpy
from mathutils import Vector

from . import build as B


def dress(w):
    pass


def lights(w):
    """key sun + soft sky + an edge light that follows him, always on the far side of the camera"""
    s = {"sun": (.55, .75, -1.0), "sun_energy": 3.4, "sun_color": (1, .93, .82), "edge_energy": 95., "fill_energy": 16., **w.shot.cfg["finish"].get("light", {})}
    B.sun("key", s["sun"], s["sun_energy"], s["sun_color"], .10)
    k = w.motion.scale * B_UNITS
    w.edge = [B.area("edge_" + n, (0, 0, 0), (0, 0, -1), s["edge_energy"] * k * k, .9 * k, (1, .95, .86), None, False) for n in "LR"]
    w.fill = B.area("fill", (0, 0, 0), (0, 0, -1), s["fill_energy"] * k * k, 2.2 * k, (.86, .92, 1), None, False)


B_UNITS = 4.1          # the character is this many units tall, so the lights grow with him


def live(w, f):
    m, k = w.motion, w.motion.scale * B_UNITS
    i = min(max(f, 0), m.n - 1)
    H, C = Vector(m.head[i]), Vector(m.cam[i])
    d = (H - C).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    for o, s in zip(w.edge, (-1, 1)):
        p = H + d * .95 * k + side * s * 1.05 * k + Vector((0, 0, .75 * k))
        w.key(o, f, p, (H - p).to_track_quat("-Z", "Y"))
    p = H - d * 1.6 * k + side * .5 * k + Vector((0, 0, .5 * k))
    w.key(w.fill, f, p, (H - p).to_track_quat("-Z", "Y"))


def look(w, prof):
    S, R = w.scene, w.scene.render
    v = S.view_settings
    try:                                             # keeps toy colours clean; the default filmic view greys them out
        v.view_transform = "Khronos PBR Neutral"
    except TypeError:
        v.view_transform = "Standard"
    v.exposure = float(w.shot.cfg["finish"].get("exposure", 0.))
    if prof["engine"] == "cycles":
        R.engine = "CYCLES"
        c = S.cycles
        c.samples, c.use_adaptive_sampling, c.adaptive_threshold = prof["samples"], True, .02
        c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 7, 3, 3, 16
        c.sample_clamp_indirect = 4
        c.caustics_reflective = c.caustics_refractive = False
        R.use_persistent_data = True
        use_gpu(S)
    else:
        try:
            R.engine = "BLENDER_EEVEE"
        except TypeError:
            R.engine = "BLENDER_EEVEE_NEXT"          # Blender 4.2-4.5
        S.eevee.taa_render_samples = prof["samples"]
        S.eevee.use_raytracing = True
    glow = float(w.shot.cfg["finish"].get("glow", 0.))
    if glow and hasattr(S, "compositing_node_group"):
        g = bpy.data.node_groups.new("finish", "CompositorNodeTree")
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl, gl, go = (g.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
        for n, x in dict(Type="Bloom", Threshold=1.6, Strength=glow, Size=.5).items():
            gl.inputs[n].default_value = x
        g.links.new(rl.outputs["Image"], gl.inputs["Image"])
        g.links.new(gl.outputs["Image"], go.inputs[0])
        S.compositing_node_group, R.use_compositing = g, True


def use_gpu(S):
    p = bpy.context.preferences.addons["cycles"].preferences
    for k in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            p.compute_device_type = k
        except TypeError:
            continue
        p.get_devices()
        if any(d.type == k for d in p.devices):
            for d in p.devices:
                d.use = d.type == k
            S.cycles.device = "GPU"
            return k
    print("NOTE no GPU found: Cycles on the CPU, much slower")
