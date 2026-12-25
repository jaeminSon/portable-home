"""Targets, designs and scores: load them, judge them, and notice when something got worse."""
import copy
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import settings, spec
from .kit import Kit
from .reading import RANK, Reading
from .spec import MET, MISSED, PAPER, UNKNOWN, judge, show, show_reading

ROOT = Path(__file__).resolve().parent.parent
RUNG = {MET: 2, PAPER: 1, MISSED: 0, UNKNOWN: 0}            # missed after unknown is no step back: something was learned


@dataclass(frozen=True)
class Target:
    id: str
    category: str
    name: str
    unit: str
    rule: str
    value: float | bool
    level: str
    proof: str
    why: str
    source: tuple
    hint: str

    def reached(self, value):
        return spec.reached(self, value)

    def changed_from(self, old):
        """What is different from an earlier version of this target (a dict)."""
        return [f"{part} {old[part]} became {getattr(self, part)}" for part in ("rule", "value", "level", "proof") if old[part] != getattr(self, part)]


class Goal:
    """targets.toml and assumptions.toml."""

    def __init__(self, folder=ROOT):
        raw = tomllib.loads((folder / "targets.toml").read_text())
        self.categories, self.site = raw["category"], raw["site"]
        self.targets = [Target(**{**t, "source": tuple(t["source"])}) for t in raw["target"]]
        self.by_id = {t.id: t for t in self.targets}
        if len(self.by_id) != len(self.targets):
            raise ValueError("two targets share an id")
        self.assumptions = tomllib.loads((folder / "assumptions.toml").read_text())

    def world(self):
        return {**self.assumptions, "goal": {t.id: t.value for t in self.targets}}


# ---- designs

def names(folder=ROOT):
    return sorted(p.stem for p in (folder / "designs").glob("*.toml"))


def _merge(base, over, where=""):
    out = copy.deepcopy(base)
    for key, value in over.items():
        path = f"{where}{key}"
        if key not in out and not path.startswith("reading"):
            raise ValueError(f"the design it extends has no setting {path}: a slip of the pen, or add it there first")
        out[key] = _merge(out[key], value, path + ".") if isinstance(value, dict) and isinstance(out.get(key), dict) else copy.deepcopy(value)
    return out


def load(name, folder=ROOT, below=()):
    """A design by name. `extends = "other"` starts from another design and changes only what the file says."""
    path = folder / "designs" / f"{name}.toml"
    if not path.exists():
        raise ValueError(f"no design called {name}; there are {', '.join(names(folder))}")
    if name in below:
        raise ValueError(f"designs extend each other in a circle: {' -> '.join([*below, name])}")
    design = tomllib.loads(path.read_text())
    parent = design.pop("extends", None)
    if not parent:
        return design
    try:
        return _merge(load(parent, folder, (*below, name)), design)
    except ValueError as e:
        raise ValueError(f"designs/{name}.toml: {e}") from None


def setting(text):
    """'panel.wall=0.15' as ("panel.wall", 0.15). The value is read as TOML; bare words count as text."""
    path, sep, value = text.partition("=")
    if not sep:
        raise ValueError(f"write a change as name=value, not {text}")
    try:
        return path.strip(), tomllib.loads(f"v = {value}")["v"]
    except tomllib.TOMLDecodeError:
        return path.strip(), value


def place(design, path):
    """The table a setting is in, and its key."""
    *tables, key = path.split(".")
    for t in tables:
        if not isinstance(design.get(t), dict):
            raise ValueError(f"the design has no table {t} ({path})")
        design = design[t]
    if key not in design:
        raise ValueError(f"the design has no setting {path}; it has {', '.join(design)}")
    return design, key


def kind(value):
    return "yes or no" if isinstance(value, bool) else "a number" if isinstance(value, (int, float)) else "text" if isinstance(value, str) else type(value).__name__


