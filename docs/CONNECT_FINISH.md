# Your own light and finish

Copy `char3d/finish.py` to the shot folder as `my_finish.py`, keep only what you change (replace `from . import build as B` with
`from char3d import build as B`) and set `"finish": {"module": "my_finish.py"}`.

| Function | When | For |
|---|---|---|
| `dress(w)` | after the set and the hero exist | better materials, textures, props, fog, something on the hero |
| `lights(w)` | once | the lights (a `lights(w)` in world.py wins) |
| `live(w, f)` | every frame, after `animate` | anything of the finish that moves; use `w.key(...)` |
| `look(w, prof)` | once, at the end | render engine, colour, glow. `prof` = the profile of shot.json |

A missing function uses the default one. If you replace `lights` and also want the light that follows him, create `w.edge` (two lights) and
`w.fill`, or write your own `live`.

Separate him from the background: an edge light behind him, brighter than his face, and a background of another colour or brightness.
`toon.py light SHOT` measures it: the edge should be at least 20 % brighter than the face.
Images as textures: keep them in the shot folder with their licence next to them, and load them with a path from `w.shot.path("textures/x.png")`.
