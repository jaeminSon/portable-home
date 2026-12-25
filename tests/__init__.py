"""Run all: python3 -m unittest"""
import json
import re
import shutil
import subprocess
import tomllib
import unittest
from pathlib import Path

from home import score
from home.kit import Kit

HERE = Path(__file__).parent
ENGINE = HERE.parent / "page" / "engine.js"
GOAL = score.Goal()


def documented(command):
    """What the guides show after `python3 check.py`, or another command: a list of words for each time it is named."""
    pages = [HERE.parent / name for name in ("README.md", "AGENTS.md", ".claude/skills/house-calculator/SKILL.md", "docs/designs.md", "docs/lessons.md", "docs/pascal.md", "evidence/README.md")]
    found = {m[1].strip() for page in pages for m in re.finditer(rf"python3 {re.escape(command)}((?: [^\s`]+)*)", page.read_text(encoding="utf-8"))}
    return [text.rstrip(".,;:").split() for text in sorted(found)]


class Case(unittest.TestCase):
    def near(self, value, expected, share):
        """value lies within this share of what was expected."""
        self.assertAlmostEqual(value, expected, delta=abs(expected) * share)

    def alike(self, one, other, share=1e-9, where=""):
        """Two trees of dictionaries, lists, texts and numbers are the same, numbers within this share."""
        if isinstance(one, dict) and isinstance(other, dict):
            self.assertEqual(list(one), list(other), where)
            for key in one:
                self.alike(one[key], other[key], share, f"{where}.{key}")
        elif isinstance(one, (list, tuple)) and isinstance(other, (list, tuple)):
            self.assertEqual(len(one), len(other), where)
            for i, (a, b) in enumerate(zip(one, other)):
                self.alike(a, b, share, f"{where}[{i}]")
        elif isinstance(one, (int, float)) and isinstance(other, (int, float)) and not isinstance(one, bool) and not isinstance(other, bool):
            self.assertLessEqual(abs(one - other), share * max(1e-3, abs(one), abs(other)), where)
        else:
            self.assertEqual(one, other, where)

    def in_javascript(self, script, **given):
        """What a script of the page's engine returns. It finds what it needs in `given` and the engine in `E`."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        code = "const E = require(process.argv[1]), given = JSON.parse(require('fs').readFileSync(0, 'utf8')); console.log(JSON.stringify((() => {" + script + "})()));"
        run = subprocess.run([node, "-e", code, str(ENGINE)], input=json.dumps(given), capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        return json.loads(run.stdout)


def study(*changes, steps=None):
    """The frozen first kit, with changes such as "panel.wall=0.15". steps: its length in panels, seven in the file; the study kept 2.30 m between the posts whatever the length."""
    design = tomllib.loads((HERE / "study_kit.toml").read_text(encoding="utf-8"))
    score.change(design, changes)
    if steps:
        design["house"]["length"] = round(1.15 * steps, 2)
    return design


def study_kit(*changes, steps=None):
    return Kit(study(*changes, steps=steps))


# The line kit's sizes when its hand-worked cases were written. The design file may change; these cases may not.
AS_WRITTEN = ("house.length=8", "house.width=4.26", "house.wall=2.3", "house.clearance=0.4", "panel.wall=0.13", "panel.roof=0.19", "panel.floor=0.12", "panel.skin=0.0005", "panel.width=1",
              "panel.wall_core=PIR", "panel.roof_core=PIR", "panel.floor_core=PIR", "roof.fall=0.08", "roof.extra_board=0", "roof.held_by=posts", "roof.fixing=pins", "roof.rod_every_inland=2",
              "roof.rod_every_coast=1", "windows.count=5", "windows.width=0.8", "windows.height=1.35", "windows.sill=0.8", "door.width=0.85", "door.height=2", "frame.beam=100x100x3.2",
              "frame.post=50x50x2.3", "frame.end_rail=75x75x3.2", "frame.rod=M10 strong", "frame.spacing=2.667", "frame.end_posts=false", "end_walls.squared_by=rods", "end_walls.plates_inland=0",
              "end_walls.plates_coast=1", "anchors.inland.edge=short", "anchors.inland.middle=long", "anchors.inland.at_corners=1")


def as_written(*changes):
    d = line(*AS_WRITTEN)
    score.change(d, changes)
    return d


def line(*changes, design="line-kit"):
    """One of the designs with changes. Tests ask it for relations that hold for any numbers in its file, never for the numbers themselves."""
    d = score.load(design)
    score.change(d, changes)
    return d


def line_kit(*changes, design="line-kit"):
    return Kit(line(*changes, design=design))
