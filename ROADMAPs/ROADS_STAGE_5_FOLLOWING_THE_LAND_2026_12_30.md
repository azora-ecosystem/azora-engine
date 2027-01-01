# Roads stage 5: following the land — implementation plan of 2026-12-30

**Goal:** "sculpt under a road and watch it follow". Whoever raises a hill under a street sees the street climb it as an
engineer would lay it: no steeper than its type allows, smooth over crests and through hollows, with a cut where it goes
through and a bank or a wall where it stands above. Whoever wants it otherwise fixes a height by hand, and that holds.
Whoever takes the street away finds the land as they sculpted it.

**Architecture:** the land keeps a list of the places where it was sculpted, undone, brought or let go. `RoadNet` reads
it, asks the land again only there, and solves what stands on it: first the nodes, as one graph, then each street alone
between the two states its nodes give it. Both steps are plain functions of the land without roads, the network and what
is held by hand: they know nothing of what was solved before, so the same world always has the same heights, in whatever
order it was made or loaded. What came out is kept with the nodes and the streets, as in stage 3. Walls are found once
all heights are known, and are kept too: a square is built without asking the land.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 5, "The model", "Automatic until touched", "In
Studio", "How it streams", "Speed"; [0.1/roads/README.md](0.1/roads/README.md), "Landscape adaptation, bridges and
tunnels".

**State:** begun on 2026-12-30. The list of tasks below says what is done.

## Measured first

The Engine as stage 4 left it, with 100.8 km of streets and 221 nodes of three arms or more on a sculpted land, Apple M1
Max; one node moves, 40 edits: all of it finished after 234 ms in the middle and 300 ms at worst; on the main thread the
most in one frame 4.6 ms in the middle and 9.8 ms at worst (wanted: below 2 ms). Studio shows an edit after 5 to 27 ms.
A brush under roads moved only the land.

## Decisions

Each of these was open in the plan. The owner was told of them, and has not been asked.

### Heights

- **A height is held, or it is free.** A node goes with the land, or stands where somebody put it (`RoadHeight`). A
  street is held by nothing, by pins, or by a lock over a part or all of it. There is no third thing such as "so much
  above the land": whoever raises a road wants it where it is, and not to see it rise when somebody digs beside it.
- **Limits are met by construction, and not by trying.** Three steps, each with a proof that is short enough to be
  written beside the code:
  1. *No steeper than g.* Of all lines that nowhere rise more than g, the one that is off a wish by the least at its
     worst place is the mean of two: the lowest above the wish, and the highest below it. On a graph both are one walk
     along its streets, for any number of crossings, and a height that is held is a bound of the same kind.
  2. *As little earth as possible.* Inside a street the line comes from the sum of what is cut and filled, and not from
     its worst place: a ravine of 40 m is passed over, and not gone down into. That is a fit with a bound on the slope,
     solved exactly by going along the street once and back.
  3. *No tighter than the crests and the hollows of the type.* The highest line below a given one whose crests are no
     sharper than c is a convex hull, and so is the lowest one above it for hollows. One after the other keeps both, and
     the slope as well. The mean of "crests first" and "hollows first" favours neither the cut nor the fill.
- **A height with its slope is a corridor.** From a place where both are given, a line can only be between two parabolas
  that bend as much as the type allows. The higher of all lower ones and the lower of all upper ones is where the street
  has to be. If they cross, two heights contradict each other, it is known which two, and from where to where.
  Weighed: *a system of equations over the whole network* (every edit moves everything a little, for ever), *trying and
  correcting in rounds* (depends on where it began, and never says that something cannot be), *a spline through chosen
  points* (as the old roads: knows neither slope nor crest).
- **What reaches how far is a fact, too.** A node whose neighbours want nothing of it (*unstrained*) screens off all
  that lies behind it: whatever is wanted there, it cannot be felt here. So an edit goes on from node to node only as
  far as slopes are at their limit, and everything beyond is the same to the last digit.
- **Nodes first, then streets.** A node's wish is the land around it, from the first metres of all its streets. It
  leans as they rise there. Then a street has a height and a slope at both its ends and is solved alone, so any number
  of them can be.