def change(design, changes):
    """Change settings in place. `changes`: texts such as 'panel.wall=0.15', or a dictionary {"panel.wall": 0.15}. What else moves with a setting is in settings.put()."""
    pairs = changes.items() if isinstance(changes, dict) else [setting(text) for text in changes]
    for path, value in sorted(pairs, key=lambda pair: pair[0] not in settings.FIRST):
        table, key = place(design, path)
        if isinstance(table[key], dict):
            raise ValueError(f"{path} is a table; its settings are {', '.join(f'{path}.{k}' for k in table[key])}")
        if path == "windows.count":                             # a number, or as many as fit
            if value != "auto" and kind(value) != "a number":
                raise ValueError(f"windows.count must be a number or auto, not {value}")
        elif kind(value) != kind(table[key]):
            raise ValueError(f"{path} must be {kind(table[key])}, such as {spec.show(table[key]) if kind(value) == 'yes or no' else table[key]}, not {value}")
        settings.put(design, path, value)


def readings(design, goal, folder=ROOT):
    """Every target's reading for a design. Its [reading.*] tables may only put something better in the place of a calculated number."""
    if design["kind"] not in ("kit", "recorded"):
        raise ValueError(f"kind must be \"kit\" or \"recorded\", not {design['kind']}")
    given, world = design.get("reading", {}), goal.world()
    for name, table in given.items():
        if name not in goal.by_id:
            raise ValueError(f"[reading.{name}]: there is no such target")
        proof, file = table["proof"], table.get("file", "")
        if proof not in RANK:
            raise ValueError(f"[reading.{name}]: proof must be one of {', '.join(RANK)}")
        if RANK[proof] == 3:
            path = (folder / file).resolve()
            if not file or not path.is_file() or (folder / "evidence").resolve() not in path.parents or path.name == "README.md":
                raise ValueError(f"[reading.{name}]: a {proof} number needs file = \"evidence/...\", and the file has to be there")
    if given and design["kind"] == "kit":
        mine = spec.calculate(Kit(design), world)
        for name, table in given.items():
            if name in mine and mine[name].value is not None and RANK[table["proof"]] <= RANK[mine[name].proof]:
                raise ValueError(f"[reading.{name}]: this number is {mine[name].proof} already; only a test, a quote or a certificate may replace it")
    return spec.readings(design, world)


# ---- judging

def score(design, goal, folder=ROOT):
    """{target id: (status, reading)}"""
    return {name: (judge(goal.by_id[name], r), r) for name, r in readings(design, goal, folder).items()}


def snapshot(goal, scores, losses=()):
    """What baseline.json holds: the yardstick and every design's status, to compare the next version with."""
    keep = ("rule", "value", "level", "proof")
    return {"targets": {t.id: {k: getattr(t, k) for k in keep} for t in goal.targets}, "assumptions": goal.assumptions,
            "designs": {name: {i: {"status": s, "value": show(r.value)} for i, (s, r) in result.items()} for name, result in scores.items()},
            "accepted_losses": list(losses)}


def yardstick_changes(old, goal):
    """What only the owner may do: change or remove a target, change an assumption. New targets are not listed: they hide nothing."""
    out = []
    for name, was in old["targets"].items():
        if name not in goal.by_id:
            out.append(f"target {name} is gone")
        else:
            out += [f"target {name}: {what}" for what in goal.by_id[name].changed_from(was)]
    for table in {**old["assumptions"], **goal.assumptions}:
        was, now = old["assumptions"].get(table, {}), goal.assumptions.get(table, {})
        out += [f"assumption {table}.{k} changed from {was.get(k)} to {now.get(k)}" for k in {**was, **now} if was.get(k) != now.get(k)]
    return out


def steps(old, scores):
    """(losses, gains): every target whose status fell or rose since a baseline."""
    losses, gains = [], []
    for design, was in old["designs"].items():
        if design not in scores:
            losses.append({"design": design, "target": "all", "was": "here", "now": "gone"})
            continue
        for name, before in was.items():
            if name in scores[design]:
                status, reading = scores[design][name]
                step = {"design": design, "target": name, "was": f"{before['status']} ({before['value']})", "now": f"{status} ({show(reading.value)})"}
                if RUNG[status] < RUNG[before["status"]]:
                    losses.append(step)
                elif RUNG[status] > RUNG[before["status"]]:
                    gains.append(step)
    return losses, gains


def dumps(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"
