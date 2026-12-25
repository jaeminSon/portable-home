"""docs/scores.svg: one cell for each target and design, for the README. Written by check.py --accept, in the style of the page."""
from html import escape

from . import score as S

GOOD, BAD, GREY = "#0a8f1d", "#dc3c3d", "#5f5f5f"
CHECK = "M4.2 7.8l2.4 2.5 4.3-5.5"
LOOK = {S.MET: (GOOD, GOOD, "#fff", CHECK), S.PAPER: ("none", GOOD, GOOD, CHECK), S.MISSED: (BAD, BAD, "#fff", "M4.8 4.8l5.4 5.4M10.2 4.8l-5.4 5.4"),
        S.UNKNOWN: ("none", GREY, GREY, "M5.4 5.8a2.1 2.1 0 1 1 3.1 1.9c-.7.3-1 .7-1 1.3M7.5 11.1v.1")}


def cell(x, y, status, aim=False):
    fill, edge, ink, mark = LOOK[status]
    return (f'<g transform="translate({x:g} {y:g})"><rect x=".75" y=".75" width="13.5" height="13.5" rx="{6.75 if aim else 3.5}" fill="{fill}" stroke="{edge}" stroke-width="1.5"/>'
            f'<path d="{mark}" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g>')


def text(x, y, words, size=13, weight=400, colour="#191919"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{colour}">{escape(words)}</text>'


def scores(goal, results):
    """`results`: {design id: {target id: (status, reading)}}, as S.score gives them."""
    names = {n: S.load(n)["name"] for n in results}
    out, x, bottom = [], 132, 62 + 46 * len(results)
    for c in goal.categories:
        mine = [t for t in goal.targets if t.category == c["id"]]
        out.append(text(x, 34, c["title"], weight=600))
        for row, result in enumerate(results.values()):
            out += [cell(x + 17 * k, 50 + 46 * row, result[t.id][0], t.level == "aim") for k, t in enumerate(mine)]
        x += max(17 * len(mine) - 2, 6.9 * len(c["title"])) + 18
    said = []
    for row, (n, result) in enumerate(results.items()):
        met = sum(status == S.MET for status, _ in result.values())
        said.append(f"{names[n]}: {met} of {len(goal.targets)} met")
        out += [text(20, 58 + 46 * row, names[n], 14, 600), text(20, 75 + 46 * row, f"{met} of {len(goal.targets)} met", 12.5, 400, GREY)]
    at = 132
    for status, words in ((S.MET, "met"), (S.PAPER, "reached on paper only"), (S.MISSED, "missed"), (S.UNKNOWN, "nobody knows yet")):
        out += [cell(at, bottom, status), text(at + 21, bottom + 12, words, 12.5, 400, GREY)]
        at += 21 + 6.6 * len(words) + 18
    out.append(text(at, bottom + 12, "round: an aim, not a must", 12.5, 400, GREY))
    w, h = round(x + 2), bottom + 34
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"><title>{escape("; ".join(said))}</title>\n'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="#fff" stroke="#e7e7e7"/>\n' + "\n".join(out) + "\n</svg>\n")