- **What a crossing takes of a street does not climb.** The pavement of a crossing is a plane, so of a street of 26 m
  that loses 13 to it only the other 13 can rise. How much a street can rise between two nodes (`wayBetween`) counts
  the plane at either end as it lies, then the bend into the slope and out of it. How much a crossing takes, and how it
  lies, is found for that from the plan and the land alone (`RoadLevel.ends`), before anybody has a height: otherwise
  heights would come from heights, and the result from the order. Once there are heights a crossing leans as its streets
  would like it, as far as each of them still gets to where it goes with half of what it has to spare (`leanWithin`).
- **Where one street goes on into the next** the slope is between what either would like, and the shorter one has more
  to say, but only as far as either still gets to where it goes and need not go past it (`goOnWithin`, `leastSlope`). A
  hairpin on a hillside between two long legs begins steeper than the legs: with the mean alone its crest was tighter
  than its type allows, on a pass that nobody had touched.
- **Rules for a type that says nothing**, from its speed v alone: at most 13.5 % less 0.27 % for each m/s, between 4
  and 12 %; crests as round as it takes to see something as low as 0.3 m where one can still stop for it, hollows and
  crests so that nobody is lifted by more than 0.5 m/s², and neither tighter than 60 m. These are physics and round
  numbers, and no country's; a type can name its own (`RoadGrading`), and national ones come with stage 7. A type
  without a speed is held to what the slowest road is.
- **Between the limit and half as much again** a road is built and listed as steep, because somebody held its heights
  so. Beyond that Studio refuses, says where and by how much, and leaves everything as it was. In the Engine there is no
  one to ask: there the least steep line is built, and listed.
- **Without any land the old even line stays.** Roads in the air, and the streets of generated worlds, which are solved
  before there is a land, come out to the last digit as in stage 4. New generated worlds do not use the new solver
  either: there the land is made to go with the streets, and not the streets with the land.
- **Bridges and tunnels** come where a street is held so far above the land, or so deep under it, that a bank or a cut
  would be unreasonable: 5 m up and 14 m down unless the type says otherwise. A bridge begins where the bank is no
  more than 3 m high (at 2 m, 40 m of a road that was hardly above the land became one), and a tunnel where there is
  something over it.
- **What nobody asked for is not built in secret:** a height that is held on a street can take an end of it far from
  the land that this end goes with. Beyond where it would be a bridge or a tunnel Studio refuses, and says to hold that
  end as well (`HeightFault.Away`).

### Who changes what

- **The land tells, and nobody guesses.** `landNews` has every place with what became of it: `Sculpted`, `Undone`,
  `Arrived`, `Left`. Only `Sculpted` makes a street move by itself. `Undone` moves none that got its old heights back
  with the same undo. What roads cut is no news, so a road never answers to itself.
- **Streets keep what they were told** of the land, in memory: only places inside what changed are asked again.
- **A scene of before is as it was saved.** Its nodes have no `RoadHeight`. The first time the land under one changes,
  it becomes one that goes with the land if it stood on it, within 1 m, and one held by hand if it did not.
- **Who passes over whom is decided once,** when two streets first cross with room for it between them, and kept
  (`RoadProfile.over`). The land never turns that round; somebody who moves one of the two to the other side does.
- **Only an editor's world follows.** A world has to say so (`FollowLand`); Studio's do. A crater in a game does not
  move the street that is driven on.
- **An edit is all that it changed.** Whoever begins an edit opens a journal; the network writes into it what every
  node and street was before it touches one. So a stroke of the brush brings back the land and every road, however far
  the slopes carried it, and a square that is not loaded is fetched before anything in it is changed
  (`beginShaping`, `shapeAround`, `endShaping` for a stroke of the brush; `planAll` for every other edit). While a
  journal is open, a square that comes has its nodes and streets be as those of the same key that are here already: its
  file knows nothing of the edit yet.
- **What a street knows of a node that is not there is at its own end.** Whether it is a crossing, how it lies there and
  how high it is are kept with the street, so it comes out the same whoever is loaded. Only a street that goes on
  straight into another needs that one for its slope, and is solved again when it comes.
