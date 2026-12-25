# Prompt 1 — Fact check and story (stop at the storyboard)

Choose first who tells it: **SILENT** (nobody talks, the pictures carry it) or **TALKING** (the hero tells it himself). Paste the common part
and one of the two endings.

```
/animation-engine-3d
Write a short 3D animation, <HORIZONTAL or VERTICAL>, about <SECONDS> seconds.
Hero: <WHO>. He is <ONE TRAIT, for example: very proud>. What happens: <ONE ACTION>.
Fact behind it: <ONE FACT, or "none, it is pure fiction">.

BEFORE WRITING, check the fact. Tell me where you read it (at least one source I can open), what it proves and what it does NOT prove.
If you cannot check it, say so and stop. Claim only what the fact supports: if a joke needs more than that, change the joke, not the fact.

THEN write the story with these rules:
- Hook in the first second: the first frame is already strange or already moving. No introduction.
- A joke or a surprise every four or five seconds. Mark each one in the table with its second.
- The ending links back to the beginning: something small from the first seconds returns and now means something else.
- It must be understandable without sound.
Show me a table with one row per moment: seconds, what we SEE him do, his face, where the camera is, the joke (if there is one).
```

SILENT ending:
```
Nobody talks: no lines, no narrator, and his mouth never moves as if he were speaking. His face and his body tell everything.
Add a column with what we HEAR in each row (a hit, a creak, the crowd, music). Every sound comes from something we can see.
Do not hang anything on a word: the moments are seconds of the action. Stop at the storyboard and wait for my yes.
```

TALKING ending:
```
He tells it himself, in first person, while it happens to him. The joke: what he says is not what we SEE.
Add a column with the line he says, under eight words. Stop at the storyboard and wait for my yes.
```

Good signs: you can draw every row; something changes in every row; no gap between jokes is longer than five seconds; you can point at the
thing that comes back at the end. The seven-part structure for longer stories is in `GUIDE.md`, step 1.
Output: `STORY.md` (with the fact and its source) and, only if he talks, `script.txt` (`1 | line`).
Start the folder with `toon.py new my_shot --silent` or `toon.py new my_shot`.
