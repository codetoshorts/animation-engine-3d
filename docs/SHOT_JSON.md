# shot.json

Only `character`, `seconds` and `beats` are usually needed; the rest has a default (`char3d/config.py`, DEFAULT).

| Key | Meaning | Default |
|---|---|---|
| `format` | `horizontal` 1920x1080, `vertical` 1080x1920, `square` 1080x1080. `--format` wins | horizontal |
| `fps`, `seconds` | length of the shot | 30, 5 |
| `character` | the character sheet | character.json |
| `framing.<format>.lens` / `.distance` | multiplies the lens / the camera distance in that format. In vertical the same lens shows him smaller, so 1.2-1.6 | 1, 1 |
| `beats` | names for moments: seconds, or a word: `{"word": "jump", "nth": 1, "add": 0.75, "est": 1.5}` = 0.75 s after the first "jump" is said, or 1.5 s while there is no voice | {} |
| `render.draft` / `render.final` | `engine` eevee or cycles, `samples`, `scale` (0.5 = half size), `motion_blur`, `detail` (0 = light mesh) | eevee 12 at half size / cycles 128 full |
| `mouth.provider` | `char3d.lips`, a `.py` in the shot folder, or null (nobody talks: write the beats as seconds; `toon.py new X --silent` does both) | char3d.lips |
| `mouth.lead_frames`, `.offset`, `.amount` | the mouth opens this much before the sound; seconds added to the voice; how wide | 1.5, 0, 1 |
| `finish.module` | your own light and picture finish (docs/CONNECT_FINISH.md) | none |
| `finish.light` | change the default light: `sun` (direction), `sun_energy`, `sun_color`, `edge_energy`, `fill_energy` | |
| `finish.exposure`, `finish.glow` | stops; bloom strength (0 = off) | 0, 0 |
| `limits` | thresholds of `check`: `margin`, `head_min`, `head_max`, `turn_deg`, `move_m`, `near_hero`, `near_things`, `face_deg` | see char3d/check.py |
| `guard.max_swap_mb`, `guard.turn_seconds` | stop above this swap (null = never); length of a Blender turn | 9000, 150 |
| `seed` | blinks and anything random in world.py | 4 |