- **A road that is converted keeps its heights** as a lock over all of the street, so that the land may be shaped beside
  it and it stays what it was until somebody takes the lock away.

### On the street

- **`HeightPin`, `HeightLock` and `RoadBank` are entities below their street**, placed by metres from its start, as the
  plan says. Edits, undo and squares take them along with their street, as text beside its own. In a sketch they are
  data (`StreetMarks`), and every way to change a street says what becomes of them: bent, they stay at the nearest
  place; split, each goes with its half; joined, they are one list again. One whose place is gone is named in a message.
- **A lock keeps heights, and is not a second kind of pin:** it has the profile it was given, in even steps. Over all of
  a street it is what the acceptance list calls a designed profile.

### Lines in bends (asked for by the owner, 2026-12-30)

- **A dash is measured along its own line**, not along the middle of the road. Measured along the middle, dashes on the
  outside of a tight bend came out three times as long as those on the inside. What does not come out even goes into the
  gaps; a dash keeps the length its road type gives it (`dashesOn` in `surface.az`). Lines through junctions do the same.
- **A line shows as much of the picture of paint as it is wide.** All of the picture, a metre each way, was pressed into
  the 12 cm of a line and so drawn out eight times along it. It goes on from mark to mark, slanting through the picture,
  or it would wear the same way every metre (`layOn`).
- The asphalt, curbs and sidewalks have their pictures from the place in the world, and were never drawn out.
- **Old Spline Roads keep their dashes as they were**, measured along the middle, because old scenes have to look as
  they did. "Convert to Network" makes them right. A line in the middle of a road never was wrong.

### Banks and walls

- **Slopes belong to the type**, for cut and fill apart (`GroundStrip.fill`). Those that say nothing have 1 in 2 for
  both, as every street has had, so no land of a saved scene changes.
- **A wall stands where a bank has no room:** it would be wider than the type leaves it, or the slope between it and
  another road would be steeper than a bank. Of two roads the one farther from the land has it. Or somebody wants one
  (`RoadBank`), or wants none. The land goes straight up or down inside it (`GroundStrip.wallLeft`, `wallRight`), and is
  beyond it as nobody asked for anything. One wall can hold a cut and go over into one that holds what the street lies
  on: there its top is a parapet. An end goes down with the bank that comes round it, and a wall that goes on beside the
  next street goes on around the corner of the crossing between the two.
- **What is solved for walls is kept** (`RoadSides`), so tiles are still built without asking anybody. Walls follow from
  the solved heights alone, so they are found last. A few streets a frame look for theirs, and whoever cannot wait gets
  all of them at once.
- **A bridge keeps the land below it, and fills none up** (`GroundStrip.fills`): the bank of a neighbour ends under it.
  Where a bridge begins the bank comes down 1 in 1 to what is under it (`GroundWall.spill`), or it would run along the
  side of a valley without ever reaching it.
  Bridges of scenes of before leave the land as they did.
- **Walls are met** (`engine.scene.standing`): wheels stand on them, and nobody drives through them.

### In Studio

- **Nobody has to open anything.** The brushes are the land's own; roads above follow while they move. Raising a node
  holds it, "Follow the land" lets it go. The profile editor is one button away from a selected street.
- **Under a brush pavement and land change together, one step after the other.** A step is: the streets are solved,
  their tiles built, the land cut for them, its triangles made; all of it on other threads but for the first. The next
  step begins when the last one is there (`LandNews.cutting`), and until then what is drawn is what was drawn: pavement,
  cut and triangles of the step before, on which the brush goes on. Otherwise the land lies over a street that goes down
  with it, or the street over the land. An edit by hand is not held back: there the pavement is the preview.
- **The land's triangles are made on threads** (`azora-landscape/src/meshing.az`), what is old longest first. Eight
  nodes a frame, the nearest first, as it was, never got beyond the brush: that changed the nearest ones every time.
- **What a brush shaped is cut on threads too**, where something on the ground is near it (`Land.handShaped`): all of
  it, each time that all of the last time is there. It was cut in the frame itself, all seven levels of it, and beside
  a crossing that took 40 to 80 ms in every frame of a stroke. Whoever is not patient, a game that stands on the land
  for one, still finds it cut on return.
