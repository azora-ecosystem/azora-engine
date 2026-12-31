# Roads

[Test network](../../tests/road-network/src/main.az) · [Intersections](../../tests/road-junctions/src/main.az) · [In squares](../../tests/road-cells/src/main.az) · [On the land](../../tests/road-land/src/main.az) · Design of the [network](../../ROADMAPs/ROADS_STAGE_3_NETWORK_2026_12_28.md) and of its [intersections](../../ROADMAPs/ROADS_STAGE_4_INTERSECTIONS_2026_12_29.md) and of its [heights](../../ROADMAPs/ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md) · [Plan](../../ROADMAPs/ROADS_PLAN_2026_12_23.md) · [Traffic](../azora-driving/README.md)

Streets that are drawn, driven on and driven along. A street is a `RoadSegment` between two `RoadNode`s, with a road type. From that alone come the asphalt, the curbs one feels, sidewalks, all that is painted on them, the cut in the land, bridges, tunnels, and the lanes that traffic takes.

```azora
import engine.roads.network

fin west = world.spawn()
world.insert(west, Transform(translation: .(-80.0, 0.0, 0.0)))
world.insert(west, RoadNode("west"))
fin east = world.spawn()
world.insert(east, Transform(translation: .(80.0, 0.0, 0.0)))
world.insert(east, RoadNode("east"))
world.insert(world.spawn(), RoadSegment("main-street", "west", "east", "Roads/street.azon"))
```

The module is there with `import engine.game`; no system has to be called. In Azora Studio streets are drawn with **World → Roads…**.

## The parts

| Component | What it says |
| --- | --- |
| `RoadNode` | A place where streets begin, end or meet, with a key of its own. How high it stands is the height of its `Transform` |
| `RoadSegment` | The keys of its two nodes, its type, and the two handles that bend it |
| `RoadElevation` | What it does in between: `Automatic` goes over what is far below it, or `OnGround`, `Bridge`, `Tunnel`. A tunnel has its mouths where the land is a metre over its vault; before them the road is in a cut |
| `RoadIntersection` | On a node: what somebody wants otherwise than its streets do by themselves. Without it all is automatic |
| `Roundabout` | On a node: one drives round it. Its radius, lanes, apron and grass; as large as it needs to be without them |
| `RoadHeight` | On a node: whether it goes with the land or is held where its `Transform` is. Without it the node is as it was saved |
| `HeightPin`, `HeightLock` | Below a street: a height that is held at one place, and a stretch whose heights stay as they are |
| `RoadBank` | Below a street: a wall, or none, on one side of a stretch, whatever the rule says |
| `RoadProfile`, `RoadPatch`, `RoadLevel`, `RoadSides` | What was solved: the heights along a street and what its nodes take of it; how far a node reaches, and how it leans; where walls stand. Made and kept up by the package, and saved, so a game never asks the land |
| `RoadGroup` | Holds the nodes and streets of a scene together in its list |

Keys are text and are what is saved. `StartsAt` and `EndsAt` are the relations between the entities, and follow the keys.

Change any of them at any time: only the squares of 64 m that it touches are built again, beside the game. `RoadProfile` alone is not to be written.

## Design a street

Open **World → Roads → Design a street**. Choose lanes per direction, transit and side strips.
For a stop, enable **Platforms and shelters** before creating the type. The island takes 2.5 m per side.
Use **Edit section** to duplicate, move, turn or resize a strip. Editing a shared type changes all streets
using it. Save a copy first to change a single corridor. On a tram or trolley strip choose the support style
for both directions. Under **Markings** switch the scene profile. Custom uses the authored line settings.

```az
import engine.roads.boulevard
import engine.roads.types

fin tram = cityStreet("West", .(transit: .Tram, poles: .CentreT, stops: true))
fin bus = cityStreet("Station", .(transit: .Bus, cycle: true, stops: true))
fin trolley = cityStreet("Central", .(transit: .Trolleybus, arms: .Split))
```

Only `Lane` feeds the general car graph. See the [procedural guide](../../ROADMAPs/ROADS_PROCEDURAL_2026_12_31.md)
for layout sizes, crossings, station placement, references and known limits.

## Running a service

