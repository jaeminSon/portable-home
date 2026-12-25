"""The owner's files and the designs are complete and make sense."""
import re
import unittest

from home import cost, report, score as S
from home.kit import Kit
from home.reading import RANK
from tests import GOAL, line, study


class Targets(unittest.TestCase):
    def test_well_formed(self):
        categories = [c["id"] for c in GOAL.categories]
        for t in GOAL.targets:
            with self.subTest(target=t.id):
                self.assertIn(t.category, categories)
                self.assertIn(t.rule, (">=", "<=", "is"))
                self.assertEqual(t.rule == "is", isinstance(t.value, bool))
                self.assertIn(t.level, ("must", "aim"))
                self.assertIn(t.proof, set(RANK) - {"claimed"})
                self.assertTrue(all((t.name, t.why, t.source, t.hint)))
        for c in categories:
            self.assertGreaterEqual(sum(t.category == c for t in GOAL.targets), 3, c)

    def test_site_checks(self):
        for s in GOAL.site:
            self.assertTrue(s["name"] and s["ask"].endswith(("?", ".")) and s["source"])


class DesignFiles(unittest.TestCase):
    def test_every_target_is_answered(self):
        for name in S.names():
            result = S.score(S.load(name), GOAL)
            with self.subTest(design=name):
                self.assertEqual(list(result), [t.id for t in GOAL.targets])
                self.assertEqual([i for i, (_, r) in result.items() if r.note == "nobody has looked yet" and i not in ("airtight", "rain", "rebuilds")], [])

    def test_no_setting_without_effect(self):
        """A kit may only have settings that the frozen kit has too, so that a slip of the pen does not go unnoticed."""
        def paths(table, where=""):
            for key, value in table.items():
                yield from paths(value, f"{where}{key}.") if isinstance(value, dict) else [where + key]
        known = set(paths(study()))
        for name in S.names():
            design = S.load(name)
            if design["kind"] == "kit":
                self.assertEqual({p for p in paths(design) if not p.startswith("reading.")} - known, set(), name)


class Papers(unittest.TestCase):
    def test_links_lead_somewhere(self):
        for page in [*S.ROOT.glob("*.md"), *S.ROOT.glob("docs/*.md"), *S.ROOT.glob("evidence/*.md")]:
            for link, place in re.findall(r"\]\(([^)#\s]*)(?:#([^)\s]+))?\)", page.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    there = page.parent / link if link else page
                    self.assertTrue(there.exists(), f"{page.name}: {link}")
                    if place:
                        self.assertIn(place, [report.anchor(title) for title in re.findall(r"^#+ (.+)$", there.read_text(encoding="utf-8"), re.M)], f"{page.name}: {link}#{place}")

    def test_the_map_is_true(self):
        """Every file that AGENTS.md names in its table is there, and every module is in the table."""
        table = (S.ROOT / "AGENTS.md").read_text(encoding="utf-8").split("## Where things are")[1].split("\n## ")[0]
        folder, named = "", set()
        for row in table.splitlines():
            for name in re.findall(r"`([^`]+)`", row.split("|")[1] if row.startswith("| `") else ""):
                folder = name.rsplit("/", 1)[0] + "/" if "/" in name else folder
                found = [p for p in (S.ROOT / name, S.ROOT / folder / name) if p.exists()]
                self.assertTrue(found, name)
                named.add(found[0].resolve())
        self.assertLessEqual({p for p in (S.ROOT / "home").glob("*.py") if p.name not in ("__init__.py", "reading.py", "catalog.py", "joints.py", "numbers.py")}, named)

    def test_the_readme_knows_the_house(self):
        kit = Kit(line())
        won = sum(cost.standing(kit, GOAL.world()).values())
        self.assertIn(f"{kit.inside:.1f} m² inside for {won / 1e6:.1f} million won", (S.ROOT / "README.md").read_text(encoding="utf-8"))

    def test_count_of_targets(self):
        for page in ("README.md", "AGENTS.md"):
            for count in re.findall(r"(\d+) targets", (S.ROOT / page).read_text()):
                self.assertEqual(int(count), len(GOAL.targets), page)
