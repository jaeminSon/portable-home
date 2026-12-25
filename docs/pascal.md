# What the Pascal editor provides, and what we took from it

Read on 25 December 2026 in its public guides at [github.com/pascalorg/editor](https://github.com/pascalorg/editor). Nobody has run it here.
Its licence is MIT: the code may be used and changed if the licence text goes along. None of its code is in this repository.

## What it is

A 3D editor for buildings, in the browser. People draw sites, levels, walls, roofs, doors, windows, rooms and furniture; agents do the same through tools.

| It provides | How |
|---|---|
| The editor on your own computer, without an account | `npx @pascal-app/cli editor`, or one Docker container |
| About 60 tools for agents: make a room, a wall, a roof, a door; place furniture; look at the scene; measure; check collisions; undo | an MCP server, for Claude Code, Cursor, Codex and others |
| Two sets of instructions for agents | skills: `pascal-3d` and `architect` |
| Its pieces for other programs | npm packages: core, viewer, editor, nodes |
| New kinds of parts from others | plugins, with [plugin-trees](https://github.com/pascalorg/plugin-trees) as the example |
| Files in and out | IFC, which architects exchange, and GLB for 3D |

It is large: 6,593 files and about 2,500 commits since October 2025. Two people made most of the commits.

## Pascal draws, this repository judges

The guides that were read (README, decisions, agent tools, the `pascal-3d` skill) say nothing about strength, heat or price. Pascal says what a building looks
like; this repository says what it costs, whether it stands and how warm it is. So there is no point in building a second editor here. The useful
thing is to be the calculator that an editor, a shop or an agent can ask (D-8).

## What we took from it

| There | Here |
|---|---|
| One core, and several ways to reach it: editor, packages, tools for agents | One set of formulas, `home/`, reached from Python (`home/api.py`), a command line (`ask.py`), an MCP server (`mcp_server.py`), JavaScript (`page/engine.js`) and a page |
| Tools named after what a person means ("make a room"), with checks inside | Nine tools: `calculate_house`, `compare_houses`, `find_best_house`, `prove_strength`, `answer_questions`, `list_parts` … A house that cannot be built is refused with a sentence that says why |
| Settings are described as data, which editor and tools read | `home/settings.py`: 34 settings with range, step and unit. The page's sliders, the JSON Schema, the MCP tools and the search all read this one list |
| New parts come in as plugins | `catalog.toml`: a new panel core or rod is a few lines of data with a source, no code |
| Skills that teach an agent how to use it | `.claude/skills/house-calculator/SKILL.md`, beside `AGENTS.md` for those who change it |
| GLB files, so that other programs can show the result | `python3 ask.py line-kit --glb house.glb`, every part with its name and what it does. Checked against the format's rules by a test; nobody has opened it in Pascal yet |
| `AGENTS.md` is a short map: who owns what, where to read more | the same |
| `DECISIONS.md`: settled choices with a number and a reason, and "everything not listed is open" | taken over: [DECISIONS.md](../DECISIONS.md) |
| About 1,780 test files | About 190 tests: hand-worked cases, formula against finite elements, Python against JavaScript, every door for other tools, and a ratchet that stops scores from slipping |

## What could come next

1. **The kit inside Pascal.** Open the GLB file there first. If that is worth it, a plugin with the panel as a new kind of part: then one can place a bed and a kitchen and walk through. It needs
   TypeScript and Pascal's packages, so it belongs in a repository of its own (D-6), and it would ask this one for price and strength.
2. **Example requests** that test whether an agent follows `AGENTS.md` and the skill.
3. **Quotes as data.** A maker's price list as a second catalog, chosen like a design.
