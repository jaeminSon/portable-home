#!/usr/bin/env python3
"""The calculator as an MCP server, so that an AI agent can use it: it talks JSON-RPC over standard input and output, and needs no package.

Claude Code finds it through .mcp.json when it works in this folder. From another folder:

    claude mcp add portable-home -- python3 /path/to/portable-home/mcp_server.py

It speaks the revisions of 2024-11-05 to 2025-11-25, which begin with `initialize`, and that of 2026-07-28, where every request brings its version.
"""
import json
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"mcp_server.py needs Python 3.11 or newer; this is {sys.version.split()[0]}")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from home import api

NEW, OLD = ["2026-07-28"], ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
ME = {"name": "portable-home", "title": "Portable home calculator", "version": "1.0.0"}
ABOUT = ("Calculates small portable homes built from insulated panels: choices in; total price, specification, parts and structural proof out. Begin with list_houses, then list_settings. "
         "calculate_house and compare_houses answer at once; find_best_house takes seconds; prove_strength solves the whole house in finite elements. "
         "Prices are Korean won of 2026 and estimates. Nothing here was built or tested, and no engineer has signed it: say so when you pass results on.")

DESIGN = {"type": "string", "description": "A house from list_houses, such as line-kit."}
CHOICES = {"type": "object", "description": 'Settings to change, by path: {"panel.wall": 0.15, "windows.count": 6}. list_settings has all paths, ranges and units (metres and shares, not mm or %).'}
SITE = {"enum": ["inland", "coast"], "description": "Which set of ground screws and which storm: 45 m/s inland, 60 m/s at the coast."}


def shape_of(required=(), **properties):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def calculate(design, choices=None, every_target=False):
    out = api.calculate(design, choices)
    if not every_target:
        del out["targets"]["each"]
    return out


def save(design, file, choices=None, site="inland"):
    path = Path(file).expanduser()
    if path.suffix != ".glb":
        raise ValueError("file must end in .glb")
    data = api.model(design, choices, site)
    path.write_bytes(data)
    return {"file": str(path.resolve()), "bytes": len(data)}


# name: (title, what it does, its arguments, the function, whether it only reads)
TOOLS = {
    "list_houses": ("The houses to start from", "Lists the houses with their price, room and the targets they miss. Start here.", shape_of(), lambda: {"houses": api.designs()}, True),
    "list_settings": ("What can be chosen", "Lists every setting of a house: its path, range or options, unit, and its value now.", shape_of(["design"], design=DESIGN), lambda design: {"settings": api.settings(design)}, True),
    "calculate_house": ("Price and specification", "Works out one house: total price with its parts, specification (size, strength, warmth, work), and which targets it misses.",
                        shape_of(["design"], design=DESIGN, choices=CHOICES, every_target={"type": "boolean", "description": "Also list all targets with their numbers."}), calculate, True),
    "compare_houses": ("What a change does", "Compares a house with choices against the same house as it is, or against another one: won more, what changes in the specification, which targets are won or lost.",
                       shape_of(["design"], design=DESIGN, choices=CHOICES, other={**DESIGN, "description": "Another house to compare with. Left out: the same one without choices."}, other_choices=CHOICES), api.compare, True),
    "find_best_house": ("Find the best house", "Searches for the house that is best in one respect and still stands every load and fits the law. What you put in choices stays as it is. Takes some seconds.",
                        shape_of(["design", "aim"], design=DESIGN, aim={"enum": list(api.looking.AIMS), "description": "; ".join(f"{k}: {v}" for k, v in api.looking.AIMS.items())}, choices=CHOICES,
                                 sites={"type": "array", "items": {"enum": ["inland", "coast"]}, "description": "Where it must stand storms. Left out: both."}), api.best, True),
    "prove_strength": ("Finite elements", "Solves the whole house in finite elements and lists the share of its strength that every kind of part uses, beside the hand formula's. Above 1.0 it fails. About 8 seconds for the storm, 15 for all loads.",
                       shape_of(["design"], design=DESIGN, choices=CHOICES, site=SITE, loads={"type": "array", "items": {"enum": list(api.whole.LOADS)}, "description": 'Some loads only, such as ["storm", "snow"]. Left out: all eight.'}), api.prove, True),
    "answer_questions": ("Seven questions", "Explains in words and numbers how walls, floor and roof hold, how the house stays warm and what the best insulation would cost, and how power, water and sewage are connected.",
                         shape_of(["design"], design=DESIGN, choices=CHOICES), lambda design, choices=None: {"questions": api.questions(design, choices)}, True),
    "list_parts": ("What to order", "Lists the panels by size, all other parts and the ground screws, with counts and weights.", shape_of(["design"], design=DESIGN, choices=CHOICES), api.parts, True),
    "save_model": ("Save the 3D model", "Writes the house as a .glb file (glTF) for Pascal, Blender or a browser. An older file of that name is replaced.",
                   shape_of(["design", "file"], design=DESIGN, file={"type": "string", "description": "Where to write it, ending in .glb."}, choices=CHOICES, site=SITE), save, False)}