- **Few strips say how the land lies at a place** (`StripsNear`). Up to hundreds reach a column of blocks at a crossing;
  for every 4 by 4 places those that cannot be the lowest cut or the highest fill of any of them are not asked. The
  result is the same to the last digit, which a unit test compares.
- **The land's height at a place is read, not searched** (`Field.highestAt`): 0.4 µs, where a ray took 1.5.
- **The lanes follow a change of the streets two frames later** for whoever drives (`updateLaneGraph` with `patient`):
  the first frame solves the streets, the second takes over their pavement and hands out the land's cut. It is a number
  of frames and not the moment when threads are done, so that whoever drives does the same in every run.
- **The profile is one line** for a street and all that goes evenly on from it, up to the next crossing.
- **Snapping to a contour** is one more rule of the ones there are (`SnapRules.contour`, "One height"): the pointer goes
  to the place near it that is as high as the last point.
- **What the eye needs to know is beside the pointer:** under a brush how steep the roads that go along become, at a
  handle the height, the slope, and how much is cut or filled.

## Constraints

- No git, in any repository. `azora-lang` is not changed. The Engine and Studio are edited by others at the same time.
- Only the sculpted Landscape. `.azon` for data. No third-party code, nothing downloaded.
- Old roads, their drawing and driving, and every name that games use stay as they are.
- Playing reads what was solved; only an edit solves. Nothing depends on the frame rate.
- 100 km of streets and 200 intersections: preview below 50 ms, finished below 250 ms, below 2 ms of it in one frame of
  the main thread; none of it worse than stage 4.

## Where things live

| New | What |
| --- | --- |
| `azora-scene/src/landnews.az` | what became of the land, where, and who tells it |
| `azora-roads/src/limits.az` | the limits of a type: slope, crests, hollows, banks, bridge, tunnel, headroom |
| `azora-roads/src/profile.az` | the heights of one street: fit, corridor, crests and hollows |
| `azora-roads/src/levels.az` | the heights of nodes, as a graph |
| `azora-roads/src/marks.az` | pins, locks and banks of a street, as entities and as data |
| `azora-roads/src/nettable.az` | the network as a table: who holds what, and what was solved |
| `azora-roads/src/netheights.az` | what an edit of the land or a street solves again, and how far that goes |
| `azora-roads/src/following.az` | a stroke of the brush as one edit of the roads |
| `azora-roads/src/journal.az` | what nodes and streets were before an edit |
| `azora-roads/src/heightchecks.az` | what of the heights is beyond a limit, with metres and a reason |
| `azora-roads/src/sides.az` | where walls stand, and how high the land is beyond them |
| `azora-roads/src/sidewalls.az` | what is kept of a wall, and its faces |
| `azora-scene/src/standing.az` | walls that nobody goes through |
| `azora-landscape/src/meshing.az` | the triangles of a land, made beside the game |
| `azora-roads/src/stretches.az` | stretches of a street, cut and joined |
| `tests/road-land` | the network on a land that changes |
| `tests/road-shaping` | brush strokes by chance under a town: roads, land, contact and lanes as if laid from nothing |
| `azora-roads/src/profileline.az` | a street and what goes on from it as one line, with land, crossings and room |
| `azora-roads/src/contour.az` | the places near one that are as high as another |
| `azora-roads/src/markediting.az` | what somebody does to a stretch: locks, walls, letting go |
| `tests/road-cells/src/shaping.az` | the same in squares: who comes when, and strokes over some that are not there |
| Studio `roadwatch.az` | what is wrong with heights, and the facts of a street in words |
| Studio `roaddraw.az` | outlines, pins, arrows and numbers in the view |
| Studio `roadheights.az`, `roadheightpanel.az` | what the panel and the commands do with heights |
| Studio `roadprofile.az`, `tests/road-land.sh` | the profile editor; sculpting, pins, walls and the profile by script |

