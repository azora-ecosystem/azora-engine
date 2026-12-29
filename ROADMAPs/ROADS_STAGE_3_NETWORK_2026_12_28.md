# Roads stage 3: the network — implementation plan of 2026-12-28

**Goal:** "draw any street": pick a road type in Studio, click twice on the sculpted land, and there is a street with
asphalt, curbs, sidewalks and lane lines that cars drive on at once, in the editor and in the game. It can be bent,
split, raised, retyped, removed, undone, saved, and streamed by cell.

**Architecture:** a street is data: nodes, and segments between them with two handles and a road type. A system keeps
the *network*, a table of nodes and segments by their saved keys, in step with the entities, and notes what changed.
What changed is solved in the plan (where each segment ends at its nodes) and in height, and cut into *tiles* of 64 m.
A worker makes the tiles that were touched: triangles to draw, to drive on, lines, and what the land is cut by. A tile
is one shared, never changed *sheet* of the world's `Ground`, so copying the ground copies references, and the land, the
colliders and the plants look only at sheets that are new.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 3, "The model", "What can be built", "In Studio",
"How it streams", "Speed"; [0.1/roads/README.md](0.1/roads/README.md), what of it belongs to this stage.

## Measured first

100 km of roads as they were (1050 `SplineRoad`s of 100 m, a section every 6 m, four triangles a section, no curbs), on
an Apple M1 Max, all on the main thread, after any change to any of them:

| | |
| --- | --- |
| Laying it for the ground, with its contact | 12 to 19 ms |
| Finding out what changed for one land (`groundPieces`), once for each side | 37 ms |
| Its lanes (`buildLaneGraph`) | 25 ms |
| A collider's copy of its contact (71 400 triangles) | 0.5 ms |

A street with curbs and sidewalks has about five times the triangles. So an edit has to stay local, and neither the
ground nor its readers may walk over everything.

## Decisions

- **Keys are text** ("r7k2m9x4qd"), made at random: two people, or two cells that are not loaded together, never make
  the same one, which a counter or a 32 bit number could. The network gives each a small number while it is in the
  world.
- **One fact in one place: a node's height is its place's.** The plan has a segment keep heights above the ground at
  both ends. Two streets that meet would then keep the height of their node twice and could disagree. So a node stands
  where it stands, `roadLift` tells how far above the land that is, and `RoadElevation` on a segment says what the road
  between does: `.Automatic` (a bridge where it is 5 m and more above the land), `.OnGround`, `.Bridge`, `.Tunnel`.
- **What was solved is saved.** `RoadProfile` on a segment has the places of its ends, how much is cut off at each, and
  its heights every 8 m with what holds them up. A game with its cells never asks the land for a height, so nothing
  depends on which cell came first; where the node of an end is not loaded, the profile is what is known of it. It keeps
  a print of what it was solved from: what does not match is solved again, and nothing else is.
- **Who knows the land?** `azora-roads` must not know landscapes. `@LandSource` in `engine.scene.ground` marks a
  function that answers with the height of the land as it is without roads; `naturalLand(world, x, z)` asks all of them.
- **A cross-section is a line of points** from left to right, aside and up; a strip lies between two of them. A step
  between two strips is a face that leans a little, within the higher strip. Seen from above nothing overlaps, so the
  contact of stage 0 (`pavedHeight`, `castPaving`) works on curbs as it is, and a wheel climbs them.
- **Two arms** go on into each other. Of one type and one direction they share their last section. Else both are cut
  back and a short curve joins them; on it the two sections are blended point by point. Strips are paired by use and
  direction (the longest common order), and one without a partner narrows to nothing.
- **Three and more** get one patch: every arm is cut back to where its edges meet its neighbours', its curbs come down
  over the last 1.5 m, and the patch is spanned over the very points where the arms end. Two ways to fill it were
  weighed: *a fan from the node* is smooth, but wrong where the outline is not seen from the node; *cutting ears* always
  works but gives long triangles. The fan is taken: arms are cut back until every one of their ends is seen from the
  node, so it always works, and where two arms leave more than half a circle free the outline goes by the node itself.
- **`solveNode(arms)` is one function with one result** (`NodeShape`: how much each arm is cut back, and how the node is
  filled). Stage 4 replaces it.
- **Sheets.** Weighed: *one flat array, swapped*, is simple, but each collider copies 40 MB and each land compares every
  piece; *one layer for each tile* needs no new code, but everything loops over layers. Taken: `GroundSheet`s in a
  layer, shared by reference, each with its own small grid, found through one coarse grid. Readers go through the
  functions of `engine.scene.ground`, so games that call `roadSurfaceAt(surface.roads, …)` find tiles as well as old
  triangles.
