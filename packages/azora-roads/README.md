# Roads

[Test network](../../tests/road-network/src/main.az) · [In squares](../../tests/road-cells/src/main.az) · [Design](../../ROADMAPs/ROADS_STAGE_3_NETWORK_2026_12_28.md) · [Plan](../../ROADMAPs/ROADS_PLAN_2026_12_23.md) · [Traffic](../azora-driving/README.md)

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
| `RoadProfile` | What was solved: the heights along it. Made and kept up by the package, and saved, so a game never asks the land |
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

Streets share their types: a file that is saved again changes every street that has it. Grass grows on strips of `Grass` and on no other. Nine neutral types come with the Engine, with their materials:

```sh
bash tools/import-standard-materials.sh PROJECT roads
```

Their sizes belong to no country. Copy one and give it yours.

## Where streets meet

One arm is an end. Two go on into each other, with a taper where their types differ. Three and more get one plain patch, up to which each arm brings its lines and its curbs. `solveNode` in [solve](src/solve.az) decides all of this in one place.

## Modules

| Module | What it has |
| --- | --- |
| [parts](src/parts.az), [network](src/network.az) | The components; the table of a world's streets, and what changed in it |
| [types](src/types.az), [section](src/section.az) | Road types and their files; cross-sections, and one going over into another |
| [curve](src/curve.az), [fitting](src/fitting.az) | Curves; the fewest clean ones through a line drawn by hand |
| [solve](src/solve.az) | Nodes, and heights along a street |
| [surface](src/surface.az), [deck](src/deck.az), [tiles](src/tiles.az), [workers](src/workers.az) | Triangles, contact, lines and the cut in the land, by squares, beside the game |
| [turns](src/turns.az), [networklanes](src/networklanes.az), [lanes](src/lanes.az) | Lanes along streets and across nodes, in the `LaneGraph` of `buildLaneGraph(world)` |
| [sketch](src/sketch.az), [checks](src/checks.az), [snapping](src/snapping.az), [beside](src/beside.az) | Drawing, splitting, bending, crossing and retyping on a plan; what cannot be built and why; where a pointer means |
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

In a world of `azora-world-partition` streets are in a layer of their own, `<world>/roads`. A node is written in the square it stands in, a street in every square it passes, once under its key, with its solved heights. The order in which squares come makes no difference, and a street stays until the last of them goes. The package does not know who loads them: both use `engine.scene.cells`.

## Old roads

`SplineRoad`, `RoadPoint` and `RoadJunction` go on as they were, beside the network and in the same `LaneGraph`. **Convert to Network** in Studio makes streets of them. What a street cannot keep, as the island of a roundabout, it says.

## What it does not do yet

- Corners at crossings are straight: no radii, islands, turn lanes, crosswalks, signs or signals. Two streets that leave a node almost the same way do not meet well.
- Bridges and tunnels are one plain kind. Parapets are seen and do not hold a car; pillars are 35 m long and no longer.
- The land that is sculpted under a street after it was drawn does not move it, until something at the street changes.
- On Vulkan and in the browser streets have no lane lines, because laid decals are not there yet.
- An old `SplineRoad` that ends at a node of the network is not joined to it.
