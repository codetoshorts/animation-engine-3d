"""Pip's jump. Metres; he travels along +X. Try: python3 ENGINE/toon.py check ."""

A, B = (0, 0, 1.1), (3.9, 0, .8)          # top of the first and the second mushroom

ARMS = {"hand_R": {"p": (-1.80, -.25, 1.05)}, "hand_L": {"p": (1.80, -.25, 1.05)}}     # arms to the sides, so they do not cover his face


def motion(m):
    m.hero(arcs=[("jump", "land", A, B, 1.25, .35)],
           heading=[(0, -28), ("jump-0.5", 0), ("jump+0.3", 0), ("jump+0.7", -38), ("land+0.3", -30)],
           flip=[("jump+0.03", 0), ("jump+0.60", 1)],
           lean=[(0, 0), ("jump-0.35", 4), ("jump", 22), ("jump+0.35", 8), ("land-0.15", -12), ("land+0.12", 8), ("land+0.5", 0)],
           squash=[(0, 1), ("jump-0.45", 1), ("jump-0.12", .84), ("jump+0.07", 1.16), ("jump+0.45", .97), ("land-0.12", 1.08), ("land+0.08", .78), ("land+0.26", 1.07), ("land+0.45", 1)],
           ground=[(0, 1), ("jump", 1), ("jump+0.1", 0), ("land-0.05", 0), ("land", 1)])
    m.poses([(0, "wave+proud"), ("jump-1.0", "wave+proud"), ("jump-0.75", "stand+sly"), ("jump-0.30", "crouch+focus"), ("jump-0.05", "crouch+focus"), ("jump+0.10", "stretch+happy"),
             ("jump+0.30", "tuck+joy"), ("jump+0.45", "tuck+joy"), ("jump+0.75", "star+scared", ARMS), ("land-0.14", "star+scared", ARMS), ("land+0.08", "land+scared"),
             ("land+0.42", "land+dizzy"), ("land+0.75", "stand+sly"), ("land+1.05", "shrug+proud"), ("end", "shrug+proud")])
    m.look([(0, "camera"), ("jump-0.5", (3.9, 0, 1.6)), ("jump+0.52", "camera"), ("land-0.3", (5.4, -1.6, .7)), ("land+0.2", "camera")])
    m.camera(offset=[(0, 1.75, -1.35, .30), ("jump-0.4", 1.35, -2.10, .10), ("jump+0.25", .75, -2.55, -.10), ("jump+0.75", 1.95, -1.75, -.25), ("land", 1.90, -1.80, .15), ("land+0.9", 1.45, -1.60, .32), ("end", 1.30, -1.45, .30)],
             lens=[(0, 24), ("jump", 21), ("far", 20), ("land", 22), ("end", 26)],
             aim=[(0, .55), ("jump", .35), ("far", .15), ("land", .35), ("land+0.9", .6)], bank=.22)
    m.impact("land", .5)
    m.capsule("mushroom 1", (0, 0, .1), (0, 0, .75), .62)
    m.capsule("mushroom 2", (3.9, 0, .1), (3.9, 0, .45), .72)
    m.box("ground", (-60, -60, -2), (60, 60, 0))
