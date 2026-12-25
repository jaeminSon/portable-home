# Lessons

What was tried, what happened, and the number that decided it. Add to it: failures save the next one the most time.

A share is the load on a part over its strength: more than 1 is too much.

## Stays put

- **The first formulas were too kind.** They let the brick kit stand a 47 m/s gust. Finite elements of the whole house put its roof bolts at 1.86 and its cam locks at 1.75 of their strength at 45 m/s. It now counts as standing 33.
- **Pins locate, rods hold.** 16 upright rods and a few pins do the work of 500 cam locks and 84 bolts: 155 pieces to handle instead of 262, 17 hours instead of 24, and the walls lean 19 mm in the storm.
- **What you leave out, stagger.** Rods at every second joint of the eaves and ridge studs at the joints between: 0.88. The same number of both, left out at the same joints: 3.09, because then a roof panel hangs on one end only.
- **A few weak fasteners are worse than none.** Screws along the roof seams, two a metre, were overloaded at 1.3. Without any, the parts beside them carried the roof at 0.75.
- **A part that carries nothing should go.** Take one kind of part at a time out of the finite-element house (`python3 prove.py --leave-out`). Inland, eight rods, the plates between the end walls' panels and the corner strips turned out to change next to nothing.
- **What only the coast needs, only the coast should carry.** Rods at every joint and pinned end walls cost 2.4 million won and two hours. As a set of their own they leave the ordinary kit lighter.
- **Snow that lies for weeks decides the roof, not the cold.** Foam keeps about half of its strength under a load of weeks. That asks for 190 mm; the law's insulation would be content with 150.
- **A roof without posts pushes its walls apart.** Tied across the eaves it needs 250 mm instead of 190, a steel plate behind every pin at the eaves, a tie at every joint and one outside each end wall. On the coast the rivets of the end walls then reach 1.37.
- **Ground screws do not share evenly.** The stiffer ones take more of the sideways push, and the last one of a line carries more of the roof than its length of wall says. Divide by stiffness, not by number.
- **Openings are weak places.** In the coast's storm the strip of panel beside the door carries 0.93 of its strength, as much as any part. Keep windows and door narrower than the panel by 15 cm or more.
- **Cam locks do not carry storms.** Tested ones hold 0.45 to 1.1 kN each in foam rails, 1.6 in wood. In a kit that has them, bolts and tie rods must carry the wind; locks only shut the joint.
- **An unbolted roof seam destroys the house.** In the folding house it took 4.6 times the strength there was. Seam bolts are not optional, so they must be easy to see and count.
- **A broken window decides, not the wind alone.** It adds 0.45 of the gust's pressure from inside: the brick kit's walls went from 0.63 to 0.84 of their strength on the coast.
- **Snow pushes harder than wind pulls.** At 3 kPa a middle screw of the brick kit is pressed with 37 kN; the worst storm pull inland is 9. The first check compared only the pull with the ground.
- **Weak foam is the quiet killer.** 30 % weaker foam, by age or by a bad batch, pushed the folding house to 1.16 of its strength under snow. Order a declared wrinkling stress, measured after ageing.
- **Screws fail in soft clay by the soil, not the steel.** At 10 kPa a 76 mm × 2.0 m screw holds about 4 kN. Its 15 kN test needs about 39 kPa, a longer 89 mm one about 22.
- **What works on soft clay:** plywood mats buried 1 m deep under each line of posts, 1.22 × 4.88 m, two layers of 24 mm, held down by the soil put back on them. Two people
  dig and lay four in a day with a small excavator; about ₩4 M, 1.2 t. By the sea three or more slices need them joined into one raft. The posts' heads must be bolted square to the floor frame, or the plywood breaks.
- **Rejected for soft ground:** stacked concrete slabs (12 t to carry), water bags (freeze, leak, too light), cement in the soil (stays there), mats on the surface with bags of soil (sit in the frost).
- **Do not glue walls hard to a steel floor frame.** In frost the steel shrinks more than the panels: bonded hard, floor and walls reached 1.01 of their strength. A soft adhesive brought it to 0.73.
- **Drawing the kit found what the numbers hid.** The brick kit's two rods in each end wall cross the door, and no formula noticed. Look at the page after every change of shape.

## Keeps weather out

