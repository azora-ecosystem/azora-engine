# Roads stage 4: intersections — implementation plan of 2026-12-29

**Goal:** "a street network that is driven by the traffic of today": wherever streets meet, at any angle and in any
number, there is an intersection that looks and drives as a real one. Curbs and sidewalks run round its corners, lanes
lead across it where a driver would go, wide roads get turn lanes, ramps merge, and a click makes a roundabout of it.
It comes by itself from drawing, and every part of it can be changed by hand without the rest being lost.

**Architecture:** `solveNode` stays the one place that decides how streets meet. It works in the plan, on the main
thread, and answers with a few numbers: how much of every arm is cut, one curve for each corner, what is added to the
arms before they come to the node, and what cannot be. A worker makes the surface of them: every corner is a *sweep* of
the strips beside the carriageway from the one street into the other, the middle is a triangulation over the very
points where streets and corners end. What somebody sets by hand is a component on the node. Lanes and movements follow
from the same numbers, and a small map of the whole world's streets answers for what is not loaded.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 4, "The model", "Automatic until touched",
"Intersections", "In Studio", "How it streams", "Speed", "Risks";
[0.1/roads/README.md](0.1/roads/README.md), "Intersections, junctions and traffic controls".

**State:** done on 2026-12-30, and checked by a second reader on the same day. Of the three targets for speed the first
is met, the second in Studio and most times in the Engine alone, the third is missed and further off than before. Four
templates wait for a fault of the compiler to be mended. See task 13 and "Checked again".

## Measured first

The Engine as stage 3 left it, with 100.8 km of streets and 221 nodes of three arms or more on a sculpted land, Apple M1
Max. One node moves; 40 edits, in frames of 16.7 ms, one run in turn with one of the new tree (see task 13):

| | Middle | One in ten is worse than | Worst |
| --- | --- | --- | --- |
| All of it finished, the land cut too | 234 ms | 267 ms | 267 ms |
| On the main thread, the most in one frame | 3.2 ms | 7.2 ms | 7.4 ms |
| On the main thread, all frames together | 11.5 ms | 15.5 ms | 16.7 ms |
| Of the first frame, the lanes | 0.5 ms | 0.6 ms | 0.6 ms |

All squares of streets from nothing: 34 ms on eight threads. All 3188 lanes: 19 ms. An intersection was a fan of
triangles around its middle, and its lanes were straight: whatever comes here costs more, and has to be local.

## Decisions

Each of these was open in the plan and was decided while it was built. The owner has not been asked about any of them.

- **The corner is a circle that touches both edges, found on the streets as they bend.** The middle of a circle of
  radius R that touches two edges is where the two lines R beside them cross. That is true for bent streets as well, so
  one rule serves all. Weighed: *circles for straight arms only* (wrong for a ramp), *a spline between the two ends*
  (no radius that somebody could ask for).
- **Every line of a corner has its own circle.** Seen from the corner of the block the back of a sidewalk has a smaller
  circle than the curb: from line to line it gets less by the smaller of the widths that the strip between them has in
  the two streets, and it is never below zero: there the back of the sidewalk is a plain corner. So the lines never
  cross, whatever the two streets have beside them.
- **Between 150 and 210 degrees there is no corner to round.** The far side of a T goes from the one edge to the other
  on a smooth curve, which is a straight line where both are in line, and a taper where one is wider.
- **The middle is a constrained triangulation** (Delaunay, with points inside it every few metres) and not a fan: it
  has islands as holes and goes round every corner. Its heights are those of its rim, evened out until every point is
  the mean of those around it. Such a surface has no hollow, so water runs off; that is a fact, not a hope.
- **A node leans as its streets do.** In stage 3 a node was level, and a street over a hill had a step in it. Now it
  lies in the plane that goes on as the streets do, by the heights of their far ends, in steps of half a percent. By the
  far ends, and not by the land: they are kept with every street, so no square needs its neighbours for it.
- **A median ends with a nose** within the node. An added lane, a wider or narrower median and a curb that is built out
  are all one thing: an *approach*, another section of the street over its last metres before the node, with a taper
  into it. So a turn lane, the island before a roundabout and the lane that speeds up on a highway need no code of
  their own on the way from the plan to the lanes.
- **Settings are a component on the node, `RoadIntersection`,** and `Roundabout` is one beside it. The plan has a
  `LaneLink` as an entity below its node. It is data in `RoadIntersection` now: an edit, an undo and a square of the
  world know nodes and streets by their components, and would lose an entity below them.
- **A setting names streets by their keys, and never by a number.** Where a street is split the half at the node takes
  the setting over. What names a street that is gone stays in the component, does nothing, and Studio lists it.
- **What cannot be built** has a reason (`NodeFault`). Studio shows it in red and does not build it. Where a node is
  changed by something else than Studio it is filled as in stage 3, which works for anything, so there is never a hole.