- **The old roads stay a source of their own.** `layRoads` and `buildRoadNetwork` are not touched; the network is a
  second layer of the ground. `buildLaneGraph(world)` gives the lanes of both.
- **An edit is a value**, `RoadEdit`: nodes and segments by key, before and after. Applying it, taking it back, one undo
  and saving into cells are all the same operation, whatever the size, and none of it depends on entity numbers.
- **Tiles are given to the span whose middle is in them.** Nothing is cut at a tile's edge, so there is no seam to
  close.
- **Lines lie on the pavement as laid decals,** one line at a time, by the two or three sections around a span: the cost
  does not grow with the length of the street.
- **Road types are `.azon` files** in `Roads/`, with `"format": "azora-road"` as landscapes have theirs. The plan had an
  ending of their own, `.azroad`; the owner chose `.azon` on 2026-12-29: it is what is in them, and the format says the
  rest. They are read and written by the language's own serializer (`decodeSerialValue`, `encodeSerialValue`), which
  knows no comments, so what a type has to say about itself is its `notes`. They are read by path; the network keeps a
  print of each, so a type that is changed or saved changes every street that has it. A street whose file is missing is
  drawn as a plain two-lane street, and says so once.
- **Roads of a world in squares are a layer of their own**, `<world>/roads`, beside the squares somebody made or cooked:
  a road tool never rewrites a file that is not its own. `cells.azadded` names such layers. `CellGrid` says where the
  squares are, `lookAtCells` holds some for a hand that is not where the camera is, `openCells` brings those an edit
  needs, `CellDrafts` keeps what is changed until it is saved. All of it is in `engine.scene`, so neither roads nor
  `azora-world-partition` knows the other.
- **A node is in its own square, a street in every square within 32 m of its middle line** (`besideStreet`), whatever
  its type: so retyping it does not change where it is written. `openStreets` brings the squares an edit has to see
  first.
- **What is written goes through the standard serializer**, both ways: types, and the squares of roads. A solved street
  is numbers in arrays, which the scene format got for it. A square that cannot be read stays as it is and says so.
- **Work beside the game** is a snapshot nobody else touches, done by `azThread`, whose threads wait for more work: one
  that ends would take the free blocks of the allocator along. Whoever can wait for land says so (`patient`), so games
  that ask for a collider at once get it as before.
- **Lanes know who they are** (`Lane.identity`), made from the segment's key and the place of the strip, so a route
  survives an edit elsewhere, and `updateLaneGraph` replaces only the lanes of what changed, in their old places.
- **Marks are seen from the program's main file only.** `reflect<*>.withAnnot<X>` finds the modules a program imports
  itself, or gets by `exposed import`; a marked function that is only imported deeper is left out without a word. So the
  saved components have a module of their own (`parts.az`), the landscape's two answers as well (`answers.az`), and
  `engine.game` exposes both. `tests/road-scene` is a game that names no road, and fails without that.
- **`@BeforeGround`** marks what has to be planned before the ground is laid. Roads use it for their heights, so a
  street that comes with a square is in the ground of the same frame.
- **Squares an edit needs are held** (`holdCells`) from when it begins until the tool lets go, by the name of whoever
  holds them; otherwise they would go again before the click, being far from the eye.
- **A key that is made of numbers is multiplied by odd ones.** A `Long` is its own hash and a map goes by its lowest
  digits, so keys with round factors all lie in one place. The columns of the land had such keys since stage 1: Studio
  on a land of 3.5 km stood still for more than 90 s, and now runs at 80 to 120 frames a second.
- **The road tool looks at the land as somebody who can wait** (`patient`), so it is cut beside the game: 604 ms on the
  main thread before, 91 to 123 ms beside it after.
- **Bridges have a deck of their own** (`deck.az`), closed and seen from all sides. The one of a `SplineRoad` has no
  underside, a slot beside its parapets, and those on the left inside out; it stays as it is, because old scenes have to
  look the same. A crossing where all streets come on bridges is held up as well.
- **What cannot be built is said, with its number**: too steep (45 %), too tight for its width, too short between two
  nodes, too low over another street. The limits are what the geometry can carry and belong to no country; the grades
  and radii of real streets come with stages 5 and 7.
- **Converting** loses nothing in silence. A `SplineRoad` becomes a type of its own, written beside the others, and as
  few streets as stay within 0.2 m of it beside and 0.3 m in height. What a street has no place for is said (the island
  of a roundabout, a tunnel height of its own), and a junction that loses something stays in the scene, switched off.
