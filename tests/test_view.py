"""The page of view.py: it stands alone, opens with the changes asked for, and everything its scripts look for is there. tests/test_engine.py checks what it calculates, tests/test_shape.py what it draws."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

import view
from home import picture, score as S
from tests import GOAL, Case


class Page(Case):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.file = Path(folder.name) / "page.html"
        with contextlib.redirect_stdout(io.StringIO()):
            cls.code = view.main(["open-kit", "--set", "panel.wall=0.15", "windows.count=4", "--no-open", "--out", str(cls.file)])
        cls.html = cls.file.read_text(encoding="utf-8")
        cls.data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', cls.html, re.S)[1])

    def test_it_stands_alone(self):
        self.assertEqual(self.code, 0)
        frame = re.sub(r'<script type="application/json".*?</script>', "", self.html, flags=re.S)
        self.assertEqual(re.findall(r'(?:src|href)="(?!#)[^"]*"|@import|url\(|fetch\(', frame), [])

    def test_it_holds_every_house_and_target(self):
        self.assertEqual([t["id"] for t in self.data["targets"]], [t.id for t in GOAL.targets])
        self.assertEqual(sorted(self.data["order"]), sorted(S.names()))
        self.assertEqual(set(self.data["designs"]), set(S.names()))
        self.assertEqual(self.data["order"][0], "line-kit")

    def test_it_opens_with_the_changes(self):
        self.assertEqual(self.data["start"], {"design": "open-kit", "choices": {"panel.wall": .15, "windows.count": 4}})

    def test_the_scripts_find_what_they_look_for(self):
        """Every id that a script asks for stands in the page's frame."""
        read = lambda name: (view.PAGE / name).read_text(encoding="utf-8")
        there = set(re.findall(r'id="([\w-]+)"', read("index.html")))
        asked = {a or b for name in ("app.js", "scene.js", "ui.js") for a, b in re.findall(r"getElementById\('([\w-]+)'\)|\$\('#?([\w-]+)'\)", read(name))}
        self.assertGreater(len(asked), 10)
        self.assertLessEqual(asked, there)

    def test_a_slip_of_the_pen(self):
        for words in (["line-kit", "--set", "panel.wal=0.15"], ["line-kit", "--set", "panel.wall=9"], ["no-such-house"]):
            with self.subTest(words=words), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(view.main([*words, "--no-open", "--out", str(self.file.with_name("no.html"))]), 2)
        self.assertFalse(self.file.with_name("no.html").exists())


class Picture(Case):
    def test_it_is_fresh(self):
        now = picture.scores(GOAL, {n: S.score(S.load(n), GOAL) for n in S.names()})
        self.assertEqual((S.ROOT / "docs" / "scores.svg").read_text(), now, "python3 check.py --accept writes it")


if __name__ == "__main__":
    unittest.main()