- **An intersection in squares:** its node is written into every square that it reaches into, and each of its streets
  into all of those too. So wherever a part of an intersection has to be seen, all that it is made of is there, and
  nothing is solved over a gap. How far its pavement goes is kept with it (`RoadPatch`, and with the ends of its
  streets); "reaches into" is that and 16 m more. Squares of stage 3 are as they were until somebody changes a node in
  them: then its streets are put where they were missing. Weighed: *saving the solved outline with every street*, which
  is more to keep, and can be out of date.
- **Generated worlds:** `WorldRecipe` gets `network`. Without it, as in every recipe of today, a world is what it was
  to the last digit, and its key too. Studio's new worlds have it on. With it the plan has streets and nodes: the grid
  of each settlement, the middle of a town a roundabout, and roads between them that go round settlements, join and
  cross each other in nodes, and wind where it would be too steep (7 % wanted, 14 % at most).
- **Each square of a generated world** is solved with all that meets at its nodes, so it has the same streets as the
  whole. The map of all lanes is made once beside the squares (`streets.azon` of the recipe), and belongs to a world
  that stands where it was made; it goes when that world goes.
- **The land of such a world** goes with its streets, not only with its settlements. It is known every 60 to 125 m, so
  it is lowered at those places, by the least that does, until it is below every street in either of the two ways a
  square can be drawn. The old kind of road is left as it lies.
- **Which side one drives on** is one function, `drivesOnTheRight()` in `engine.roads.movements`.
- **A strip of ground leans too** (`GroundStrip.tilt`), so the land under a node is cut in the node's own plane. A
  street begins in the plane of its node and turns into its own fall over at most a third of what is left of it.
- **An added lane takes half of its width from either side** of the street's middle, so lanes that go straight on lie
  opposite each other. How many are added, and how long they are, comes from speeds and from what the arms carry.
- **A turn is the widest circle that keeps a car 1.1 m from every curb on its inner side**, and no lane leaves the
  outline of its node. A turn that is too sharp for a car is no movement at all.
- **A side goes on straight until the next one comes.** The first version faded between the edges of both arms, thought
  on to the node: before a ramp the pavement came in by 3 m and went out again. Now the edge of the lane goes on past
  the node to where the edge of the ramp crosses it, and that one leads from there. Curbs, lanes and lines use the same.
  What is beside the edge goes beside it at its own distance; lines with a curve each crossed by a hair.
- **Lines go through a node where lanes only part or join**, and end at one where ways cross. A line that would lie
  across the lane of another arm is left out. Between a road and its lane for a ramp there are dashes, as wide and as
  long as the road has them.
- **What no arm and no corner covers in the middle of a wide node** gets strips of its own under it, or the land would
  show through. The first pictures of random nodes had such green spots.
- **What is set at a node is one text of the language's own AZON** in `RoadIntersection`, beside the radius of every
  corner, which is a field of its own. A component of a scene holds numbers, words and rows of numbers, and no packs.
  What is not set is not in the text.
- **A node at which something is set stays** when its other streets go: two halves of a street that would become one
  again do not, or what is set would be gone with the node.
- **A lane round a corner** (slip lane) is not built by itself anywhere. Asked for, the corner goes round as wide as an
  island needs that is 5 m deep, or at least 2.5 m; where there is no room for that the corner is a plain one, and
  Studio says so. Behind the island there is one lane; from others nobody turns there.
- **A median through a node** parts it into two halves that are filled on their own. Whoever would cross it does not:
  the side a lane comes from and the side it leads to have to be the same.
- **A turning place** is a node of two arms with an opening in the median. A car that turns back needs 9.75 m between
  the middles of the two lanes and 3 m beyond the half circle: the Engine's cars go no narrower a circle than about
  6 m, and swing out ahead.
- **A roundabout is a ring that lies in the plane of its node,** with a corner of its own kind between each two arms: on
  a circle from the edge of the street into the edge of the ring, along that, and on another circle out. Everything
  beside the carriageway keeps its distance to that edge, so the circles have to be wider than all that lies beside it.
  Weighed: *a circle of its own for each line*, which was built first. Lines that come to the ring and lines that do
  not had their places differently there, and folded over each other by millimetres.
- **How large a roundabout is comes from its lanes, its arms and their speed**, between a radius of 6 and of 22 m to the
  outer edge. It gets smaller until it fits. A size that somebody asks for is built or refused, never changed in
  silence: the node is an ordinary intersection then, with the fault `Round` and how much room it would take.
- **Whoever goes round has one lane from the street in to the street out**, of the kind `Ring`. A ring of pieces from
  arm to arm would need drivers who change lanes in the ring, and nobody does that well in 10 m. From several lanes the
  one at the edge leads out up to straight ahead, and those farther in go farther round. Lanes that lead out by
  themselves come from that.
