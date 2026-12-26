#!/usr/bin/env python3
"""kit_basic.py — a small, neutral character kit that draws flat cartoon CARDS (PNG with alpha) for the engine.

Ball head, bean body, stick arms and legs, simple mitten hands, a few faces. Ink outline on everything.
Only needs Pillow + numpy. Draws at 3x and scales down for clean edges.

    from kit_basic import Character, draw, save
    hero = Character(skin="#f2c9a0", top="#3f7fd0", bottom="#2b2f45", shoes="#2a2328")
    save(draw(hero, pose=POSES["wave"], face=FACES["smile"]), "cards/hero_wave.png")

Canvas: 1000 x 1320 px, feet on y = 90 % of the canvas, so in Blender use cards.card(key, feet_point, 1.8 * scale,
cam, py=0.10). Measured, not guessed: head outline is ~3.8 % of the head width, inner lines ~2 %, arms ~5.5 %.
Check the feet are planted: python3 characters/kit_basic.py --check cards/*.png (prints the lowest opaque row)."""
import math
import os
import sys

try:
    import numpy  # noqa: F401  (install.sh puts numpy/Pillow/scipy in the repo's .venv)
except ImportError:  # plain python3 without numpy: run this script again with the .venv python
    _d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(3):
        for _v in (os.path.join(_d, ".venv", "bin", "python"), os.path.join(_d, ".venv", "Scripts", "python.exe")):
            if os.path.exists(_v) and os.path.abspath(sys.executable) != _v and os.path.isfile(sys.argv[0]):
                if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
                    import subprocess
                    sys.exit(subprocess.call([_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]]))
                os.execv(_v, [_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
        _d = os.path.dirname(_d)
    raise

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, SS = 1000, 1320, 3
FEET = .90
INK = (23, 18, 26, 255)


def rgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(h, k):
    r, g, b, a = rgb(h)
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v * k))) for v in (r, g, b))


class Character:
    def __init__(self, skin="#f2c9a0", top="#3f7fd0", bottom="#2b2f45", shoes="#2a2328", hands="#fbf9f4", height=1.0, width=1.0,
                 hair=None, hat=None, extras=()):
        self.skin, self.top, self.bottom, self.shoes, self.hands = skin, top, bottom, shoes, hands
        self.height, self.width, self.hair, self.hat, self.extras = height, width, hair, hat, list(extras)

    def geometry(self):
        """key points in canvas pixels (1x)"""
        hc = H * .80 * self.height
        g = H * FEET
        D = hc * .36                               # head diameter
        leg = hc * .27
        body_h = hc * .37
        hip = g - leg
        neck = hip - body_h
        head_c = (W / 2, neck - D * .46)
        return dict(D=D, ground=g, hip=hip, neck=neck, head=head_c, body_w=D * .80 * self.width, leg=leg, arm=hc * .25,
                    shoulder_y=neck + body_h * .18)


# ------------------------------------------------------------------ poses: angles in degrees, 0 = straight down, + = outwards
POSES = {
    "stand": dict(arm_l=(12, 0), arm_r=(12, 0), leg_l=(4, 0), leg_r=(4, 0), lean=0),
    "wave": dict(arm_l=(12, 0), arm_r=(150, 30), leg_l=(4, 0), leg_r=(4, 0), lean=0),
    "shock": dict(arm_l=(125, -25), arm_r=(125, -25), leg_l=(10, 0), leg_r=(10, 0), lean=0),
    "point": dict(arm_l=(12, 0), arm_r=(95, 0), leg_l=(4, 0), leg_r=(6, 0), lean=-3, point_r=True),
    "reach": dict(arm_l=(40, 10), arm_r=(80, 0), leg_l=(8, 0), leg_r=(18, 0), lean=6),
    "sit": dict(arm_l=(25, 30), arm_r=(25, 30), leg_l=(80, -85), leg_r=(80, -85), lean=0, sit=True),
    "tuck": dict(arm_l=(60, 40), arm_r=(60, 40), leg_l=(35, -60), leg_r=(35, -60), lean=12),
}

