#!/usr/bin/env python3
"""Prove it: solve whole houses with finite elements, compare them with the hand formulas, and write docs/proof.md.

  python3 prove.py                       every kit, at both sites (about a minute, four houses at a time)
  python3 prove.py line-kit              these kits only; the others keep their last results
  python3 prove.py line-kit --set panel.roof=0.170
                                         try a change: prints the shares and writes nothing
  python3 prove.py --leave-out           take one kind of part after the other out of the line kit and see what breaks (another minute)
  python3 prove.py --write               only write docs/proof.md and its pictures again, from the last results (a second)
  python3 prove.py --joints              solve the joints' cross-sections again and write home/joints.json

A share is the load on a part over its design strength, load factors and safety factors included. 1.0 is the limit.
"""
import argparse
import hashlib
import json
import sys
from multiprocessing import Pool

if sys.version_info < (3, 11):
    sys.exit(f"prove.py needs Python 3.11 or newer; this is {sys.version.split()[0]}")

from home import joint_table, leave_out, proof, report, score as S
from home.kit import Kit
from home.whole import House

STORE = S.ROOT / "docs" / "proof.json"
SITES = ("inland", "coast")
MOVED = ("sideways", "roof", "floor", "pulled", "pressed", "aside")


def fingerprint(design):
    """Changes when anything changes that a proof depends on: the design, the loads, the products, or the calculation."""
    keep = {k: v for k, v in design.items() if k not in ("name", "about", "look", "reading", "permission")}
    text = json.dumps(keep, sort_keys=True) + "".join((S.ROOT / f).read_text(encoding="utf-8") for f in ("assumptions.toml", "catalog.toml", "home/fem.py", "home/whole.py", "home/kit.py", "home/stays_put.py"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def kept(name):
    """The last proof of a design from docs/proof.json, or None if anything changed since."""
    proof = json.loads(STORE.read_text(encoding="utf-8")).get(name) if STORE.exists() else None
    return proof if proof and proof["fingerprint"] == fingerprint(S.load(name)) else None


def solve(task):
    """One house at one site under every load. drawn: the loads whose bent house goes into the picture."""
    design, site, drawn = task
    goal = S.Goal()
    kit, world = Kit(design), goal.world()
    house, cases, shots = House(kit, world, site), {}, {}
    for case in house.cases():
        got = house.solve(case)
        cases[case["name"]] = {"shares": {k: round(v, 3) for k, v in got["shares"].items()}, "moved": {k: round(got[k], 1) for k in MOVED}}
        if case["name"] in drawn:
            shots[(site, case["name"])] = house.bent(got, report.TIMES)
    hand = {k: round(v, 3) for k, v in proof.by_hand(kit, world, site).items()}
    return {"nodes": len(house.f.nodes), "springs": len(house.f.springs), "cases": cases, "hand": hand,
            "table": proof.side_by_side(hand, {name: c["shares"] for name, c in cases.items()})}, shots


def without(number):
    """One line of the study in home/leave_out.py."""
    return leave_out.run(S.load(report.MAIN), S.Goal().world(), number)


def show(name, site, got):
    print(f"\n{name}, {site}: {got['nodes']} nodes, {got['springs']} joints")
    print(f"  {'share of strength used':38s}{'by hand':>9s}{'finite elements':>17s}")
    for row in got["table"]:
        hand = f"{row['hand']:.2f}" if row["hand"] is not None else "-"
        print(f"  {row['name']:38s}{hand:>9s}{row['finite']:17.2f}  {row['case']}{'  TOO MUCH' if row['finite'] > 1.005 else ''}")
    storm, snow = got["cases"]["storm"]["moved"], got["cases"]["snow"]["moved"]
    print(f"  in the storm the walls lean {storm['sideways']:.0f} mm; under the snow the roof sags {snow['roof']:.0f} mm")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("designs", nargs="*", metavar="design")
    p.add_argument("--set", nargs="+", metavar="NAME=VALUE", default=[])
    p.add_argument("--joints", action="store_true")
    p.add_argument("--leave-out", action="store_true")
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.leave_out:
        return study()
    if a.write:
        return write(stored())
    if a.joints:
        joint_table.write()
        print(f"{joint_table.FILE.relative_to(S.ROOT)} written")
        return 0
    try:
        names = a.designs or [n for n in S.names() if S.load(n)["kind"] == "kit"]
        designs = {n: S.load(n) for n in names}
        for n in names:
            S.change(designs[n], a.set)
            Kit(designs[n])
    except (ValueError, KeyError) as e:
        print(f"prove.py: {'missing setting ' if isinstance(e, KeyError) else ''}{e}", file=sys.stderr)
        return 2
    tasks = [(n, site) for n in names for site in SITES]
    drawn = lambda n, site: [load for where, load, _ in report.SHOTS if where == site and n == report.MAIN]
    with Pool(min(4, len(tasks))) as pool:
        solved = pool.map(solve, [(designs[n], site, drawn(n, site)) for n, site in tasks], chunksize=1)
    got, shots = [s[0] for s in solved], {k: v for s in solved for k, v in s[1].items()}
    for (n, site), result in zip(tasks, got):
        show(n, site, result)
    if a.set:
        return 0
    store = stored()
    for (n, site), result in zip(tasks, got):
        if store.get(n, {}).get("fingerprint") != fingerprint(designs[n]):
            store[n] = {"fingerprint": fingerprint(designs[n])}
        store[n][site] = result
    return write(store, shots)


def stored():
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}


def write(store, shots=None):
    """docs/proof.json, and docs/proof.md with its pictures from it, once every kit is in there."""
    store = {n: store[n] for n in sorted(store) if n in S.names()}
    text = json.dumps(store, separators=(",", ":"), ensure_ascii=False)
    for word in ("fingerprint", "inland", "coast", "left_out"):
        text = text.replace(f'"{word}":', f'\n"{word}":')
    STORE.write_text(text + "\n", encoding="utf-8")
    print(f"\n{STORE.relative_to(S.ROOT)} written")
    old = [n for n in S.names() if S.load(n)["kind"] == "kit" and not kept(n)]
    if old:
        print(f"docs/proof.md is not written: {', '.join(old)} changed since its last proof. Run python3 prove.py for all of them.")
        return 0
    report.write(S.Goal(), store, shots, store[report.MAIN].get("left_out"))
    print("docs/proof.md, its pictures and docs/line-kit.svg written" + ("" if store[report.MAIN].get("left_out") else ". What can be left out is not in it yet: python3 prove.py --leave-out"))
    return 0


def study():
    """Leaves one kind of part after the other out of the line kit."""
    if not kept(report.MAIN):
        print(f"prove.py: run python3 prove.py {report.MAIN} first, it changed since its last proof", file=sys.stderr)
        return 2
    with Pool(4) as pool:
        lines = pool.map(without, range(len(leave_out.STUDY)), chunksize=1)
    for line in lines:
        print(f"{line['site']:7s} {line['what'][:84]:84s} {line['storm']:6.2f}  {line['where']}")
    store = stored()
    store[report.MAIN]["left_out"] = lines
    return write(store)


if __name__ == "__main__":
    sys.exit(main())