- **An island that parts who comes from who goes** (a splitter) stands before every ring in a street that has lanes both
  ways of 2.9 m or more, and no median. Beside narrower lanes a car would run over it.
- **The island is low**: a mound of at most 0.8 m, so that one sees who comes. One that cannot be wider than 2 m is
  paved, and long vehicles go over it.
- **Nobody turns back who can go on.** Every way round to where one came from is a way at a roundabout, and traffic that
  chose among all of them turned back at one in four. `Lane.leadsBack` says so, and only who has nothing else takes it.
- **Taking turns:** what crosses or joins what, and who has to give way, is data (`NodeMovements`). Nobody obeys it
  before stage 8.
- **The map of a whole world is a file beside its squares** (`streets.azon`), written whenever squares are. It has one
  entry for a street: its curve, its speed, how many lanes each way, and into which streets one can go on from either
  end. It has no lanes of its own: those matter only where somebody drives now, and that is loaded. Weighed: *all lanes
  of the world*, much more to keep for the same routes; and *a map made on demand* from all squares, which takes 0.15 s
  for 100 km and holds up a frame. Where the file is missing it is made that way.
- **A route is planned over the map and driven over lanes**: `lanesAlong` answers which loaded lanes follow it, up to
  the last street that is there. More come as the world does. `Journey` in `azora-driving` does this for a car, and
  whoever chases somebody into streets that are not loaded goes by the map too.
- **How much of a street a node may take** (`longestCut`): 45 % of it, and 150 m at most. Where the node at its other
  end takes nothing (it ends there, or only goes on) more, but not so much that the rest would be steeper than 12 %.
  Found by pulling a short dead end in Studio: it was refused, though there was room.
- **What Studio says while somebody draws is what will be there.** `checkStreets` solves each node of the plan with the
  solver of the world (`engine.roads.sketchnodes`), and has no rules of its own about corners any more.
- **Converting a roundabout:** its place becomes a node first, and the roads that end at its edge are led on to its
  middle. Then it gets its old size; where that has no room, the size the solver finds, or none, and both are said. One
  that no road leads to stays the junction it was. Crosswalks, traffic lights and priority signs do not come along yet,
  and that is said as before.
- **In Studio everything is done to the selected intersection, or to the corner or street chosen of it**, by commands
  with words: one command is one action and one undo. The bar has what one most often wants as words to press, the panel
  every number, and the lanes open from the bar. All three send the same commands, so there is one way in.
- **The bar keeps its place while the pointer is on it.** Rounder corners make the intersection larger and the bar
  longer; the second press on the same "+" met "Turn lanes" first.
- **"Turn lanes" first leaves it to the solver.** Only where that has none by itself they are set.
- **What an edit elsewhere leaves without a street or without room is said with it**, and stays set. A plan is asked
  for that before and after, for the nodes that have settings and whose streets change.
- **Lanes in hand-made connections are counted from the middle of their street**, and move on with a lane that is added
  there. They do not when the *type* of a street changes how many lanes wait at its end.
- **An approach may have nearly all of a street that ends beyond it**, or goes on there (`mostAlonePart`): splitting a
  street near an intersection took its turn lanes away.
- **A new World Recipe in Studio has `network` on** and brings the five types of its streets into the project. The
  component's own default stays off, because that is what a scene without the word means.

- **How high a place inside a node is, without its triangles** (`heightInside`): eight lines through it say how high the
  outline is, and the two at a right angle that find the least room say how much it bows. Taking the mean of all eight
  was right for an ellipse and between straight edges, and two to three times too much where streets open into each
  other, because half of the lines lead out through the openings.

- **The squares of an edit go to several threads,** six squares or more to each, as those of a new world do. One thread
  was enough for fans, and with real intersections it kept the land waiting for a frame or two.
- **A strip that cuts the land is made ready once for all places of a column** (`StripAsked` in `azora-landscape`). A
  corner cuts the land with a dozen strips where there was one, and each place asked every strip for its length, its
  direction and its walls again.

## Constraints

- `azora-lang` is not touched. No third-party code. Nothing downloaded.
- The names that code outside uses stay as they are: `roadSurfaceAt`, `castRoadSurface`, `buildRoadNetwork`,
  `network.triangles`, `roadNormal`, `cacheStaticRoadTransforms`, `loadLandscapeColliders`, `syncLandscapeColliders`,
  `castLandscape`, `landscapeWheel`, `landscapePenetration`, `drawScene`, `LaneGraph`, `buildLaneGraph(world)`, and
  shaders that call `localLights`.
- `SplineRoad` and `RoadJunction` look and drive as they do today. Scenes of stage 3 open.
- `azora-roads` holds no number that belongs to a country. What it holds is geometry, comfort and speed.
- Not in this stage: arrows, stop lines, crosswalks, words and signs (7), signals and drivers who obey (8), grades and
  pins (5), real bridges and tunnels (6), ready interchanges (12). The solver says where a stop line and a crossing
  would lie.