After the network settles, call `serviceLine(net, types, keys, use)` from `engine.roads.services`.
Pass at least three node names in travel order, omitting the repeated first node. Segments must be named
`start-end` in their authored direction. Each piece must have a matching strip in the requested direction.
An empty path means the circuit could not be built. Platforms beside the chosen strip supply stop distances.
Rebuild lines after road edits. Use `advanceService(run, line, step, train, limit)` in a fixed update.
The optional limit is free distance in metres. Read `line.path.pointAt(run.along)` for the vehicle centre.

The default railway gate stays raised. Selecting game control leaves the bases and signal heads in the mesh.
Use `gateSite(arm)` from `engine.roads.transit` for the hinge location and span. The game must supply the
arms and lamps, combine approaching and occupying trains, call `updateCrossing` once per crossing per tick
and apply the resulting state to approaching traffic. The TestRoads example uses east–west road approaches.

## Pedestrian access

Call `walksAt(net, types, node)` in `engine.roads.footways` after roads settle. Each returned open track
follows one sidewalk to the painted zebra and returns on the opposite sidewalk. The `enter` and `leave`
distances delimit that crossing. Recompute the tracks after editing their roads. For urban platforms,
`ServiceLine.boarding` stores the island and sidewalk centres beside each stop. A median tram platform
with suitable access and enough length also has a marked crossing behind the shelter. `PavedPiece.access`
sets the two edges and chainage for this paint. The TestRoads crowd uses these distances and the service
dwell timer to animate Life Forge actors, with traffic controls in the example project.

## Road types

A type is a file, an ordered list of strips from left to right:

```
{
  "format": "azora-road", "version": 1,
  "name": "Lane and a verge", "family": "Rural", "speed": 13.889, "fall": 0.02,
  "strips": [
    { "use": "Lane", "width": 3.5, "way": "Forward", "line": "Solid" },
    { "use": "Verge", "width": 2, "surface": "Grass" }
  ]
}
```

| Field | Values |
| --- | --- |
| `use` | `Lane`, `Parking`, `Bike`, `Shoulder`, `Gutter`, `Curb`, `Sidewalk`, `Median`, `Verge`, `Bus`, `Tram`, `Trolleybus`, `Emergency`, `Railway`, `Guardrail`, `Platform` |
| `way` | `Forward`, `Backward`, `Both`, `None`, `Reversible` (currently forward), `Reversed` (currently backward) |
| `poles` on Tram | `CentreT`, `Trackside`, `Roadside`, `Suspended` |
| `arms` on Trolleybus | `Split` (default), `Joined` |
| `gates` on Railway | `Open` (default), `Automatic` (game control) |
| `surface` | `Asphalt`, `Concrete`, `Paving`, `Curbstone`, `Gravel`, `Dirt`, `Grass` |
| `line`, on its right border | `None`, `Solid`, `Dashed`, `Double`, `SolidDashed`, `DashedSolid`, with `lineWidth`, `paint` (`White`, `Yellow`), `dash`, `gap` |
| `coat` | The colour it is painted in all over: `None`, `Red`, `Green` |
| `sign`, every `signEvery` metres | `None`, `Bicycle`, `Walker`, `Arrow`, `BicycleArrow`, `WalkerArrow`; turned the way one goes there, by turns where one goes both ways |
| `wear` | How much of its paint is gone, from 0 to 1: its coat, its signs and the lines at both of its borders |
| `height` | Metres above the carriageway. A step between two strips is a face, and wheels feel it |
| `speed` | Metres a second. `fall`: metres lower for each metre from the middle |

A dash is as long as its type says on the inside and on the outside of a bend: each line is measured for itself, and what does not come out even goes into its gaps.

How steep a street may be, how round its crests and hollows are, and what is beside it come from `speed` by a few rules that name no country. A type can say otherwise with `grading`, each number for itself:

| In `grading` | What it says | Without it |
| --- | --- | --- |
| `steepest` | Metres up for each metre along | 0.135 less 0.0027 for each m/s, from 0.04 to 0.12 |
| `crest`, `hollow` | Their least radius, seen from the side, in metres | As it takes to see 0.3 m that lies on the road, and so that nobody is lifted by more than 0.5 m/s²; 60 at least |
| `cutSlope`, `fillSlope` | How much a bank rises in a cut, and falls from a fill, for each metre | 0.5 |
| `bank` | So wide a bank may be; beyond that there is a wall | 24 m |
| `bridgeFrom`, `tunnelFrom` | So high above the land it is a bridge, and so deep below a tunnel | 5 m, 14 m |
| `clearance` | Room for whoever drives below | 4.7 m |
| `bend` | The least radius of its bends, for its middle | What its lanes need to get round, and what one sees and holds at its speed: 9.5 m for a street or a mountain road, over 200 m for a highway |

A bend that is tighter is not built: one that is drawn or pulled in Studio stays on the tightest there may be, and one from an older scene is laid rounder.

Streets share their types: a file that is saved again changes every street that has it. Grass grows on strips of `Grass` and on no other. Neutral types come with the Engine, with their materials: streets, roads, a highway, a ramp, a path, and tracks for bicycles.

```sh
bash tools/import-standard-materials.sh PROJECT roads
```

Their sizes belong to no country. Copy one and give it yours.

### Tracks for bicycles

A track is a strip of `Bike` like any other, on a street (`street-bikes`, `street-cycle-track`) or a way of its own. The four kinds are made of the fields above, and each is there with one lane a way and, as `-wide`, with two:

| Type | What it is |
| --- | --- |
| `cycle-shared` | Bicycles beside who walks, with a line between them and the sign of each |
| `cycle-red` | Red all over, with a sign that has an arrow |
| `cycle-dashed` | Asphalt with white dashes in the middle |
| `cycle-yellow` | Asphalt with yellow dashes in the middle |
| `cycle-one-way` | One lane, one way |

Give a strip another `width`, add one for another lane, set its `wear`.

## Where streets meet

One arm is an end. Two go on into each other, with a taper where their types differ. Three and more, at any angle, are an intersection: curbs and sidewalks run round its corners, wide roads get lanes to wait in before they turn left, a ramp gets a lane to slow down or to speed up in, and medians end with a nose. `solveNode` in [solve](src/solve.az) decides all of this in one place, from the streets alone.

What somebody wants otherwise is set at the node and names streets by their keys, so it stays when they are moved, bent or split:

```azora
import engine.roads.settingchanges
import engine.roads.settings

var settings: NodeSettings = .()
fin mainStreet = armName("main-street", true)      // the end of that street, as its name in the settings
settings.putArm(ArmSetting(mainStreet, waiting: 2, length: 40.0))
settings.putCorner(CornerSetting(mainStreet, armName("side-street", false), 12.0))
world.insert(node, RoadIntersection(radius: 6.0, settings: settingsText(settings)))
world.insert(other, Roundabout(radius: 18.0, lanes: 2))
```

| Setting | What it says |
| --- | --- |
| `CornerSetting` | The radius of one corner; how wide a lane is that goes round it beside an island |
| `ArmSetting` | Lanes to turn left, to turn right and to join from; their length and taper; the median; curbs that come forward |
| `LaneLink` | One lane leads into another, or does not; with no lane named, nobody turns there |
| `opening`, `closed` | A place to turn back in a median; a median that goes on through |
| `bare` | Nothing is painted there |

A size that has no room is not built, and `unmetIn` says so in words. `NodeShape.fault` says why streets cannot meet: too short, too near to each other, no room for the roundabout.

### What is painted there

`marksAt` in [nodemarks](src/nodemarks.az) says it for a whole node, from what the streets are. It is what such places have in common everywhere, and belongs to no country:

- A crossing where sidewalks lead along both sides of a street, at nodes of three streets or more.
- A line to stop at for whoever has to let others go first; where no street is greater than the others, for all.
- The lines at the edge of a road go on round its corners. Those of the greater road, and the colour of its tracks, go on through: whole where no street leads off, in short dashes where one does.
- A dashed line at the ring of a roundabout.
- On each lane, 7 m and 27 m before the end of the street, the arrow of the ways it leads to, where lanes lead to different ones.

Every way across is a `Movement`, from one lane into another, with what it crosses, what it joins and who gives way. Drivers do not obey that yet.

## On the land

