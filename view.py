#!/usr/bin/env python3
"""Make the page: a house in 3D, sliders for every choice, and what they do to the price, the specification and the strength.

  python3 view.py                               write view.html and open it in the browser
  python3 view.py open-kit                      the same, starting from this house
  python3 view.py line-kit --set panel.wall=0.15 windows.count=4
                                                the same, with these changes made
  python3 view.py --no-open                     only write it
  python3 view.py --out docs/index.html         write it somewhere else, for example for GitHub Pages

The page is one file that needs no network. It works everything out itself: home/translate.py writes the formulas of home/*.py into page/engine.js.
"""
import argparse
import json
import re
import sys
import webbrowser
from datetime import date
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"view.py needs Python 3.11 or newer; this is {sys.version.split()[0]}")

from home import best, score as S, settings, translate
from home.kit import Kit
from prove import kept

PAGE = S.ROOT / "page"


def pretty(text):
    return re.sub(r"\bm([23])(?!\d)", lambda m: "m" + {"2": "²", "3": "³"}[m[1]], text)


def order(goal):
    """The houses by what they cost for each square metre: first those that stand every storm, then the others, the recorded ones last."""
    world, places = goal.world(), {}
    for name in S.names():
        design = S.load(name)
        kit = Kit(design) if design["kind"] == "kit" else None
        places[name] = (kit is None, bool(best.short_of(kit, world, ["inland"])), best.figures(kit, world)["price"]) if kit else (True, True, 0)
    return ["line-kit", *sorted((n for n in places if n != "line-kit"), key=places.get)]


def data(goal, start="line-kit", changes=()):
    """Everything the page holds besides the formulas: the designs, the targets, the assumptions, and the last proofs that still fit the designs."""
    house = S.load(start)
    S.change(house, changes)                            # a wrong name or an impossible size is found here, not in the page
    if house["kind"] == "kit":
        Kit(house)
    names, proofs = order(goal), {}
    for name in names:
        proof = kept(name)
        if proof:
            proofs[name] = {site: {"nodes": proof[site]["nodes"], "table": proof[site]["table"]} for site in ("inland", "coast")}
    words = lambda t: {k: pretty(getattr(t, k)) for k in ("name", "unit", "why", "hint")}
    return {"made": f"{date.today():%d %B %Y}".lstrip("0"), "start": {"design": start, "choices": dict(S.setting(c) for c in changes)}, "order": names, "designs": {n: {**S.load(n), "about": pretty(S.load(n)["about"])} for n in names},
            "world": goal.world(), "categories": goal.categories, "site": goal.site, "proofs": proofs,
            "targets": [{"id": t.id, "category": t.category, "rule": t.rule, "value": t.value, "level": t.level, "proof": t.proof, "source": t.source, **words(t)} for t in goal.targets]}


def page(contents):
    """page/index.html with its style, its scripts and the data written into it."""
    translate.write()                                   # so that the page counts as home/*.py counts now
    read = lambda name: (PAGE / name).read_text(encoding="utf-8")
    html = re.sub(r'<link rel="stylesheet" href="(.+?)">', lambda m: f"<style>\n{read(m[1])}</style>", read("index.html"))
    html = re.sub(r'<script src="(.+?)"></script>', lambda m: f"<script>\n{read(m[1])}</script>", html)
    held = json.dumps(contents, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return html.replace('<script type="application/json" id="data"></script>', f'<script type="application/json" id="data">{held}</script>')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("design", nargs="?", default="line-kit")
    p.add_argument("--set", nargs="+", metavar="NAME=VALUE", default=[])
    p.add_argument("--out", metavar="FILE", default=str(S.ROOT / "view.html"))
    p.add_argument("--no-open", action="store_true")
    a = p.parse_args(argv)
    try:
        contents = data(S.Goal(), a.design, a.set)
    except (ValueError, KeyError) as e:
        print(f"view.py: {'missing setting ' if isinstance(e, KeyError) else ''}{e}", file=sys.stderr)
        return 2
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(contents), encoding="utf-8")
    print(f"{out} ({out.stat().st_size / 1024:.0f} KB)")
    if not a.no_open:
        webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