## Where things live

| Module of `azora-roads` | What it does |
| --- | --- |
| `engine.roads.solve` | `solveNode`, heights (as before) |
| `engine.roads.armtracks` | The edges of an arm along its bends, and what a corner is |
| `engine.roads.corners` | Circles that touch two edges, the lines of a corner |
| `engine.roads.ringcorner` | The corners of a roundabout |
| `engine.roads.approaches` | What a street has more, or less, before a node; tapers |
| `engine.roads.fill` | The triangulation with holes, and its heights |
| `engine.roads.planning` | Which lanes the arms of a node get, from their types and speeds |
| `engine.roads.junction` | The surface of a node: corners, noses, islands, the ring, the middle |
| `engine.roads.junctionparts` | What that is made of: ends of streets, raised lines and their heights |
| `engine.roads.junctionland` | How the land is cut under a node |
| `engine.roads.islands` | Islands beside a lane round a corner, and round ones |
| `engine.roads.rounds` | Roundabouts: how large, how many lanes, whether there is room |
| `engine.roads.roundlanes` | Which lane of a street leads where through a ring, and on what line |
| `engine.roads.settings` | What is set at a node by hand |
| `engine.roads.settingchanges` | Changing that, one thing at a time |
| `engine.roads.sketchnodes` | How the nodes of a plan would be solved, for whoever draws it |
| `engine.roads.nodelanes` | The ends of the lanes at a node, and where they would lead by themselves |
| `engine.roads.movements` | Which lane leads where, what crosses what, who gives way |
| `engine.roads.nodelines` | The lines through a node where lanes part or join |
| `engine.roads.streetlanes` | The lanes of one street, with what is added before its nodes |
| `engine.roads.lanemap` | The streets of the whole world, for routes |
| `engine.roads.worldlanes` | Where that map comes from and is kept, and which loaded lanes follow a route |
| `engine.driving.journey` (in `azora-driving`) | Driving to a place, however far |
| `engine.procedural.streets` (in `azora-procedural`) | The plan of the streets of a generated world |
| `engine.procedural.streetcells` | Each square of it, solved; its lane map; the land below its streets |
| `engine.procedural.roadland`, `.land` | That land; the land without streets |

| Module of Studio | What it does |
| --- | --- |
| `studio.roadnode` | What is changed at an intersection, as commands; roundabouts |
| `studio.roadlanes` | The lane editor |
| `studio.roadbar` | The bar and the marks at the selected intersection |
| `studio.roadnodepanel` | Its part of the Roads panel |

## Interfaces

- `solveNode(arms, wishes): NodeShape` and `solveRound(arms, wishes, wanted): NodeShape`, which stage 7 reads for
  `ArmShape.stop` and `.crossing`. `solvedNode(arms, turns, names, wants)` is both, from what is set at a node.
- `RoadIntersection`, `Roundabout`; `settingsFrom(text)`, `settingsText(settings)`, `armName(key, last)`;
  `NodeSettings.putCorner`, `.putArm`, `.connect`, `.disconnect`, `.forget`; `unmetIn`, `lostIn`; `wantsOf`, `putWants`.
- `LaneGraph.movementsAt(net, types, node): NodeMovements`: ways, what crosses and joins, who waits. Stage 8 obeys it.
- `LaneGraph.endsAt`, `.plannedAt` for whoever connects lanes by hand.
- `meetingAt(world, sketch, node)`: a node of a plan as it would be solved.
- `laneMap(world, lanes)`, `LaneMap.nearest`, `.plan`, `lanesAlong`; the component `Journey`; `@CellsWritten`.
- `WorldRecipe.network`.

## Review focus

1. No crack, no hole, nothing twice at any angle: the awkward cases and the random ones.
2. What is set by hand stays with its street through every edit, and one action is one undo.
3. A square alone shows its intersections as the whole world does; squares of stage 3 open.
4. Worlds, roads and lanes from before this stage are what they were.
5. What the main thread does after an edit, with 100 km of streets.

## Tasks

- [x] 1. The triangulation, with its tests
- [x] 2. The solver: corners, sides, cuts, faults, the lean of a node
- [x] 3. The surface: sweeps, noses, the middle, land and contact
- [x] 4. The awkward cases and many random ones as an Engine test, with pictures
- [x] 5. Approaches: tapers, turn lanes, curbs built out; merges and ramps
- [x] 6. Movements and lanes, crossings of movements, priority
- [x] 7. Settings and slip lanes
- [x] 8. Roundabouts
- [x] 9. Squares; the lanes of the whole world
- [x] 10. Generated worlds
- [x] 11. Convert to Network
- [x] 12. Studio: the bar at an intersection, the roundabout tool, the lane editor, the preview
- [x] 13. Everything again, measured; READMEs and the acceptance list

## Evidence