A street goes over the land as an engineer would lay it: as little earth moved as possible, no steeper than its type allows, round over crests and through hollows, and with a cut, a bank, a wall, a bridge or a tunnel where the land is not where the street is. Nodes get their heights first and all together, then each street between two of them. The solver knows the land without its roads, so a street never answers to its own cut, and the same world always has the same heights, whoever came first.

Whoever shapes the land says so, and gets one edit that takes back the land's streets as well:

```azora
import engine.roads.edit
import engine.roads.following
import engine.roads.netheights

insertResource(world, FollowLand())     // an editor; without it streets stay as they are
beginShaping(world)
shapeAround(world, x, z, radius)        // before each stamp of the brush
fin roads = endShaping(world)           // putRoads(world, roads.after, roads.before) takes it back
```

In between, the streets go along one step at a time: the next step begins when pavement and land of the last one are there. In the browser, which has no threads, they go along when the brush rests. An edit goes on from node to node only as far as slopes are at their limit; whatever is beyond that stays the same to the last digit.

What somebody wants otherwise is held, and named in metres from the start of the street:

```azora
import engine.roads.marks
import engine.roads.sketch

var sketch = sketchOf(world)
sketch.raise(world, node, 12.0)                     // a node is held there; sketch.release lets it go
var marks: StreetMarks = .()
marks.addPin(.(60.0, 9.5))                          // 9.5 m high after 60 m
marks.banks.add(.(20.0, 90.0, .Left, .Wall))        // a wall on its left
sketch.mark(world, street, marks)
```

They stay at their place when the street is bent, split or joined. `sketch.lost` names those whose place is gone. What cannot be met is built as well as it can be and is in `roadHeightChecks(world)`, with its reason and from where to where: too steep, a crest or a hollow too sharp, two heights held too far apart, too little room under another road, an end taken far from the land.

A wall stands where a bank has no room beside another road or on a steep side, or where somebody wants one. Wheels are stopped by it, and by the parapets of bridges and walls.

## Modules

| Module | What it has |
| --- | --- |
| [parts](src/parts.az), [network](src/network.az) | The components; the table of a world's streets, and what changed in it |
| [types](src/types.az), [section](src/section.az) | Road types and their files; cross-sections, and one going over into another |
| [curve](src/curve.az), [fitting](src/fitting.az) | Curves; the fewest clean ones through a line drawn by hand |
| [solve](src/solve.az), [planning](src/planning.az), [approaches](src/approaches.az) | How streets meet, and heights along a street; which lanes they get before a node; the street with those |
| [armtracks](src/armtracks.az), [corners](src/corners.az), [ringcorner](src/ringcorner.az), [rounds](src/rounds.az) | Edges and the circles that touch them; roundabouts |
| [fill](src/fill.az), [junction](src/junction.az), [junctionparts](src/junctionparts.az), [junctionland](src/junctionland.az), [islands](src/islands.az) | The surface of a node, and the cut in the land under it |
| [limits](src/limits.az), [profile](src/profile.az), [levels](src/levels.az) | What a type allows; the heights of one street; those of all nodes together |
| [nettable](src/nettable.az), [netheights](src/netheights.az), [heightchecks](src/heightchecks.az) | The table of streets; what is solved again after an edit, and how far that goes; what cannot be met |
| [marks](src/marks.az), [stretches](src/stretches.az), [markediting](src/markediting.az) | Pins, locks and banks of a street; cutting and joining stretches; changing them |
| [sides](src/sides.az), [sidewalls](src/sidewalls.az) | Where walls stand; what is kept of them, and their faces |
| [following](src/following.az), [journal](src/journal.az) | A stroke of a brush as one edit; what streets were before |
| [profileline](src/profileline.az), [contour](src/contour.az) | A road seen from the side, with its crossings; places of one height |
| [settings](src/settings.az), [settingchanges](src/settingchanges.az) | What is set at a node, and changing it one thing at a time |
| [movements](src/movements.az), [roundlanes](src/roundlanes.az), [nodelines](src/nodelines.az), [nodelanes](src/nodelanes.az) | Which lane leads where and who gives way; lines through a node; the ends of the lanes there |
| [nodemarks](src/nodemarks.az), [laneways](src/laneways.az), [streetpaint](src/streetpaint.az) | What is painted at a node; the arrows of the lanes before it; paint on streets, and the pictures it needs (`paintOf`) |
| [mapping](src/mapping.az) | The streets on the map that is drawn when a scene is saved in Studio |
| [lanemap](src/lanemap.az), [worldlanes](src/worldlanes.az) | The streets of a whole world for routes, also where nothing is loaded |
| [surface](src/surface.az), [deck](src/deck.az), [tiles](src/tiles.az), [workers](src/workers.az) | Triangles, contact, lines and the cut in the land, by squares, beside the game |
| [turns](src/turns.az), [streetlanes](src/streetlanes.az), [networklanes](src/networklanes.az), [lanes](src/lanes.az) | Lanes along streets and across nodes, in the `LaneGraph` of `buildLaneGraph(world)`; `updateLaneGraph` changes those whose streets changed, two frames later for whoever is `patient` |
| [sketch](src/sketch.az), [sketchnodes](src/sketchnodes.az), [checks](src/checks.az), [snapping](src/snapping.az), [beside](src/beside.az) | Drawing, splitting, bending, crossing and retyping on a plan; what cannot be built and why; where a pointer means |
| [edit](src/edit.az) | A plan shown in the world, and one action that can be undone |
| [convert](src/convert.az) | `SplineRoad`s and `RoadJunction`s as streets |
| [roads](src/roads.az), [corridor](src/corridor.az), [lanebuild](src/lanebuild.az) | `SplineRoad`, `RoadPoint` and `RoadJunction` |