- **A better fan is the cheapest insulation.** For every W/K less, the line kit pays 100,000 won for a fan that gives back more heat, 310,000 for a thicker floor, 360,000 for thicker walls, 520,000 for better glass and 690,000 for a thicker roof.
- **With a heat pump more insulation hardly pays.** A W/K less saves 97,000 won in 20 years, with a plain heater 244,000. Build to the law and the coldest night, not to the thickest panel that fits.
- **The end of the ladder is the container, not the foam.** The most that still fits loses 27.8 W/K instead of 36.6, for 3.3 million won. After that the panels no longer go into 20 feet, or get too heavy for two people.
- **Steel through a joint undoes the insulation.** The first folding house lost 54 of its 84 W/K in the joints. With glass-fibre edges it was 9 of 39.
- **The inside skin must stop short of the edge.** Cut back 60 mm, the brick kit's coldest corner is 14.0 °C on a −15 °C night. With the skin run through it is 10.0, and mould grows. The line kit has only a slot there and stays at 13.8.
- **Steel frames round windows are wrong.** They made the reveal −4.9 °C. A second skin on the panel's faces beside the opening does the same job without the cold.
- **Outside blinds, not inside ones.** Sun through the glass was half of the brick kit's cooling load on a hot day. Glass with a sun coating (0.42) and one window fewer brought the line kit under the limit without blinds.

## Plugs in

- **Wires in the panels cost ten hours at every move,** a duct along the skirting that plugs together 0.6. And then a panel can stand anywhere.
- **An air conditioner in one piece saves the installer:** 0.6 hours against 4 and a tradesperson, for 900,000 won. It needs two round sleeves instead of pipes with gas.
- **A pipe that empties itself beats any foam.** At −15 °C a 20 mm riser is blocked after half an hour bare and under three hours in 50 mm of foam. With a valve that lets it run dry nothing is left to freeze.
- **A drain that falls by itself reaches 20 m,** and every metre costs twelve minutes of work. A pump with a thin hose reaches 100 m at two minutes a metre, for 700,000 won and a need for power.
- **Every opening is made in the factory.** A hole cut on site weakens the panel, breaks its seal and lets the cold in. The floor hatch, the fan's sleeve and one power inlet cover it.
- **Drains fill a tank fast.** A 1.5 m³ tank lasts one careful person a month, and two people with an ordinary toilet six days.

## Moves and repeats, and cost

- **An ordinary product beats a special one.** The brick kit's panel is pressed in a mould of its own. Panels off a continuous line, and the parts that could go with the mould, brought the square metre from 1.08 to 0.91 million won.
- **0.80 million won a square metre is out of reach with these parts.** The search tried every setting and found 0.90. What is left are quotes, a hired lift and cradles (1.0 million won), or fewer ground screws.
- **Count what two people handle, not what the parts list says.** Rivets, edge channels and corner plates come fitted from the factory. What has to be carried, set and fastened is 155 pieces, against 262 for the brick kit.
- **Hours are the price.** The brick kit's material costs about as much as the folding house's. It is cheaper because one panel is made 50 times. If its panels took as many factory hours a square metre, nearly all of the advantage would be gone.
- **Folding saves site hours, not space.** The brick kit packs to about the same volume as the folding house, without hinges.
- **Anchors and bolts are slow.** 15 screws take 5 of the 24 hours it takes to put the brick kit up, 84 through-bolts another 2. In the line kit the 12 screws are the longest step that is left, 4 of 17.
- **A ready-made hut is still cheaper:** about ₩0.77 M a square metre with a kitchen and toilet. It needs a road and a crane, does not grow and is thinly insulated. The kit has to earn its price in warmth, storms and places no crane reaches.
- **The best score is not the best house.** A search over all mixes first chose three steps of the brick kit: nine targets more, and 13.9 m² for two people. A search may never give up a target that is already reached.

## Permission

- **33 m² is measured between the middles of the walls.** Seven steps of the brick kit are 35.5, the folding house 33.6: both miss. The line kit is 32.5.
- **The housing minimum is rising.** 26 m² for two people is today's rule. At a forum of the housing ministry in November 2026, 27, 29 and 32 were proposed. The line kit has 31.0 m² inside.
- **A window that opens too little is no way out.** A sliding window of 0.85 m opens 0.38 m wide; a person needs 0.51. A window air conditioner wants a sliding one, so the two needs pull apart.

## Calculating

- **Every kind of part needs its line in the comparison.** Four had no formula and were silently missing from the table of formula against finite elements. A test now asks for them.
- **Mesh lines must run along the edges of an opening.** Until they did, the strip beside the door looked stronger than it is.
- **Judge foam over the width of a panel, not at a point.** At a sharp corner the computed shear grows with every finer mesh and means nothing.
- **Test the formulas on sizes nobody tuned them on.** At odd widths two formulas read 0.03 low. They decide nothing there, and the test says how much is allowed.
- **Python that runs is not yet JavaScript that runs.** A method passed on without being called worked here and would have stopped the page for every house. The translator now refuses it.
- **A test can hide what it should find.** One handed over tables where lists were due: 54 W of sun were missing on the hot day, and it passed. Work a case by hand and compare with that.
