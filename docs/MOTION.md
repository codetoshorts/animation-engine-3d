# motion.py

`def motion(m):` with metres, Z up. Heading 0 = he faces +X, 90 = +Y. A time is seconds, `"beat"` or `"beat+0.2"`.

| Call | What for |
|---|---|
| `m.hero(path=, arcs=, heading=, lean=, tilt=, flip=, twist=, squash=, ground=, smooth=)` | path: `[(t, x, y, z)]` of his feet. arcs: `[(t0, t1, from, to, height, hang)]` jumps. flip: 1 = one somersault. ground: 1 on the floor, 0 in the air |
| `m.poses([(t, "body+face"[, changes])])` | reaches each pose with a small rebound; the head and hands arrive later |
| `m.look([(t, "camera" / "front" / (x, y, z))])` | eyes first, then the head |
| `m.camera(offset=, lens=, aim=, bank=, lag=, inertia=, shake=, up=, side=)` | one take; offset from his body centre |
| `m.orbit([(t, angle, radius, height)], fade=.6, centre=None)` | circle round him or round a point, blended in and out |
| `m.impact(t, strength)` | the camera jolts |
| `m.clock([(t, speed)])` | slow motion for the world; read it with `w.tau(f)` in world.py. His own path you slow down by giving it more time |
| `m.sphere / box / capsule / ring(name, ...)` | things the camera must not cross |

There is no walk cycle yet: he slides if you only move his path. Jumps, flights, falls, turns, gestures and rides do work.

`world.py`: `build(w)` once, `animate(w, f)` for every frame (optional), `lights(w)` (optional, replaces the lights).
`w.build` = shapes and materials (`char3d/build.py`), `w.hero`, `w.cam`, `w.motion`, `w.t("beat")`, `w.random` (seeded),
`w.key(object, f, loc, rot, scale)`. `animate` must be a pure function of `f`: frames are rendered in pieces and out of order.
