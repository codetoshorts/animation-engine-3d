# character.json

| Key | Meaning |
|---|---|
| `name`, `height_m` | height in metres from the floor to the top of the head |
| `colors` | `skin suit belly hands shoes sole nose lips mouth tongue teeth iris pupil brows extra` (`belly: null` = no belly patch; `extra` colours the things on the head) |
| `backdrop` | background of the character sheet |
| `head.size` | half width, depth, height (1.06, .97, .95 = almost a ball; .95, .9, 1.15 = tall) |
| `head.cheeks` | 0 = plain ball, 1 = soft, 1.5 = chubby |
| `eyes.size / spacing / height` | |
| `mouth.height` | -.45; higher = closer to the nose |
| `nose` | size, 0 = none |
| `body.width` | .8 thin ... 1.35 big belly |
| `arms`, `legs` | thickness |
| `extras` | any of `sprout antennae ears_round ears_long cap scarf`; the loose ones swing by themselves. The cap does not leave room for round ears; a tall head (over 1.1) covers part of the scarf, and the scarf part of a big mouth |

Poses (`char3d/poses.py`): bodies `stand wave crouch stretch tuck dive star land cheer shy shrug point think`; faces `neutral happy proud
shout scared joy focus sly offended dizzy`. Combine: `"wave+proud"`. Change a detail: `("jump", "star+scared", {"head": (0, 8, 0)})`.
A new pose is one line of data in that file.

How he is built: the head mesh starts at the lips, so every mouth shape has the same points and shapes can be blended (head, lip, teeth and
tongue together). Arms and legs are curves with hooks: `apply()` works out where every joint goes, there is no Blender armature.
Hands: five ready-made shapes that swap. Something of your own: `w.build.ball(..., parent=w.hero.head)` in world.py; `w.hero.face(x, z)`
gives a point on the face.