FACES = {
    "neutral": dict(eyes="open", mouth="flat", brows=0),
    "smile": dict(eyes="open", mouth="smile", brows=0),
    "grin": dict(eyes="happy", mouth="grin", brows=.2),
    "shock": dict(eyes="wide", mouth="o", brows=.8),
    "worry": dict(eyes="open", mouth="wobble", brows=-.6),
    "blink": dict(eyes="closed", mouth="flat", brows=0),
    "determined": dict(eyes="open", mouth="flat", brows=-1.0),
}


class Pen:
    """drawing helpers in 1x canvas units on a 3x image"""
    def __init__(s, im):
        s.im = im
        s.d = ImageDraw.Draw(im)

    def P(s, x, y):
        return (x * SS, y * SS)

    def line(s, pts, w, col=INK):
        P = [s.P(*p) for p in pts]
        s.d.line(P, fill=col if isinstance(col, tuple) else rgb(col), width=int(w * SS), joint="curve")
        r = w * SS / 2
        for x, y in (P[0], P[-1]):
            s.d.ellipse([x - r, y - r, x + r, y + r], fill=col if isinstance(col, tuple) else rgb(col))

    def circle(s, c, r, fill, outline=0.0):
        x, y = s.P(*c)
        R = r * SS
        if outline:
            o = outline * SS
            s.d.ellipse([x - R - o, y - R - o, x + R + o, y + R + o], fill=INK)
        s.d.ellipse([x - R, y - R, x + R, y + R], fill=rgb(fill) if isinstance(fill, str) else fill)

    def poly(s, pts, fill, outline=0.0):
        P = [s.P(*p) for p in pts]
        if outline:
            s.d.line(P + [P[0]], fill=INK, width=int(outline * 2 * SS), joint="curve")
            for x, y in P:
                r = outline * SS
                s.d.ellipse([x - r, y - r, x + r, y + r], fill=INK)
        s.d.polygon(P, fill=rgb(fill) if isinstance(fill, str) else fill)

    def text(s, c, txt, size, col=INK):
        f = None
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for p in (os.path.join(here, ".cache", "fonts", "Montserrat-Black.ttf"),):
            if os.path.exists(p):
                f = ImageFont.truetype(p, int(size * SS))
        if f is None:
            try:
                f = ImageFont.load_default(size=int(size * SS))
            except TypeError:
                f = ImageFont.load_default()
        s.d.text(s.P(*c), txt, font=f, fill=col if isinstance(col, tuple) else rgb(col), anchor="mm")


def bean(cx, top, bottom, w, n=40, lean=0.0):
    """bean body outline: narrow shoulders, round belly"""
    pts = []
    h = bottom - top
    for i in range(n):
        a = i / n * math.tau
        y = math.cos(a)                      # +1 top .. -1 bottom
        k = .78 + .22 * (1 - y) / 2          # wider at the bottom
        x = math.sin(a) * w / 2 * k
        yy = top + (1 - y) / 2 * h
        pts.append((cx + x + lean * (bottom - yy), yy))
    return pts


def _limb_end(p, length, ang, bend, side):
    a = math.radians(ang) * side
    e = (p[0] + math.sin(a) * length * .5, p[1] + math.cos(a) * length * .5)
    b = math.radians(ang + bend) * side
    return e, (e[0] + math.sin(b) * length * .5, e[1] + math.cos(b) * length * .5)


