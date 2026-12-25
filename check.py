#!/usr/bin/env python3
"""Score the designs against targets.toml.

  python3 check.py                              all designs side by side
  python3 check.py line-kit                     one design
  python3 check.py line-kit --todo              what to work on, must-haves first, with ideas
  python3 check.py line-kit --why up_hours      what a number is made of, and why the target is what it is
  python3 check.py line-kit --set panel.wall=0.15 windows.count=4
                                                try changes without touching a file
  python3 check.py --site                       what to check at every site
  python3 check.py --json                       everything, for programs
  python3 check.py --ratchet                    fail if a score fell or the yardstick changed since baseline.json
  python3 check.py --accept [--because WHY]     lock the scores in: baseline.json, SCORES.md and docs/scores.svg
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"check.py needs Python 3.11 or newer; this is {sys.version.split()[0]}")

from home import picture, score as S

BASELINE, SCORES, PICTURE = S.ROOT / "baseline.json", S.ROOT / "SCORES.md", S.ROOT / "docs" / "scores.svg"
STATUSES = (S.MET, S.PAPER, S.MISSED, S.UNKNOWN)


def aim(target):
    return f"{target.rule} {S.show(target.value)} {target.unit}".rstrip()


def totals(result, targets):
    count, must = Counter(s for s, _ in result.values()), [t.id for t in targets if t.level == "must"]
    return (f"{count[S.MET]} met, {count[S.PAPER]} on paper, {count[S.MISSED]} missed, {count[S.UNKNOWN]} unknown, of {len(result)}. "
            f"Must-haves met: {sum(result[i][0] == S.MET for i in must)} of {len(must)}")


def table(goal, scores):
    wide, name, goals = max(18, *(len(n) + 2 for n in scores)), max(len(t.name) for t in goal.targets) + 2, max(len(aim(t)) for t in goal.targets) + 1
    lines = [f"{'':17}{'':{name}}{'target':{goals}}" + "".join(f"{n:>{wide}}" for n in scores)]
    for category in goal.categories:
        lines.append(category["title"])
        for t in goal.targets:
            if t.category == category["id"]:
                cells = "".join(f"{S.show_reading(t, r[t.id][1]) + ' ' + f'{r[t.id][0]:8}':>{wide}}" for r in scores.values())
                lines.append(f"  {t.id:15}{t.name:{name}}{aim(t):{goals}}{cells}{'' if t.level == 'must' else '   (aim)'}")
    return "\n".join(lines + [""] + [f"{n}: {totals(r, goal.targets)}" for n, r in scores.items()])


def todo(goal, name, result):
    order = {S.MISSED: 0, S.UNKNOWN: 1, S.PAPER: 2}
    open_ones = sorted((t for t in goal.targets if result[t.id][0] != S.MET), key=lambda t: (t.level != "must", order[result[t.id][0]]))
    lines = [f"{name}: {len(open_ones)} of {len(goal.targets)} targets are open.", ""]
    for n, t in enumerate(open_ones, 1):
        status, reading = result[t.id]
        needs = f"; needs to be {t.proof}, is {reading.proof}" if status == S.PAPER else ""
        lines += [f"{n:2}. [{status}] {t.id}: {t.name}. {S.show_reading(t, reading)}, target {aim(t)}{needs}{'' if t.level == 'must' else ' (aim)'}", f"    {t.hint}"]
    return "\n".join(lines)


def why(goal, target, scores):
    lines = [f"{target.id}: {target.name}", f"Target: {aim(target)} ({target.level}), {target.proof}", target.why, f"Source: {', '.join(target.source)}", f"Idea: {target.hint}"]
    for name, result in scores.items():
        status, r = result[target.id]
        lines += ["", f"{name}: {S.show_reading(target, r)} {target.unit}".rstrip() + f", {status} ({r.proof})" + (f". {r.note}" if r.note else "") + (f" [{r.file}]" if r.file else "")]
        for title, parts in r.detail.items():
            lines.append(f"  {title}:")
            lines += [f"    {part:62}{S.show(v):>10}" for part, v in parts.items()]
    return "\n".join(lines)


def differences(goal, before, after):
    lines, name, goals = [], max(len(t.name) for t in goal.targets) + 2, max(len(aim(t)) for t in goal.targets) + 1
    for t in goal.targets:
        (s0, r0), (s1, r1) = before[t.id], after[t.id]
        a, b = S.show_reading(t, r0), S.show_reading(t, r1)
        if a != b or s0 != s1:
            lines.append(f"  {t.id:15}{t.name:{name}}{aim(t):{goals}}{a:>8} -> {b:8}{s1 if s0 == s1 else f'{s0} -> {s1}'}")
    return "\n".join(lines or ["  nothing changes"])


def markdown(goal, scores, losses):
    out = ["# Scores", "", "Written by `python3 check.py --accept`. Do not edit by hand. `python3 view.py` shows the same as a page.", "", "![One cell for each target and design](docs/scores.svg)", "",
           "**met**: the number is reached and shown well enough. **on paper**: reached in a calculation, not yet in a test, quote or certificate. "
           "**missed**: not reached. **unknown**: nobody has measured or decided it.", ""]
    out += [f"- **{n}**: {totals(r, goal.targets)}." for n, r in scores.items()]
    for category in goal.categories:
        out += ["", f"## {category['title']}", "", category["covers"] + ".", "", "| Target | At | " + " | ".join(scores) + " |", "|---|---|" + "---|" * len(scores)]
        for t in goal.targets:
            if t.category == category["id"]:
                cells = " | ".join(f"{S.show_reading(t, r[t.id][1])} {'**missed**' if r[t.id][0] == S.MISSED else r[t.id][0]}" for r in scores.values())
                out.append(f"| {t.name}{'' if t.level == 'must' else ' (aim)'} `{t.id}` | {aim(t)} | {cells} |")
    if losses:
        out += ["", "## Losses accepted, and why", ""] + [f"- {x['design']}, `{x['target']}`: {x['was']} became {x['now']}. {x['because']}" for x in losses]
    return "\n".join(out) + "\n"


def ratchet(goal, scores, old, accepted):
    """Problems since `old`. A loss counts as accepted if baseline.json gives a reason that `old` did not have yet."""
    known = [x for x in accepted if x not in old["accepted_losses"]]
    losses, gains = S.steps(old, scores)
    problems = [f"only the owner may do this: {x}" for x in S.yardstick_changes(old, goal)]
    for x in losses:
        reasons = [k["because"] for k in known if (k["design"], k["target"]) == (x["design"], x["target"])]
        text = f"{x['design']}, {x['target']}: {x['was']} became {x['now']}"
        if reasons:
            print(f"accepted loss: {text}. {reasons[-1]}")
        else:
            problems.append(f"worse: {text}")
    return problems, gains


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("designs", nargs="*", metavar="design")
    p.add_argument("--why", metavar="TARGET")
    p.add_argument("--todo", action="store_true")
    p.add_argument("--set", nargs="+", metavar="NAME=VALUE", default=[])
    p.add_argument("--site", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--ratchet", action="store_true")
    p.add_argument("--against", metavar="FILE", help="with --ratchet: an older baseline.json, such as the main branch's")
    p.add_argument("--accept", action="store_true")
    p.add_argument("--because", metavar="WHY", help="with --accept: why a loss is right, for example a mistake found in a calculation")
    p.add_argument("--owner", action="store_true", help="with --accept: for the owner, after changing targets.toml or assumptions.toml")
    a = p.parse_args(argv)
    try:
        goal = S.Goal()
        if a.site:
            print("Check at every site, before building:\n" + "\n".join(f"- {x['name']}: {x['ask']}" for x in goal.site))
            return 0
        if (a.ratchet or a.accept) and (a.designs or a.set):
            raise ValueError("--ratchet and --accept look at all designs as they are in the files")
        chosen = a.designs or S.names()
        designs = {n: S.load(n) for n in chosen}
        scores = {n: S.score(d, goal) for n, d in designs.items()}
        if a.set:
            if len(chosen) != 1:
                raise ValueError("--set needs one design, for example: check.py line-kit --set panel.wall=0.15")
            name, before = chosen[0], scores[chosen[0]]
            S.change(designs[name], a.set)
            scores = {name: S.score(designs[name], goal)}
            if not (a.json or a.todo or a.why):
                print(f"{name} with {', '.join(a.set)}\n{differences(goal, before, scores[name])}\n\nbefore: {totals(before, goal.targets)}\nafter:  {totals(scores[name], goal.targets)}")
                return 0
        if a.why:
            if a.why not in goal.by_id:
                raise ValueError(f"no target called {a.why}; there are {', '.join(goal.by_id)}")
            print(why(goal, goal.by_id[a.why], scores))
        elif a.todo:
            print("\n\n".join(todo(goal, n, r) for n, r in scores.items()))
        elif a.json:
            print(S.dumps({n: {i: {"status": s, "value": r.value, "proof": r.proof, "note": r.note, "detail": r.detail} for i, (s, r) in result.items()} for n, result in scores.items()}), end="")
        elif a.ratchet or a.accept:
            now = json.loads(BASELINE.read_text()) if BASELINE.exists() else None
            accepted = now["accepted_losses"] if now else []
            if a.ratchet:
                if now is None:
                    raise ValueError("there is no baseline.json yet: python3 check.py --accept")
                old = json.loads(Path(a.against).read_text()) if a.against else now
                problems, gains = ratchet(goal, scores, old, accepted if a.against else [])
                print("\n".join(problems) if problems else f"Nothing got worse since {Path(a.against or BASELINE).name}, and no target or assumption changed.")
                if gains and not a.against:
                    print("\n".join(f"better: {x['design']}, {x['target']}: {x['was']} became {x['now']}" for x in gains) + "\nLock it in: python3 check.py --accept")
                return 1 if problems else 0
            if now:
                owner, (losses, _) = S.yardstick_changes(now, goal), S.steps(now, scores)
                if owner and not a.owner:
                    raise ValueError("targets.toml or assumptions.toml changed, and those are the owner's:\n  " + "\n  ".join(owner))
                because = a.because or (f"The owner changed the yardstick: {'; '.join(owner)}" if owner else None)
                if losses and not because:
                    raise ValueError("some scores fell. Undo it, or give the reason with --because:\n  " + "\n  ".join(f"{x['design']}, {x['target']}: {x['was']} became {x['now']}" for x in losses))
                accepted = accepted + [{**x, "because": because} for x in losses]
            BASELINE.write_text(S.dumps(S.snapshot(goal, scores, accepted)))
            SCORES.write_text(markdown(goal, scores, accepted))
            PICTURE.write_text(picture.scores(goal, scores))
            print("Locked in: baseline.json, SCORES.md and docs/scores.svg\n" + "\n".join(f"{n}: {totals(r, goal.targets)}" for n, r in scores.items()))
        else:
            print(table(goal, scores))
        return 0
    except (ValueError, KeyError) as e:
        print(f"check.py: {'missing setting ' if isinstance(e, KeyError) else ''}{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
