# Instructions for coding agents

This repository is the calculator behind a home for two people that can be **reused, moved and afforded**. Choices go in; the total price, the
specification, the parts and a structural proof come out, for people and for other tools (D-8). `targets.toml` says in numbers what a good house is.
`designs/*.toml` are the houses. Your work is to make a design meet more targets, honestly, or to make the calculator truer or easier to use.

Only a question about a house ("what does it cost with thicker walls?")? Do not change anything: `.claude/skills/house-calculator/SKILL.md` says how to ask.

## Commands

No packages to install; Python 3.11 or newer. With `node` on the computer the tests also compare the page's JavaScript.

```
python3 check.py                            all designs side by side
python3 check.py line-kit --todo            open targets, must-haves first, with ideas
python3 check.py line-kit --why TARGET      what a number is made of
python3 check.py line-kit --set panel.wall=0.15 windows.count=4      try without editing
python3 ask.py line-kit --best price        the cheapest house that does everything it must (or: loss, hours, kg)
python3 ask.py line-kit --set panel.wall=0.15 --prove      the same house in finite elements, nothing written (15 seconds)

python3 -m unittest                         tests, about half a minute
python3 check.py --ratchet                  fails if a score fell or a target or assumption changed
python3 check.py --accept                   lock better scores in (writes baseline.json, SCORES.md and docs/scores.svg)
python3 prove.py                            solve every kit in finite elements and write docs/proof.md (a minute)
python3 prove.py --leave-out                then: which parts could go (another minute)
python3 view.py                             the page: the house in 3D, sliders, price, specification, proof
```

## The loop

1. Take one open target from `--todo`. Must-haves come first. If the user named a category, stay in it.
2. Read `DECISIONS.md`, `docs/lessons.md` and `docs/designs.md`: many ideas were already tried, and some failed for reasons that are easy to miss.
3. Look at `--why TARGET`, then try changes with `--set`. Watch what else moves: weight, price, hours, heat.
4. Edit the design file. To try something quite different, add a new file in `designs/` that starts with
   `extends = "line-kit"` and holds only the differences.
5. If a design, a product, a load or a strength formula changed, run `prove.py` and `prove.py --leave-out`. Tests compare `docs/proof.json` with the files.
6. Run the tests and `--ratchet`. When nothing got worse, run `--accept`.
7. Write down what you learned in `docs/lessons.md`, failures too: one bullet, with the number that decided it.
8. Run `python3 view.py --no-open`, look at the house if you can, and give the user `view.html`. Drawing it has found mistakes that no number showed.

## Rules

- **`targets.toml` and `assumptions.toml` are the owner's.** Do not edit them unless the user asks for that change in so
  many words. If a target looks wrong, say so and say why. Never run `--accept --owner` on your own.
- **Do not claim proof you do not have.** `tested`, `quoted` and `certified` need a real document in `evidence/`, given by
  the user. Never write one yourself. Finite elements are a calculation too.
- **Do not improve a score by calculating more kindly.** A formula may change only when the old one was wrong or left
  something out. Then add a test with a case worked by hand, and say what it changed. If a score falls because a calculation got
  better, that is good work: `python3 check.py --accept --because "what was wrong"`.
- **Formula and finite elements must agree.** Where the finite elements find more than the formula, the formula is wrong until shown otherwise.
- **Every improvement has a price.** If a new part or setting has no weight, no cost or no working time in the model, add them.
- **Only things one can buy.** A new product goes into `catalog.toml` with its price and a source, or the word "estimate".
  `ON_SALE` in `home/kit.py` holds the believable ranges; widen one only with a product's data sheet.
- **One house for real people.** Do not trade safety, light, headroom or space for a better number elsewhere.
- **What is settled stays settled.** `DECISIONS.md` lists it. Everything else is open.
- **Do not edit what checks you.** Only `--accept` writes `baseline.json`, `SCORES.md` and `docs/scores.svg`; only `prove.py` writes `docs/proof.*`.
  A test changes only when what it says is wrong, and then your summary says so.
- Say clearly what is calculated, what is guessed and what is unknown.
- Keep personal details out of the repository: names, addresses, phone numbers, prices with a maker's name on them unless the
  user agrees.

## Where things are