def draw(ch, pose=None, face=None, mirror=False, behind=(), front=()):
    """-> RGBA Image (W x H). behind/front: extra drawing functions f(pen, geometry) under / over the character"""
    pose = dict(POSES["stand"], **(pose or {}))
    face = dict(FACES["neutral"], **(face or {}))
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    pen = Pen(im)
    G = ch.geometry()
    D = G["D"]
    lw_body = D * .038
    lw_in = D * .020
    arm_w = D * .055
    leg_w = D * .075
    cx = W / 2
    lean = math.tan(math.radians(pose.get("lean", 0)))
    for f in behind:
        f(pen, G)
    sit = pose.get("sit")
    hip = (cx, G["hip"] + (G["leg"] * .45 if sit else 0))
    # legs
    feet = []
    for side, key in ((-1, "leg_l"), (1, "leg_r")):
        ang, bend = pose[key]
        h0 = (hip[0] + side * G["body_w"] * .22, hip[1] - D * .05)
        k, e = _limb_end(h0, G["leg"], ang, bend, side)
        pen.line([h0, k, e], leg_w + lw_body * 2)
        pen.line([h0, k, e], leg_w, ch.bottom)
        feet.append((e, side))
    for (e, side) in feet:
        sx = e[0] + side * D * .07
        pen.poly([(sx - D * .16, e[1] - D * .09), (sx + D * .16, e[1] - D * .09), (sx + D * .18, e[1] + D * .02), (sx - D * .18, e[1] + D * .02)], ch.shoes, lw_body)
    # body
    top, bottom = G["neck"] - D * .02, hip[1] + D * .06
    pen.poly(bean(cx, top, bottom, G["body_w"], lean=lean), ch.top, lw_body)
    sh = shade(ch.top, .82)
    pen.poly(bean(cx + G["body_w"] * .18, top + (bottom - top) * .35, bottom - D * .02, G["body_w"] * .45, lean=lean), sh)
    for f in ch.extras:
        f(pen, G)
    # head
    hc = (G["head"][0] + lean * D * .8, G["head"][1])
    pen.circle(hc, D / 2, ch.skin, lw_body)
    for s_ in (-1, 1):
        pen.circle((hc[0] + s_ * D * .27, hc[1] + D * .10), D * .06, rgb("#f08a8a", 90))
    if ch.hair:
        ch.hair(pen, hc, D)
    _face(pen, hc, D, face, lw_in)
    if ch.hat:
        ch.hat(pen, hc, D)
    # arms + mitts (over the body)
    for side, key in ((-1, "arm_l"), (1, "arm_r")):
        ang, bend = pose[key]
        s0 = (cx + side * G["body_w"] * .36 + lean * D * .4, G["shoulder_y"])
        el, hd = _limb_end(s0, G["arm"], ang, bend, side)
        pen.line([s0, el, hd], arm_w + lw_body * 2)
        pen.line([s0, el, hd], arm_w, ch.top)
        pen.circle(hd, D * .085, ch.hands, lw_body)
        if pose.get("point_r") and side == 1:
            d = ((hd[0] - el[0]), (hd[1] - el[1]))
            n = math.hypot(*d) or 1
            tip = (hd[0] + d[0] / n * D * .17, hd[1] + d[1] / n * D * .17)
            pen.line([hd, tip], D * .05 + lw_body * 2)
            pen.line([hd, tip], D * .05, ch.hands)
    for f in front:
        f(pen, G)
    out = im.resize((W, H), Image.LANCZOS)
    return out.transpose(Image.FLIP_LEFT_RIGHT) if mirror else out


def _face(pen, c, D, f, lw):
    x, y = c
    ex, ey, er = D * .15, y - D * .02, D * .055
    up = f["brows"] * D * .03
    for s in (-1, 1):
        px = x + s * ex
        if f["eyes"] == "closed":
            pen.line([(px - er, ey), (px + er, ey)], lw * 1.2)
        elif f["eyes"] == "happy":
            pen.line([(px - er, ey + er * .3), (px, ey - er * .6), (px + er, ey + er * .3)], lw * 1.2)
        else:
            r = er * (1.35 if f["eyes"] == "wide" else 1.0)
            pen.circle((px, ey), r, "#ffffff", lw * .8)
            pen.circle((px + D * .012, ey + D * .008), r * .5, INK)
        tilt = -f["brows"] * s * D * .02
        pen.line([(px - er * 1.2, ey - D * .11 - up + tilt), (px + er * 1.2, ey - D * .11 - up - tilt)], lw)
    my = y + D * .19
    m = f["mouth"]
    if m == "smile":
        pen.line([(x - D * .11, my - D * .02), (x, my + D * .035), (x + D * .11, my - D * .02)], lw)
    elif m == "grin":
        pen.poly([(x - D * .14, my - D * .03), (x + D * .14, my - D * .03), (x, my + D * .09)], "#7a2630", lw * .8)
    elif m == "o":
        pen.circle((x, my + D * .01), D * .055, "#7a2630", lw * .8)
    elif m == "wobble":
        pen.line([(x - D * .10, my), (x - D * .05, my - D * .015), (x, my), (x + D * .05, my - D * .015), (x + D * .10, my)], lw)
    else:
        pen.line([(x - D * .08, my), (x + D * .08, my)], lw)


