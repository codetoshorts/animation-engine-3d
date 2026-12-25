"""Generic set dressing (inside Blender): fir trees, rocks, grass tufts, snow clumps, floating motes.
Everything is built once as a prototype and placed as instances (cheap to render many)."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from . import scene as S
from . import materials as MAT
from .materials import hexc


def _cone_layers(bm, col, h, rb, layers, top, seed):
    q = random.Random(seed)
    for i in range(layers):
        t = i / layers
        z0 = h * (.12 + .80 * t)
        r = rb * (1 - t) ** .9 + .05
        seg = 11
        ring = []
        for k in range(seg):
            a = k / seg * math.tau + q.uniform(-.12, .12)
            rr = r * q.uniform(.82, 1.08)
            ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z0 - r * .32 + q.uniform(-.03, .03))))
        tip = bm.verts.new((0, 0, z0 + r * .9))
        for k in range(seg):
            f = bm.faces.new((ring[k], ring[(k + 1) % seg], tip))
            for l in f.loops:
                l[col] = (*(hexc(top)[:3] if l.vert is tip else hexc("#1b3d38")[:3]), 1)
    return bm


def fir(name="AE_Fir", h=6.0, rb=1.45, color="#24524a", tip="#6a9a7c", snowy=True, seed=0):
    """stylized fir tree (stacked jagged cones + trunk), optional snow caps. Returns a prototype collection"""
    def make():
        bm = bmesh.new()
        col = bm.loops.layers.float_color.new("Col")
        _cone_layers(bm, col, h, rb, 6, tip, seed)
        S.ob(name + "_needles", S.bm_mesh(name, bm, False), MAT.vcol("AE_Needles", .8, .15))
        S.cyl(name + "_trunk", (0, 0, 0), (0, 0, h * .25), rb * .09, MAT.wood("AE_Bark", "#5a3c2a", 3), seg=8)
        if snowy:
            q = random.Random(seed + 9)
            for i in range(5):
                t = i / 6
                z = h * (.12 + .80 * t) - .05
                r = (rb * (1 - t) ** .9 + .05) * .7
                S.sphere(name + "_snow", (q.uniform(-.1, .1), q.uniform(-.1, .1), z), (r, r, r * .22), MAT.snow("AE_SnowClump", .6), sub=2)
    return S.proto(f"{name}_{seed}_{int(snowy)}", make)


def forest(points, heights=(.75, 1.3), seed=1, snowy=True, variants=3):
    """place fir instances at [(x, y, z), ...]"""
    q = random.Random(seed)
    P = [fir(seed=v, snowy=snowy) for v in range(variants)]
    return [S.inst(P[i % variants], p, q.uniform(0, math.tau), q.uniform(*heights)) for i, p in enumerate(points)]


def rock(name="AE_Rock", r=.4, seed=0, color="#8a8696"):
    """lumpy low-poly rock"""
    def make():
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        q = np.random.RandomState(seed)
        for v in bm.verts:
            v.co *= 1 + .25 * q.uniform(-1, 1)
            v.co.z *= .62
        o = S.ob(name, S.bm_mesh(name, bm, False), MAT.painted("AE_Rock_" + color.lstrip("#"), color, .8, dents=.3))
        S.smooth(o)
    return S.proto(f"{name}_{seed}", make)


def tufts(points, h=(.10, .24), color="#4d8f1f", seed=3):
    """grass tufts: a few bent blades per point, one mesh"""
    q = np.random.RandomState(seed)
    bm = bmesh.new()
    col = bm.loops.layers.float_color.new("Col")
    c0, c1 = np.array(hexc(color)[:3]), np.array(hexc("#a7cf5a")[:3])
    for p in points:
        for _ in range(7):
            a = q.uniform(0, math.tau)
            hh = q.uniform(*h)
            w = .012
            lean = q.uniform(.02, .08)
            d = Vector((math.cos(a), math.sin(a), 0))
            n = Vector((-d.y, d.x, 0)) * w
            b = Vector(p) + d * q.uniform(0, .05)
            t = b + d * lean + Vector((0, 0, hh))
            vs = [bm.verts.new(b - n), bm.verts.new(b + n), bm.verts.new(t)]
            f = bm.faces.new(vs)
            for l in f.loops:
                c = c1 if l.vert is vs[2] else c0
                l[col] = (*c, 1)
    return S.ob("AE_Tufts", S.bm_mesh("AE_Tufts", bm, False), MAT.vcol("AE_Grass", .7, .25))


def snow_clumps(centres, seed=1):
    """[(centre, (rx, ry, rz)), ...] -> irregular flattened snow lumps (one object)"""
    q = np.random.RandomState(seed)
    bm = bmesh.new()
    for c, r in centres:
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in g["verts"]:
            k = 1 + .18 * q.uniform(-1, 1)
            v.co = Vector((v.co.x * r[0] * k + c[0], v.co.y * r[1] * k + c[1], max(-.2, v.co.z) * r[2] * k + c[2]))
    o = S.ob("AE_SnowClumps", S.bm_mesh("AE_SnowClumps", bm, True), MAT.snow("AE_SnowClump", .6))
    return o


def motes(cam, n=120, near=.8, far=9.0, size=(.006, .016), color="#fff6e8", seed=2):
    """dust / snowflakes floating in front of the camera (small emissive spheres). Returns [(obj, start pos), ...]
    so a step(f) can drift them."""
    q = np.random.RandomState(seed)
    bpy.context.view_layer.update()
    M = cam.matrix_world
    mat = MAT.emission("AE_Mote", color, 1.2)
    out = []
    for i in range(n):
        d = q.uniform(near, far)
        x, y = q.uniform(-.6, .6) * d * .6, q.uniform(-1, 1) * d * .6
        p = M @ Vector((x, y, -d))
        o = S.sphere("mote", p, q.uniform(*size), mat, sub=1)
        o.visible_shadow = False
        out.append((o, tuple(p)))
    return out
