# Scores

Written by `python3 check.py --accept`. Do not edit by hand. `python3 view.py` shows the same as a page.

![One cell for each target and design](docs/scores.svg)

**met**: the number is reached and shown well enough. **on paper**: reached in a calculation, not yet in a test, quote or certificate. **missed**: not reached. **unknown**: nobody has measured or decided it.

- **brick-kit**: 15 met, 1 on paper, 19 missed, 3 unknown, of 38. Must-haves met: 14 of 33.
- **folding-house**: 12 met, 7 on paper, 16 missed, 3 unknown, of 38. Must-haves met: 12 of 33.
- **line-kit**: 23 met, 6 on paper, 6 missed, 3 unknown, of 38. Must-haves met: 22 of 33.
- **open-kit**: 23 met, 5 on paper, 7 missed, 3 unknown, of 38. Must-haves met: 22 of 33.
- **warm-kit**: 23 met, 6 on paper, 6 missed, 3 unknown, of 38. Must-haves met: 22 of 33.
- **wool-floor-kit**: 23 met, 6 on paper, 6 missed, 3 unknown, of 38. Must-haves met: 22 of 33.

## Stays put

Anchors, frame and roof as one chain, against wind, snow, earthquake and soft ground.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Gust it stands inland, a window broken `gust_inland` | >= 45 m/s | 33.0 **missed** | 60 on paper | 46.4 on paper | 50.4 on paper | 46.4 on paper | 46.4 on paper |
| Gust it stands on the coast, a window broken `gust_coast` | >= 60 m/s | 33.0 **missed** | 61 on paper | 62.3 on paper | 50.9 **missed** | 62.1 on paper | 62.3 on paper |
| Snow it carries `snow` | >= 3 kPa | 2.26 **missed** | 3.50 on paper | 3.02 on paper | 3.05 on paper | 3.05 on paper | 3.02 on paper |
| People the floor carries `floor_load` | >= 2 kPa | 3.71 met | 5.60 met | 3.16 met | 3.16 met | 3.09 met | 3.10 met |
| Share of its strength an earthquake uses `quake` | <= 1 | 0.653 met | 0.250 met | 0.347 met | 0.267 met | 0.354 met | 0.347 met |
| Softest clay it can stand on `soft_ground` | <= 10 kPa | 50.4 **missed** | 10 met | 54.0 **missed** | 48.7 **missed** | 55.1 **missed** | 54.7 **missed** |
| Concrete or waste left in the ground `left_behind` | <= 0 kg | 0 met | 0 met | 0 met | 0 met | 0 met | 0 met |

## Keeps weather out

Cold, heat, rain, damp and mould.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Heat through a wall panel `u_wall` | <= 0.170 W/m2K | 0.172 **missed** | 0.172 **missed** | 0.166 met | 0.166 met | 0.131 met | 0.166 met |
| Heat through the roof `u_roof` | <= 0.150 W/m2K | 0.173 **missed** | 0.109 met | 0.115 met | 0.087 met | 0.112 met | 0.115 met |
| Heat through the floor `u_floor` | <= 0.180 W/m2K | 0.168 met | 0.167 met | 0.175 met | 0.175 met | 0.129 met | 0.176 met |
| Heat needed on a -15 °C night `cold_night` | <= 1.50 kW | 1.43 met | 1.56 **missed** | 1.28 met | 1.26 met | 0.980 met | 1.28 met |
| Cooling needed on a sunny 35 °C day `hot_day` | <= 2.30 kW | 2.52 **missed** | 1.75 met | 2.25 met | 2.24 met | 2.16 met | 2.25 met |
| Coldest inside corner on that night `coldest_corner` | >= 12.6 °C | 14.0 met | 11.4 **missed** | 13.8 met | 14.2 met | 14.1 met | 13.8 met |
| Air leaking at 50 Pa `airtight` | <= 3 /h | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown |
| Wind pressure in a spray test, dry inside `rain` | >= 500 Pa | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown |

## Plugs in

Electricity, water, sewage, air conditioning and fresh air, connected again after every move.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Current with everything on, on that cold night `amps` | <= 32 A | 18.0 met | 18.3 met | 19.2 met | 19.1 met | 18.1 met | 19.2 met |
| Tradesperson's jobs and panel cuts at a move `trades` | <= 0 | 1 **missed** | 1 **missed** | 0 met | 0 met | 0 met | 0 met |
| Work to connect everything after a move (aim) `hookup_hours` | <= 4 person-hours | 6.30 **missed** | 6.30 **missed** | 2.90 on paper | 2.90 on paper | 2.90 on paper | 2.90 on paper |
| Hours at -15 °C until the water pipe freezes `frost` | >= 12 h | 2.75 **missed** | 2.75 **missed** | 168 met | 168 met | 168 met | 168 met |
| Fresh air from the fan `fresh_air` | >= 0.500 /h | 0.379 **missed** | 0.394 **missed** | 0.609 met | 0.566 met | 0.614 met | 0.609 met |

