#!/usr/bin/env python3
"""Ask for a house, in JSON: choices in; the total price, the specification, the parts, the strength out. For scripts and other programs.

  python3 ask.py                                          the houses to start from
  python3 ask.py line-kit                                 price, specification and targets of one
  python3 ask.py line-kit --set panel.wall=0.15           the same after a change, and what the change did
  python3 ask.py line-kit --settings                      what can be chosen: ranges, options, units
  python3 ask.py line-kit --schema                        the same as a JSON Schema
  python3 ask.py line-kit --best price                    the cheapest house that does everything; what --set chose stays (or: loss, hours, kg)
  python3 ask.py line-kit --prove                         the whole house in finite elements (15 seconds), or only: --prove storm snow
  python3 ask.py line-kit --questions                     how walls, floor and roof hold, how it stays warm, how it is connected
  python3 ask.py line-kit --parts                         what to order
  python3 ask.py line-kit --glb house.glb                 the house in 3D for Pascal, Blender or a browser
  echo '{"do": "calculate", "design": "line-kit", "choices": {"panel.wall": 0.15}}' | python3 ask.py -
                                                          a question as JSON: do is the name of a function in home/api.py

Every answer goes to standard output. A mistake ends with status 2 and {"error": "..."}.
"""
import argparse
import json
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"ask.py needs Python 3.11 or newer; this is {sys.version.split()[0]}")

from home import api, score

MAY_ASK = ("designs", "settings", "schema", "calculate", "compare", "best", "questions", "prove", "parts", "drawing")


def asked(text):
    """Answer a question that came as JSON."""
    try:
        question = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"that is no JSON: {e}") from None
    if not isinstance(question, dict) or question.get("do") not in MAY_ASK:
        raise ValueError(f'write {{"do": ..., "design": ..., "choices": {{...}}}}; do is one of {", ".join(MAY_ASK)}')
    do = question.pop("do")
    try:
        return getattr(api, do)(**question)
    except TypeError as e:
        raise ValueError(f"{do}: {e}") from None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("design", nargs="?")
    p.add_argument("--set", nargs="+", metavar="NAME=VALUE", default=[])
    p.add_argument("--site", choices=("inland", "coast"), default="inland", help="with --prove and --glb")
    one = p.add_mutually_exclusive_group()
    for name in ("settings", "schema", "questions", "parts"):
        one.add_argument("--" + name, action="store_true")
    one.add_argument("--best", metavar="AIM")
    one.add_argument("--prove", nargs="*", metavar="LOAD")
    one.add_argument("--glb", metavar="FILE")
    a = p.parse_args(argv)
    try:
        choices = dict(score.setting(text) for text in a.set)
        if a.design == "-":
            out = asked(sys.stdin.read())
        elif not a.design:
            out = api.designs()
        elif a.settings or a.schema:
            out = (api.schema if a.schema else api.settings)(a.design)
        elif a.questions:
            out = api.questions(a.design, choices)
        elif a.parts:
            out = api.parts(a.design, choices)
        elif a.best:
            out = api.best(a.design, a.best, choices)
        elif a.prove is not None:
            out = api.prove(a.design, choices, a.site, a.prove)
        elif a.glb:
            data = api.model(a.design, choices, a.site)
            Path(a.glb).write_bytes(data)
            out = {"file": a.glb, "bytes": len(data)}
        else:
            out = api.calculate(a.design, choices)
            if choices:
                out["what_the_change_did"] = {k: v for k, v in api.compare(a.design, choices).items() if k not in ("before", "after")}
    except (ValueError, OSError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
