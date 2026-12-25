import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import check
from home import score as S
from tests import documented


def run(*words):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = check.main(list(words))
    return code, out.getvalue(), err.getvalue()


class Asking(unittest.TestCase):
    def test_documented_commands_work(self):
        """All that the guides show and that only asks something."""
        shown = [words for words in documented("check.py") if not {"--accept", "--ratchet", "TARGET"} & set(words)]
        self.assertGreater(len(shown), 3)
        for words in shown:
            with self.subTest(words=words):
                code, out, err = run(*words)
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(out.strip())

    def test_why_for_every_target(self):
        for t in S.Goal().targets:
            code, out, _ = run("--why", t.id)
            self.assertEqual(code, 0)
            self.assertIn(t.why, out)

    def test_for_programs(self):
        got = json.loads(run("--json")[1])
        self.assertEqual(set(got), set(S.names()))
        self.assertIn("status", got["line-kit"]["price_m2"])

    def test_what_if_leaves_the_file_alone(self):
        before = (S.ROOT / "designs/line-kit.toml").read_bytes()
        out = run("line-kit", "--set", "panel.wall=0.15")[1]
        self.assertIn("->", out)
        self.assertEqual((S.ROOT / "designs/line-kit.toml").read_bytes(), before)

    def test_mistakes_are_explained(self):
        for words in (["nowhere"], ["--why", "beauty"], ["--set", "panel.wall=0.15"], ["line-kit", "--set", "house.floors=2"], ["line-kit", "--set", "panel.wall=9"], ["line-kit", "--ratchet"]):
            with self.subTest(words=words):
                code, _, err = run(*words)
                self.assertEqual(code, 2)
                self.assertTrue(err.startswith("check.py: "))


class Locking(unittest.TestCase):
    """The ratchet from outside, on a copy of the project with only the frozen kit in it."""

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "copy"
        shutil.copytree(S.ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests", "designs", "baseline.json", "SCORES.md"))
        (self.root / "designs").mkdir()
        shutil.copy(S.ROOT / "tests/study_kit.toml", self.root / "designs/kit.toml")
        self.check(0, "--accept")

    def check(self, code, *words):
        r = subprocess.run([sys.executable, "check.py", *words], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def edit(self, name, old, new):
        path = self.root / name
        text = path.read_text()
        self.assertEqual(text.count(old), 1, old)
        path.write_text(text.replace(old, new))

    def test_better_then_worse(self):
        self.assertIn("Nothing got worse", self.check(0, "--ratchet"))
        self.edit("designs/kit.toml", "length = 8.05 ", "length = 6.90 ")
        self.assertIn("better: kit, area_law", self.check(0, "--ratchet"))
        self.check(0, "--accept")
        shutil.copy(self.root / "baseline.json", self.root / "before.json")

        self.edit("designs/kit.toml", "length = 6.90 ", "length = 8.05 ")
        self.assertIn("worse: kit, area_law", self.check(1, "--ratchet"))
        self.assertIn("--because", self.check(2, "--accept"))
        self.check(0, "--accept", "--because", "Two people asked for more room.")
        self.assertIn("Two people asked for more room.", (self.root / "SCORES.md").read_text())
        self.check(0, "--ratchet")
        self.assertIn("accepted loss: kit, area_law", self.check(0, "--ratchet", "--against", "before.json"))

        shutil.copy(self.root / "baseline.json", self.root / "before.json")         # an old reason does not excuse a new loss
        self.edit("designs/kit.toml", "floor = 0.125", "floor = 0.060")
        self.assertIn("worse: kit, floor_load", self.check(1, "--ratchet", "--against", "before.json"))

    def test_only_the_owner_moves_the_goalposts(self):
        shutil.copy(self.root / "baseline.json", self.root / "before.json")
        self.edit("targets.toml", "value = 0.80", "value = 1.20")
        self.assertIn("only the owner may do this: target price_m2: value 0.8 became 1.2", self.check(1, "--ratchet"))
        self.assertIn("those are the owner's", self.check(2, "--accept"))
        self.check(0, "--accept", "--owner")
        self.check(0, "--ratchet")
        self.assertIn("price_m2", self.check(1, "--ratchet", "--against", "before.json"))       # a pull request still shows it

    def test_a_stricter_target_explains_its_own_loss(self):
        self.edit("assumptions.toml", "outside = -15 ", "outside = -25 ")
        self.assertIn("winter.outside", self.check(1, "--ratchet"))
        self.check(0, "--accept", "--owner")
        self.assertIn("The owner changed the yardstick: assumption winter.outside changed from -15 to -25", (self.root / "SCORES.md").read_text())