**Task 4** (`tests/road-junctions`; 14 awkward cases, pairs of near nodes, ramps, and 36 random nodes with three to six
arms at any angle, of any type, on slopes):

- No crack, no hole in the contact, no pavement twice, no step in a lane, no lane off the pavement, no land over it.
  The test takes one triangle away first and has to find that hole.
- One car for each node and wave, 8 waves of 13 s: all come across, no wheel leaves the road or stands on a curb.
- Not looked at for cracks: within 107 m of a node that has a fault, since its streets lie on each other.
- The same with eight other seeds, 288 more nodes, by a program that is not in the repository: one hairline, half a
  millimetre high and 17 cm long; and one node (seed 8) where two bent streets cross *between* their nodes, which is
  not an intersection (16 edges, 6 places with pavement twice).
- That run also found lanes 0.255 m under the pavement in the middle of a wide node: they went straight from end to end
  while the pavement follows its rim and bows up. Lanes now take their height from the rim (`heightInside`, without a
  triangulation). The worst of the 288 nodes is 0.125 m off, and the test allows 0.15 m, where it allowed 0.25.
- All 741 lanes of the 36 random nodes, built from nothing: 18 ms, 57 before this task's end. Most of it had been memory
  for places that a function returns.
- Pictures: all cases from above by day, six from the driver's seat by day, a crossing and six arms by night, wet and
  in snow. Not looked at so: every case in every weather.

**Task 5** (`Roads/ramp.azon` is new in the library; two ramps with 330 m of highway on either side):

- The highway gets a lane to slow down in before the ramp that leaves, and one to speed up in behind the one that
  joins; the lane goes on into the ramp without a wave, the lines part before the nose. Seen from above, from the
  driver's seat, at dusk and wet.
- A unit test follows the edge from the lane into the ramp: it may not come back by more than 2 cm, and with the old
  way of joining it does by 6 cm in the first metres alone.
- 480 combinations of three arms (every ten degrees, five kinds of road, on a slope) are one surface each, and the 288
  random nodes as in task 4.

**Task 6**: unit tests for lanes that stay in line, left from the left, connections by hand, priority, who waits for
whom, and turns that keep off curbs. In `tests/road-junctions` a car drives across every node in 8 waves. In
`engine.roads.networklanes` the lanes after 80 edits are those of a clean start, and lanes far away keep their numbers.

**Task 7** (12 more nodes in `tests/road-junctions`, each with something set by hand):

- Lanes round every corner, one round a wide corner, a median past a side street and through a crossing, a turning
  place, curbs built out, lanes to wait in, to turn off and to join from, one corner of 22 m beside others of 2 m, sharp
  corners, no turning left. All are as whole as the awkward cases, and a car drives across on their ways.
- 140 combinations of angles and kinds with a lane round every corner that has room, half of them with a median through
  the node, are one surface each.
- Settings stay with their streets through splitting, mending, turning round and joining two nodes; 25 random edits with
  settings and roundabouts among them are undone and done again to the letter (`engine.roads.edit`).
- The test looks for land over the pavement in the whole node now, and not only under lanes. That found a gap in the
  cut land between a bent arm and its street, with land 6 cm over the road; it is closed.
- Pictures: all twelve from above; six from the driver's seat, one of them wet at dusk and one in snow.

**Task 8** (12 roundabouts in `tests/road-junctions`: of one, two and three lanes, a bump of 8 m, five and six streets,
country roads, one way in and out, at the end of a street, on a bent one, paved; and the 36 random nodes as roundabouts,
of sizes that fit and that do not):

- All whole, as the awkward cases are. 85 ways are driven, for 30 s each: every car comes out where it should, and none
  leaves the road or stands on a curb. Two first did, on a gravel road with lanes of 2.4 m, where the wheels on the
  inner side ran beside the road; such lanes turn in farther out now, and have no splitter.
- 288 more random nodes as roundabouts, and the same 288 as ordinary ones: no crack, no hole, nothing twice, no lane
  more than 0.15 m off the pavement; the one hairline of task 4 is gone too. All that is left are the two streets of
  seed 8 that cross between their nodes. Of the roundabouts 6 to 9 of 36 have no room, since the test asks for 20 m
  also where streets are short, and say so.
- 150 combinations of one to six arms are one surface each.
- No leak in building the twelve and their lanes (`leaks`, unoptimized).
- Pictures: all twelve from above; from the driver's seat by day, at dusk and at night, wet and in snow. The mounds
  were metres high at first, and hid the other side.

**Task 9** (`tests/road-cells`: ten edits over squares of 150 m, with crossings pulled onto edges and corners of squares
and made roundabouts; three ways through that world, looked at wherever everything has loaded):

- At every stop the pavement, the streets and the lanes are those of the whole world. With only the squares of its
  middle a node on an edge would be missing (the test finds none on an edge then), and without the streets put beside
  it 12 streets are missing in old squares. Squares written before this stage look as they did, and what is changed in
  them is whole in every square.