| Changed | What |
| --- | --- |
| `azora-landscape` `land.az`, `grading.az`, `field.az` | tells its news; two slopes, and banks that end at a wall; what a brush shaped is cut on threads; the height at a place |
| `azora-render` `land.az` | triangles from threads; what is cut for a new ground is seen all at once |
| `azora-scene` `ground.az` | `GroundStrip` with `fill`, `fills`, `wallLeft`, `wallRight`; walls on a sheet |
| `azora-roads` `network.az`, `solve.az`, `parts.az`, `types.az`, `sketch.az`, `edit.az`, `surface.az`, `tiles.az` | |
| Studio `state.az`, `landscape.az`, `roadtool.az`, `roadview.az`, `roadpanel.az`, `roadstate.az` | |

## Review focus

- The same heights whatever came first: edits, undo, squares, a program that opens the file.
- Nothing beyond an unstrained node moves, not in the last digit, and not after ten rebuilds.
- What was held by hand is where it was put, or there is a reason beside it.
- A scene of stage 4 that is only opened has the same roads and the same land.

## Tasks

- [x] 1. The land tells where it changed, and how.
- [x] 2. Limits of a type, in its file and by rule.
- [x] 3. The heights of one street; awkward cases as unit tests.
- [x] 4. The heights of nodes; what is strained, and how far that goes.
- [x] 5. Pins, locks and banks as entities, in the network's table.
- [x] 6. The network follows the land; headroom; the journal; what cannot be met.
- [x] 7. Banks of two slopes, and banks that end at a wall.
- [x] 8. Walls: where, their faces, ends and corners.
- [x] 9. Bridges and tunnels where the land asks for them.
- [x] 10. Pins and walls in the sketch, in edits, in undo and in squares.
- [x] 11. `tests/road-land`, `tests/road-shaping`, and streets that go with the land in `tests/road-cells`.
- [x] 12. Studio: roads follow the brush, one undo, heights in the view, problems, commands.
- [x] 13. Studio: the profile editor.
- [x] 14. Pictures: day, night, wet, snow; from above, beside and the driver's seat; mend what is wrong.
- [x] 15. Everything again, and measured. Verified on 2027-01-01; see the record below.
- [x] 16. README files and the acceptance list. The stage 5 checks below passed on this host.

## Verification · 1 January 2027

Host: Linux cursor 6.12.120+ x86_64. Compiler: Azora 0.1.0-dev.1 native Linux x64, azora-lang `4330b339e`.

| Check | Result |
| --- | --- |
| `tests/road-land` | Pass. Output matched `expected.txt`. A hill of 18.23 m under a street looked again at 4 of 24 streets. |
| `tests/road-shaping` | Pass. Ten rebuilds matched. Traffic stayed in lane and on the ground. Six cars stopped at a wall. |
| `tests/road-cells` | Pass, after Linux `az_live_heap` was added to the runtime. Heights and walls matched in squares. |
| `profile`, `levels`, `limits` unit tests | Pass: 12, 6 and 4. |
| `netheights`, `heightchecks` | No `test` blocks in those files. Their checks ran inside `tests/road-land`. |

Locked heights held in the mountain-pass case printed by `tests/road-land`. No named check was skipped.

Small undulations inside the crest and hollow limits now stay on the pavement. A wave that would break a crest is smoothed. See the profile test `a gently uneven road follows the waves, and a tight crest is smoothed`.

## Evidence

All of 2026-12-30, on an Apple M1 Max, with the compiler of that morning.

**Heights** (`tests/road-land`, unit tests of `profile`, `levels`, `limits`, `netheights`, `heightchecks`):

- Under a street a hill of 18 m is raised: 4 streets of 24 are looked at again, over 480 m. All others keep their
  heights to the last digit, and do after ten rebuilds of a copy of a copy.
- 40 random edits, and 24 random strokes of a brush, come out as if everything had been laid from nothing. Nowhere is a
  street steeper than its type, or it says so, with the reason and from where to where.
- A mountain pass with two hairpins on a slope of 20 %: the land is raised and lowered across one of them four times.
  The hairpin goes 7 m up and 10 m down with it, a hundred metres that are locked beside it hold (to the millimetre,
  and to 2 cm where they begin and end), ten rebuilds of a copy of a copy are the same to the last digit, and 600 m farther on
  nothing is solved again.