- **Types are saved with the project**, not at once: what somebody tries in the cross-section is undone like all else.

## Interfaces

- `sketchOf(world)`, `RoadSketch.draw`, `.split`, `.bend`, `.moveNode`, `.retype`, `.remove`, `.drawGrid`,
  `.drawBeside`, `.drawLine`; `checkStreets(world, sketch)`; `RoadDraft.show`, `.takeBack`, `.finish`; `putRoads(world,
  from, to)`.
- `solveNode(arms): NodeShape`, which stage 4 replaces, and `solveHeights(…)`, which stage 5 does.
- `roadTypes(world)`, `roadTypeAt(world, path)`, `keepRoadType(world, path, type)`, `readRoadType(text)`,
  `writeRoadType(type)`.
- `groundSheets(ground)`, `pavedHeight(layer.paving, x, z)`, `naturalLand(world, x, z)`, `@LandSource`, `@BeforeGround`.
- `CellGrid`, `lookAtCells`, `holdCells`, `leaveCells`, `openCells`, `CellDrafts`, `@CellPart`.
- `updateLaneGraph(world, graph)`, `Lane.identity`; `buildLaneGraph(world)` as before.

## Constraints

- `roadSurfaceAt(surface.roads, x, z)`, `castRoadSurface(surface.roads, …)`, `buildRoadNetwork(world, .Render)`,
  `network.triangles`, `roadNormal(t)`, `cacheStaticRoadTransforms()`, `loadLandscapeColliders`,
  `syncLandscapeColliders`, `castLandscape`, `landscapeWheel`, `landscapePenetration`, `drawScene`, `LaneGraph` and
  `buildLaneGraph(world)`, and shaders written by hand that call `localLights`: names, signatures and results as before.
- Scenes with `SplineRoad` and `RoadJunction` look and drive exactly as before.
- `azora-roads` holds no number that belongs to a country, and never imports `azora-world-partition` or `azora-game`.
- Terrain is the sculpted landscape. Nothing new is built on heightfields; they go on being cut as before.
- No git, no new keyword, no third-party code, nothing downloaded, no numbers fitted to a scene, nothing that depends on
  the frame rate.

## Where things live

| File | What |
| --- | --- |
| `azora-scene/src/ground.az` | `GroundSheet`, `PavedGround.sheets`, `sheetChanges`, `@LandSource`, `naturalLand` |
| `azora-roads/src/types.az` | `RoadStrip`, `RoadType`, their `.azon` files, `RoadTypes` |
| `azora-roads/src/curve.az` | `RoadCurve`: places, ways, bends, splitting; `fitting.az`: curves through a drawn line |
| `azora-roads/src/parts.az` | `RoadNode`, `RoadSegment`, `RoadElevation`, `RoadProfile`, `RoadGroup`, relations |
| `azora-roads/src/network.az` | `RoadNet`, `planRoads`, what changed |
| `azora-roads/src/section.az` | cross-sections, and blending two of them |
| `azora-roads/src/solve.az` | `solveNode`, heights |
| `azora-roads/src/surface.az` | pieces into triangles, contact, cuts and lines |
| `azora-roads/src/deck.az` | what carries a bridge |
| `azora-roads/src/tiles.az` | tiles, the worker, the layer of the ground |
| `azora-roads/src/tiledrawing.az` | drawing the tiles |
| `azora-roads/src/networklanes.az` | lanes of the network, changed locally |
| `azora-roads/src/workers.az` | tiles built beside the game; the web has its own copy, which builds them at once |
| `azora-roads/src/turns.az` | the lanes across a node |
| `azora-roads/src/sketch.az` | `RoadSketch`: draw, split, bend, retype, remove, cross, on a copy of the network |
| `azora-roads/src/edit.az` | `RoadDraft` shows a sketch, `RoadEdit` is what came of it; roads in squares |
| `azora-roads/src/checks.az`, `snapping.az`, `beside.az` | what cannot be built and why; what a pointer means; parallel streets |
| `azora-roads/src/convert.az` | old roads as streets |
| `azora-landscape/src/cutting.az`, `cutters.az` | land cut beside the game |
| `azora-landscape/src/answers.az` | how high the land is, and when a square of it is ready, for whoever asks by a mark |
| `azora-scene/src/cells.az`, `celldrafts.az` | the squares of a world, who looks at them, what is changed in them |
| `materials/roads/` | the neutral types, and concrete and paving made by `tools/generate-road-materials.py` |
| `runtime/src/ffi/az_ffi.c` | `azThread`: threads that wait for more work |
| `tests/road-network`, `road-cells`, `road-scene` | build, contact, lanes, driving, random edits; squares in any order; a game that names no road |
| Studio `native/src/roadstate.az`, `roadtool.az`, `roadview.az` | the tool's state; its commands; its pointer and what it shows |
| Studio `native/src/roadlibrary.az`, `roadpanel.az`, `roadsection.az`, `roadconvert.az` | types and their pictures, panel, cross-section, Convert |
| Studio `native/tests/roads.sh` | all of it, as a person does it |

