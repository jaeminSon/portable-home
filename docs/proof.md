# Why it stands, stays warm and connects easily

`python3 prove.py` writes this page from `designs/line-kit.toml`, the targets and the loads. Do not edit it by hand.

Strength is worked out twice. The formulas (`home/stays_put.py`) are quick and score the designs. The finite elements (`home/fem.py`, `home/whole.py`) cut the whole house into small pieces, 1,341 points with 2,490 springs for the joints, and let joints open, slip and press. The two share only the loads and the strength of each part. Where they differ, the formula has to be on the safe side; `tests/test_whole.py` lets it be lower by 0.02, and by a tenth more where a part uses less than 0.6 of its strength. A share is the load on a part over its strength, with load and safety factors in it: 1 is the limit.

## In short

| Question | Answer |
|---|---|
| [How do the walls stand?](#how-do-the-walls-stand) | The panels stand on steel, and steel rods pull the roof down on them. In a 45 m/s gust the most loaded place uses 92% of its strength. |
| [Why does the floor not slip?](#why-does-the-floor-not-slip) | It is screwed to the ground. Without its 12 screws a 22 m/s gust would push it away; with them it stands 46 m/s. |
| [How does the roof stand rain, snow and wind?](#how-does-the-roof-stand-rain-snow-and-wind) | It falls to both sides, its core is thick enough for weeks of snow, and rods tie it to the ground. Under 3 kPa of snow it uses 99% of its strength. |
| [How is the heat kept inside, and what is the most one can do?](#how-is-the-heat-kept-inside-and-what-is-the-most-one-can-do) | 130 mm of PIR in the walls, 190 in the roof, 120 in the floor. 37 W go out for every degree. |
| [How is electricity connected?](#how-is-electricity-connected) | One plug outside, and 0.6 person-hours inside. |
| [How does water come in?](#how-does-water-come-in) | Through one hose coupling: 0.5 person-hours. |
| [Where does the sewage go?](#where-does-the-sewage-go) | Out through the same hatch, by its own fall: 0.7 person-hours. |

## The house under load

![The finite-element house in a storm inland, in a storm at the coast and under snow](proof-house.svg)

In the storm the walls lean 19 mm inland and 20 mm at the coast. Under the snow the roof sags 9 mm. Inland every second joint of the eaves has no rod: there the edge lifts a little, and a stud at the ridge holds the panel instead.

## How do the walls stand?

The panels stand on steel, and steel rods pull the roof down on them. In a 45 m/s gust the most loaded place uses 92% of its strength.

- Each wall panel is a shelf between floor and roof: two steel skins 130 mm apart carry the bending, the core between them the shear.
- The roof is one stiff plate. It hands half of the wind on the long walls, 9 kN (the weight of 0.9 t), to each end wall.
- There every panel would like to tip over its lower corner. The rod at its other edge holds it back: 16 rods in all, 24 at the coast, each good for 33 kN.
- Rivets and pins at the head and the foot keep the panels from sliding.

| Share of strength used in the storm |  |
|---|---|
| End wall panel's foot, pressed at a corner | 92% |
| Rivets at the walls' heads and feet | 80% |
| Panel strips beside the door: skin | 58% |
| Wall panel at a corner: foam | 47% |
| Panel strips beside a window: skin | 45% |
| End walls, held square by their rods | 40% |

## Why does the floor not slip?

It is screwed to the ground. Without its 12 screws a 22 m/s gust would push it away; with them it stands 46 m/s.

- A 45 m/s gust pushes the house sideways with 41 kN (the weight of 4.2 t). 12 ground screws share it, 3.4 kN each, and use 88% of their strength.
- If the house only stood on wet ground, it would slide at 22 m/s, tip over at 31 and lift off at 40.
- A screw is a steel tube 76 mm thick and 2 m long. Each one is pulled with 15 kN before the floor goes on, and comes out again when the house moves.
- The floor panels lie on the steel tubes. Pins on the tubes hook into their steel edges, so none can slide off.

| Gusts, m/s |  |
|---|---|
| slides, if it only stood there | 22 |
| tips over, if it only stood there | 31 |
| lifts off, if it only stood there | 40 |
| what it must stand | 45 |
| what it stands with its screws | 46 |

## How does the roof stand rain, snow and wind?

It falls to both sides, its core is thick enough for weeks of snow, and rods tie it to the ground. Under 3 kPa of snow it uses 99% of its strength.

- Rain: the roof falls 8 cm in every metre. When 3 kPa of snow has lain on it for weeks, its panels sag 16 mm and 4.9 cm in a metre are left at the eaves, so no water stands on it.
- Snow: the core carries it across to the walls and the middle. It uses 99% of its strength, counted for snow that lies for weeks, when foam holds only 50% of what it holds for a minute.
- Wind: a 45 m/s gust lifts the roof with 57 kN (the weight of 5.8 t), and the roof weighs only 0.7 t. The upright rods hold the rest down and use 40% of their strength.
- Down the middle a steel beam on 2 posts carries it, and a steel stud at every seam holds it on the beam.

| Share of strength used |  |
|---|---|
| Snow. Roof panel: foam, for weeks | 99% |
| Snow. Middle beam | 87% |
| Snow. Middle post | 85% |
| Snow. End wall under the middle beam's end | 62% |
| Storm. Pins at the roof panels' corners | 94% |
| Storm. End walls, held square by their rods | 40% |
| Storm. Ridge studs | 19% |

## How is the heat kept inside, and what is the most one can do?

130 mm of PIR in the walls, 190 in the roof, 120 in the floor. 37 W go out for every degree.

- For every degree between inside and outside 36.6 W go out. That is 2,371 kWh in a winter in Seoul: about 218 thousand won with the heat pump, 545 with a plain heater.
- The most that still fits: 27.8 W, 24% less, for 3.3 million won more. Then a panel gets too heavy for two people or the container is full: walls 170 mm, roof 190, floor 170, windows 0.7 W/m²K, a fan that gives back 90%.
- The cheapest next step is a better fan: 100 thousand won for each W. Over 20 years a W saved is worth 97 thousand won with the heat pump and 244 with a plain heater. So more insulation pays with a plain heater only.
- Near every edge a slot cuts the inside skin, so no sheet of steel runs from the cold into the room. On the design night the coldest corner stays at 13.8 °C. The law asks for 0.17, 0.15 and 0.18 W/m²K in wall, roof and floor.

![W for each degree by million won more](proof-warmth.svg)

| Where the heat goes, W for each degree |  |
|---|---|
| windows and door | 8.5 |
| walls | 8.0 |
| air | 6.2 |
| floor | 5.4 |
| joints | 4.9 |
| roof | 3.6 |

## How is electricity connected?

One plug outside, and 0.6 person-hours inside.

- The house draws 19 A on the coldest night. One cable of 6 mm² with a plug brings that, up to 46 m from the site's box; beyond that the lights would dim.
- Inside, the sockets sit in a skirting duct whose pieces plug into each other, with a box of breakers beside the door. No wire runs in a panel, so a panel can stand anywhere.
- The site's own box and its earth rod are an electrician's work, once.

| Person-hours at every move |  |
|---|---|
| Power: one 32 A plug | 0.2 h |
| Inside wiring: skirting duct with plug-in sockets and lights | 0.6 h |
| Inside wiring: tubes in the panels, wires pulled on site | 10.0 h |

## How does water come in?

Through one hose coupling: 0.5 person-hours.

- One hose coupling in the floor hatch joins the house to the site's tap. Every pipe inside comes ready with kitchen and bathroom.
- A valve lets the pipe run empty when the water stops, so frost finds nothing to burst.
- A 16 mm pipe brings 12 litres a minute over 112 m before a bar of pressure is lost.
- On the ground the pipe lies in foam with a heating cable. Each metre takes 1 minute for two people and 12,000 won once.

| Person-hours at every move |  |
|---|---|
| Water: riser with a hose coupling, through the floor hatch | 0.5 h |

## Where does the sewage go?

Out through the same hatch, by its own fall: 0.7 person-hours.

- A 100 mm pipe with a rubber coupling falls 1 in 80 to the site's sewer. From 0.4 m above the ground that reaches 20 m, if the sewer's inlet lies at the ground.
- A pump box under the floor and a 32 mm hose need no fall, reach 100 m and take less work for every metre. The pump costs 700,000 won and needs power.
- Right beside the site's sewer the least work is the pump, by a little. The kit takes the pipe all the same while it reaches: it needs no power, has nothing that wears out and costs 700,000 won less.
- Where no sewer is near, a tank or a small treatment plant is the site's part, with its own permit. It is not in the price.

![person-hours by metres to the sewer](proof-sewage.svg)

| Person-hours at every move |  |
|---|---|
| Sewage: 100 mm drain with a rubber coupling, through the floor hatch | 0.7 h |
| Sewage: pump box with a 32 mm hose, through the floor hatch | 0.4 h |

## By hand and by finite elements

Every kind of part of the line kit, at its worst place and under its worst load. More than 1 is too much.

| Part | Inland: by hand | finite elements | in the | Coast: by hand | finite elements | in the |
|---|---|---|---|---|---|---|
| Wall panels: skin | 0.92 | 0.70 | storm, windows whole | 0.90 | 0.86 | storm |
| Wall panels: foam | 0.47 | 0.33 | storm | 0.83 | 0.58 | storm along the house |
| Panels round the openings | 0.58 | 0.55 | storm | 0.93 | 0.84 | storm |
| Rivets at the walls' heads and feet | 0.80 | 0.74 | storm | 0.89 | 0.83 | storm |
| Pins at the roof panels' corners | 0.94 | 0.88 | storm | 0.80 | 0.77 | storm |
| Roof panels: skin | 0.80 | 0.41 | storm | 0.68 | 0.62 | storm |
| Roof panels: foam | 0.99 | 0.99 | snow | 0.99 | 0.98 | snow |
| Floor panels: skin | 0.40 | 0.39 | crowd | 0.40 | 0.40 | crowd |
| Floor panels: foam | 0.63 | 0.60 | crowd | 0.63 | 0.60 | crowd |
| Middle beam | 0.87 | 0.57 | snow | 0.87 | 0.56 | snow |
| Posts | 0.85 | 0.79 | snow | 0.85 | 0.78 | snow |
| Base tubes | 0.68 | 0.43 | crowd | 0.68 | 0.43 | crowd |
| Tubes under the end walls | 0.36 | 0.27 | storm, windows whole | 0.39 | 0.38 | storm |
| Upright rods | 0.40 | 0.28 | storm | 0.38 | 0.38 | storm |
| Ridge studs | 0.19 | 0.18 | storm | 0.17 | 0.18 | storm |
| Steel over the panels' edges | 0.37 | 0.31 | storm | 0.50 | 0.48 | storm |
| Ground screws, pulled | 0.86 | 0.82 | storm | 0.75 | 0.67 | storm, windows whole |
| Ground screws, bent | 0.88 | 0.67 | storm | 0.82 | 0.72 | storm, windows whole |
| Frames round the openings | – | 0.16 | storm | – | 0.27 | storm |
| Angles at the walls' heads and feet | – | 0.05 | storm | – | 0.09 | storm |
| Pins between the end walls' panels |  |  |  | 0.93 | 0.92 | storm |

The other kits. Wherever a formula is clearly lower than the finite elements, the kit fails at that site by hand as well:

| Kit | Site | Most used part, by hand / finite elements |  | Where the formula is the lower one |
|---|---|---|---|---|
| Brick kit | inland | roof bolts: **1.86** / **1.84** | **too much** | roof panels: foam **1.31** / **1.35**; upright rods 0.33 / 0.68 |
| Brick kit | coast | roof bolts: **3.31** / **3.45** | **too much** | roof bolts **3.31** / **3.45**; roof panels: foam **1.31** / **1.35**; floor panels: foam 0.44 / 0.64; upright rods 0.61 / **1.28**; ground screws, bent 0.64 / 0.70 |
| Open kit | inland | roof panels: foam: 0.98 / 0.98 | stands | none |
| Open kit | coast | rivets at the walls' heads and feet: **1.37** / **1.32** | **too much** | wall panels: skin **1.03** / **1.05**; ground screws, pulled 0.68 / 0.77 |
| Warm kit | inland | roof panels: foam: 0.98 / 0.97 | stands | none |
| Warm kit | coast | roof panels: foam: 0.98 / 0.97 | stands | none |
| Wool-floor kit | inland | roof panels: foam: 0.99 / 0.99 | stands | none |
| Wool-floor kit | coast | roof panels: foam: 0.99 / 0.98 | stands | none |

## What could go, and what could not

A part that carries nothing should not be carried. So each kind of part was taken out of the finite-element house, one at a time, and the storms came again (`python3 prove.py --leave-out`):

| What is different | Site | Most used part in the storm | Leans | So |
|---|---|---|---|---|
| As designed: rods at every second joint, ridge studs at the joints between | inland | 0.88, pins at the roof panels' corners | 19 mm |  |
| A rod and a stud at every joint | inland | 0.81, ground screws, pulled | 16 mm | Eight rods, eight plates and three studs more help little. **Left out.** |
| Rods and studs left out at the same joints | inland | **3.09**, wall panels' heads, riveted | 37 mm | A roof panel then hangs on one end only. **Never like this.** |
| Pinned plates between the end walls' panels added | inland | 0.87, pins at the roof panels' corners | 15 mm | They change little inland. **Left out.** |
| No rods along the long walls | inland | **2.72**, wall panels: skin | 147 mm | Needed. |
| No rods on the end walls | inland | **1.48**, pins at the roof panels' corners | 71 mm | Needed. |
| No ridge studs | inland | **3.85**, wall panels' heads, riveted | 61 mm | Needed. |
| As designed: a rod and a stud at every joint, plates between the end walls' panels | coast | 0.92, pins between the end walls' panels | 20 mm |  |
| Rods at every second joint, studs between | coast | **1.57**, pins at the roof panels' corners | 25 mm | Needed: the coast set brings the missing ones. |
| No rods along the long walls | coast | **4.31**, wall panels: skin | 247 mm | Needed. |
| No rods on the end walls | coast | **nothing holds it** |  | Needed. |
| No plates between the end walls' panels | coast | **1.30**, wall panels: skin | 27 mm | Needed. |
| No pins in the plates over the rods | coast | **1.10**, wall panels' heads, riveted | 23 mm | Needed. |
| No rivets at the walls' feet | coast | **3.30**, panels round the openings: skin | 645 mm | Needed. |
| No strips in the corners | coast | 0.90, panels round the openings: skin | 20 mm | They carry nothing. They stay as seals. |

The first kit has 262 pieces to handle and takes two people 23.9 h. This one has 155 and takes 17.1 h. What went, and what does its work now:

| Part of the first kit | Count | Why it can go |
|---|---|---|
| Cam locks in the panels' edges | 500 | Pins put each panel in its place, rods press the house together. They were also overloaded in a storm. |
| Bolts through floor and roof panels | 84 | 2.1 h of work, a hole through the insulation each, and overloaded in a storm. |
| Roof cover with battens | 1 | The panels' own steel is the roof, with a fall of 8%. The cover took 1 h at every move. |
| Skirt and its wedges | 1 | The floor's steel edge ends in a drip. Saves 44 minutes. |
| Strips under and over the walls | 22 | Riveted on in the factory. Saves 66 minutes. |
| Eaves rail | 1 | The roof panels' own steel edge does it. With the rods it took 2.2 h; the rods alone take 0.8. |
| Diagonal rods in the end walls | 4 | They crossed the door. The upright rods hold the end walls square. |
| Panels cut to a narrower width | 4 | Two plain corners instead of a pinwheel, and a length in whole metres. |
| Posts at the ends of the middle beam | 2 | The end walls carry the beam's ends. |

## What this does not show

- **Nothing here is a test.** The strength of the panels comes from makers' sheets of similar products. The chosen maker's own sheet, a pulled ground screw, a pin in its steel edge and one loaded panel have to confirm it.
- **Rain and air.** No calculation shows that the joints keep out driving rain, or how much air leaks. That needs a wall and a roof edge under a spray and in front of a fan.
- **Ten rebuilds.** How holes, seals and rivets look after ten moves is unknown.
- **Wind from a corner** is not calculated, only from the side and from the end, with the pressures the European code gives for these.
- **Soft ground.** Under 54 kPa of clay strength the screws need more length, more of them, or mats.
- **How the steel behaves beyond its limit** is left out: the elements are elastic, joints may open and slip, and a skin counts as lost as soon as it would wrinkle.
- **An engineer** has to repeat this with the full Korean code (KDS 41) and sign it.
