---
name: house-calculator
description: Price and check a small portable home. Use it when someone asks what a small house or cabin of a given size, wall thickness, window or roof costs, how much heat it loses, whether it stands a storm, snow or an earthquake, which mix is cheapest or warmest, or what parts to order. Also use it when another program (a 3D editor, a shop, a spreadsheet) needs the price, the specification, the parts list or a 3D model of such a house.
---

# House calculator

Choices go in; the total price, the specification, 38 targets, the parts list and the strength come out. Every number comes
from `home/*.py`. Never work one out yourself, and never guess one: run the calculator.

## Ask it

If the tools `calculate_house`, `compare_houses`, `find_best_house`, `prove_strength`, `answer_questions`, `list_parts`, `list_settings`,
`list_houses` and `save_model` are there (the server in `.mcp.json`), use them. Otherwise the same on the command line, from this folder, as JSON:

```
python3 ask.py                                              the houses to start from
python3 ask.py line-kit --settings                          what can be chosen, with ranges and units
python3 ask.py line-kit --set panel.wall=0.15 windows.count=4       price, specification, targets, and what the change does
python3 ask.py line-kit --set windows.count=4 --best price  the cheapest house with four windows that does everything it must (also: loss, hours, kg)
python3 ask.py line-kit --set panel.wall=0.15 --prove       the whole house in finite elements, about 15 seconds
python3 ask.py line-kit --questions                         walls, floor, roof, warmth, power, water, sewage in words
python3 ask.py line-kit --parts                             what to order
python3 ask.py line-kit --glb house.glb                     a 3D model for Pascal, Blender or a browser
```

## How to go about it

1. Start from the house in `designs/` that is nearest to the wish. `line-kit` if nothing else is said; `open-kit` for a room without posts,
   inland only; `warm-kit` for the least heating; `wool-floor-kit` for the lowest price.
2. Look up the settings' names and ranges with `--settings`. Lengths are metres (150 mm is `0.15`), shares are 0 to 1, colours are `#rrggbb`.
3. Change only what the person asked for. If the house then misses something it has to do, run `--best` with the same `--set`: what was chosen
   stays, and the search turns the rest.
4. If strength matters to the answer, run `--prove` for the site in question (`--site coast` within a few kilometres of the sea).

## How to answer

- Give the total price with the change against the start, then only the parts of the specification that moved.
- Say what the house now misses (`missed_ones`). Do not hide it behind the price.
- The prices are estimates within about 25 %, in won. No maker has quoted. Nothing was built or tested, and no engineer has signed it. Say so
  when someone is about to spend money or to live in it.
- An error is a sentence that says what does not fit, for example that no window may stand in a corner panel. Pass it on and suggest the nearest thing that fits.

To change a design or a formula, not only to ask: `AGENTS.md`.