## Fire safety

Materials that do not feed a fire, alarms and a second way out. Distance to neighbours is a site check.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Panel core certified semi-noncombustible `core` | is yes | yes on paper | yes on paper | yes on paper | yes on paper | yes on paper | yes on paper |
| Smoke alarms and extinguishers missing `fire_kit` | <= 0 | 2 **missed** | 2 **missed** | 0 met | 0 met | 0 met | 0 met |
| Ways out big enough to climb through `exits` | >= 2 | 7 met | 3 on paper | 6 met | 6 met | 6 met | 6 met |

## Moves and repeats

Weight, truck, hours, and joints that survive many rebuilds.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Heaviest piece `lift` | <= 50 kg | 48.7 met | 1,670 **missed** | 42 met | 43.8 met | 42 met | 46.8 met |
| Crane time at a move `crane` | <= 0 h | 0 met | 2 **missed** | 0 met | 0 met | 0 met | 0 met |
| Two people put it up, anchors included (aim) `up_hours` | <= 16 h | 23.9 **missed** | 10 on paper | 17.1 **missed** | 17.4 **missed** | 17.1 **missed** | 17.1 **missed** |
| Two people take it down, anchors out (aim) `down_hours` | <= 8 h | 13.3 **missed** | 8 on paper | 9.43 **missed** | 9.66 **missed** | 9.43 **missed** | 9.43 **missed** |
| Everything on the truck `load` | <= 5,000 kg | 3,967 met | 4,990 met | 3,376 met | 3,604 met | 3,534 met | 3,633 met |
| Fits a 20-foot container (aim) `container` | is yes | yes met | no **missed** | yes met | yes met | yes met | yes met |
| Rebuilds in a test, joints still tight `rebuilds` | >= 10 | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown | ? unknown |

## Lifetime cost

Buying it, moving it and keeping it, for the empty shell on its anchors. No land, energy, kitchen, toilet, fan or air conditioner.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Price, standing on its anchors `price_m2` | <= 0.800 million won/m2 | 1.08 **missed** | 1.58 **missed** | 0.913 **missed** | 0.965 **missed** | 1.02 **missed** | 0.897 **missed** |
| One move, with a paid crew (aim) `move_cost` | <= 1 million won | 2.41 **missed** | 2.10 **missed** | 1.87 **missed** | 1.90 **missed** | 1.87 **missed** | 1.87 **missed** |
| Cost per month over its life `month_cost` | <= 265 thousand won | 318 **missed** | 390 **missed** | 246 on paper | 256 on paper | 264 on paper | 243 on paper |

## Permission

What the law lets two people stay in.

| Target | At | brick-kit | folding-house | line-kit | open-kit | warm-kit | wool-floor-kit |
|---|---|---|---|---|---|---|---|
| Floor area by the law's measure `area_law` | <= 33 m2 | 35.5 **missed** | 33.6 **missed** | 32.5 met | 32.5 met | 32.6 met | 32.5 met |
| Floor area inside `room` | >= 26 m2 | 33.9 met | 32.2 met | 31.0 met | 31.0 met | 30.7 met | 31.0 met |
| Lowest headroom `headroom` | >= 2.10 m | 2.26 met | 2.32 met | 2.30 met | 2.30 met | 2.30 met | 2.30 met |
| Window area for each m2 of floor `daylight` | >= 0.100 | 0.188 met | 0.310 met | 0.174 met | 0.174 met | 0.176 met | 0.174 met |
| A structural engineer has signed it off `engineer` | is yes | no **missed** | no **missed** | no **missed** | no **missed** | no **missed** | no **missed** |

## Losses accepted, and why

- brick-kit, `gust_inland`: on paper (47.2) became missed (33.0). The first formulas were too kind. Finite elements of the whole house showed that the cam locks and the bolts through the roof panels are overloaded in a storm, and that foam under weeks of snow holds only part of its short-time strength.
- brick-kit, `gust_coast`: on paper (63.0) became missed (33.0). The first formulas were too kind. Finite elements of the whole house showed that the cam locks and the bolts through the roof panels are overloaded in a storm, and that foam under weeks of snow holds only part of its short-time strength.
- brick-kit, `snow`: on paper (3.14) became missed (2.26). The first formulas were too kind. Finite elements of the whole house showed that the cam locks and the bolts through the roof panels are overloaded in a storm, and that foam under weeks of snow holds only part of its short-time strength.