To change streets in code as Studio does, with crossings made and heights solved:

```azora
import engine.roads.curve
import engine.roads.edit
import engine.roads.sketch

var sketch = sketchOf(world)
sketch.draw(world, .(.(-50.0, 0.0, 20.0)), .(.(50.0, 0.0, 20.0)),
    straightCurve(.(-50.0, 20.0), .(50.0, 20.0)), "Roads/street.azon")
var draft: RoadDraft = .()
draft.show(world, sketch)
fin edit = draft.finish(world)          // putRoads(world, edit.after, edit.before) takes it back
```

## Worlds in squares

In a world of `azora-world-partition` streets are in a layer of their own, `<world>/roads`. A node is written in the square it stands in, a street in every square it passes, once under its key, with its solved heights. The order in which squares come makes no difference, and a street stays until the last of them goes. An intersection is in every square that it reaches into, with all of its streets, so none is ever solved by halves. The package does not know who loads them: both use `engine.scene.cells`.

Beside the squares is `streets.azon`, a small map of all streets and of what leads into what: 61 KB for 100 km. `laneMap(world, lanes)` has it, its `plan` finds a way over it, and `lanesAlong` says which of the lanes that are loaded follow that. `Journey` in [azora-driving](../azora-driving/README.md) does all of it for a car. Whoever writes squares himself imports `engine.roads.worldlanes`, or the map is not kept up.

A stroke of a brush, or a height that is held, fetches the squares that it goes on into before it changes them.

A world that is generated has such streets with `network` of its `WorldRecipe` on: settlements with a grid and a roundabout, and roads between them that meet in nodes. Without it a recipe makes the world it always made.

## Old roads

`SplineRoad`, `RoadPoint` and `RoadJunction` go on as they were, beside the network and in the same `LaneGraph`. **Convert to Network** in Studio makes streets of them. A roundabout becomes a node with a `Roundabout` of its size. What does not come along, as crosswalks and signals, is said.

## What it does not do yet

- No signs on posts and no signals, no words or numbers on the asphalt, and no driver who gives way or stops at a line. What is painted is the same in every country.
- One drives on the right: `drivesOnTheRight()` in [movements](src/movements.az) is the only place that says so, and there is no switch for it.
- Two streets that cross without a node lie on each other. Drawing in Studio makes a node there.
- A roundabout has no lanes that lead round its corners.
- Bridges and tunnels are one plain kind. Pillars are 35 m long and no longer.
- Water is not looked at: a street goes down to the bed of a lake as it goes into a valley, unless its heights are held.
- Streets do not bank in bends.
- On Vulkan streets have no lane lines, because laid decals are not there yet. On Metal and in the browser they are.
- An old `SplineRoad` that ends at a node of the network is not joined to it.