class Refused(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.error = {"code": code, "message": message, **({"data": data} if data else {})}


def described(name):
    title, about, arguments, _, reads = TOOLS[name]
    return {"name": name, "title": title, "description": about, "inputSchema": arguments, "annotations": {"title": title, "readOnlyHint": reads, "destructiveHint": not reads, "idempotentHint": True, "openWorldHint": False}}


def call(params):
    name, given = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS:
        raise Refused(-32602, f"Unknown tool: {name}")
    _, _, arguments, function, _ = TOOLS[name]
    try:
        strange = [k for k in given if k not in arguments["properties"]]
        missing = [k for k in arguments["required"] if k not in given]
        if strange or missing:
            raise ValueError("; ".join([*[f"there is no argument {k}" for k in strange], *[f"the argument {k} is missing" for k in missing]]))
        out = function(**given)
    except (ValueError, TypeError, OSError) as e:               # the agent can read this and try again
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, separators=(",", ":"))}], "structuredContent": out, "isError": False}


def answer(method, params):
    """The result for one request."""
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion")
    if version is not None and version not in NEW:
        raise Refused(-32022, "Unsupported protocol version", {"supported": NEW, "requested": version})
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"protocolVersion": asked if asked in OLD else OLD[0], "capabilities": {"tools": {}}, "serverInfo": ME, "instructions": ABOUT}
    if method == "ping":
        return {}
    if method == "server/discover":
        out = {"supportedVersions": NEW, "capabilities": {"tools": {}}, "_meta": {"io.modelcontextprotocol/serverInfo": ME}, "instructions": ABOUT, "ttlMs": 3600000, "cacheScope": "public"}
    elif method == "tools/list":
        out = {"tools": [described(name) for name in TOOLS], **({"ttlMs": 3600000, "cacheScope": "public"} if version else {})}
    elif method == "tools/call":
        out = call(params)
    else:
        raise Refused(-32601, f"Method not found: {method}")
    return {"resultType": "complete", **out} if version or method == "server/discover" else out


def serve(lines, write):
    """One message a line, both ways. A message without an id asks for no answer."""
    for line in lines:
        if not line.strip():
            continue
        message, back = None, {"jsonrpc": "2.0", "id": None}
        try:
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                raise Refused(-32700, "Parse error") from None
            if not isinstance(message, dict) or "method" not in message:
                if isinstance(message, dict) and ("result" in message or "error" in message):
                    continue                                    # an answer; this server asks nothing
                raise Refused(-32600, "Invalid request")
            if "id" not in message:
                continue
            back["id"] = message["id"]
            back["result"] = answer(message["method"], message.get("params") or {})
        except Refused as e:
            back["error"] = e.error
        except Exception as e:                                  # a mistake in this server must not end it
            print(f"mcp_server.py: {type(e).__name__}: {e}", file=sys.stderr)
            back["error"] = {"code": -32603, "message": f"Internal error: {type(e).__name__}: {e}"}
        write(json.dumps(back, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")

    def write(text):
        sys.stdout.write(text)
        sys.stdout.flush()
    try:
        serve(sys.stdin, write)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
