# Roads

[Test network](../../tests/road-network/src/main.az) · [Intersections](../../tests/road-junctions/src/main.az) · [In squares](../../tests/road-cells/src/main.az) · Design of the [network](../../ROADMAPs/ROADS_STAGE_3_NETWORK_2026_12_28.md) and of its [intersections](../../ROADMAPs/ROADS_STAGE_4_INTERSECTIONS_2026_12_29.md) · [Plan](../../ROADMAPs/ROADS_PLAN_2026_12_23.md) · [Traffic](../azora-driving/README.md)

Streets that are drawn, driven on and driven along. A street is a `RoadSegment` between two `RoadNode`s, with a road type. From that alone come the asphalt, the curbs one feels, sidewalks, lane lines, the cut in the land, bridges, tunnels, and the lanes that traffic takes.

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
| `RoadElevation` | What it does in between: `Automatic` goes over what is far below it, or `OnGround`, `Bridge`, `Tunnel` |
| `RoadIntersection` | On a node: what somebody wants otherwise than its streets do by themselves. Without it all is automatic |
| `Roundabout` | On a node: one drives round it. Its radius, lanes, apron and grass; as large as it needs to be without them |
| `RoadProfile`, `RoadPatch` | What was solved: the heights along a street and what its nodes take of it; how far a node reaches. Made and kept up by the package, and saved, so a game never asks the land |
| `RoadGroup` | Holds the nodes and streets of a scene together in its list |

Keys are text and are what is saved. `StartsAt` and `EndsAt` are the relations between the entities, and follow the keys.

Change any of them at any time: only the squares of 64 m that it touches are built again, beside the game. `RoadProfile` alone is not to be written.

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
| `use` | `Lane`, `Parking`, `Bike`, `Shoulder`, `Gutter`, `Curb`, `Sidewalk`, `Median`, `Verge` |
| `way` | `Forward`, `Backward`, `Both`, `None` |
| `surface` | `Asphalt`, `Concrete`, `Paving`, `Curbstone`, `Gravel`, `Dirt`, `Grass` |
| `line`, on its right border | `None`, `Solid`, `Dashed`, `Double`, `SolidDashed`, `DashedSolid`, with `lineWidth`, `paint` (`White`, `Yellow`), `dash`, `gap` |
| `height` | Metres above the carriageway. A step between two strips is a face, and wheels feel it |
| `speed` | Metres a second. `fall`: metres lower for each metre from the middle |

Streets share their types: a file that is saved again changes every street that has it. Grass grows on strips of `Grass` and on no other. Eleven neutral types come with the Engine, with their materials:

```sh
bash tools/import-standard-materials.sh PROJECT roads
```

Their sizes belong to no country. Copy one and give it yours.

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

A size that has no room is not built, and `unmetIn` says so in words. `NodeShape.fault` says why streets cannot meet: too short, too near to each other, no room for the roundabout.

Every way across is a `Movement`, from one lane into another, with what it crosses, what it joins and who gives way. Drivers do not obey that yet.

## Modules

| Module | What it has |
| --- | --- |
| [parts](src/parts.az), [network](src/network.az) | The components; the table of a world's streets, and what changed in it |
| [types](src/types.az), [section](src/section.az) | Road types and their files; cross-sections, and one going over into another |
| [curve](src/curve.az), [fitting](src/fitting.az) | Curves; the fewest clean ones through a line drawn by hand |
| [solve](src/solve.az), [planning](src/planning.az), [approaches](src/approaches.az) | How streets meet, and heights along a street; which lanes they get before a node; the street with those |
| [armtracks](src/armtracks.az), [corners](src/corners.az), [ringcorner](src/ringcorner.az), [rounds](src/rounds.az) | Edges and the circles that touch them; roundabouts |
| [fill](src/fill.az), [junction](src/junction.az), [junctionparts](src/junctionparts.az), [junctionland](src/junctionland.az), [islands](src/islands.az) | The surface of a node, and the cut in the land under it |
| [settings](src/settings.az), [settingchanges](src/settingchanges.az) | What is set at a node, and changing it one thing at a time |
| [movements](src/movements.az), [roundlanes](src/roundlanes.az), [nodelines](src/nodelines.az), [nodelanes](src/nodelanes.az) | Which lane leads where and who gives way; lines through a node; the ends of the lanes there |
| [lanemap](src/lanemap.az), [worldlanes](src/worldlanes.az) | The streets of a whole world for routes, also where nothing is loaded |
| [surface](src/surface.az), [deck](src/deck.az), [tiles](src/tiles.az), [workers](src/workers.az) | Triangles, contact, lines and the cut in the land, by squares, beside the game |
| [turns](src/turns.az), [streetlanes](src/streetlanes.az), [networklanes](src/networklanes.az), [lanes](src/lanes.az) | Lanes along streets and across nodes, in the `LaneGraph` of `buildLaneGraph(world)` |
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

A world that is generated has such streets with `network` of its `WorldRecipe` on: settlements with a grid and a roundabout, and roads between them that meet in nodes. Without it a recipe makes the world it always made.

## Old roads

`SplineRoad`, `RoadPoint` and `RoadJunction` go on as they were, beside the network and in the same `LaneGraph`. **Convert to Network** in Studio makes streets of them. A roundabout becomes a node with a `Roundabout` of its size. What does not come along, as crosswalks and signals, is said.

## What it does not do yet

- No arrows, stop lines, crosswalks, signs or signals, and no driver who gives way. The solver says where a stop line and a crossing would lie (`ArmShape.stop`, `.crossing`).
- One drives on the right: `drivesOnTheRight()` in [movements](src/movements.az) is the only place that says so, and there is no switch for it.
- Two streets that cross without a node lie on each other. Drawing in Studio makes a node there.
- A roundabout has no lanes that lead round its corners.
- Bridges and tunnels are one plain kind. Parapets are seen and do not hold a car; pillars are 35 m long and no longer.
- The land that is sculpted under a street after it was drawn does not move it, until something at the street changes.
- On Vulkan streets have no lane lines, because laid decals are not there yet. On Metal and in the browser they are.
- An old `SplineRoad` that ends at a node of the network is not joined to it.