- One drives 1.6 km from one corner of the world to the other, planned while the end of the way is not loaded, and
  arrives, on his lanes all the time.
- For 60 journeys between any two places the map finds a way exactly where the lanes themselves have one, and the map
  that was read takes as long for each as the one just made.
- For 100 km of streets (420 streets, 225 crossings, 4528 lanes): the file has 61 KB, beside 753 KB of squares. Read in
  4 ms, a journey planned in 0.15 ms, made from all squares in 147 ms; saving all 100 km takes 163 ms with it.
- **A fault of stage 3, found here and mended:** streets farther than 2147 m from the middle of the world were one
  point there, and nothing was built of them. Numbers were rounded to a millionth by way of an `Int`. The measurement
  of stage 3 had its 100 km within 1680 m around the middle. A unit test builds a crossing 47 km out now.
- After all of this again: 288 random nodes and 288 random roundabouts as in task 8, with the same outcome.

**Task 10** (`tests/world-partition`, unit tests in `engine.procedural.roadland`):

- A recipe without `network` gives all cells of a world of 9 km, and its name, with the same two numbers as the
  generator from before this stage, which was built and run for that. The first cell of the 60 km world is the same too.
- Streamed between two towns with several squares loaded at a time, in seven places, each street that is there has the
  pavement of the whole world. If a square is solved without its neighbours, the test fails.
- Four worlds of 9 km: every street can be reached from every other, none crosses another without a node, every node
  can be built, none rises by more than 15 %, and the land is above none. Looked at apart from the test: 4 worlds of
  60 km (6200 to 6300 nodes, 8700 to 9000 streets) and 8 of 16 km, without a fault.
- Of 1.5 million places on the streets of three worlds of 60 km four are under the land, by 0.3 m at most. Of the
  roads of an old recipe it is 23 % (8 % in a world of 16 km), by up to 436 m.
- **Found on the way:** the land begins at `baseHeight`, but a settlement could be planned lower, and lay under it.
  With `network` settlements stay within what is drawn; without it that is as it was.
- 60 km: planned in 1.5 s (1.75 s without a network), the lane map made in 2.8 s once and read in 0.13 s (1.5 MB), the
  land cut in 38 ms, a cell full of city written in 0.15 s (0.05 s without).
- Pictures of towns, country roads and crossings, from above and from the driver's seat.

**Task 11** (`native/tests/roads.sh` of Studio, unit tests in `engine.roads.convert`):

- The racing starter with a roundabout of 16 m and three roads to it added: 13 roads become 238 streets, the roundabout
  a node with a `Roundabout` of its size, in which its three streets meet. One without roads stays. One undo brings all
  of it back.
- With the longer reach of a node, 288 random nodes: 11 with streets too short or too near to each other, 17 before.
  Of the 288 as roundabouts 38 have no room, where it was 6 to 9 of each 36 before.
- **Found by looking at more slopes:** a street that climbs in an S between two even parts was drawn beside its heights,
  by 14 cm where it rises 3 m within 8; it is looked at in quarters now, and a unit test fails without that. Lanes in a
  ring on a slope were up to 0.29 m off the pavement; they know the height of the ring exactly now.

**Task 12** (`native/tests/intersections.sh` of Studio, new, 26 checks in 31 s; `roads.sh` has one more):

- By pointer and by command: selecting on the pavement, each word of the bar, one corner dragged, one street set, all
  of it automatic again; a roundabout made, taken off, put into a street, refused with its reason; lanes connected,
  parted, left to the streets again; each saved, opened again and undone. Settings stay through a split, a move, a
  roundabout and back, and a street that is taken away; what lost its street or its room is said.
- **Found by the tests:** the bar moved away under the pointer; a split took turn lanes without a word; and Studio kept
  no map of the lanes beside squares it saved, because what marks a function for others is found only in modules that
  the program names itself.
- Pictures: the bar, the marks, the panel with a corner, a street, a roundabout and a lost street chosen, the lanes
  from near and far, and the preview while a street is drawn into an intersection, a node moved, a street bent. The land
  follows the preview by up to about half a second at a roundabout of 90 m, as it does for streets since stage 3.

**Task 13**, everything again, 2026-12-30. The language got `.[n]` for `.() * n` while this was under way, and the
Engine went over to it. So there are two sets of results. *Final* is this tree with a frozen copy of the compiler that
was built on 2026-12-30 at 02:27. *Comparison* is a copy of this tree with only that syntax turned back, with the
compiler of 2026-12-28, which the Engine from before this stage needs too; what is held against "before" comes from
there.

- **Final:** all 34 Engine tests, `tests/run.sh` (12 of 12), the unit tests of the 39 modules made or changed that have
  any, seven scripts of Studio (`intersections`, `roads`, `decals`, `racing`, `pursuit`, `forge`, `motion`) and the
  eleven starters, each made by Studio's own service, built and linked, pass.