| Path | What |
|---|---|
| `targets.toml` | the 38 targets, why each number, where it comes from, an idea for reaching it; checks for the site |
| `assumptions.toml` | weather, loads, prices, working times, years: the same for every design |
| `catalog.toml` | what can be bought: panel cores, rods, pins, drains, coolers, with sources |
| `designs/line-kit.toml` | the main house, every setting with its unit. `wool-floor-kit`, `warm-kit` and `open-kit` hold only what differs |
| `designs/brick-kit.toml`, `folding-house.toml` | the first kit, and the older folding house (recorded, not calculated here); for comparison |
| `home/kit.py` | from a design file to sizes, counts, parts and weights |
| `home/stays_put.py` `weather.py` `services.py` `fire.py` `moves.py` `cost.py` `permission.py` | one per category; each `read()` returns the readings for its targets |
| `home/fem.py` `whole.py` | finite elements, and the whole house in them |
| `home/proof.py` `leave_out.py` `report.py` `drawing.py` | formula against finite elements; which parts could go; `docs/proof.md` and its pictures |
| `home/heatflow.py` `joint_table.py` `joints.json` | heat through the joints in two dimensions; `prove.py --joints` works the table out again |
| `home/spec.py` `answers.py` `best.py` | the specification; seven questions answered in words; the search for better mixes |
| `home/settings.py` | what can be chosen, with ranges, steps and units. The page, `ask.py`, the MCP server and the search all read this list |
| `home/api.py`, `ask.py`, `mcp_server.py`, `.mcp.json`, `.claude/skills/` | the doors for other tools: one set of functions, reached in three ways |
| `home/shape.py` `glb.py` | the house as solids: where each part stands, when it goes up, which checks are about it; the same as a 3D file |
| `home/translate.py`, `page/engine.js` | turns the formulas into the page's JavaScript. `engine.js` is written by it, never by hand |
| `view.py`, `page/` | the page: `app.js` what one sees and sets, `scene.js` the 3D view, `ui.js` its building blocks. No formula of the house belongs here |
| `home/score.py` `picture.py` | statuses, evidence, comparison with the baseline; the picture of the scores |
| `DECISIONS.md` | what is settled |
| `docs/designs.md` | how the houses go together and why, what is weak, and patents to stay clear of |
| `docs/lessons.md` | what was tried and why it failed or worked |
| `docs/pascal.md` | what a large 3D editor for buildings does, and what we took from it |

## How to change things

- **A new setting:** add it to `designs/line-kit.toml` and `designs/brick-kit.toml` with a comment on its unit, use it in the module, give it weight, cost and time.
  Add it to `tests/study_kit.toml` with the value that changes nothing: that file is a frozen copy of the first kit, which tests compare with an
  independent calculation, so do not tune it. If one can see it, draw it in `home/shape.py`. With a line in `home/settings.py` it has a slider on the page,
  a place in `ask.py` and a turn in the search.
- **A new product:** a table in `catalog.toml`. A panel core or a rod named there can be chosen at once; another drain, cooler or fan also needs its option in `home/settings.py`.
- **A new part that carries something:** weight and price in `Kit.parts()`, minutes in `home/moves.py`, a check in `home/stays_put.py` with a hand-worked test, the part itself in
  `home/whole.py`, a row in `PAIRS` in `home/proof.py`, a drawing in `home/shape.py`. Then `prove.py`: if the house stands as well without it, leave it out.
- **Something extra for some sites only** (soft ground, for example): like the coast set, with its own price, weight and hours. See `coast_set` in `home/cost.py`.
- **Another door for other tools:** through `home/api.py`, never past it.
- **Python that becomes JavaScript:** the modules in `MODULES` in `home/translate.py` use plain functions, lists, dictionaries and f-strings only. Join lists as `[*a, *b]`, and write
  `lambda x: k.method(x)` instead of passing `k.method`. The translator stops with a sentence at anything it cannot turn.
- **Evidence:** put the file in `evidence/`, then in the design:

  ```toml
  [reading.airtight]
  value = 2.6
  proof = "tested"
  file = "evidence/2027-03-blower-door.md"
  note = "mock-up of two walls and a roof edge, after three rebuilds"
  ```

  A `[reading.*]` table replaces the calculated number, so use it only for something better than the calculation.
- **A new target:** the owner's decision. Propose the block for `targets.toml` in your answer.

## Statuses

`met`: reached, with the proof the target asks for. `on paper`: reached, but only in a calculation or a plan. `missed`: not
reached. `unknown`: nobody has measured or decided it. Going from unknown to missed is not a step back.

## Done means

Tests pass, `--ratchet` passes, `SCORES.md` and `docs/proof.md` are fresh, lessons are written, and your summary names the targets that moved, what
got worse in exchange, and what is still only on paper.
