"""A small toy garden made only of simple shapes."""
import math


def mushroom(w, x, y, top, r, color):
    b = w.build
    cream, red, dot = b.material("stem", "#f6e7c8", .6, .1), b.material("cap_" + color, color, .32, .5), b.material("dots", "#fff6e6", .5, .2)
    e = b.empty("mushroom", None, (x, y, 0))
    b.lathe("stem", b.profile([(r * .62, 0), (r * .42, top * .35), (r * .40, top * .75), (r * .5, top - .18)], 40), cream, e, 64)
    h = r * .52
    cap = b.empty("cap", e, (0, 0, top))
    b.lathe("cap", b.profile([(.01, 0), (r * .22, -h * .012), (r * .5, -h * .10), (r * .88, -h * .42), (r, -h * .78), (r * .93, -h * .98), (r * .6, -h * .92), (r * .3, -h * .86)], 60), red, cap, 96)
    for k in range(9):
        a, q = k * 2.4, (.70 if k % 3 else .42) * r
        b.ball("dot", (math.cos(a) * q, math.sin(a) * q, -h * (.06 + .42 * (q / r) ** 3)), (r * .13, r * .13, r * .035), dot, cap, nu=24, nv=12)
    return cap


def build(w):
    b, R = w.build, w.random
    w.sky("#ffe9c9", "#6db4ea", .8)
    b.lathe("ground", [(.01, 0), (8, 0), (20, .02), (45, 1.2), (60, 6)], b.material("grass", "#86bd62", .9, 0), None, 96)
    w.caps = [mushroom(w, 0, 0, 1.1, 1.0, "#ff5a4a"), mushroom(w, 3.9, 0, .8, 1.15, "#ff9a2e")]
    for x, y, t, r, c in ((-3.0, 3.4, 1.9, 1.3, "#ff7fa8"), (1.9, 4.6, 2.6, 1.7, "#ff5a4a"), (6.9, 3.2, 1.6, 1.2, "#ff7fa8"), (9.5, 7.5, 3.4, 2.2, "#ff9a2e"), (-7, 8, 3.2, 2.1, "#ff9a2e")):
        mushroom(w, x, y, t, r, c)
    blade, petals = b.material("blade", "#4fae45", .6, .1), [b.material("petal%d" % i, c, .45, .2) for i, c in enumerate(("#ffffff", "#ffd23f", "#8f7bff"))]
    for k in range(170):
        x, y = R.uniform(-9, 14), R.uniform(-1.2, 10)
        if min(math.hypot(x, y), math.hypot(x - 3.9, y)) < 1.0:
            continue
        s = R.uniform(.12, .34)
        b.ball("blade", (x, y, s * .8), (s * .12, s * .06, s), blade, None, (R.uniform(-16, 16), R.uniform(-16, 16), R.uniform(0, 180)), 10, 8)
        if k % 5 == 0:
            z = s * 1.9
            b.ball("flower", (x, y, z), (.13, .13, .05), petals[k // 5 % 3], None, (20, 0, 0), 16, 10)
            b.ball("flower_c", (x, y - .02, z + .035), (.05, .05, .04), petals[1 if k // 5 % 3 != 1 else 0], None, (0, 0, 0), 12, 8)
    for k in range(9):                                                 # round trees and hills far away
        x = -26 + k * 7.5 + R.uniform(-2, 2)
        b.ball("hill", (x, 34 + R.uniform(0, 8), -1), (R.uniform(6, 10), 6, R.uniform(4, 8)), b.material("hill%d" % (k % 2), ("#8fd06c", "#6fbf74")[k % 2], .9, 0), None, nu=48, nv=24)
    cloud = b.material("cloud", "#ffffff", .9, 0, 0, .25)
    w.clouds = []
    for k in range(5):
        e = b.empty("cloud", None, (-16 + k * 9, 30 + 3 * (k % 2), 10 + 2.6 * (k % 3)))
        for dx, dz, r in ((0, 0, 1.5), (1.5, -.25, 1.1), (-1.5, -.3, 1.0), (.5, .7, 1.0)):
            b.ball("puff", (dx, 0, dz), (r, r * .7, r * .8), cloud, e, nu=32, nv=20)
        w.clouds.append((e, e.location.copy()))


def animate(w, f):
    """the caps give when he pushes off and when he lands; the clouds drift"""
    t = f / w.fps
    for cap, t0, top in ((w.caps[0], w.t("jump"), 1.1), (w.caps[1], w.t("land"), .8)):
        q = max(0, t - t0)
        k = -.10 * math.exp(-5 * q) * math.sin(2 * math.pi * 3.2 * q) if t > t0 else 0
        w.key(cap, f, (0, 0, top + k * .5), None, (1 - k * .4, 1 - k * .4, 1 + k))
    for e, p in w.clouds:
        w.key(e, f, (p.x + .12 * w.tau(f), p.y, p.z))
