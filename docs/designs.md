# The designs

- [Line kit](#line-kit): the main one, and [three variants](#three-variants)
- [Brick kit](#brick-kit): the first kit, for comparison
- [Folding house](#folding-house): older still, for comparison
- [Patents to stay clear of](#patents-to-stay-clear-of)

## Line kit

![The line kit taken apart](line-kit.svg)

**The idea: pins locate, rods hold.** A pin puts every panel in its place and keeps it from sliding. Upright steel rods outside the walls run from the eaves to the base and
press roof, walls and floor together. No lock, no screw and no bolt goes through a panel. That saves work at every move and keeps the insulation whole: only the thin ridge studs carry a little cold inside.

**The panels.** Ordinary cold-store panels, 1.00 m wide, as they come off a continuous line: PIR foam between two 0.5 mm steel skins. Three lengths and no narrower ones: 16 for the
floor (2.13 m, 120 mm thick), 16 for the roof (2.14 m, 190 mm), 24 for the walls (2.30 m, 130 mm). The heaviest weighs 40 kg; the door, with 42, is the heaviest thing to carry. The factory adds:

| Where | What | Why |
|---|---|---|
| Outer ends of floor and roof panels | Folded steel channel, 1.5 mm | It hands the wall's load past the soft foam, the pins hook into it, and it ends in a drip, so the house needs no skirt |
| Their inner ends | A block of hard foam, 40 mm | They rest on the middle beam and the middle tube there |
| Feet and heads of wall panels | Steel angle with 24 rivets a metre, 60 mm tall, 120 mm on the end walls, on a plastic cap | Pins go through it. The tall one spreads what rods and wind put on a panel's corners |
| Inner corners of roof and floor panels | Small steel plate under the skin, with a hole | For the pins of the ridge studs and the middle tube |
| Beside every edge | A slot in the inside skin | No sheet of steel runs from the cold into the room |
| Panels with a window or the door | Glass-fibre frame, second skins beside the opening | The strips beside the opening carry what the opening took away |

**How it goes up.** Two people, 17 hours (`python3 check.py line-kit --why up_hours`):

1. 12 ground screws in three lines, one every 2.67 m. Nothing is dug and nothing poured. 4 hours, the longest step.
2. Three lines of 100 × 100 × 3.2 mm steel tube on the screws, levelled, and a 75 × 75 mm tube under each end wall.
3. Floor panels across the tubes, two abreast, each on its pins.
4. Wall panels on the floor's steel edge. The long walls run the whole length, the end walls stand between them. The end walls' panels come cut to the roof's slope.
5. Two posts down the middle, and a beam of the same tube on them. The end walls carry its ends.
6. Roof panels, wound up with a hand-cranked lift, falling 8 % to both long walls. Stainless studs on the beam and a cap close the ridge.
7. 16 upright M10 rods. Each has a folded plate with two pins on top, which holds the two roof panels beside it, and one nut on disc springs.
8. Windows, door, loose floor boards. Power, water and sewage come in through one hatch in the floor, fan and air conditioner through sleeves in a wall.

**What carries what**

- *Wind on a long wall.* Every panel stands like a shelf between floor and roof. The roof is one stiff plate and hands the push to the two end walls. There each panel would like to tip over its
  lower corner, and the rod at its other edge holds it back.
- *Wind lifting the roof.* Rods at the eaves, studs at the ridge.
- *Snow.* Half goes to the long walls, half to the middle beam, its two posts and the longer screws under them. The roof's thickness comes from here: foam under weeks of snow holds half of what it holds for a minute.
- *Slipping.* Pins hold floor to tubes and walls to floor. Below, the ground screws bend a little and pass it to the ground.

**Rods at every second joint.** Inland a rod stands at every second joint of the long walls and a ridge stud at the joints between, so every roof panel is pinned at two opposite
corners. That is as strong as it needs to be, with eight rods and three studs fewer.

**The coast set.** For a site at the sea: eight more rods with plates, three more studs, pinned plates across the joints of the end walls, and longer ground screws, two at each corner. 2.4 million won, 209 kg, 1.9 hours.
The kit itself stays the same.

**Connections.** Right beside the site's own connections everything together takes 2.9 person-hours and no tradesperson: one plug, one hose coupling, one drain, an air conditioner in one piece, a fan, and
wiring in a skirting duct that plugs together. Every metre further adds one minute of work for the cable, two for the water pipe, and twelve for a drain that falls by itself or two for a pumped one.

**Weak or open**

- **Soft ground.** The middle screws are pressed so hard by the snow that they need clay of about 54 kPa; the target is 10. A set of buried mats, as the folding house has them, is the likely answer. Nobody has worked it out for this kit.
- **The roof's foam has nothing to spare** under 3 kPa of snow: 0.99 of its strength. The strength comes from another maker's sheet. Ask for the declared shear strength under long loads before ordering.
- **Price.** 0.91 million won a square metre against 0.80. No mix of the present parts gets below about 0.90; quotes may.
- **Hours.** 17.1 to put it up and 9.4 to take it down, against 16 and 8. The screws are a quarter of it. The minutes are estimates.
- **The coldest night.** The air conditioner's maker gives 1.2 to 1.3 kW of heat at such temperatures, and the house needs 1.28. Keep a small plain heater ready.
- **Rain and air.** Nobody has sprayed a joint or measured a leak.
- **Ten moves.** Whether holes, seals and pins stay tight is unknown.
- **Fire class.** Ordinary cold-store panels do not have the semi-noncombustible (준불연) approval. Ask for it.

### Three variants

They share the line kit's parts and hold only their differences in their files.

- **Wool-floor kit:** mineral wool, 210 mm, in the floor instead of 120 mm of PIR. About half a million won cheaper, the lowest price found. Its floor panels weigh 47 kg.
- **Warm kit:** 165 mm walls and floor, 195 mm roof, the best windows on sale, a fan that gives back 90 % of the heat. It loses 28 W for every degree instead of 37, for 3.1 million won more.
- **Open kit:** no posts and no beam. The two roof slopes, 25 % steep, lean on each other, and a steel tube across the eaves at every joint keeps them from sliding apart. The slopes press on each other with the
  whole snow, so they are 250 mm thick, with steel plates behind their edges at the eaves and a rod at every joint. For inland sites: at the sea the rivets of its end walls would carry 1.37 times their strength.

## Brick kit

One panel, 1.15 × 2.30 × 0.125 m and 44 kg, pressed one at a time in a mould, makes the floor, the walls and the roof: 50 of them, held together by cam locks in their edges, 84 bolts through roof and floor, a steel rail with rods
at the eaves and a cover over the whole roof.

It was the first kit. Finite elements then showed what its formulas had missed: in the storm its roof bolts carry 1.9 times their strength inland and 3.3 at the coast, its cam locks 1.8 and 3.1, and its thin roof is too weak for weeks of
snow. The line kit grew out of it: standard panels instead of a mould, pins and rods instead of locks and bolts. [What went, and what does its work now](proof.md#what-could-go-and-what-could-not).

It is always 4.60 m wide and grows in steps of 1.15 m.

## Folding house

Three slices, each 2.44 × 4.80 m, whose walls hang from their roofs. Lifting a roof lets its walls swing down. The slices bolt together side by
side; folded, they stack to 1.75 m. Checked with two finite-element programs, a thermal model of every joint and thousands of random storms, before this repository existed.

Better than the line kit: 10 hours instead of 17 to put it up, no posts in the room, and it stands on soft clay. Worse: a square metre costs three quarters more, every move needs a truck with a crane, it has 15 types of
piece, and it is too wide for a container.

## Patents to stay clear of

From a search in December 2026 about folding houses and cam locks. Not legal advice; ask a patent attorney before spending on tooling or selling in the United States.

- **The line kit has no locks.** Nobody has searched yet for patents on its pinned plates and upright rods.
- **The brick kit's lock is free:** a hook that turns round a pin, as cold stores have used since US 3,353,314 (1967, expired).
- **Closest live family for locks:** Strategic Operations' relocatable units, US 8,677,698 (to 2029-03-25), 9,016,002 and 10,036,157 (to 2028-03-06),
  11,149,430 and 12,270,194 (to 2030-03-10). To stay clear: all hooks on the tongue edge and all pins on the groove edge; no cam with two ramps;
  no lock in a post or a beam.
- **Folding as such is not protected**, but particular constructions are: Boxabl's US 11,821,196 and 12,209,403.