- **Final, not passed: four of the fourteen templates.** `game-racing`, `game-runner`, `game-sidescroller-2d` and
  `game-sidescroller-3d` do not get through `check` with the new compiler. It says that `clamp` is ambiguous in
  `lamps.az`, which imports only one of the two; it takes the imports of the program for those of the module. That is
  a fault of the compiler, and those files are as they were before this stage. The other ten pass. *Comparison:* the
  four pass.
- **Final, Vulkan:** 8 of 9 (`ground`, `particles`, `foliage`, `local-lights`, `weather-parts`, `render-stages`,
  `road-network`, `road-cells`); `road-scene` fails as before this stage: its materials are not cooked for Vulkan.
- **Final, web:** a town with a roundabout and 134 lanes was built for the browser and run in Chrome without a window:
  123 frames, no error, the same nodes and lanes as natively, and a picture with its lane lines.
- **All "final" results are from after the last change of a source file,** the work on speed below included.
- **Comparison,** before the work on speed: all 34 Engine tests, `tests/run.sh` (12 of 12) and the unit tests passed,
  but for one unit test that was out of date and is mended.
- **Pictures** of the starters `3d-racing`, `3d-empty`, `3d-third-person` and `2d-sidescroller`, held against the Engine
  from before this stage: no more apart than two runs of the same program. `3d-pursuit` is the same in some runs and
  not in others, on both sides, as its camera settles. Only `3d-racing` was taken again after the work on speed.
- **An old recipe** without `network` gives the same square of a world to the letter as before this stage.
- **Many more random nodes** than the test has, by a program that is not in the repository. 288 crossings: no crack, no
  hole, no land over the pavement, but at the one node that task 4 names. 288 roundabouts, of which 37 had no room: no
  crack, no hole, no pavement twice or missing. At 7 places a lane is more than 0.15 m off the surface, 0.19 m at most.
