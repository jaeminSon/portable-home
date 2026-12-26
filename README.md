# Portable home

**The calculator behind a small portable home.** You start from a design that works and change what you like. Out come the total
price, the specification, the parts list and a structural proof. People use it as a page. Scripts, web pages, 3D editors and AI
agents use the same calculator, each through its own door.

![The line kit taken apart: roof, middle beam, walls, floor and ground screws, held together by upright rods](docs/line-kit.svg)

The line kit, where every design here starts: 31.0 m² inside for 28.3 million won, standing on its ground screws. Two people carry every piece.

## Try it

Python 3.11 or newer, nothing to install.

```
python3 view.py
```

This makes a page, `view.html`, and opens it: the house in 3D, a slider for every size, and beside each one what a step more does to
the price, the heat, the weight and the work. It bends the house in a storm with finite elements, and looks for the cheapest, warmest,
quickest or lightest mix from where you are. The page is one file, needs no network and works everything out itself. To put it on
GitHub Pages: `python3 view.py --out docs/index.html`.

## Use it from another tool

This repository does one thing: **choices in; price, specification, parts and strength out.** It is not an editor and not a shop. Whoever
builds one hands it choices and takes the numbers.

| From | Use |
|---|---|
| a script, in any language | `python3 ask.py line-kit --set panel.wall=0.15 windows.count=4` prints JSON: price, specification, targets, and what the change did |
| a form or a shop | `python3 ask.py line-kit --schema`: every choice with its range and unit, as a JSON Schema |
| Python | `from home import api`, then `api.calculate("line-kit", {"panel.wall": 0.15})` |
| a web page or Node | `page/engine.js`: the same formulas as JavaScript, in one file. `data()` in `view.py` shows what to hand it |
| an AI agent | the MCP server `mcp_server.py`, nine tools. Claude Code finds it in `.mcp.json` when it starts in this folder; from elsewhere: `claude mcp add portable-home -- python3 /path/to/mcp_server.py` |
| a 3D editor | `python3 ask.py line-kit --glb house.glb`: a file for Pascal, Blender or a browser, every part with its name |

`python3 ask.py --help` shows the rest: the best house for given wishes, the parts to order, the answers in words, the finite elements.

## Does it stand, stay warm, connect?

Strength is worked out twice. Formulas score every change at once. Finite elements solve the whole house, with a spring for every joint.
[docs/proof.md](docs/proof.md) puts both side by side and answers seven questions: how the walls stand, why the floor does not slip, how the
roof bears rain, snow and wind, how far insulation can go and what it costs, and how electricity, water and sewage are connected with the
least work. `python3 prove.py` works it all out again in about a minute.

![The line kit in a storm inland, in a storm at the coast and under snow, bent twenty times as much as it really does](docs/proof-house.svg)

## The houses

| | What it is |
|---|---|
| `line-kit` | Ordinary cold-store panels, one metre wide, in three lengths. Pins put them in place, upright rods hold them |
| `wool-floor-kit` | The same with mineral wool in the floor: the cheapest mix found |
| `warm-kit` | The same, as warm as it gets before its panels fill a container |
| `open-kit` | The same without posts, under a higher roof. For inland sites |
| `brick-kit` | The first kit, one pressed panel for floor, walls and roof. Kept for comparison: finite elements showed that its locks and bolts are too weak |
| `folding-house` | The older house of three hinged slices. Its strength was calculated elsewhere and is recorded, for comparison |

How they go together, and why: [docs/designs.md](docs/designs.md). What was tried and what failed: [docs/lessons.md](docs/lessons.md). What is settled:
[DECISIONS.md](DECISIONS.md).

## The goal

A home for two people that can be **reused, moved and afforded**. `targets.toml` says what that means: 38 targets in seven categories, each with its
reason, its source and an idea for reaching it. It is what counts if this table falls behind.

| Category | Main targets |
|---|---|
| 1. Stays put | A 45 m/s gust inland and 60 on the coast with a window broken; 3 kPa of snow; soft clay of 10 kPa; no concrete left behind |
| 2. Keeps weather out | The law's insulation for the coldest region; one 1.5 kW heater on a −15 °C night; one 2.3 kW air conditioner on a 35 °C day; no corner cold enough for mould; dry and airtight in a test |
| 3. Plugs in | One 32 A plug; no tradesperson and no cut panel at a move; connected in 4 person-hours; the pipe survives 12 hours of frost |
| 4. Fire safety | A certified semi-noncombustible (준불연) core; an alarm in every room and an extinguisher; a second way out |
| 5. Moves and repeats | Nothing over 50 kg; no crane; two people, two days up and one down; ten rebuilds with tight joints |
| 6. Lifetime cost | ₩0.8 M per m² standing; ₩1.0 M a move; ₩265,000 a month over its life |
| 7. Permission | At most 33 m² by the law's measure and at least 26 m² inside; 2.1 m of headroom; daylight; an engineer's signature |

![One cell for each target and design: which are met, reached on paper only, missed or unknown](docs/scores.svg)

The numbers behind it: [SCORES.md](SCORES.md), or `python3 check.py`.

## Improve it with an agent

Open the folder in a coding agent. It reads `AGENTS.md` (Claude Code reads it through `CLAUDE.md`). Then ask, for example:

- "Take the first must-have from the to-do list and work on it."
- "Let the line kit stand on soft clay, with an extra set like the one for the coast."
- "Bring the price below 0.9 million won a square metre. Show me each step, and what it costs elsewhere."
- "Which parts could go? Ask the finite elements, and get the building time under 16 hours."

Three things keep the work honest:

- **The targets are yours.** Agents are told not to touch `targets.toml` or `assumptions.toml`, and `check.py --ratchet` reports it if one does.
- **A calculation is not a proof.** Strength, airtightness, price and fire class stay "on paper" until a test, quote or certificate is in `evidence/`. Product data better than anything known to be on sale is refused.
- **Scores do not slip quietly.** `--ratchet` compares with `baseline.json`. A score may fall only with a written reason, which then stands in `SCORES.md`.
  GitHub checks the same: a pull request that changes a target fails on purpose, and you merge it yourself if you meant it;
  a push straight to the main branch only gets a warning.

You change a target like this: edit `targets.toml`, then `python3 check.py --accept --owner`.

## What this is not

It is a study, not a structural design and not legal advice. Nothing was built or tested. The strength of the panels comes from makers' sheets of
similar products. Prices are estimates within about 25 %, and no maker has quoted. Insulation limits, standard rents and the fire-class
rules were read on secondary pages, not in the official texts. Nobody should sleep in this house before a licensed engineer has
checked it and the ground screws have been pulled at the site.

## Licence

[MIT](LICENSE). Use the code, the designs and the texts in your own tools and houses, change them and sell them, as long as the copyright
notice goes along. It comes without any warranty, and it says nothing about patents: [these](docs/designs.md#patents-to-stay-clear-of) are the
ones to stay clear of. Documents by others in `evidence/` stay theirs.
