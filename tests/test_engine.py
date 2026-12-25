"""page/engine.js, which the page counts with, says what home/*.py says: on the designs, on houses thrown together by dice, in searches and in one storm of finite elements."""
import random
import unittest

from home import answers, best, cost, proof, settings, shape, spec, translate
from home.kit import Kit
from home.whole import House
from tests import ENGINE, GOAL, Case, line

WORLD = GOAL.world()
KITS = ("line-kit", "open-kit", "wool-floor-kit", "warm-kit", "brick-kit")


def thrown(dice, design):
    """A design with a third of its settings turned at random."""
    out = settings.copied(design)
    for s in settings.SETTINGS:
        if dice.random() < .35:
            if s["kind"] == "range":
                value = dice.randint(s["low"], s["high"]) if s["step"] == 1 else round(dice.uniform(s["low"], s["high"]), 4)
            else:
                value = dice.choice(s["options"])[0] if s["kind"] == "options" else f"#{dice.randrange(1 << 24):06x}"
            settings.put(out, s["path"], value)
    return out


def everything(design):
    try:
        kit = Kit(design)
    except ValueError as e:
        return {"refused": str(e)}
    got = spec.calculate(kit, WORLD)
    return {"readings": {name: [r.value, r.proof, r.note, r.detail] for name, r in got.items()}, "shown": [spec.show(r.value) for r in got.values()], "specification": spec.specification(kit, WORLD, got),
            "hand": [proof.by_hand(kit, WORLD, site) for site in ("inland", "coast")], "parts": [[p.name, p.count, p.kg, p.materials, p.fitted] for p in kit.parts()], "layout": kit.layout(),
            "price": cost.standing(kit, WORLD), "heaps": cost.heaps(kit, WORLD), "coast": cost.coast_set(kit, WORLD), "misses": best.short_of(kit, WORLD), "figures": best.figures(kit, WORLD)}


EVERYTHING = """
    const everything = design => {
        let kit;
        try { kit = new E.kit.Kit(design); } catch (e) { return {refused: e.message}; }
        const W = given.world, got = E.spec.calculate(kit, W), all = Object.entries(got);
        return {readings: Object.fromEntries(all.map(([name, r]) => [name, [r.value, r.proof, r.note, r.detail]])), shown: all.map(([, r]) => E.spec.show(r.value)), specification: E.spec.specification(kit, W, got),
            hand: ['inland', 'coast'].map(site => E.proof.by_hand(kit, W, site)), parts: kit.parts().map(p => [p.name, p.count, p.kg, p.materials, p.fitted]), layout: kit.layout(),
            price: E.cost.standing(kit, W), heaps: E.cost.heaps(kit, W), coast: E.cost.coast_set(kit, W), misses: E.best.short_of(kit, W), figures: E.best.figures(kit, W)};
    };
"""


class Fresh(Case):
    def test_it_was_written_from_these_formulas(self):
        self.assertTrue(ENGINE.read_text(encoding="utf-8") == translate.engine(), "outdated: python3 -m home.translate")

    def test_it_refuses_python_it_does_not_know(self):
        module = translate.Module("reading", translate.signatures())
        for text in ("print(a)", "a @ b", "{*a}", "a if (b := c) else d", "f(kit.anchor_count)"):
            with self.subTest(python=text), self.assertRaises(SyntaxError):
                module.value(translate.ast.parse(text, mode="eval").body)


class SameNumbers(Case):
    def test_houses(self):
        """Every design, and forty houses thrown together. Some cannot be built: then both say so in the same words."""
        dice = random.Random(8)
        designs = [d for name in KITS for d in (line(design=name), *(thrown(dice, line(design=name)) for _ in range(8 if name != "brick-kit" else 0)))]
        mine = [everything(d) for d in designs]
        theirs = self.in_javascript(EVERYTHING + "return given.designs.map(everything);", designs=designs, world=WORLD)
        self.assertGreater(sum("refused" not in m for m in mine), 15)
        for i, (one, other) in enumerate(zip(mine, theirs)):
            self.alike(one, other, where=f"house {i}")

    def test_answers_and_pictures(self):
        for name in KITS:
            design = line(design=name)
            kit = Kit(design)
            theirs = self.in_javascript("""const kit = new E.kit.Kit(given.design), W = given.world;
                return {answers: E.answers.answers(kit, W, E.spec.calculate(kit, W)), parts: E.shape.parts(given.design, W), stages: E.shape.stages(given.design, W), views: E.shape.views(given.design, W)};""", design=design, world=WORLD)
            mine = {"answers": answers.answers(kit, WORLD, spec.calculate(kit, WORLD)), "parts": shape.parts(design, WORLD), "stages": shape.stages(design, WORLD), "views": shape.views(design, WORLD)}
            for part in mine:
                self.alike(mine[part], theirs[part], where=f"{name} {part}")

    def test_changes_and_searches(self):
        turned = {"panel.wall": .16, "house.length": 9, "windows.count": 4}
        theirs = self.in_javascript("""const W = given.world, found = E.best.search(given.design, 'price', W, [], ['inland']);
            return {changed: E.settings.changed(given.design, given.turned), found: found, choices: E.best.found_choices(given.design, found.design), ladder: E.best.ladder(given.design, W)};""", design=line(), turned=turned, world=WORLD)
        found = best.search(line(), "price", WORLD, sites=["inland"])
        self.alike({"changed": settings.changed(line(), turned), "found": found, "choices": best.found_choices(line(), found["design"]), "ladder": best.ladder(line(), WORLD)}, theirs)

    def test_a_storm_in_finite_elements(self):
        """A house of 4 m, so that it takes a moment only. Both solve 700 points with joints that open; the last digits of such a search may differ."""
        design = line("house.length=4", "windows.count=2")
        house = House(Kit(design), WORLD, "inland")
        case = next(c for c in house.cases() if c["name"] == "storm")
        got = house.solve(case)
        theirs = self.in_javascript("""const house = new E.whole.House(new E.kit.Kit(given.design), given.world, 'inland'), got = house.solve(house.cases().find(c => c.name === 'storm'));
            return {nodes: house.f.nodes.length, springs: house.f.springs.length, shares: got.shares, sideways: got.sideways, roof: got.roof};""", design=design, world=WORLD)
        self.alike({"nodes": len(house.f.nodes), "springs": len(house.f.springs), "shares": got["shares"], "sideways": got["sideways"], "roof": got["roof"]}, theirs, share=1e-4)


if __name__ == "__main__":
    unittest.main()