- Without its streets the land is as it was sculpted.
- Traffic keeps its lanes and stays on the ground; six cars that are driven at a wall do not get past it.

**The land, the pavement and what is met** (`tests/road-shaping`): after strokes by chance under a town there is no
land over pavement and no gap beside it, and roads, land, contact and lanes are those of a clean start.

**Squares** (`tests/road-cells`): from west to east and from corner to corner, in a game and in an editor, the heights
and the walls are the same at every moment, and nothing is written. Four strokes with few squares there do what they do
in the whole world, and are undone.

**Scenes of before**: three that the Engine of that morning saved (69, 165 and 43 streets with crossings and
roundabouts; 30,477, 76,782 and 54,218 triangles) opened by both Engines: every corner of every triangle, every strip
and the height of the cut land at 116,281 places are the same, in a game and in an editor. Saved again their text has
one empty field more, `RoadProfile.over`. A world of an old recipe comes out the same to the letter.

**In Studio** (`tests/road-land.sh`, 32 checks, by its own script): sculpting under streets and crossings, one undo for
land and streets, pins by their arrow, in the profile and by commands, locks, walls, what is refused, one height, and
squares; saved and opened again.

**Speed**, with 100.8 km of streets and 221 nodes of three arms or more. One node moves, 16 edits each in the first two
columns and 8 in the last, run in turn; middle / one in ten / worst, in ms:

| | Target | Before the stage | Now, the same scene | Now, streets that go with the land |
| --- | --- | --- | --- | --- |
| All of it finished, the land cut too | 250 | 250 / 317 / 317 | 234 / 284 / 284: **missed in part** | 217 / 234 / 234: **met** |
| On the main thread, the most in one frame | 2 | 5.6 / 10.2 / 10.5 | 4.3 / 4.8 / 4.9 | 4.6 / 5.1 / 5.1: **missed, but better** |
| On the main thread, all frames together | 2 | 17.1 / 25.0 / 28.0 | 18.0 / 22.7 / 23.1 | 19.7 / 23.1 / 23.1: **missed** |

The first column is the Engine of before, measured again in turn with the others. Measured alone on the evening before,
with 40 edits, it had 4.6 ms in the middle and 9.8 at worst in one frame.

A stroke of a brush of 24 m radius under streets, 60 frames, 8 strokes:

| | Middle | Worst |
| --- | --- | --- |
| Streets, land and lanes on the main thread, the most in one frame | 5.4 ms | 6.9 ms |
| The same in the mean of all frames of a stroke | 2.1 ms | 2.5 ms |
| The brush itself, the most in one frame (before the stage, at worst: 35 to 81 ms) | 6.2 ms | 6.9 ms |
| Steps in which the streets went along | 13 | 15 |
| Everything finished after its end | 136 ms | 172 ms |

In Studio, on the same streets: the pavement of an edit is there after 1 or 2 frames (7 to 34 ms, on a screen of 60 Hz;
stage 4 had 1 or 2 frames too, at 120 Hz), the cut land after 5 to 7 frames (8 to 11 before). To show a plan takes the
main thread 1.2 to 4.1 ms where it took 0.6 to 2.2, which is **worse**: heights are solved for whatever moves, also
along the streets that go with it. An idle pointer costs 0.25 ms (0.1 before). Not measured: the profile editor.

**What is left above the 2 ms.** The frame in which the streets are solved and their squares handed out takes up to
5 ms, and the one in which the lanes follow 2 to 3.5. Either is one piece of work that reads the network as it is at that
moment; to take less in one frame it would have to be done in parts, or on a copy.

## Known limits

- On the web, where there are no threads, streets go along when the brush rests and not while it moves: the land is cut
  there a little in every frame, where everybody sees it, and would lie over the streets all the while.
- Water under a street is not looked at: a road goes down to the bed of a lake as it does into a valley.
- The top of a wall above the road (a parapet) is only drawn. Wheels are stopped by the wall, not by its parapet.
- On land steeper than 1 in 1 the bank before a bridge has nowhere to end and runs far down the slope.

## Left for later stages

- What bridges and tunnels look like, pillars, portals: stage 6. The limits of a country: stage 7.
- Fences and barriers on walls, lamps: stage 11.