- **Memory:** nothing is lost in 60 random edits with roundabouts and settings, nor in laps through a world whose
  squares come and go (counted at `-O0` with the system's allocator).
- **Faults put in on purpose** are found by the tests: settings that are not copied, or not solved again; the end of a
  corner 5 mm too high; lanes that do not follow the bow of a node; a lane map that stays as it was. The last one was
  *not* found at first, and `tests/road-cells` asks the map after each edit now. Done before the work on speed.
- **Speed in Studio** (final tree and compiler, `-O2`, the 100.8 km of below, a new street that follows the pointer and
  goes through an intersection, eight steps, run twice, as stage 3 measured it):

  | | Target | Stage 3 | Now |
  | --- | --- | --- | --- |
  | First preview: the pavement is there | 50 ms | 4 to 21 ms | 5 to 27 ms, 1 or 2 frames: **met** |
  | All of it finished, the land cut too | 250 ms | 4 to 100 ms | 5 to 108 ms, 1 to 11 frames: **met** |

- **Speed of the Engine alone**, against the table under "Measured first", 40 edits each, run in turn. The numbers of
  the final tree and of the comparison are the same within 0.4 ms, so the compiler has no part in it. As in that table,
  one frame plans the streets and leads the lanes.

  | | Target | Before | Now, middle | One in ten | Worst |
  | --- | --- | --- | --- | --- | --- |
  | All of it finished, the land cut too | 250 ms | 234 ms | 234 ms | 300 ms | 300 ms: **missed in part** |
  | On the main thread, the most in one frame | 2 ms | 3.2 ms | 4.6 ms | 9.1 ms | 9.8 ms: **missed, and worse** |
  | On the main thread, all frames together | 2 ms | 11.5 ms | 14.0 ms | 20.0 ms | 20.9 ms: **missed, and worse** |
  | Of the first frame, the lanes | | 0.5 ms | 1.9 ms | 2.3 ms | 2.8 ms |

  Everything from nothing: 58 ms to plan (68 before), 66 to build all squares (34), 55 to cut the land (56), 25 for the
  lanes (19). There are 373 871 triangles where there were 277 851, and 26 402 strips that cut the land where there were
  15 136.

  In a game the lanes come before the ground is looked at, so those of a street that moved come a frame later. Measured
  in that order the most in a frame is 4.7 ms in the middle, 6.8 for one in ten and 6.9 at worst, where it was 2.9,
  6.6 and 6.8: the worst as before, the middle still worse.

- **What was done about it.** At first it was 317 ms in the middle and 417 at worst until all was finished, and 6.1 ms
  in a frame, 3.3 of them for the lanes. The lanes were made twice as fast, the squares of streets of an edit take
  4.8 ms where they took 7.7 (1.8 before this stage), and the land is cut faster for each street than before.
- **What was not done.** Streets that are added or loaded are planned and get their lanes in one frame. Lanes that wait
  for the next one would not agree with the network meanwhile, and a journey reads both together.
- **What is left of it.** The first frame plans the streets (1.5 to 6 ms, as before) and leads the lanes through every
  node that changed (seven for one that moves). Most of the planning asks the land for its height along all ten
  streets that change, and only four of them lie elsewhere. They could keep what they were told if the land said when
  it was sculpted; it does not yet.
- **Found by `tests/road-network`:** a node that is set to be a roundabout stopped the program when its last street was
  taken away. It is a node without streets now, and what is set stays. A unit test holds it.
- **Found by `tests/road-junctions`:** lanes 18 cm above the pavement where two streets of a roundabout are 35 degrees
  apart. The bow in `heightInside` was two to three times too much where streets open into each other. Of 26 347 places
  on lanes of 36 random roundabouts 3236 were more than 5 cm off, now 345, and the worst 9 cm where it was 15; of 8105
  on random crossings 979, now 41, the worst 9 cm where it was 11. It takes no longer. A unit test has two streets
  across each other, and the old way fails it.
- **`tests/road-cells` counted memory while land was still being cut**, so it failed now and then on a busy machine. It
  waits for all land now; ten laps end within 700 blocks of each other, where it was 17 000.
- **`tests/road-network`** sets roundabouts and numbers at nodes among its random edits now, and holds the result
  against a clean world with the same settings.

**Checked again by a second reader** (2026-12-30), who read the new code, ran the tests once more with the compiler of
task 13 and drew crossings, a T, a skew one, four arms and a roundabout of their own in Studio. Three things were
repaired after that:

- Somebody whose journey leads nowhere, or on none of its lanes, had it planned again in every frame. Now that is when
  they come to another lane, have come 25 m on, or the streets are others (`journey.az`, "who has no way asks again when
  he comes to another lane, has come on or the streets are others, not every frame"; the test failed before).
- The dashed line in the middle of a street went on beside the island at a roundabout and was cut off there: a stray bit
  of paint. It ends where the island begins (`approaches.az`, "an island parts a street…"; the test failed before).
- Comments that stood at the wrong field and the wrong function (`roadstate.az` of Studio, `networklanes.az`).

After the repairs all 34 Engine tests pass, and the unit tests of the nine modules that have to do with them; so do
`intersections.sh`, `roads.sh`, `racing.sh` and `pursuit.sh` of Studio and `tests/run.sh`. Before them passed: the other
three scripts of Studio, all eleven starters, ten of the fourteen templates (the other four as in task 13), eight of
the nine Vulkan tests (`road-scene` as in task 13), and `qualify.sh` of Studio in a copy.

- **Unit tests of all 62 modules that were made or changed and have any:** four do not pass, and did not before this
  stage: `azora.navigation` does not compile, and `engine.ecs.storage`, `engine.tilemap.atlas` and `engine.tilemap.map`
  meet faults of the compiler.
- **By pointer in Studio:** a lane drawn from its end to another one and taken back; the scene saved after that is the
  same as before. Play begins and ends in it.
- **Speed measured again,** 40 edits before and now in turn: until all is finished 234 ms in the middle and 300 at worst
  (234 and 267 before), the most in one frame 4.6 and 9.8 ms (3.3 and 7.2), all frames together 13.9 and 20.8 ms (11.5
  and 15.7). That is what task 13 has.
- **An old recipe** gives the same world of 9 km with the Engine from before this stage and with that of now.
- **Not run by anybody:** `portrait.sh` of Studio, which speaks aloud, and a build for Android.
- `packages/azora-decals/README.md` said that the browser has no decals. It draws laid ones, and says so now.

## Known limits

- The land of a generated world is a heightfield known every 60 to 125 m. It stays below its streets, so on slopes a
  street can stand metres above it, on a bank of its own.
- What is made of a generated world is kept by its recipe. It does not know when somebody changes a road type of it.
- The height of a lane within a node is a good guess and not the surface: the test allows 0.15 m, and random roundabouts
  had 7 places with up to 0.19 m, where country roads leave them beside their islands (see task 13). Who
  drives stands on the surface; the height of a lane serves to judge crests and to place somebody near it.
- At a roundabout there are no lanes round a corner and no median that goes on: what is set of those does nothing there,
  and Studio does not offer it.
- At a dead end the land comes up to 2 to 4 mm under the pavement in the last decimetre.
- Two streets that cross without a node lie on each other. Drawing in Studio makes a node there; a scene that is
  written by hand does not.

## Left for later stages

- Heights that follow the land, with grades, walls and pins: stage 5. Real bridges and tunnels: stage 6.
- Arrows, stop lines, crosswalks, words, signs, and every number of a national standard: stage 7. The solver says where
  a stop line and a crossing would lie.
- Signals, and drivers who give way: stage 8. Who waits for whom is known.
- Interchanges as ready pieces: stage 12.
- Driving on the left: `drivesOnTheRight()` is one function, and nothing else has been tried with it the other way.