# ------------------------------------------------------------------ accessories
def beanie(color="#e8323a", band="#fbf6f0", pompom=True):
    def f(pen, c, D):
        x, y = c
        pen.poly([(x - D * .50, y - D * .12), (x - D * .44, y - D * .36), (x, y - D * .52), (x + D * .44, y - D * .36), (x + D * .50, y - D * .12)], color, D * .038)
        pen.poly([(x - D * .53, y - D * .10), (x + D * .53, y - D * .10), (x + D * .51, y - D * .22), (x - D * .51, y - D * .22)], band, D * .03)
        if pompom:
            pen.circle((x, y - D * .56), D * .10, band, D * .03)
    return f


def goggles(strap="#f07a28", lens="#26304f"):
    def f(pen, c, D):
        x, y = c
        pen.line([(x - D * .50, y - D * .26), (x + D * .50, y - D * .26)], D * .07 + D * .05)
        pen.line([(x - D * .50, y - D * .26), (x + D * .50, y - D * .26)], D * .07, strap)
        pen.poly([(x - D * .24, y - D * .34), (x + D * .24, y - D * .34), (x + D * .26, y - D * .18), (x - D * .26, y - D * .18)], lens, D * .03)
    return f


def stripe(color="#fbf6f0", side=1):
    def f(pen, G):
        x = W / 2 + side * G["body_w"] * .38
        pen.line([(x, G["neck"] + G["D"] * .08), (x + side * G["D"] * .03, G["hip"])], G["D"] * .06, color)
    return f


def bib(num="21", color="#fbf6f0", ink=INK):
    def f(pen, G):
        D = G["D"]
        y0, y1 = G["neck"] + D * .25, G["neck"] + D * .70
        x0, x1 = W / 2 - D * .24, W / 2 + D * .24
        pen.poly([(x0, y0), (x1, y0), (x1 + D * .01, y1), (x0 - D * .01, y1)], color, D * .025)
        pen.text((W / 2, (y0 + y1) / 2), num, D * .30, ink)
    return f


def hi_vis(stripe_col="#e8e4d8"):
    def f(pen, G):
        D = G["D"]
        for y in (G["neck"] + D * .45, G["neck"] + D * .62):
            pen.line([(W / 2 - G["body_w"] * .42, y), (W / 2 + G["body_w"] * .42, y)], D * .05, stripe_col)
    return f


def skis(color="#e8323a", ang=-8):
    """two skis under the feet, seen from the side-front (drawn behind the boots)"""
    def f(pen, G):
        D = G["D"]
        g = G["ground"]
        for s, dy in ((-1, 0), (1, D * .05)):
            x = W / 2 + s * D * .2
            a = math.radians(ang)
            L = D * 1.25
            p0 = (x - math.cos(a) * L * .45, g + dy + math.sin(a) * L * .45)
            p1 = (x + math.cos(a) * L * .55, g + dy - math.sin(a) * L * .55)
            pen.line([p0, p1], D * .07 + D * .05)
            pen.line([p0, p1], D * .07, color)
    return f


def poles(color="#cfd3db"):
    def f(pen, G):
        D = G["D"]
        for s in (-1, 1):
            top = (W / 2 + s * G["body_w"] * .62, G["shoulder_y"] + G["arm"] * .9)
            bot = (W / 2 + s * G["body_w"] * 1.05, G["ground"] + D * .02)
            pen.line([top, bot], D * .035 + D * .04)
            pen.line([top, bot], D * .035, color)
            pen.circle(bot, D * .06, "#f2c22c", D * .02)
    return f


def save(img, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    img.save(path, "PNG", optimize=True)           # no text chunks, no metadata
    print("wrote", path)


def check_feet(paths):
    """lowest opaque row of each card: they should all match (feet planted in the same spot)"""
    rows = {}
    for p in paths:
        a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 128
        ys = np.where(a.any(1))[0]
        rows[p] = int(ys.max()) if len(ys) else -1
    base = max(set(rows.values()), key=list(rows.values()).count)
    for p, r in rows.items():
        print(f"{r:5d}  {'OK' if abs(r - base) <= 3 else 'MOVED ' + str(r - base) + ' px'}  {os.path.basename(p)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        check_feet(sys.argv[2:])
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else "cards"
        c = Character()
        for pk in ("stand", "wave", "shock"):
            save(draw(c, POSES[pk], FACES["shock" if pk == "shock" else "smile"]), os.path.join(out, f"sample_{pk}.png"))