## Review focus

1. An edit gives what a clean rebuild gives (tests with random edits), and any order of cells what the whole world does.
2. What the main thread does after an edit, with 100 km of roads.
3. Old roads: pictures and lane graphs before and after.
4. Curbs: seen, felt by wheels, and ended cleanly at nodes; joints of two types; no cracks.
5. One action, one undo.

## Tasks

- [x] 1. Road types and the library of neutral ones; curves; cross-sections. Unit tests.
- [x] 2. The model: components, relations, `RoadNet`, `linkRoads`, solving nodes and heights. Unit tests.
- [x] 3. Sheets of the ground and their readers: contact, land, plants. Unit tests, `tests/ground`.
- [x] 4. Surface: tiles, worker, drawing, bridges and tunnels as today's. Pictures.
- [x] 5. Lane lines.
- [x] 6. Lanes with identity and speed; traffic, routes and chases across nodes; local changes.
- [x] 7. Old scenes: pictures and lane graphs compared; Convert to Network.
- [x] 8. Local rebuild: random edits against a clean rebuild, `tests/road-network`; measured with 100 km.
- [x] 9. Cells: `tests/road-cells`.
- [x] 10. Studio: panel, drawing, snapping, editing without a tool, types, bulldozer, cross-section, Convert, commands,
      `native/tests/roads.sh`.
- [x] 11. Materials of our own for what is missing.
- [x] 12. Everything again: Engine, Studio, starters, templates, Vulkan; pictures by day, at night, wet, in snow;
      READMEs.

## Evidence

All on 2026-12-29, Apple M1 Max, on its battery, with one frozen copy of the compiler for "before" (the Engine as
stage 2 left it) and "after".

**Speed**, with 100.8 km of streets, 221 nodes of three arms or more, on a sculpted land. "In Studio" is an optimised
build (`-O2`) with a new street that follows the pointer, eight steps, run twice, 80 to 120 frames a second. "Engine
alone" is one node moved, eight edits, run three times, in frames of 16.7 ms.

| | Target | In Studio | Engine alone |
| --- | --- | --- | --- |
| First preview: the pavement is there | 50 ms | 4 to 21 ms, 1 or 2 frames: **met** | |
| All of it finished, the land cut too | 250 ms | 4 to 100 ms, 1 to 11 frames: **met** | 184 to 267 ms, middle 234 to 250: **missed in part** |
| On the main thread, the most in one frame | 2 ms | not measured by itself | 2.0 to 7.2 ms, middle 3.5: **missed** |
| On the main thread, all frames together | 2 ms | not measured by itself | 8 to 16 ms, middle 12: **missed** |

- **Where the time goes.** The streets themselves cost the main thread about 1.8 ms an edit, measured without a land.
  The rest is the land: finding the columns that changed, and putting what the workers cut in its place. That is work
  in `azora-landscape`, and the first thing to do about the target that is missed.
- **Everything from nothing:** 107 ms to place, 68 ms to plan, 34 ms to build on eight threads, 57 ms to cut the land,
  19 ms for 3188 lanes, 22 ms for the colliders around one place.
- **The size of an edit:** one street of 100 m is 856 bytes of history. A grid of 10 by 10 streets, 360
  nodes and streets after it is split at its crossings, is one record of 136 KB, drawn, shown and kept in 18 ms. Measured
  with the functions Studio calls, outside of it.
- **Not measured:** what the pavement costs the GPU, against old roads of the same length.

**Tests:**

- **All 33 projects with an expected output pass,** new among them `road-network`, `road-cells` and `road-scene`.
  `tests/run.sh`: 12 of 12. The unit tests of every module made or changed pass.
- **Each new project fails without what it tests.** Planted one at a time in a copy: squares that are not built again
  after an edit, lanes that are not joined again at a node, a street that forgets how it was solved, a square whose
  unsaved text is not read, a sheet lost for each square built (59 902 blocks a lap, where 200 are allowed), the marks
  of the land and of the streets left out of a game. All seven were caught.
