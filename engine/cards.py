"""2D character cards inside the 3D world.

A card is a flat PNG (with alpha) on a quad that turns to face the camera. It looks exactly like the drawing to the
camera (emission), but lights the world like a matte surface, and its shadow has the character's shape
(the transparent parts let shadow rays through, so the shadow is not a rectangle).

    cards.DIR = "<project>/cards"
    hero = cards.card("hero_idle", (0, 0, 0), 1.8, cam)      # feet at (0,0,0), canvas 1.8 m tall
    cards.swap(hero, "hero_shock")                            # change face on a cut (same canvas size)
"""
import os
import bmesh
import bpy

from . import scene as S
from .materials import nodes_of, tex_node, mix_col, out

DIR = os.path.join(os.getcwd(), "cards")
_M = {}


def mat_card(key, strength=1.0):
    n = f"Card_{key}_{strength}"
    if n in _M and _M[n].name in bpy.data.materials:
        return _M[n]
    m = bpy.data.materials.new(n)
    nt, N, L = nodes_of(m)
    t = tex_node(N, os.path.join(DIR, key + ".png"), ext='CLIP')
    ti = N.new("ShaderNodeAttribute")
    ti.attribute_type = 'OBJECT'
    ti.attribute_name = '["tint"]'
    col = mix_col(N, L, 1.0, t.outputs[0], ti.outputs["Color"], 'MULTIPLY')
    e = N.new("ShaderNodeEmission")
    L.new(col, e.inputs[0])
    e.inputs[1].default_value = strength
    lp = N.new("ShaderNodeLightPath")
    df = N.new("ShaderNodeBsdfDiffuse")
    L.new(col, df.inputs[0])
    m1 = N.new("ShaderNodeMixShader")       # camera sees the drawing; bounce light sees a matte card
    L.new(lp.outputs["Is Diffuse Ray"], m1.inputs[0])
    L.new(e.outputs[0], m1.inputs[1])
    L.new(df.outputs[0], m1.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(t.outputs[1], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(m1.outputs[0], mx.inputs[2])
    out(N, L, mx.outputs[0])
    _M[n] = m
    return m


def card(key, loc, h, cam=None, mirror=False, px=0.5, py=0.0, rz=None, tilt=0.0, name=None, track_all=False, shadow=True, parent=None, tint=(1, 1, 1, 1)):
    """(px, py): point of the canvas (0..1 from bottom-left) that sits on loc. h: canvas height in metres.
    cam: turns around Z to face it (track_all=True: also tilts, for steep high/low angles). rz: fixed heading instead."""
    im = bpy.data.images.load(os.path.join(DIR, key + ".png"), check_existing=True)
    W, H = im.size
    w = h * W / H
    s = -1 if mirror else 1
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    P = [(0, 0), (1, 0), (1, 1), (0, 1)]
    f = bm.faces.new([bm.verts.new(((a - px) * w * s, 0, (b - py) * h)) for a, b in P])
    for l, q in zip(f.loops, P):
        l[uv].uv = q
    me = S.bm_mesh("card_" + key, bm, False)
    o = S.ob(name or "card_" + key, me, mat_card(key), loc, (0, tilt, rz or 0.0), parent)
    o["tint"] = tint
    o["card"] = key
    o.visible_shadow = shadow
    if cam is not None and rz is None:
        c = o.constraints.new('TRACK_TO' if track_all else 'LOCKED_TRACK')
        c.target = cam
        c.track_axis = 'TRACK_NEGATIVE_Y'
        if track_all:
            c.up_axis = 'UP_Z'
        else:
            c.lock_axis = 'LOCK_Z'
    return o


def swap(o, key):
    """new drawing on the same card (face change on a cut)"""
    o.material_slots[0].material = mat_card(key)
    o["card"] = key


def is_card(o):
    return o.type == 'MESH' and "card" in o.keys()
