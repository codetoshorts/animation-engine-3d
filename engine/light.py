"""Light by colour temperature: low warm sun placed relative to the camera, blue fill from the sky side,
painted sky, aerial haze. apply(look) after the set and the camera exist."""
import math
import bpy
from mathutils import Vector

from . import scene as S
from . import looks as LK
from .materials import hexc


def kelvin(k):
    """colour temperature (K) -> linear RGB, normalised so the brightest channel is 1 (Tanner Helland fit)"""
    t = k / 100.0
    r = 255.0 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492
    b = 255.0 if t >= 66 else (0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    c = [max(0.0, min(255.0, v)) / 255.0 for v in (r, g, b)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    m = max(lin)
    return tuple(x / m for x in lin)


def _cam_heading(cam):
    """horizontal direction the camera looks at (deg, 0 = +Y)"""
    bpy.context.view_layer.update()
    q = cam.matrix_world.to_quaternion()
    f = q @ Vector((0, 0, -1))
    if math.hypot(f.x, f.y) < .3:
        f = q @ Vector((0, 1, 0))
    return math.degrees(math.atan2(f.y, f.x)) - 90


def apply(look="morning", cam=None, **over):
    """sun + fill + sky + haze for this shot. Returns the look dict actually used"""
    L = LK.get(look, **over)
    cam = cam or bpy.context.scene.camera
    head = _cam_heading(cam) if cam else 0.0
    az = head + L["side"]
    S.sun(L["elev"], az + 180, kelvin(L["kelvin"]), L["energy"], L["angle"])
    # fill: a big soft area light opposite the sun, tinted like the open sky
    if cam is not None:
        c = cam.matrix_world.translation
        a = math.radians(az)
        p = c + Vector((math.sin(a) * 6, -math.cos(a) * 6, 4))
        fc = hexc(L["fill_color"])[:3]
        S.area(p, c, 60 * L["fill"], 8, fc)
    S.sky(L["sky"], L["clouds"], strength=1.0)
    if L.get("haze", 0) > 0:
        S.mist(L["haze_color"], L["haze_start"], L["haze_depth"], L["haze"])
    sc = bpy.context.scene
    sc.view_settings.exposure = L.get("exposure", 0.0)
    sc["ae_look"] = {k: v for k, v in L.items() if isinstance(v, (int, float))}
    return L