- **Two of them failed now and then at first,** where they count memory: `road-cells` in two runs of this day and
  `road-network` in one, when much else ran or on a cold start. They compared two single moments, and what is in use
  goes up and down by itself. They hold the least of one stretch against the least of the next now, and passed seven
  runs in a row, cold, warm and side by side. 4000 edits in a row, with the system's allocator, end with as much
  memory in use as the 250th: 33 MB. With Azora's own it goes from 85 MB to about 120, ever slower.
- **Studio:** `native/tests/roads.sh` (new, 25 checks), `decals.sh`, `racing.sh`, `pursuit.sh`, `forge.sh`,
  `motion.sh` pass. The numbers that racing and pursuit print are those of before, to the last digit. `portrait.sh`,
  which plays a voice aloud, and `qualify.sh` were not run.
- **Starters and templates:** the eleven starters of Studio build and run, the fourteen templates compile.
- **Vulkan:** `particles`, `render-stages`, `local-lights`, `foliage`, `weather-parts`, `ground`, `road-network` and
  `road-cells` pass. `road-scene` gives the right answers, but its output has three lines more, which say that the
  materials of the project have not been cooked for Vulkan. A town of streets draws, without its lane lines.
- **Web:** a town of streets compiles and links for the browser. It was not run in one.

**Old roads are as they were.** `3d-racing`: 137 lanes, 80 across junctions, 15 012.207 m; `3d-pursuit`: 136, 96,
8554.312 m. A sum over every number of every lane, and over the lanes nearest to 2000 places, is the same before and
after. The fifth frame of both differs by 0.0016 and 0.0000 of 255.

**Looked at:** streets from above and from the driver's seat, by day, at night, wet, in light and in deep snow; a node
of five arms, bends, a hollow, a hill, joints of street, gravel and country road, a path that ends in a street, a
highway, a tunnel, a bridge from below, a crossing of bridges, a road across the edges of squares, grass on a median.
In Studio: the panel, every tool, the arrows and knobs, what is red and why, the cross-section, Convert, Play.

**Faults found by looking,** all repaired: a game drew no streets at all, since nothing it imported led to their marks
(`tests/road-scene`). Bridges had no underside, and pillars that were inside out. Studio stood still with 100 km of
streets, since the columns of a wide land all wanted the same places of a map; that was so before this stage. Deleting
"Roads" in the tree only took the group away, since two packs had one name.

**Checked again by a second reader** (2026-12-29), who read the new code, ran all of the above once more and drew a small
town of their own in Studio. Three things were repaired after that:

- Two cuts of the land that were under way at once could lie on each other the wrong way round when the older one was
  done last. They lie in the order they were handed out now (`land.az`, "what was handed out last lies on top, whoever
  is done first"; the test failed before).
- "Convert to Network" took away a Spline Road with a single point, of which no street comes. It stays now, and Studio
  says so (`roads.sh`, "a road that is only begun stays, with its point"; the check failed before).
- `tools/build-web.py` takes the folder `Roads` along.

## Known limits

- **The main thread does more than 2 ms after an edit** where a land is cut, see above.
- **Nodes are plain.** Corners are straight, and streets that leave a node in almost the same direction are not joined
  well. There are no islands, crosswalks or signals. Where a sidewalk tapers in a bend the kink can be seen.
- **No lane lines on Vulkan and the web,** which have no laid decals yet.
- **Land sculpted under a street** does not move the street until the street is edited (stage 5).
- **Old roads:** a `SplineRoad` that ends at a node of the network is not joined to it, and old roads that are
  streamed in after the lanes were made are not in them.
- **Cars stop at dead ends.** Parapets are seen but do not hold a car. Pillars are 35 m long at most.
- **Squares:** the patch of a node is missing while the node's own square is not there. Roads go to the scene if the
  World Partition was moved (Studio says so), and in worlds that are generated. Two tabs with scenes of one folder do
  not see each other's unsaved squares. A square that was emptied leaves an empty file.
- **Road types** are written with the project, not with each change. Comments in a file are not read; `notes` is for
  them.
- **In deep snow** lines vanish, while the faces of curbs stay dark.
- **The runtime library has to be built again** (`runtime/build.sh`) in an older checkout. The Windows branch of its
  new thread queue was never compiled.

## Left for later stages

- Corners with radii, islands, crosswalks, turn lanes, roundabouts, signs and signals: stage 4.
- Heights that follow the land with grades, walls and pins: stage 5. Real bridges and tunnels: stage 6.
- Arrows, words, crossings and the American standard: stage 7.
