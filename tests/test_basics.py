"""Quick tests of the parts that do not need Blender, credits or internet.

    python3 -m unittest discover tests            (from the animation-engine-3d folder)

Blender is a small fake script here and "what else is running" is a fake ps, so your own programs do not matter. macOS / Linux."""
import json
import os
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv", "bin", "python")
PY = VENV if os.path.exists(VENV) else sys.executable


@unittest.skipIf(os.name == "nt", "uses small shell scripts")
class Basics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.bin = os.path.join(self.d, "bin")
        os.mkdir(self.bin)
        self.lock = os.path.join(self.d, "cache", "render.lock")
        self.calls = os.path.join(self.d, "calls.txt")
        self.others("")
        self.blender = self.script("fake_blender", f'[ -d "{self.lock}" ] && echo locked >> "{self.calls}" || echo FREE >> "{self.calls}"\n'
                                   'echo "Blender 5.3.0"\necho "AE_GPU=METAL:Test"\n', self.d)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("AE_") and k != "ELEVENLABS_API_KEY"}
        self.env.update(PATH=self.bin + os.pathsep + os.environ["PATH"], AE_CACHE=os.path.join(self.d, "cache"), AE_LOCK=self.lock, AE_LOCK_PAUSE="0.01",
                        AE_WAIT_SECONDS="1", BLENDER=self.blender, PYTHONDONTWRITEBYTECODE="1")

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, name, body, folder=None):
        p = os.path.join(folder or self.bin, name)
        with open(p, "w") as f:
            f.write("#!/bin/sh\n" + body)
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p

    def others(self, name, args=""):
        """what ps says that is running"""
        self.script("ps", f'case "$*" in *args=*) echo "{name} {args}";; *) echo "4242 {name}";; esac\n' if name else "exit 0\n")

    def run_(self, *a, ok=None):
        r = subprocess.run([PY, *a], cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=60)
        out = r.stdout + r.stderr
        self.assertNotIn("Traceback", out)
        if ok is not None:
            self.assertEqual(r.returncode == 0, ok, out)
        return out

    def new(self, *a):
        p = os.path.join(self.d, "shot" + "".join(a))
        self.run_("toon.py", "new", p, *a, ok=True)
        return p

    # -------------------------------------------------------- the queue
    def test_open_blender_warns_and_gives_up(self):
        self.others("Blender")
        t = time.time()
        out = self.run_("engine/run_locked.py", os.path.join(self.d, "log"), "--", "true", ok=False)
        self.assertIn("WAITING: Blender is open", out)
        self.assertIn("STOPPED after waiting", out)
        self.assertLess(time.time() - t, 10)
        self.assertFalse(os.path.exists(self.lock))

    def test_another_render_and_forgotten_lock(self):
        self.others("Blender", "-b --factory-startup")
        self.assertIn("another Blender is rendering", self.run_("engine/run_locked.py", os.path.join(self.d, "log"), "--", "true", ok=False))
        self.others("")
        os.makedirs(self.lock)
        self.assertIn("delete the empty folder", self.run_("engine/run_locked.py", os.path.join(self.d, "log"), "--", "true", ok=False))
        self.assertTrue(os.path.exists(self.lock))          # it says so, it does not take it from somebody else

    def test_goes_on_when_the_other_one_ends(self):
        self.others("Blender")
        self.env["AE_WAIT_SECONDS"] = "20"
        p = subprocess.Popen([PY, "engine/run_locked.py", os.path.join(self.d, "log"), "--", "true"], cwd=ROOT, env=self.env, stdout=subprocess.PIPE, text=True)
        self.assertIn("WAITING", p.stdout.readline())
        self.others("")
        self.assertEqual(p.wait(15), 0)
        p.stdout.close()

    def test_cut_off_job_frees_the_lock(self):
        p = subprocess.Popen([PY, "engine/run_locked.py", os.path.join(self.d, "log"), "--", "sleep", "30"], cwd=ROOT, env=self.env, stderr=subprocess.DEVNULL)
        t = time.time()
        while not os.path.exists(os.path.join(self.d, "log")) and time.time() - t < 10:
            time.sleep(.05)
        p.send_signal(signal.SIGTERM)
        p.wait(10)
        self.assertFalse(os.path.exists(self.lock))

    # -------------------------------------------------------- doctor
    def test_doctor_asks_blender_inside_the_queue(self):
        self.assertIn("METAL:Test", self.run_("doctor.py", "--no-render"))
        with open(self.calls) as f:
            self.assertEqual(f.read().split(), ["locked"])

    def test_doctor_with_blender_open(self):
        self.others("Blender")
        out = self.run_("doctor.py", ok=False)
        self.assertIn("Blender is busy", out)
        self.assertNotIn("3D test picture", out)
        self.assertFalse(os.path.exists(self.calls))

    # -------------------------------------------------------- silent
    def test_silent_shot(self):
        p = self.new("--silent")
        with open(os.path.join(p, "shot.json")) as f:
            c = json.load(f)
        self.assertIsNone(c["mouth"]["provider"])
        self.assertTrue(all(isinstance(b, (int, float)) for b in c["beats"].values()))
        for n in ("script.txt", "timings.json", "STORY_SILENT.md"):
            self.assertFalse(os.path.exists(os.path.join(p, n)), n)
        with open(os.path.join(p, "STORY.md")) as f:
            self.assertIn("never talks", f.read())
        for fmt in ("horizontal", "vertical"):
            out = self.run_("toon.py", "check", p, "--format", fmt, ok=True)
            self.assertNotIn("estimated", out)
        self.assertIn("nobody talks", self.run_("scripts/captions.py", p, ok=False))
        self.assertIn("sound.json is missing", self.run_("scripts/mix.py", p, ok=False))

    def test_talking_shot_is_the_same_as_before(self):
        p = self.new()
        self.assertTrue(os.path.exists(os.path.join(p, "timings.json")))
        self.assertFalse(os.path.exists(os.path.join(p, "STORY_SILENT.md")))
        self.run_("toon.py", "check", p, ok=True)

    def test_new_script_with_the_old_times(self):
        p = self.new()
        with open(os.path.join(p, "script.txt"), "w") as f:
            f.write("1 | Nobody pushes me.\n")
        with open(os.path.join(p, "shot.json")) as f:
            c = json.load(f)
        c["beats"]["jump"]["word"] = "pushes"
        with open(os.path.join(p, "shot.json"), "w") as f:
            json.dump(c, f)
        out = self.run_("toon.py", "check", p, ok=True)
        self.assertIn("other words than script.txt", out)
        self.assertIn("still estimated", out)

    def test_broken_json(self):
        p = self.new()
        for n in ("shot.json", "character.json"):
            with open(os.path.join(p, n)) as f:
                good = f.read()
            with open(os.path.join(p, n), "w") as f:
                f.write('{"seconds": 3,}')
            self.assertIn("is not valid JSON", self.run_("toon.py", "check", p, ok=False))
            with open(os.path.join(p, n), "w") as f:
                f.write(good)

    # -------------------------------------------------------- captions
    def captions(self, p, *a):
        self.run_("scripts/captions.py", p, *a, ok=True)
        with open(os.path.join(p, "captions.json")) as f:
            return json.load(f)

    def test_captions_3d(self):
        p = self.new()
        C = self.captions(p)
        self.assertEqual(" ".join(c["text"] for c in C), "Watch me jump. Too far! Perfect.")
        self.assertTrue(all(0 <= c["f0"] < c["f1"] <= 150 for c in C), C)
        self.assertTrue(all(a["f1"] == b["f0"] for a, b in zip(C, C[1:])))
        with open(os.path.join(p, "captions.srt")) as f:
            self.assertEqual(len(re.findall(r"^\d\d:\d\d:\d\d,\d{3} --> ", f.read(), re.M)), len(C))

    def test_captions_shorter_picture(self):
        p = self.new()
        j = os.path.join(p, "shot.json")
        with open(j) as f:
            c = json.load(f)
        c["seconds"] = 2.0
        with open(j, "w") as f:
            json.dump(c, f)
        self.assertLessEqual(max(q["f1"] for q in self.captions(p)), 60)

    def test_captions_flat_cards(self):
        import shutil
        p = os.path.join(self.d, "chairlift")
        shutil.copytree(os.path.join(ROOT, "examples", "chairlift"), p, ignore=shutil.ignore_patterns("cards"))
        self.assertTrue(self.captions(p))

    # -------------------------------------------------------- no audio: one short sentence
    def test_missing_audio(self):
        p = self.new()
        for a in (["scripts/place_lines.py", p, "--at", "0.3,2.1,3.6"], ["scripts/check_words.py", p], ["scripts/voice_local.py", p, os.path.join(self.d, "no.m4a")]):
            out = self.run_(*a, ok=False)
            self.assertIn("is missing", out, a)
            self.assertLessEqual(len(out.strip().splitlines()), 2, out)

    def test_no_numpy(self):
        p = self.new()
        fake = os.path.join(self.d, "fake")
        os.mkdir(fake)
        with open(os.path.join(fake, "numpy.py"), "w") as f:
            f.write("raise ImportError")
        self.env["PYTHONPATH"] = fake
        for a in (["scripts/mix.py", p], ["scripts/place_lines.py", p, "--at", "0,1,2"], ["scripts/voice_local.py", p, "x.m4a"], ["toon.py", "check", p]):
            self.assertIn("run install.sh", self.run_(*a, ok=False), a)

    def test_whisper_gets_numbers(self):
        """a new PyAV broke faster-whisper's own file reading: the scripts must hand over the sound already read"""
        fake = os.path.join(self.d, "ffmpeg")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\nprintf '\\000\\100\\000\\300'\n")
        os.chmod(fake, 0o755)
        self.env["FFMPEG"] = fake
        code = "import sys; sys.path.insert(0, sys.argv[1]); from _common import whisper_audio as w; a = w('x.wav'); print(a.dtype, a.tolist())"
        py = os.path.join(ROOT, ".venv", "bin", "python")                # the one install.sh made has numpy
        out = subprocess.run([py if os.path.exists(py) else sys.executable, "-c", code, os.path.join(ROOT, "scripts")], env=self.env, capture_output=True, text=True).stdout
        self.assertEqual(out.strip(), "float32 [0.5, -0.5]")
        for n in ("voice_local.py", "check_words.py"):
            with open(os.path.join(ROOT, "scripts", n), encoding="utf-8") as f:
                self.assertIn(".transcribe(whisper_audio(wav)", f.read(), n)

    # -------------------------------------------------------- what the prompts promise
    def test_prompts(self):
        def t(n):
            with open(os.path.join(ROOT, "prompts", n), encoding="utf-8") as f:
                return re.sub(r"\s+", " ", f.read()).lower()
        for n, W in {"1_story.md": ("write a short 3d animation", "hook in the first second.", "a joke every 4-5 seconds.", "the end links to the start.", "only claim what's a fact.", "nobody talks."),
                     "4_camera.md": ("pick the hardest shot of the story. write its camera brief before the code: start, follow, on each beat.",),
                     "8_review_measure.md": ("one frame every half second, in one sheet.", "where does the picture stop moving on?")}.items():
            for w in W:
                self.assertIn(w, t(n), n)

    def test_one_page_has_every_prompt(self):
        """PROMPTS.md and prompts/ must say exactly the same"""
        def boxes(*p):
            with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
                return re.findall(r"```text\n(.*?)\n```", f.read(), re.S)
        page = boxes("PROMPTS.md")
        steps = [b for n in sorted(os.listdir(os.path.join(ROOT, "prompts"))) if n[0].isdigit() for b in boxes("prompts", n)]
        self.assertEqual(page, steps)
        self.assertIn("install.sh", boxes("README.md")[0])  # installing lives in the README only

    def test_only_one_gap_to_fill(self):
        hit = []
        for r, D, F in os.walk(ROOT):
            D[:] = [d for d in D if d not in (".venv", ".cache", ".git", "tests")]
            for n in F:
                if n.endswith((".md", ".py", ".sh", ".json")):
                    with open(os.path.join(r, n), encoding="utf-8") as f:
                        hit += [n] * f.read().count("<REPO" + "_URL>")
        self.assertIn(hit, ([], ["README.md"]))


if __name__ == "__main__":
    unittest.main()
